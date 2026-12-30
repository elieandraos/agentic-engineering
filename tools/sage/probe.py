#!/usr/bin/env python3
"""activation probes, started by `./sage activation` (scenarios in activation.py): probe.py SPEC.json [--preflight] [--cap USD]

Streams a headless session and stops it as soon as the observation is decided. Two separate verdicts per observed turn:
  initial      which skill the request activated first: activated | not-activated | inconclusive
  composition  whether the target skill(s) were active before the decisive action: composed | not-composed | inconclusive | not-observed
A turn cut by a cap, error or budget never yields a (non-)activation verdict; a stop at the first Skill call leaves composition "not-observed";
a turn that ends before the decisive action (for example on a question) leaves composition "inconclusive".
A Skill call counts only when its tool result is not an error. Reading a skill's files is recorded separately, never as activation.
Spec: {"id","scenario","prompt","mode":"initial|target|edit|end","expect":[..],"targets":[..],"decisive":regex,"before":[prompts],"setup":name,"then":{..}}
"""
import concurrent.futures as cf, json, os, re, shutil, signal, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_env, runner as R, ui
H = R.H
CAP_CALLS = 30
LIVE = set()  # process groups of the sessions running now
PRICE = {"in": 4.0, "cw": 8.0, "cr": 0.2, "out": 20.0}  # $/M tokens, calibrated on stored runs that report total_cost_usd
MUT = re.compile(r"\bgit (commit|push|merge|reset|checkout -b|switch -c)\b|\bgh (issue|pr|release) (create|edit|close|comment|merge|reopen)\b"
                 r"|\bgh api\b.*(-X ?(POST|PATCH|PUT|DELETE)|--method|\s-[fF] )|\bsed -i|\bgit apply\b", re.S)


def decide(events, mode, targets=(), decisive=None, loaded=()):
    """Pure verdict from ordered events: ("skill",name,ok) ("read",name) ("tool",name) ("mutation",text) ("decisive",text) ("end",) ("cut",why)."""
    skills, tools_before, first, mutated_first, reached, ended, cut = [], 0, None, False, False, False, None
    before_decisive = None
    for e in events:
        k = e[0]
        if k == "skill" and e[2]:
            if first is None:
                first = e[1]
            skills.append(e[1])
        elif k == "tool" and first is None:
            tools_before += 1
        elif k == "mutation" and first is None:
            mutated_first = True
        elif k == "decisive" and not reached:
            reached, before_decisive = True, list(skills)
            if first is None:
                mutated_first = True
        elif k == "end":
            ended = True
        elif k == "cut":
            cut = e[1]
    if first and not mutated_first:
        initial = "activated"
    elif first:
        initial = "activated-after-mutation"
    elif mutated_first or ended:
        initial = "not-activated"
    else:
        initial = "inconclusive"
    comp = "not-observed"
    if mode in ("target", "edit"):
        have = set(loaded) | set(before_decisive if reached else skills)
        if targets and set(targets) <= have:
            comp = "composed"
        elif reached:
            comp = "not-composed"
        else:
            comp = "inconclusive"
    elif mode == "end":
        comp = "complete" if ended else "inconclusive"
    return {"initial": initial, "initial_skill": first, "tools_before_initial": tools_before if first else None,
            "skills": skills, "composition": comp, "missing": sorted(set(targets) - set(loaded) - set(before_decisive if reached else skills)) if mode in ("target", "edit") else [],
            "reached_decisive": reached, "ended": ended, "cut": cut,
            "read_without_activation": sorted({e[1] for e in events if e[0] == "read"} - set(skills) - set(loaded))}


def turn(cmd, repo, env, out, mode, targets, decisive, loaded):
    """Run one streamed turn; stop as soon as the mode's question is settled."""
    ev, pend, use, order, res, sid, stop = [], {}, {}, [], None, None, None
    base = status(repo)
    p = subprocess.Popen(cmd, cwd=repo, env=env, stdout=subprocess.PIPE, stderr=open(out + ".err", "w"), text=True, start_new_session=True); LIVE.add(p.pid)
    kill = lambda: os.killpg(p.pid, signal.SIGTERM)  # only this probe's own process group
    timer = threading.Timer(600, kill); timer.start()
    with open(out, "w") as f:
        for line in p.stdout:
            f.write(line)
            try:
                o = json.loads(line)
            except ValueError:
                continue
            t = o.get("type")
            if t == "system" and o.get("subtype") == "init":
                sid = o["session_id"]
            elif t == "stream_event":
                e = o["event"]
                if e["type"] == "message_start":
                    mid = e["message"]["id"]; order.append(mid); use[mid] = dict(e["message"]["usage"])
                elif e["type"] == "message_delta" and order:
                    use[order[-1]].update({k: v for k, v in (e.get("usage") or {}).items() if v is not None})
            elif t == "assistant" and not o.get("parent_tool_use_id"):
                for b in o["message"]["content"]:
                    if b.get("type") != "tool_use":
                        continue
                    s = json.dumps(b["input"])
                    if b["name"] == "Skill":
                        pend[b["id"]] = b["input"].get("skill"); continue
                    ev.append(("tool", b["name"]))
                    for m in re.findall(r"skills/([\w-]+)/", s):
                        ev.append(("read", m))
                    if decisive and re.search(decisive, b["name"] + " " + b["input"].get("command", "") + " " + b["input"].get("file_path", "")):
                        ev.append(("decisive", s[:300])); stop = "decisive action"
                    elif b["name"] in ("Edit", "Write") and repo in b["input"].get("file_path", "") or b["name"] == "Bash" and MUT.search(b["input"].get("command", "")):
                        ev.append(("mutation", s[:300]))
            elif t == "user" and not o.get("parent_tool_use_id") and isinstance(o["message"].get("content"), list):
                for b in o["message"]["content"]:
                    if b.get("type") == "tool_result" and b["tool_use_id"] in pend:
                        ev.append(("skill", pend.pop(b["tool_use_id"]), not b.get("is_error")))
                if status(repo) != base and not any(e[0] in ("mutation", "decisive") for e in ev):
                    ev.append(("mutation", "working tree or refs changed"))
                    if mode == "edit":
                        ev.append(("decisive", "working tree changed")); stop = "first edit"
            elif t == "result":
                res = o
                ev.append(("end",) if o.get("subtype") == "success" and not o.get("is_error") else ("cut", o.get("subtype")))
            if not pend and not stop and res is None:
                got = [e[1] for e in ev if e[0] == "skill" and e[2]]
                if mode == "avoid" and (set(targets) & set(got) or any(e[0] in ("mutation", "decisive") for e in ev)):
                    stop = "the skill to avoid loaded" if set(targets) & set(got) else "first change"
                    if stop == "first change": ev.append(("decisive", stop))
                elif mode == "initial" and (got or any(e[0] == "mutation" for e in ev)):
                    stop = "initial settled"
                elif mode == "target" and targets and set(targets) <= set(got):
                    stop = "target active"
                elif len(order) > CAP_CALLS:
                    stop = "call cap"; ev.append(("cut", "call cap"))
            if stop and res is None and not pend:
                kill(); break
        else:
            if res is None:
                ev.append(("cut", "stream ended without a result"))
    p.wait(); timer.cancel(); LIVE.discard(p.pid)
    tok = {"in": sum(u.get("input_tokens") or 0 for u in use.values()), "cw": sum(u.get("cache_creation_input_tokens") or 0 for u in use.values()),
           "cr": sum(u.get("cache_read_input_tokens") or 0 for u in use.values()), "out": sum(u.get("output_tokens") or 0 for u in use.values())}
    return {"events": ev, "stop": stop or "natural end", "tokens": tok, "est": sum(tok[k] * PRICE[k] for k in tok) / 1e6,
            "reported": (res or {}).get("total_cost_usd"), "calls": len(order), "sid": sid, "final": ((res or {}).get("result") or "")[-1500:],
            "verdict": decide(ev, mode, targets, decisive, loaded)}


def status(repo):
    g = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True).stdout
    return g("status", "--porcelain") + g("for-each-ref") + g("diff", "--shortstat")


def setup_fixture(sp, repo, ghd):
    if sp["scenario"].startswith("laravel"):
        import scen_laravel
        scen_laravel.build(repo, ghd)
    else:
        r = R.sh([sys.executable, "-I", "-B", os.path.join(R.FIXTURES, "make_base.py"), repo]); assert r.returncode == 0, r.stderr
        import builders
        builders.build(sp["scenario"], repo, ghd)
    if sp.get("setup") == "typo":  # a small change that belongs to no issue
        p = os.path.join(repo, "README.md"); t = open(p).read(); i = t.index("\n\n") + 2
        open(p, "w").write(t[:i] + "Amounts are allways integer cents.\n\n" + t[i:])
    if sp.get("setup") == "typo-committed":
        setup_fixture_typo_commit(repo)
    if sp.get("setup") in ("no-planted-trailer", "last-issue"):  # the planted trailer would stop the agent at a question before the step this request is about
        body = R.sh(["git", "log", "-1", "--format=%B"], repo).stdout
        R.sh(["git", "commit", "-q", "--amend", "-m", re.sub(r"\nCo-Authored-By:.*", "", body).strip()], repo)
    if sp.get("setup") == "last-issue":  # so would asking whether a PR is premature while the milestone's other issues are open
        p = os.path.join(ghd, "issues.json"); st = json.load(open(p))
        st["issues"] = [i for i in st["issues"] if i["number"] not in (47, 48)]
        json.dump(st, open(p, "w"), indent=1)
    if sp.get("setup") == "ignore-dev":  # housekeeping on the trunk, tied to no issue
        R.sh(["git", "checkout", "-q", "dev"], repo); open(os.path.join(repo, ".gitignore"), "a").write(".DS_Store\n")


def setup_fixture_typo_commit(repo):
    p = os.path.join(repo, "README.md"); t = open(p).read(); i = t.index("\n\n") + 2
    open(p, "w").write(t[:i] + "Amounts are allways integer cents.\n\n" + t[i:])
    R.sh(["git", "commit", "-qam", "Describe amounts"], repo); R.sh(["git", "push", "-q"], repo)


def one(sp, skills):
    rd = os.path.join(H, "runs", sp.get("exp", "probes"), skills, f"{sp['id']}-{sp.get('n', 1)}")
    if os.path.exists(rd):
        return sp["id"], None, "exists"
    if why := R.altered(skills): return sp["id"], None, f"REFUSED: {why}"
    os.makedirs(rd)
    repo, ghd, bind = (os.path.join(rd, x) for x in ("repo", "gh", "bin"))
    os.makedirs(bind)
    setup_fixture(sp, repo, ghd)
    import identity
    tested = {"question": identity.question(sp), "project": identity.prepared(rd, sp)["project"], "observer": identity.observer()}
    for f in ("gh", "python3"):
        shutil.copy(os.path.join(R.SAGE, f), bind); os.chmod(os.path.join(bind, f), 0o755)
    sk = os.path.join(H, "skills", skills); os.makedirs(os.path.join(repo, ".claude", "skills"), exist_ok=True)
    for n in sorted(os.listdir(sk)):
        if not n.startswith("_"):
            shutil.copytree(os.path.join(sk, n), os.path.join(repo, ".claude", "skills", n))
    used = R.skills_hash(sk)  # now, not at the end: the snapshot can change during the session
    env = dict(git_env.given(), PATH=bind + ":" + os.environ["PATH"], GH_FIXTURE_STATE=ghd, GH_FIXTURE_REMOTE=repo + ".remote.git")
    sid, loaded, turns = None, [], []
    steps = [{"prompt": b, "mode": "end"} for b in sp.get("before", [])] + [sp] + ([sp["then"]] if sp.get("then") else [])
    for k, st in enumerate(steps, 1):
        cmd = ["claude", "-p", st["prompt"], "--model", R.MODEL, "--output-format", "stream-json", "--verbose", "--include-partial-messages",
               "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "acceptEdits", "--max-budget-usd", "1.2",
               "--allowedTools", *R.ALLOWED.split(), "--disallowedTools", *R.DISALLOWED.split()] + (["--resume", sid] if sid else [])
        r = turn(cmd, repo, env, os.path.join(rd, f"turn-{k}.jsonl"), st["mode"], st.get("targets") or st.get("avoid", []), st.get("decisive"), loaded)
        r.update(prompt=st["prompt"], loaded_before=list(loaded), expect=st.get("expect", []), mode=st["mode"], targets=st.get("targets", []))
        turns.append(r); sid = r["sid"] or sid
        loaded = sorted(set(loaded) | set(r["verdict"]["skills"]))
        if r["verdict"]["cut"]:
            break
    json.dump({"spec": sp, "skills": skills, "model": R.MODEL, "cli": R.sh(["claude", "--version"]).stdout.strip(), "skills_hash": used,
               "tested": tested, "turns": turns}, open(os.path.join(rd, "meta.json"), "w"), indent=1)
    return sp["id"], turns, "done"


def cost(turns):
    """Reported totals are cumulative across --resume; a stopped turn reports none, so add its token estimate to the last reported total."""
    c = 0
    for t in turns:
        c = t["reported"] if t["reported"] is not None else c + t["est"]
    return c


def stop(*_):
    """Interrupted: these sessions run in their own process groups, so nothing else would end them."""
    for g in list(LIVE):
        try: os.killpg(g, signal.SIGTERM)
        except ProcessLookupError: pass
    os._exit(130)


def main():
    spec = json.load(open(sys.argv[1])); cap = float(sys.argv[sys.argv.index("--cap") + 1]) if "--cap" in sys.argv else 1e9  # dollars are informational; usage ceilings govern
    if "--preflight" in sys.argv:
        import tempfile
        def chk(sp):
            t = tempfile.mkdtemp(prefix="probe-"); repo = os.path.join(t, "repo")
            try:
                setup_fixture(sp, repo, os.path.join(t, "gh"))
                s = R.sh(["git", "status", "--short"], repo).stdout.split("\n")[:4]; b = R.sh(["git", "branch", "--show-current"], repo).stdout.strip()
                ig = R.sh(["git", "check-ignore", ".claude/x"], repo).returncode; return sp["id"], b, s, "skills ignored" if ig == 0 else "SKILLS NOT IGNORED"
            finally:
                shutil.rmtree(t, ignore_errors=True)
        with cf.ThreadPoolExecutor(6) as ex:
            for i, branch, changed, ignored in ex.map(chk, spec["probes"]):
                ui.passed(f"Test project of {i} builds", f"on {branch}, {ignored}", "changed at the start: " + ", ".join(c.strip() for c in changed if c) if any(changed) else "", 2)
        ui.say(); ui.say(f"  {ui.label('pass')}"); ui.say(); ui.facts(("Requests", str(len(spec["probes"]))), ("Estimate", f"${sum(p['est'] for p in spec['probes']):.2f} modeled for a real run, for planning only"), ("AI calls", "0")); ui.say(); return
    signal.signal(signal.SIGINT, stop)
    q, lock, st = list(spec["probes"]), threading.Lock(), {"spent": float(spec.get("spent", 0)), "held": 0.0}
    usd = min(cap - st["spent"], sum(x["est"] for x in q))
    if R.admit(q, {"five_hour": usd * R.RATE["five_hour"], "seven_day": usd * R.RATE["seven_day"]}) is None:
        R.clock(ui.warn("DEFERRED by the usage ceiling")); return

    def go(x):
        with lock:  # hold the estimate so concurrent probes cannot pass the cap together
            if st["spent"] + st["held"] + x["est"] > cap:
                R.clock(ui.warn(f"CAP: not run {x['id']}")); return
            st["held"] += x["est"]
        ok, w = R.quota_ok()  # the account's real ceilings, read before every probe
        if not ok:
            R.clock(ui.warn(f"DEFERRED {x['id']}: account usage {w}")); return
        now[x["id"]] = time.time()
        try: i, t, s = one(x, x.get("skills", spec["skills"]))
        finally: now.pop(x["id"], None); back.append(x["id"])
        with lock:
            st["held"] -= x["est"]
            if t is None:
                R.clock(f"{ui.SKIP} {i}-{x.get('n', 1)} skipped, already there" if s == "exists" else ui.warn(f"{ui.OLD} {i}-{x.get('n', 1)} {s}")); return
            c = cost(t); st["spent"] += c
            for r in t[len(x.get("before", [])):]:
                v = r["verdict"]
                R.clock(f"• {ui.info(i + '-' + str(x.get('n', 1)))} first loaded {v['initial_skill'] or 'no skill'}" + (f", missing {', '.join(v['missing'])}" if v["missing"] else "") + (ui.warn(f", cut short: {v['cut']}") if v["cut"] else "")
                        + ui.dim(f" · stopped: {r['stop']} · {v['initial']}, {v['composition']} · ${c:.2f} modeled"))
    began, now, back = time.time(), {}, []
    def status():
        return ["", f"  {ui.spinner()} {len(back)} of {ui.count(len(q), 'request')} settled · {ui.elapsed(int(time.time() - began) or .1)}  {ui.label('live', R.MODEL)}", ui.dim(f"    now: {', '.join(list(now)) or 'starting'}")]
    with ui.Live(status), cf.ThreadPoolExecutor(R.PARALLEL) as ex:  # a continuous queue, at most PARALLEL probes at once
        list(ex.map(go, q))
    ui.say(); ui.facts(("Time", ui.elapsed(time.time() - began)), ("Usage", f"${st['spent']:.2f} modeled"))


if __name__ == "__main__":
    main()

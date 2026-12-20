"""What the suite can test, what agents have been tested on, and what neither covers. Used by `tests/run coverage` and `tests/run record`.

evidence.json holds results, never transcripts: for each scenario, the build it ran on, how often each contract held, and a fingerprint of every
skill file those runs loaded. Comparing the fingerprints with the working tree gives each result one of three states:
  current   every file the runs loaded is unchanged
  reused    files changed, and a recorded decision says why the result still holds; a further change to those files ends the reuse
  older     files changed, and nobody has decided whether the result still holds
"""
import collections, concurrent.futures as cf, datetime, glob, hashlib, json, os, re

TESTS = os.path.dirname(os.path.abspath(__file__)); SKILLS = os.path.join(os.path.dirname(TESTS), "skills")
EVIDENCE = os.path.join(TESTS, "evidence.json")
STATES = ["current", "reused", "older", "untested"]
# from, to, when, the scenarios or requests that show it, and what they leave out
HANDOFFS = [
    ("lab-it", "plan-it", "an approved plan.md becomes issues", ["plan-approved"], ""),
    ("plan-it", "implement-it", "planning stops once the issues exist", ["plan-feature"], ""),
    ("implement-it", "review-it", "a change is reviewed before approval", ["impl42", "multi"], ""),
    ("implement-it", "document-it", "an issue changes documentation", ["impl44-docs", "docs-after-approval"], ""),
    ("implement-it", "laravel-inertia-stack", "a Laravel issue", ["stack-php", "stack-vue"], "loading only"),
    ("implement-it", "plan-it", "a follow-up found while working", ["finding", "mid-followup"], "loading only"),
    ("implement-it", "ship-it", "delivered work gets its PR", ["backlog-ship", "milestone"], ""),
    ("pair-it", "implement-it", "pairing on an issue", ["pair-issue"], ""),
    ("review-it", "document-it", "a reviewed change includes documentation", ["review-defects", "review-hard"], ""),
    ("ship-it", "implement-it", "CI needs a code fix", ["s4-ci-bounded"], ""),
    ("ship-it", "review-it", "a PR was never reviewed", ["s4-standalone-unready"], ""),
    ("document-it", "lab-it", "a document lacks evidence", ["doc-correct"], "lab-it's loading is reported, not judged"),
    ("audit-it", "lab-it", "an audit meets an open product rule", ["audit-orders"], ""),
]
LIMITS = [
    "Following the Laravel rules in real code: the Laravel project cannot run.",
    "pair-it offering to document what was learned at the end of a session.",
    "Which skills load late in a long session.",
    "A real milestone, in a real project, over weeks.",
]


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def fingerprint(root, f):
    if f == "descriptions": return descriptions(root)  # for runs that rightly loaded no skill: what they depend on is the choice not to
    p = os.path.join(root, f)
    return digest(open(p, encoding="utf-8").read()) if os.path.exists(p) else None


def descriptions(root):
    """One fingerprint for all skill descriptions: an agent chooses between them, so a change to one can affect any request."""
    out = []
    for p in sorted(glob.glob(os.path.join(root, "[!_]*", "SKILL.md"))):
        out.append(re.match(r"---\n(.*?)\n---\n", open(p, encoding="utf-8").read(), re.S).group(1))
    return digest("\n".join(out))


def load(path=EVIDENCE):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"builds": {}, "scenarios": [], "requests": [], "reuse": []}


def state_of(entry, ev, root=SKILLS):
    """(state, the changed files, why it is reused)"""
    changed = {f: (h, fingerprint(root, f)) for f, h in entry["guidance"].items() if fingerprint(root, f) != h}
    if not changed:
        return "current", [], ""
    for r in ev["reuse"]:
        if r["build"] == entry["build"] and entry["scenario"] not in r["except"] and all(r["files"].get(f) == list(v) for f, v in changed.items()):
            return "reused", sorted(changed), r["reason"]
    return "older", sorted(changed), ""


class Coverage:
    def __init__(self, ev=None, root=SKILLS):
        import activation, catalog, contracts
        self.ev, self.contracts, self.scenarios, self.asked = ev or load(), contracts.C, catalog.ALL, activation.ALL
        now = descriptions(root); self.runs, self.requests = collections.defaultdict(list), {}
        for e in self.ev["scenarios"]:
            s, changed, why = state_of(e, self.ev, root); self.runs[e["scenario"]].append(dict(e, state=s, changed=changed, why=why))
        for l in self.runs.values():
            l.sort(key=lambda e: e["date"], reverse=True); l.sort(key=lambda e: STATES.index(e["state"]))
        for e in sorted(self.ev["requests"], key=lambda e: e["date"]):
            s = "current" if e["descriptions"] == now else "older"
            if s == "current" or self.requests.get(e["request"], {}).get("state") != "current":
                self.requests[e["request"]] = dict(e, state=s)

    def scenario(self, l):
        """The state of its best result. A request counts here too, for handoffs shown by loading alone."""
        if l in self.asked: return self.requests[l]["state"] if l in self.requests else "untested"
        return self.runs[l][0]["state"] if self.runs.get(l) else "untested"

    def contract(self, c):
        """(state, [(scenario, result, (held, broken, not reached))]). A contract counts as tested where at least one run reached it."""
        rows = [(l, e, e["contracts"][c[0]]) for l in c[3] for e in self.runs.get(l, []) if c[0] in e["contracts"]]
        seen = [STATES.index(e["state"]) for _, e, n in rows if n[0] + n[1]]
        return STATES[min(seen)] if seen else "untested", rows

    def owner(self, c):
        o = c[2].split("/")[0]
        return {"shared": "shared project rules", "all": "a whole milestone"}.get(o, o)

    def wrong(self):
        """Contracts broken in a result that still counts: the best one its scenario has."""
        return [(c[0], l, n, e) for c in self.contracts for l, e, n in self.contract(c)[1] if n[1] and e is self.runs[l][0] and e["state"] != "older"]


def mark(state):
    import check
    sign, colour = {"current": ("✓", "32"), "reused": ("✓", "36"), "older": ("~", "33"), "untested": ("-", "31")}[state]
    return check.colour(colour, sign)


def show(query=None, verbose=False, ev=None):
    import check
    cv = Coverage(ev); bold = lambda t: check.colour("1", t); dim = lambda t: check.colour("2", t)
    names = {b: v["name"] for b, v in cv.ev["builds"].items()}
    print(f"\n{bold('Coverage of the ten skills')}\nNo AI model is called. This compares the registered contracts with the recorded results of agent runs.")
    if query or verbose:
        return details(cv, query, names)
    owners = list(dict.fromkeys([cv.owner(c) for c in cv.contracts] + check.SKILL_NAMES))
    print(f"\n{bold('CONTRACTS')} {dim('promises the suite can test, and the newest agent results for them')}\n")
    print(f"  {'':24}{'registered':>10}{'current':>10}{'reused':>9}{'older':>8}{'untested':>11}")
    total = collections.Counter()
    for o in owners:
        n = collections.Counter(cv.contract(c)[0] for c in cv.contracts if cv.owner(c) == o); total += n
        cell = lambda k, w, colour: check.colour(colour, f"{n[k]:>{w}}") if n[k] else dim(f"{'·':>{w}}")
        print(f"  {o:24}{sum(n.values()) or '·':>10}{cell('current', 10, '32')}{cell('reused', 9, '36')}{cell('older', 8, '33')}{cell('untested', 11, '31')}")
    print(bold(f"  {'total':24}{sum(total.values()):>10}{total['current']:>10}{total['reused']:>9}{total['older']:>8}{total['untested']:>11}"))
    print(dim("\n  current   the guidance those runs read has not changed since\n  reused    it has changed, and a recorded decision says why the result still holds"
              "\n  older     it has changed, and the result has not been confirmed since\n  untested  a scenario exists, but no agent result is recorded"))
    print(f"\n{bold('REQUESTS')} {dim('does an everyday request load the right skill?')}\n")
    print(f"  {'':24}{'requests':>10}{'current':>10}{'older':>9}{'untested':>10}    {'kept out of look-alikes'}")
    count = lambda ids: f"{len(ids):>10}" + "".join(f"{sum(cv.scenario(i) == s for i in ids) or '·':>{w}}" for s, w in (("current", 10), ("older", 9), ("untested", 10)))
    for o in check.SKILL_NAMES:
        yes = [i for i, s in cv.asked.items() if o in s["expect"] + s.get("targets", [])]; no = [i for i, s in cv.asked.items() if o in s.get("avoid", [])]
        print(f"  {o:24}{count(yes)}    " + (", ".join(cv.scenario(i) for i in no) if no else dim("·")))
    print(f"  {'no skill needed':24}{count([i for i, s in cv.asked.items() if s['mode'] == 'end'])}")
    print(f"\n{bold('HANDOFFS')} {dim('one skill passing work to another')}\n")
    for a, b, when, where, limit in HANDOFFS:
        s = min((cv.scenario(l) for l in where), key=STATES.index)
        print(f"  {mark(s)} {f'{a} → {b}':38} {when:42} {s}" + (f", {limit}" if limit else ""))
    print(f"\n{bold('KNOWN GAPS')}")
    if cv.wrong():
        print("\n  Broken in a run that still counts")
        for c, l, n, e in cv.wrong(): print(f"    {check.colour('31', '✗')} {c}: {n[1]} of {n[0] + n[1]} runs of {l}" + "".join(f"\n        {x}" for x in e["notes"]))
    for s, title in (("untested", "Contracts no agent has been tested on"), ("older", "Contracts tested only on older guidance")):
        l = [c for c in cv.contracts if cv.contract(c)[0] == s]
        if l:
            print(f"\n  {title}")
            for c in l: print(f"    {mark(s)} {c[0]:30} {c[1]}")
    old = [l for l in cv.scenarios if cv.scenario(l) == "older"]
    if old:
        print(f"\n  Scenarios whose newest result is older ({len(old)}). A contract above counts its best scenario, so the\n  particular situation each of these tests may have no newer result")
        print("    " + "\n    ".join(", ".join(old[i:i + 5]) for i in range(0, len(old), 5)))
    print("\n  What no scenario covers")
    for x in LIMITS: print(f"    - {x}")
    used = collections.Counter(e["build"] for l in cv.runs.values() for e in l[:1]) + collections.Counter(e["build"] for e in cv.requests.values())
    print(f"\n{bold('VERSIONS TESTED')}\n")
    for b, v in cv.ev["builds"].items():
        if used[b]: print(f"  {v['name']:28} {v['date']}  {v['model']}  {v['commit'].split()[0] if v['commit'] else 'test build, never committed'}")
    print(f"\nOne skill, scenario by scenario: tests/run coverage plan-it. Every skill: tests/run coverage --verbose.\nTo test what is missing: tests/run plan-feature. It starts real Claude sessions and uses your account.\n")
    return 0


def details(cv, query, names):
    import check
    bold = lambda t: check.colour("1", t); dim = lambda t: check.colour("2", t)
    chosen = [c for c in cv.contracts if not query or query in (c[0], c[2].split("/")[0]) or query in c[3]]
    asked = [i for i, s in cv.asked.items() if not query or query == i or query in s["expect"] + s.get("targets", []) + s.get("avoid", [])]
    if not chosen and not asked:
        raise SystemExit(f"nothing matches {query!r}; see tests/run list")
    owner = None
    for c in chosen:
        if cv.owner(c) != owner: owner = cv.owner(c); print(f"\n{bold(owner)}")
        s, rows = cv.contract(c); print(f"\n  {mark(s)} {c[1]}  {dim(c[0])}")
        for l in c[3]:
            mine = [(e, n) for m, e, n in rows if m == l]
            if not mine: print(f"      {l:24} untested")
            for e, n in mine:
                print(f"      {l:24} {e['state']:8} " + (f"held in {n[0]} of {n[0] + n[1]}" if n[0] + n[1] else "never reached") + f" runs, {names[e['build']]}" + (f"; changed since: {', '.join(e['changed'][:2])}" + (f" and {len(e['changed']) - 2} more" if len(e["changed"]) > 2 else "") if e["state"] == "older" else ""))
                for x in e["notes"] if n[1] else []: print(f"          {x}")
    if asked: print(f"\n{bold('Requests')}\n")
    for i in asked:
        s, e = cv.asked[i], cv.requests.get(i)
        want = f"not {s['avoid'][0]}" if s.get("avoid") else ", ".join(s.get("targets") or s["expect"]) or "no skill"
        print(f"  {mark(cv.scenario(i))} \"{s['prompt']}\" → {want}: " + (f"{e['as_expected']} of {e['runs']}, {e['state']}, {names[e['build']]}" if e else "untested"))
    if any(r for r in cv.ev["reuse"]) and any(e["state"] == "reused" for l in cv.runs.values() for e in l):
        print(f"\n{bold('Why earlier results are reused')}\n")
        for r in cv.ev["reuse"]: print(f"  {names[r['build']]}: {r['reason']} Accepted by {r['accepted']}.")
    print(); return 0


def problems(ev=None):
    """evidence.json names only things that exist, and nothing private."""
    import activation, catalog, contracts
    ev = ev or load(); out = []; ids = {c[0] for c in contracts.C}
    for e in ev["scenarios"]:
        if e["scenario"] not in catalog.ALL: out.append(f"evidence.json: unknown scenario {e['scenario']}")
        out += [f"evidence.json: {e['scenario']} names the unknown contract {c}" for c in set(e["contracts"]) - ids]
        out += [f"evidence.json: {e['scenario']} on {e['build']}: {c} was broken and no note says what happened" for c, n in e["contracts"].items() if n[1] and not any(x.startswith(c) for x in e["notes"])]
        if not e["guidance"] : out.append(f"evidence.json: {e['scenario']} on {e['build']} lists no skill file")
    out += [f"evidence.json: unknown request {e['request']}" for e in ev["requests"] if e["request"] not in activation.ALL]
    out += [f"evidence.json: unknown build {e['build']}" for e in ev["scenarios"] + ev["requests"] + ev["reuse"] if e["build"] not in ev["builds"]]
    out += [f"evidence.json: a reuse decision without a {k}" for r in ev["reuse"] for k in ("reason", "accepted") if not r.get(k)]
    out += [f"coverage.py: handoff {a} → {b} names the unknown scenario {l}" for a, b, _, where, _ in HANDOFFS for l in where if l not in catalog.ALL and l not in activation.ALL]
    if re.search(r"/Users/|/home/|@[\w-]+\.\w", json.dumps(ev)): out.append("evidence.json: holds a local path or an address")
    return out


def record(run, exps, skills, name, audit, only=None, path=EVIDENCE):
    """Add the audited results of stored runs. Every flag and unfinished run needs a verdict in `audit` first:
    {"RUN": {"CONTRACT" or "run": ["broken" | "passed" | "discard", "what the transcript shows"]}}."""
    import activation as A
    from paths import H
    root = os.path.join(H, "skills", skills); rds = [os.path.dirname(m) for x in exps for m in sorted(glob.glob(os.path.join(H, "runs", x, skills, "*", "meta.json")))]
    ev, found, asked, open_, model, dates = load(path), {}, {}, [], set(), []
    key = lambda s: (s["scenario"], s["prompt"], s.get("setup") or "", tuple(s.get("before", []))); known = {key(s): i for i, s in A.ALL.items()}
    meta = lambda rd: json.load(open(os.path.join(rd, "meta.json")))
    mine = lambda rd: "verdict" not in (meta(rd)["turns"] or [{}])[-1] and (not only or run.label_of(rd) in only)
    with cf.ThreadPoolExecutor(6) as ex:  # scoring starts Git processes, so it is worth sharing out
        ready = dict(ex.map(lambda rd: (rd, (run.contracts_of(rd, fresh=True), run.loaded_files(rd, root)) if mine(rd) else None), rds))
    for rd in rds:
        M = json.load(open(os.path.join(rd, "meta.json"))); tag = os.path.basename(rd); day = datetime.date.fromtimestamp(os.path.getmtime(os.path.join(rd, "meta.json"))).isoformat()
        if M["turns"] and "verdict" in M["turns"][-1]:
            i = known.get(key(M["spec"]))
            if i is None or only and i not in only: continue
            ok, seen = A.verdict(dict(M, spec=A.ALL[i])); e = asked.setdefault(i, dict(request=i, build=skills, date=day, runs=0, as_expected=0, descriptions=descriptions(root)))
            e["runs"] += 1; e["as_expected"] += ok is True; e["date"] = max(e["date"], day)
        else:
            l = run.label_of(rd)
            if only and l not in only: continue
            (s, js), files = ready[rd]; say = audit.get(tag, {})
            if say.get("run", [""])[0] == "discard": continue
            if s["unfinished"]: open_.append(f"{tag}: unfinished"); continue
            e = found.setdefault(l, dict(scenario=l, build=skills, date=day, runs=0, contracts={}, guidance={}, notes=[])); e["runs"] += 1; e["date"] = max(e["date"], day)
            worst = {}
            for c, chk, v in js:
                v = "FAIL" if v == "missing" else v
                if v == "FAIL" and c not in say: open_.append(f"{tag}: {c} ({chk})")
                if v == "FAIL" and say.get(c, [""])[0] == "passed": v = "pass"
                worst[c] = v if v == "FAIL" or worst.get(c) in (None, "n/a") else worst[c]
            for c, v in worst.items():
                n = e["contracts"].setdefault(c, [0, 0, 0]); n[{"pass": 0, "FAIL": 1, "n/a": 2}[v]] += 1
                if v == "FAIL" and c in say and f"{c}: {say[c][1]}" not in e["notes"]: e["notes"].append(f"{c}: {say[c][1]}")
            e["guidance"].update({f: fingerprint(root, f) for f in sorted(files)})
        model.add(M["model"]); dates.append(day)
    if open_:
        print(f"Nothing recorded. {len(open_)} results need a verdict in the audit file first:"); print("\n".join("  " + x for x in open_)); return 1
    if not found and not asked:
        print("Nothing recorded: no finished run matches."); return 1
    for e in found.values(): e["guidance"] = dict(sorted(e["guidance"].items())) or {"descriptions": descriptions(root)}
    for k, new, same in (("scenarios", found, "scenario"), ("requests", asked, "request")):
        ev[k] = sorted([e for e in ev[k] if not (e["build"] == skills and e[same] in new)] + list(new.values()), key=lambda e: (e[same], e["date"]))
    ev["builds"][skills] = {"name": name, "date": max(dates + [ev["builds"].get(skills, {}).get("date", "")]), "model": ", ".join(sorted(model)), "commit": run.commit_of(root)}
    ev["builds"] = dict(sorted(ev["builds"].items(), key=lambda b: (b[1]["date"], b[1]["name"]), reverse=True)); save(ev, path)
    print(f"Recorded {sum(e['runs'] for e in found.values())} runs of {len(found)} scenarios and {sum(e['runs'] for e in asked.values())} requests on {skills}."); return 0


def save(ev, path=EVIDENCE):
    """One result per line, so a change reads well in a diff."""
    row = lambda x: json.dumps(x, ensure_ascii=False)
    parts = [f' "builds": {{\n' + ",\n".join(f"  {row(k)}: {row(v)}" for k, v in ev["builds"].items()) + "\n }"]
    parts += [f' "{k}": [\n' + ",\n".join("  " + row(x) for x in ev[k]) + "\n ]" for k in ("reuse", "requests", "scenarios")]
    open(path, "w", encoding="utf-8").write("{\n" + ",\n".join(parts) + "\n}\n")

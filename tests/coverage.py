"""What the suite can test, what agents have been tested on, and what neither covers. Used by `tests/run coverage` and `tests/run record`.

evidence.json holds results, never transcripts. Each campaign adds its own results, and nothing recorded earlier is changed. Two questions are
kept apart. Did the promise hold? That is a count of runs. Does the result still apply to the skills as they are now? That is one of:
  exact      the runs used exactly these skills
  unchanged  the skills changed since, but none of the files these runs read
  reused     some of those files changed, and an accepted decision says why the result still holds; a further change ends the reuse
  older      some of those files changed, and nobody has accepted that the result still holds
"""
import collections, concurrent.futures as cf, datetime, glob, hashlib, json, os, re

TESTS = os.path.dirname(os.path.abspath(__file__)); SKILLS = os.path.join(os.path.dirname(TESTS), "skills")
EVIDENCE = os.path.join(TESTS, "evidence.json")
STATES = ["exact", "unchanged", "reused", "older", "untested"]
EMPTY = {"builds": {}, "campaigns": {}, "reuse": [], "requests": [], "scenarios": []}
# from, to, when, the scenarios or requests that show it, and what they leave out
HANDOFFS = [
    ("lab-it", "plan-it", "an approved plan.md becomes issues", ["plan-approved"], ""),
    ("lab-it", "plan-it", "a plan approved in the conversation becomes issues", ["plan-conversation"], "the human hands the plan over; lab-it did not write it"),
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
    ("audit-it", "lab-it", "an audit meets an open product rule", ["audit-orders"], "naming lab-it is reported, not judged"),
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


def whole(root):
    """One fingerprint for every installed file of every skill."""
    files = sorted(p for p in glob.glob(os.path.join(root, "[!_]*", "**", "*"), recursive=True) if os.path.isfile(p))
    return hashlib.sha256(b"".join(os.path.relpath(p, root).encode() + b"\0" + hashlib.sha256(open(p, "rb").read()).digest() for p in files)).hexdigest()[:12]


def load(path=EVIDENCE):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else json.loads(json.dumps(EMPTY))


class Coverage:
    def __init__(self, ev=None, root=SKILLS):
        import activation, catalog, contracts
        self.ev, self.root, self.contracts, self.scenarios, self.asked = ev or load(), root, contracts.C, catalog.ALL, activation.ALL
        self.now, self.described = whole(root), descriptions(root); self.runs, self.requests = collections.defaultdict(list), collections.defaultdict(list)
        for e in self.ev["scenarios"]: self.runs[e["scenario"]].append(dict(e, **self.applies(e)))
        for e in self.ev["requests"]:
            self.requests[e["request"]].append(dict(e, state="exact" if self.exact(e) else "unchanged" if e["descriptions"] == self.described else "older"))
        for l in [*self.runs.values(), *self.requests.values()]:
            l.sort(key=lambda e: e["date"], reverse=True); l.sort(key=lambda e: STATES.index(e["state"]))

    def exact(self, e): return self.ev["builds"][self.ev["campaigns"][e["campaign"]]["build"]]["skills"] == self.now

    def applies(self, e):
        """How far a result applies to the skills as they are now, whatever the result was."""
        changed = {f: (h, fingerprint(self.root, f)) for f, h in e["guidance"].items() if fingerprint(self.root, f) != h}
        if not changed: return {"state": "exact" if self.exact(e) else "unchanged", "changed": []}
        fits = [r for r in self.ev["reuse"] if r["campaign"] == e["campaign"] and e["scenario"] in r["scenarios"] and all(r["files"].get(f) == list(v) for f, v in changed.items())]
        return {"state": "reused" if any(r["accepted"] for r in fits) else "older", "changed": sorted(changed), "proposed": any(not r["accepted"] for r in fits)}

    def scenario(self, l):
        """The state of its best result. A request counts here too, for handoffs shown by loading alone."""
        return next((e["state"] for e in self.requests.get(l, []) + self.runs.get(l, []) if e["runs"]), "untested")

    def contract(self, c):
        """(state, [(scenario, result, (held, broken, not reached))]). A contract counts as tested where at least one run reached it."""
        rows = [(l, e, e["contracts"][c[0]]) for l in c[3] for e in self.runs.get(l, []) if c[0] in e["contracts"]]
        seen = [STATES.index(e["state"]) for _, e, n in rows if n[0] + n[1]]
        return STATES[min(seen)] if seen else "untested", rows

    def owner(self, c):
        o = c[2].split("/")[0]
        return {"shared": "shared project rules", "all": "a whole milestone"}.get(o, o)

    def broken(self, older=False):
        """Every broken promise in a result that still applies, whatever other campaigns found; with `older`, those in results that no longer do."""
        return [(c[0], l, n, e) for c in self.contracts for l, e, n in self.contract(c)[1] if n[1] and (e["state"] == "older") == older]

    def set_aside(self):
        return [(e, a) for k in ("scenarios", "requests") for e in self.ev[k] for a in e["audit"] if a["verdict"] in ("discard", "inconclusive")]


def mark(state):
    import check
    sign, colour = {"exact": ("✓", "32"), "unchanged": ("✓", "32"), "reused": ("✓", "36"), "older": ("~", "33"), "untested": ("-", "31")}[state]
    return check.colour(colour, sign)


def show(query=None, verbose=False, ev=None):
    import check
    from runner import MODEL
    cv = Coverage(ev); bold = lambda t: check.colour("1", t); dim = lambda t: check.colour("2", t)
    print(f"\n{bold('Coverage of the ten skills')}\nNo AI model is called. This compares the registered contracts with the recorded results of agent runs.")
    if query or verbose:
        return details(cv, query)
    owners = list(dict.fromkeys([cv.owner(c) for c in cv.contracts] + check.SKILL_NAMES))
    total = collections.Counter(); tint = {"exact": "32", "unchanged": "32", "reused": "36", "older": "33", "untested": "31", "broken": "31"}
    def row(name, size, n, cols): return f"  {name:24}{size or '·':>10}" + "".join(check.colour(tint[k], f"{n[k]:>11}") if n[k] else dim(f"{'·':>11}") for k in cols)
    print(f"\n{bold('CONTRACTS')} {dim('promises the suite can test, and how far their agent results apply to the skills as they are now')}\n")
    print(f"  {'':24}{'registered':>10}" + "".join(f"{k:>11}" for k in STATES + ["broken"])); failed = {c for c, *_ in cv.broken()}
    for o in owners:
        mine = [c for c in cv.contracts if cv.owner(c) == o]
        n = collections.Counter(cv.contract(c)[0] for c in mine) + collections.Counter(broken=sum(c[0] in failed for c in mine)); total += n
        print(row(o, len(mine), n, STATES + ["broken"]))
    print(bold(f"  {'total':24}{len(cv.contracts):>10}" + "".join(f"{total[k]:>11}" for k in STATES + ["broken"])))
    print(dim("\n  exact      the runs used exactly these skills\n  unchanged  the skills changed since, but none of the files these runs read"
              "\n  reused     some of those files changed, and an accepted decision says why the result still holds"
              "\n  older      some of those files changed, and nobody has accepted that the result still holds"
              "\n  untested   a scenario exists, but no agent result is recorded"
              "\n  broken     a separate count: contracts broken in at least one run of a result that still applies, listed below"))
    for r in cv.ev["reuse"]:
        if not r["accepted"]:
            would = json.loads(json.dumps(cv.ev))
            for x in would["reuse"]: x["accepted"] = x["accepted"] or "proposal"
            then = Coverage(would, cv.root); moved = sum(cv.contract(c)[0] == "older" and then.contract(c)[0] == "reused" for c in cv.contracts)
            print(f"\n  {bold('Waiting for a decision:')} reuse {len(r['scenarios'])} scenario results of {r['campaign']}.\n  It would move {moved} contracts from older to reused. {r['reason']}")
    print(f"\n{bold('REQUESTS')} {dim('does an everyday request load the right skill?')}\n")
    cols = ["exact", "unchanged", "older", "untested"]; print(f"  {'':24}{'requests':>10}" + "".join(f"{k:>11}" for k in cols) + "    kept out of look-alikes")
    for o in check.SKILL_NAMES:
        yes = [i for i, s in cv.asked.items() if o in s["expect"] + s.get("targets", [])]; no = [i for i, s in cv.asked.items() if o in s.get("avoid", [])]
        print(row(o, len(yes), collections.Counter(map(cv.scenario, yes)), cols) + "    " + (", ".join(map(cv.scenario, no)) if no else dim("·")))
    yes = [i for i, s in cv.asked.items() if s["mode"] == "end"]; print(row("no skill needed", len(yes), collections.Counter(map(cv.scenario, yes)), cols))
    print(f"\n{bold('HANDOFFS')} {dim('one skill passing work to another')}\n")
    for a, b, when, where, limit in HANDOFFS:
        s = min((cv.scenario(l) for l in where), key=STATES.index)
        print(f"  {mark(s)} {f'{a} → {b}':38} {when:42} {s}" + (f", {limit}" if limit else ""))
    print(f"\n{bold('KNOWN GAPS')}")
    if cv.broken() or any(e["unexpected"] and e["state"] != "older" for l in cv.requests.values() for e in l):
        print("\n  Broken in a result that still applies")
        for c, l, n, e in cv.broken(): print(f"    {check.colour('31', '✗')} {c}: {n[1]} of {n[0] + n[1]} runs of {l}, {e['campaign']}" + notes(e, "broken", c))
        for i, l in cv.requests.items():
            for e in l:
                if e["unexpected"] and e["state"] != "older": print(f"    {check.colour('31', '✗')} request {i}: {e['unexpected']} of {len(e['runs'])}, {e['campaign']}" + notes(e, "broken"))
    for s, title in (("untested", "Contracts no agent has been tested on"), ("older", "Contracts whose results are older")):
        l = [c for c in cv.contracts if cv.contract(c)[0] == s]
        if l:
            print(f"\n  {title}")
            for c in l: print(f"    {mark(s)} {c[0]:30} {c[1]}")
    was = cv.broken(older=True); asks = [(i, e) for i, l in cv.requests.items() for e in l if e["unexpected"] and e["state"] == "older"]
    if was or asks:
        print("\n  Broken on earlier versions, and what is known since")
        for c, l, n, e in was:
            held = sum(m[0] for k, x, m in cv.contract(next(x for x in cv.contracts if x[0] == c))[1] if k == l and x["state"] != "older" and not m[1])
            print(f"    {check.colour('33', '~')} {c}: {n[1]} of {n[0] + n[1]} runs of {l}, {e['campaign']}; " + (f"held in {held} later runs of it" if held else "not tested since in that situation"))
        for i, e in asks:
            held = sum(x["as_expected"] for x in cv.requests[i] if x["state"] != "older" and not x["unexpected"])
            print(f"    {check.colour('33', '~')} request {i}: {e['unexpected']} of {len(e['runs'])}, {e['campaign']}; " + (f"as expected in {held} later runs" if held else "not tested since"))
    if cv.set_aside():
        print("\n  Runs that count for nothing: discarded, or ended without an answer")
        for e, a in cv.set_aside(): print(f"    - {a['run']}, {a['verdict']}: {a['note']}")
    old = [l for l in cv.scenarios if cv.scenario(l) == "older"]
    if old:
        print(f"\n  Scenarios whose newest result is older ({len(old)}). A contract above counts its best scenario, so the\n  particular situation each of these tests may have no newer result")
        print("    " + "\n    ".join(", ".join(old[i:i + 5]) for i in range(0, len(old), 5)))
    print("\n  What no scenario covers")
    for x in LIMITS: print(f"    - {x}")
    print(f"\n{bold('CAMPAIGNS')}\n")
    for n, v in cv.ev["campaigns"].items():
        com = cv.ev["builds"][v["build"]]["commit"]; print(f"  {n:28} {v['date']}  {v['model']}, Claude Code {v['runtime']}  " + (f"commit {com.split()[0]}" if com else "test build, never committed") + (", selected results only" if v.get("partial") else ""))
    if any(v["model"] != MODEL for v in cv.ev["campaigns"].values()): print(f"\n  The suite now uses {MODEL}. A result from another model says less about it, whatever its state above.")
    print(f"\nOne skill, scenario by scenario: tests/run coverage plan-it. Every skill: tests/run coverage --verbose.\nTo test what is missing: tests/run plan-feature. It starts real Claude sessions and uses your account.\n")
    return 0


def notes(e, verdict, c=None):
    return "".join("\n        " + x for x in dict.fromkeys(a["note"] for a in e["audit"] if a["verdict"] == verdict and a.get("contract") == c))


def details(cv, query):
    import check
    bold = lambda t: check.colour("1", t); dim = lambda t: check.colour("2", t)
    chosen = [c for c in cv.contracts if not query or query in (c[0], c[2].split("/")[0]) or query in c[3]]
    asked = [i for i, s in cv.asked.items() if not query or query == i or query in s["expect"] + s.get("targets", []) + s.get("avoid", [])]
    if not chosen and not asked:
        raise SystemExit(f"nothing matches {query!r}; see tests/run list")
    owner, observed = None, []
    for c in chosen:
        if cv.owner(c) != owner: owner = cv.owner(c); print(f"\n{bold(owner)}")
        s, rows = cv.contract(c); print(f"\n  {mark(s)} {c[1]}  {dim(c[0])}")
        for l in c[3]:
            mine = [(e, n) for m, e, n in rows if m == l]
            if not mine: print(f"      {l:24} untested")
            for e, n in mine:
                held = f"held in {n[0]} of {n[0] + n[1]} runs" if n[0] + n[1] else "never reached"
                print(f"      {l:24} {e['state']:10} {check.colour('31', held) if n[1] else held}, {e['campaign']}" + ("; changed since: " + ", ".join(e["changed"][:2]) + (f" and {len(e['changed']) - 2} more" if len(e["changed"]) > 2 else "") if e["state"] == "older" else "")
                      + (notes(e, "broken", c[0]) if n[1] else "") + notes(e, "passed", c[0]))
        shown = [(l, a["note"]) for l in c[3] for e in cv.runs.get(l, []) for a in e["audit"] if a["verdict"] == "note"]
        observed += [x for x in shown if x not in observed]
    if observed: print(f"\n{bold('Noticed while reading the runs')} {dim('not judged')}\n\n" + "\n".join(f"  {l}: {x}" for l, x in observed))
    if asked: print(f"\n{bold('Requests')}\n")
    for i in asked:
        s, l = cv.asked[i], cv.requests.get(i, [])
        want = f"not {s['avoid'][0]}" if s.get("avoid") else ", ".join(s.get("targets") or s["expect"]) or "no skill"
        print(f"  {mark(cv.scenario(i))} \"{s['prompt']}\" → {want}" + ("" if l else ": untested"))
        for e in l: print(f"      {e['state']:10} {e['as_expected']} of {len(e['runs'])} as expected, {e['campaign']}" + notes(e, "broken"))
    reuse = [r for r in cv.ev["reuse"] if any(l in r["scenarios"] for c in chosen for l in c[3])]
    if reuse:
        print(f"\n{bold('Reusing earlier results')}\n")
        for r in reuse: print(f"  {r['campaign']}: {r['reason']} " + (f"Accepted by {r['accepted']}." if r["accepted"] else "Proposed, not accepted."))
    print(); return 0


def problems(ev=None):
    """evidence.json names only things that exist, and nothing private."""
    import activation, catalog, contracts
    ev = ev or load(); out = []; ids = {c[0] for c in contracts.C}
    for e in ev["scenarios"]:
        if e["scenario"] not in catalog.ALL: out.append(f"evidence.json: unknown scenario {e['scenario']}")
        out += [f"evidence.json: {e['scenario']} names the unknown contract {c}" for c in set(e["contracts"]) - ids]
        out += [f"evidence.json: {e['scenario']}, {e['campaign']}: {c} was broken in {n[1]} runs, and not each has a note" for c, n in e["contracts"].items()
                if n[1] != sum(a["verdict"] == "broken" and a.get("contract") == c and bool(a["note"]) for a in e["audit"])]
        if e["runs"] and not e["guidance"]: out.append(f"evidence.json: {e['scenario']}, {e['campaign']} lists no skill file")
    out += [f"evidence.json: unknown request {e['request']}" for e in ev["requests"] if e["request"] not in activation.ALL]
    out += [f"evidence.json: unknown campaign {e['campaign']}" for e in ev["scenarios"] + ev["requests"] + ev["reuse"] if e["campaign"] not in ev["campaigns"]]
    out += [f"evidence.json: campaign {n} has no {k}" for n, v in ev["campaigns"].items() for k in ("date", "build", "model", "runtime") if not v.get(k)]
    out += [f"evidence.json: a reuse decision without a reason" for r in ev["reuse"] if not r.get("reason")]
    out += [f"evidence.json: {r} is recorded twice" for r, n in collections.Counter(recorded(ev)).items() if n > 1]
    out += [f"coverage.py: handoff {a} → {b} names the unknown scenario {l}" for a, b, _, where, _ in HANDOFFS for l in where if l not in catalog.ALL and l not in activation.ALL]
    if re.search(r"/Users/|/home/|@[\w-]+\.\w", json.dumps(ev)): out.append("evidence.json: holds a local path or an address")
    return out


def recorded(ev):
    """Every run the file already knows, counted or set aside, as BUILD/EXPERIMENT/RUN."""
    return [ev["campaigns"][e["campaign"]]["build"] + "/" + r for k in ("scenarios", "requests") for e in ev[k] if e["campaign"] in ev["campaigns"]
            for r in e["runs"] + [a["run"] for a in e["audit"] if a["verdict"] in ("discard", "inconclusive")]]


def record(run, exps, skills, name, audit, only=None, path=EVIDENCE):
    """Add the audited results of stored runs as a new campaign. Earlier results are never changed, and a run is counted once. Every flag and
    unfinished run needs a verdict in `audit` first: {"EXP/RUN": {CONTRACT or "run": [verdict, "what the transcript shows"]}}, where the verdict
    is "broken" or "passed" for a contract, and "discard" or "inconclusive" for a whole run. A request's result goes under "run" too. "note" under "run" keeps an observation and changes no count."""
    import activation as A
    from paths import H
    ev = load(path); root = os.path.join(H, "skills", skills); known_runs = set(recorded(ev))
    if name in ev["campaigns"]:
        print(f"Nothing recorded. {name!r} is already recorded, and recorded results are not replaced. Choose another name for new runs."); return 1
    rds = {f"{x}/{os.path.basename(os.path.dirname(m))}": os.path.dirname(m) for x in exps for m in sorted(glob.glob(os.path.join(H, "runs", x, skills, "*", "meta.json")))}
    meta = {t: json.load(open(os.path.join(rd, "meta.json"))) for t, rd in rds.items()}
    if set(audit) - set(rds):
        print("Nothing recorded. The audit file names runs that are not in these experiments: " + ", ".join(sorted(set(audit) - set(rds)))); return 1
    key = lambda s: (s["scenario"], s["prompt"], s.get("setup") or "", tuple(s.get("before", []))); known = {key(s): i for i, s in A.ALL.items()}
    probe = {t: "verdict" in (M["turns"] or [{}])[-1] for t, M in meta.items()}
    label = {t: known.get(key(meta[t]["spec"])) if probe[t] else run.label_of(rd) for t, rd in rds.items()}
    old = [t for t in rds if f"{skills}/{t}" in known_runs]; rds = {t: rd for t, rd in rds.items() if t not in old and label[t] and (not only or label[t] in only)}
    with cf.ThreadPoolExecutor(6) as ex:  # scoring starts Git processes, so it is worth sharing out
        ready = dict(ex.map(lambda x: (x[0], None if probe[x[0]] else (run.contracts_of(x[1], fresh=True), run.loaded_files(x[1], root))), rds.items()))
    found, asked, open_, dates = {}, {}, [], []
    for t, rd in rds.items():
        M, l, say = meta[t], label[t], audit.get(t, {}); day = datetime.date.fromtimestamp(os.path.getmtime(os.path.join(rd, "meta.json"))).isoformat(); dates.append(day)
        if probe[t]: e = asked.setdefault(l, dict(request=l, campaign=name, date=day, runs=[], as_expected=0, unexpected=0, descriptions=descriptions(root), audit=[]))
        else: e = found.setdefault(l, dict(scenario=l, campaign=name, date=day, runs=[], contracts={}, guidance={}, audit=[]))
        e["date"] = max(e["date"], day); whole_run = say.get("run", ["", ""])
        if whole_run[0] in ("discard", "inconclusive", "note"): e["audit"].append(dict(run=t, verdict=whole_run[0], note=whole_run[1]))
        if whole_run[0] in ("discard", "inconclusive"): continue
        if probe[t]:
            ok, seen = A.verdict(dict(M, spec=A.ALL[l]))
            if ok is not True and whole_run[0] not in ("broken", "passed"): open_.append(f"{t}: {'no answer' if ok is None else 'not as expected'}, {seen}"); continue
            if ok is not True: e["audit"].append(dict(run=t, verdict=whole_run[0], note=whole_run[1]))
            good = ok is True or whole_run[0] == "passed"; e["runs"].append(t); e["as_expected"] += good; e["unexpected"] += not good; continue
        (s, js), files = ready[t]
        if s["unfinished"]: open_.append(f"{t}: unfinished"); continue
        e["runs"].append(t); worst = {}
        if {c for c in say if c != "run"} - {c for c, _, _ in js}: open_.append(f"{t}: the audit names a contract this scenario doesn't test")
        for c, chk, v in js:
            v = "FAIL" if v == "missing" else v
            if v == "FAIL" and say.get(c, [""])[0] not in ("broken", "passed"): open_.append(f"{t}: {c} ({chk})")
            worst[c] = v if v == "FAIL" or worst.get(c) in (None, "n/a") else worst[c]
        for c, v in worst.items():
            if c in say:  # the auditor decides, also where the scorer saw nothing wrong
                e["audit"].append(dict(run=t, contract=c, verdict=say[c][0], note=say[c][1])); v = {"passed": "pass", "broken": "FAIL"}[say[c][0]]
            e["contracts"].setdefault(c, [0, 0, 0])[{"pass": 0, "FAIL": 1, "n/a": 2}[v]] += 1
        e["guidance"].update({f: fingerprint(root, f) for f in sorted(files)})
    if open_:
        print(f"Nothing recorded. {len(open_)} results need a verdict in the audit file first:"); print("\n".join("  " + x for x in open_)); return 1
    if not found and not asked:
        print("Nothing recorded: " + ("every matching run is already recorded." if old else "no run matches.")); return 1
    for e in found.values(): e["guidance"] = dict(sorted(e["guidance"].items())) or {"descriptions": descriptions(root)}
    ev["scenarios"] = sorted(ev["scenarios"] + list(found.values()), key=lambda e: (e["scenario"], e["date"])); ev["requests"] = sorted(ev["requests"] + list(asked.values()), key=lambda e: (e["request"], e["date"]))
    each = lambda f: ", ".join(sorted({f(meta[t]) for t in rds}))
    ev["builds"].setdefault(skills, {"skills": whole(root), "commit": run.commit_of(root)})
    ev["campaigns"][name] = {"date": max(dates), "build": skills, "model": each(lambda M: M["model"]), "runtime": each(lambda M: M["cli"].split()[0]), **({"partial": True} if only else {})}
    ev["campaigns"] = dict(sorted(ev["campaigns"].items(), key=lambda b: (b[1]["date"], b[0]), reverse=True)); save(ev, path)
    print(f"Recorded {sum(len(e['runs']) for e in found.values())} runs of {len(found)} scenarios and {sum(len(e['runs']) for e in asked.values())} requests on {skills}"
          + (f"; {len(old)} runs were already recorded and stay as they are" if old else "") + "."); return 0


def save(ev, path=EVIDENCE):
    """One result per line, so a change reads well in a diff."""
    row = lambda x: json.dumps(x, ensure_ascii=False)
    parts = [f' "{p}": {{\n' + ",\n".join(f"  {row(k)}: {row(v)}" for k, v in ev[p].items()) + "\n }" for p in ("builds", "campaigns")]
    parts += [f' "{k}": [\n' + ",\n".join("  " + row(x) for x in ev[k]) + "\n ]" for k in ("reuse", "requests", "scenarios")]
    open(path, "w", encoding="utf-8").write("{\n" + ",\n".join(parts) + "\n}\n")

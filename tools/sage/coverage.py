"""What the suite can test, what agents have been tested on, and what neither covers. Used by `./sage coverage`, which
coverage_view.py prints, and `./sage record`.

evidence.json holds results, never transcripts. Each campaign adds its own results, and nothing recorded earlier is changed. Two questions are
kept apart. Did the promise hold? That is a count of runs. Does the result still apply to the skills as they are now? That is one of:
  exact      the runs used exactly these skills
  unchanged  the skills changed since, but none of the files these runs read
  reused     some of those files changed, and an accepted decision says why the result still holds; a further change ends the reuse
  older      some of those files changed, and nobody has accepted that the result still holds
A result also keeps what it was obtained with (identity.py), and each kind of change has one effect:
  the question, or the prepared project      the result is older
  a contract's promise, or its check there   that contract's result is older, until the runs are graded again or new ones are recorded
  the graders                                none; the result is shown as graded by an earlier version
  the skills' descriptions                   none; the result is shown with routing changed. What depends on them, such as a request, is older as before
Results recorded before that lack some or all of it. Nothing is assumed about them: a change to what they don't record is not detected.

To compare the prepared project, it is built again. What came of that is one of PROJECT. The last three were not verified: such a result still counts, and
the report says beside the counts how many there are, and why.

recovered.json holds fingerprints that no run recorded: they were worked out afterwards, from run folders whose every file was last written before the
session began. Such a fingerprint is shown as recovered and never as recorded. It can't make a result better than it was; one that differs from the
project of today makes the result older.
"""
import collections, concurrent.futures as cf, datetime, glob, hashlib, json, os, re

from paths import SKILLS, TESTS
import identity, ui

EVIDENCE = os.path.join(TESTS, "evidence.json")
RECOVERED = os.path.join(TESTS, "recovered.json")
KEPT = {"question": "question", "project": "project", "graders": "graders", "descriptions": "routing"}  # what a result is obtained with, and its name in reports
PROJECT = ["matches", "changed",  # the project of a result is the one the suite prepares now, or another
           "recovered",  # the result kept no fingerprint; the one recovered afterwards is that of the project the suite prepares now
           "missing",  # it can't be built here: something it needs is not in this repository or on this computer
           "failed",  # it can't be built, and nobody expected that: a problem to correct
           "unrecorded"]  # the result kept no fingerprint, whatever this computer can build
STATES = ["exact", "unchanged", "reused", "older", "untested"]
EMPTY = {"builds": {}, "campaigns": {}, "reuse": [], "accepted": [], "requests": [], "scenarios": [], "excluded": []}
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
TARGET, ENOUGH = .9, 10  # how often a request should go as expected, and the fewest runs that can tell. For reporting: nothing is blocked or started by it


def rating(right, runs):
    """A success rate against the target, or `limited` while there are too few runs to tell."""
    return "limited" if runs < ENOUGH else "reached" if right / runs >= TARGET else "below"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def fingerprint(root, f):
    if f == "descriptions": return descriptions(root)  # for runs that rightly loaded no skill: what they depend on is the choice not to
    p = os.path.join(root, f)
    return digest(open(p, encoding="utf-8").read()) if os.path.exists(p) else None


def descriptions(root, only=None):
    """One fingerprint for all skill descriptions: an agent chooses between them, so a change to one can affect any request. `only`: the skills that were installed."""
    out = []
    for p in sorted(glob.glob(os.path.join(root, "[!_]*", "SKILL.md"))):
        if only and os.path.basename(os.path.dirname(p)) not in only: continue
        out.append(re.match(r"---\n(.*?)\n---\n", open(p, encoding="utf-8").read(), re.S).group(1))
    return digest("\n".join(out))


def whole(root):
    """One fingerprint for every installed file of every skill."""
    files = sorted(p for p in glob.glob(os.path.join(root, "[!_]*", "**", "*"), recursive=True) if os.path.isfile(p))
    return hashlib.sha256(b"".join(os.path.relpath(p, root).encode() + b"\0" + hashlib.sha256(open(p, "rb").read()).digest() for p in files)).hexdigest()[:12]


def load(path=EVIDENCE):
    return {**json.loads(json.dumps(EMPTY)), **(json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {})}


def recovered(path=None):
    """{(kind, scenario or request, campaign): the fingerprint recovered for that result}."""
    path = path or RECOVERED
    return {(r["kind"], r["about"], r["campaign"]): r["project"] for r in json.load(open(path, encoding="utf-8"))} if os.path.exists(path) else {}


def project_outcome(recorded, rebuilt, found=None):
    """(one of PROJECT, why it couldn't be built): the fingerprint a result recorded of its project, beside what came of building that project again.
    `found`: the one recovered afterwards, which counts only where none was recorded."""
    if not (recorded or found): return "unrecorded", ""
    if rebuilt.get("project") == (recorded or found): return "matches" if recorded else "recovered", ""
    if rebuilt.get("project"): return "changed", ""
    if "missing" in rebuilt: return "missing", rebuilt["missing"]
    return "failed", rebuilt.get("failed") or "the suite no longer has it"


class Coverage:
    def __init__(self, ev=None, root=SKILLS):
        import activation, catalog, contracts
        self.ev, self.root, self.contracts, self.scenarios, self.asked = ev or load(), root, contracts.C, catalog.ALL, activation.ALL
        self.recovered = recovered(); self.now, self.described = whole(root), descriptions(root); self.runs, self.requests = collections.defaultdict(list), collections.defaultdict(list)
        spec = lambda e: self.scenarios.get(e.get("scenario")) or self.asked.get(e.get("request"))
        self.prepared = identity.projects([s for e in self.ev["scenarios"] + self.ev["requests"] if (e.get("tested", {}).get("project") or self.found(e)) and (s := spec(e))])
        for e in self.ev["scenarios"]: self.runs[e["scenario"]].append(dict(e, **self.applies(e)))
        for e in self.ev["requests"]:
            now = self.against(e, self.asked.get(e["request"])); changed = sorted(now["differs"])
            self.requests[e["request"]].append(dict(e, **now, changed=changed, state="older" if changed or e["descriptions"] != self.described and not self.exact(e) else "exact" if self.exact(e) else "unchanged"))
        for l in [*self.runs.values(), *self.requests.values()]:
            l.sort(key=lambda e: e["date"], reverse=True); l.sort(key=lambda e: STATES.index(e["state"]))

    def found(self, e):
        """The fingerprint recovered for a result that recorded none."""
        kind = "requests" if "request" in e else "scenarios"
        return None if e.get("tested", {}).get("project") else self.recovered.get((kind, e.get("request") or e.get("scenario"), e["campaign"]))

    def exact(self, e): return self.ev["builds"][self.ev["campaigns"][e["campaign"]]["build"]]["skills"] == self.now

    def against(self, e, spec):
        """What a result was obtained with, compared with the suite as it is now. `differs`: the question or the project, {name: (then, now)}. `lapsed`: the
        contracts whose promise or check changed. `regraded`, `rerouted`: whether the graders or the skills' descriptions changed. `project`: one of PROJECT,
        and `why` it couldn't be built. What the result doesn't record is never called changed."""
        recorded, current, rebuilt, found = e.get("tested", {}), {}, {}, self.found(e)
        if spec and (recorded or found):
            rebuilt = self.prepared.get(identity.place(spec)) or {}
            current = {"question": identity.question(spec), "project": rebuilt.get("project"), "descriptions": descriptions(self.root, spec.get("install")),
                       "graders": identity.judged(identity.observer()) if "request" in e else identity.graders(spec, rebuilt.get("answers"))}
        known = {**recorded, **({"project": found} if found else {})}
        changed = {k for k in KEPT if known.get(k) and current.get(k) and known[k] != current[k]}
        project, why = project_outcome(recorded.get("project"), rebuilt, found)
        return {"differs": {k: (known[k], current[k]) for k in ("question", "project") if k in changed}, "regraded": "graders" in changed, "rerouted": "descriptions" in changed,
                "project": project, "why": why, "lapsed": [c for c, h in recorded.get("contracts", {}).items() if h != identity.contract(c, e.get("scenario"))]}

    def applies(self, e):
        """How far a result applies to the skills and the suite as they are now, whatever the result was."""
        now = self.against(e, self.scenarios.get(e["scenario"])); return {**now, **self.still(e, now["differs"])}

    def still(self, e, differs):
        changed = {**differs, **{f: (h, fingerprint(self.root, f)) for f, h in e["guidance"].items() if fingerprint(self.root, f) != h}}
        if not changed: return {"state": "exact" if self.exact(e) else "unchanged", "changed": []}
        fits = [r for r in self.ev["reuse"] if not differs and r["campaign"] == e["campaign"] and e["scenario"] in r["scenarios"] and all(r["files"].get(f) == list(v) for f, v in changed.items())]
        return {"state": "reused" if any(r["accepted"] for r in fits) else "older", "changed": sorted(changed), "proposed": any(not r["accepted"] for r in fits)}

    def scenario(self, l):
        """The state of its best result. A request counts here too, for handoffs shown by loading alone."""
        return next((e["state"] for e in self.requests.get(l, []) + self.runs.get(l, []) if e["runs"]), "untested")

    def contract(self, c):
        """(state, [(scenario, result, (held, broken, not reached))]). A contract counts as tested where at least one run reached it. A result graded by
        another promise or check of this contract is older for it, and for no other contract."""
        rows = [(l, dict(e, state="older", changed=[*e["changed"], "contract"]) if c[0] in e["lapsed"] else e, e["contracts"][c[0]]) for l in c[3] for e in self.runs.get(l, []) if c[0] in e["contracts"]]
        order = list(c[3]); rows.sort(key=lambda r: (order.index(r[0]), STATES.index(r[1]["state"])))  # a result that lapsed no longer comes first
        seen = [STATES.index(e["state"]) for _, e, n in rows if n[0] + n[1]]
        return STATES[min(seen)] if seen else "untested", rows

    def trials(self, request):
        """[(build, right, runs)] of a request's current results, newest first, and what differed between them. Its results record the skills'
        descriptions, not the rule files its runs read, so only runs on identical skills, with the same model and Claude Code, are added up.
        Each run counts once; discarded and inconclusive ones never do."""
        groups = {}
        for e in sorted(self.requests.get(request, []), key=lambda e: self.ev["campaigns"][e["campaign"]]["date"], reverse=True):
            if e["state"] == "older" or not e["runs"]: continue
            c = self.ev["campaigns"][e["campaign"]]; b = c["build"]; key = (self.ev["builds"][b]["skills"] or b, c["model"], c["runtime"])
            _, runs, wrong = groups.setdefault(key, (b, set(), set()))
            runs.update(f"{b}/{r}" for r in e["runs"]); wrong.update(f"{b}/{a['run']}" for a in e["audit"] if a["verdict"] == "broken")
        differs = [what for what, values in zip(("skills", "model", "Claude Code version"), zip(*groups)) if len(set(values)) > 1]
        return [(b, len(runs - wrong), len(runs)) for b, runs, wrong in groups.values()], differs

    def reliability(self, request):
        """A request against the target. Every group of runs that is large enough must reach it; the smaller ones are never added to help."""
        seen = {rating(right, runs) for _, right, runs in self.trials(request)[0]}
        return next((r for r in ("below", "reached", "limited") if r in seen), None)

    def handed(self, where):
        """(runs without a failure, runs) in the current results behind a handoff. Those runs may test more than the handoff itself.
        A run that broke a promise which changed since is neither, until it is graded again."""
        runs, wrong, open_ = set(), set(), set()
        for l in where:
            for e in self.requests.get(l, []) + self.runs.get(l, []):
                if e["state"] == "older": continue
                b = self.ev["campaigns"][e["campaign"]]["build"]
                runs.update(f"{b}/{r}" for r in e["runs"])
                for a in e["audit"]:
                    if a["verdict"] != "broken" or self.redone(a.get("contract"), e, a["run"], current=True): continue
                    (open_ if a.get("contract") in e["lapsed"] else wrong).add(f"{b}/{a['run']}")
        runs -= open_ - wrong; return runs - wrong, runs

    def lacking(self, some=None):
        """[(result, [what it doesn't record])], of `some` results or of all."""
        every = [e for l in (*self.runs.values(), *self.requests.values()) for e in l] if some is None else some
        return [(e, no) for e in every if e["runs"] and (no := [k for k in KEPT if k not in e.get("tested", {}) and not (k == "descriptions" and "request" in e)])]

    def within(self, c):
        """{scenario: state} of one contract: the best result in which a run of that scenario reached it."""
        rows = self.contract(c)[1]
        return {l: STATES[min([STATES.index(e["state"]) for m, e, n in rows if m == l and n[0] + n[1]] or [4])] for l in c[3]}

    def owner(self, c):
        o = c[2].split("/")[0]
        return {"shared": "shared project rules", "all": "a whole milestone"}.get(o, o)

    def broken(self, older=False):
        """Every broken promise in a result that still applies, whatever other campaigns found; with `older`, those in results that no longer do. A run that
        was graded again for a contract is counted once for it, in the result that speaks for it."""
        out = []
        for c in self.contracts:
            for l, e, n in self.contract(c)[1]:
                again = [self.verdict(c[0], e, r) for r in e["runs"] if self.redone(c[0], e, r)]; n = [n[0] - again.count("held"), n[1] - again.count("broken"), n[2] - again.count(None)]
                if n[1] and (e["state"] == "older") == older: out.append((c[0], l, n, e))
        return out

    def verdict(self, contract, e, run):
        """What this result says of one run and one contract: "held", "broken", or None when the run didn't reach it or isn't in the result."""
        if run not in e["runs"] or contract not in e["contracts"] or run in e.get("unreached", {}).get(contract, []): return None
        return "broken" if any((a["run"], a["verdict"], a.get("contract")) == (run, "broken", contract) for a in e["audit"]) else "held"

    def redone(self, contract, e, run, current=False):
        """Whether another grade of this run speaks for a contract that lapsed in `e`: one by the promise and check of today, or else the latest; with
        `current`, only one in a result that still applies."""
        build = lambda x: self.ev["campaigns"][x["campaign"]]["build"]; nth = lambda x: x.get("again", 0)
        return contract in e["lapsed"] and any(nth(x) != nth(e) and build(x) == build(e) and self.verdict(contract, x, run)
                                               and (contract not in x["lapsed"] and (not current or x["state"] != "older") or not current and nth(x) > nth(e)) for x in self.runs[e["scenario"]])

    def accepted(self, contract, e):
        """The owner's decisions on failed runs of this very result. One names a run, so it says nothing about any other failure; the counts keep it."""
        failed = {a["run"] for a in e["audit"] if a["verdict"] == "broken" and a.get("contract") == contract}
        return [x for x in self.ev.get("accepted", []) if x["accepted"] and (x["campaign"], x["scenario"], x["contract"]) == (e["campaign"], e["scenario"], contract) and x["run"] in failed]

    def unresolved(self, contract, e):
        """How many failed runs of this result nobody has accepted."""
        return e["contracts"][contract][1] - len({x["run"] for x in self.accepted(contract, e)})

    def set_aside(self):
        """(result, audit note) of every run, or new grade of a run, that counts for nothing. A result with `again` is only a new grade: the run's earlier result stays."""
        return [(e, a) for k in ("scenarios", "requests") for e in self.ev[k] for a in e["audit"] if a["verdict"] in ("discard", "inconclusive")]

    def excluded(self, request=None):
        """Results kept on file that count for nothing, because the suite no longer asks what they answered; of one request, or all."""
        return [x for x in self.ev.get("excluded", []) if request in (None, x["about"])]


def recovery_problems(rows, ev):
    """Every recovered fingerprint belongs to a result that recorded none, and was recovered under the strict rule."""
    results = {(k, e.get("request") or e.get("scenario"), e["campaign"]): e for k in ("scenarios", "requests") for e in ev[k]}; out = []
    for r in rows:
        e = results.get((r["kind"], r["about"], r["campaign"])); name = f"recovered.json: {r['about']}, {r['campaign']}"
        if not e: out.append(f"{name}: no such result")
        elif e.get("tested", {}).get("project"): out.append(f"{name}: this result recorded its own fingerprint")
        if r.get("how") != "strict": out.append(f"{name}: recovered by {r.get('how')!r}, and only the strict rule is accepted")
    return out


def problems(ev=None):
    """evidence.json names only things that exist, and nothing private."""
    import activation, catalog, contracts
    out = [] if ev or not os.path.exists(RECOVERED) else recovery_problems(json.load(open(RECOVERED, encoding="utf-8")), load()); ev = ev or load(); ids = {c[0] for c in contracts.C}
    for e in ev["scenarios"]:
        if e["scenario"] not in catalog.ALL: out.append(f"evidence.json: unknown scenario {e['scenario']}")
        out += [f"evidence.json: {e['scenario']} names the unknown contract {c}" for c in set(e["contracts"]) - ids]
        out += [f"evidence.json: {e['scenario']}, {e['campaign']}: a result for {c}, which this scenario does not test" for c in e["contracts"]
                if c in ids and not identity.contract(c, e["scenario"]) and c not in e.get("tested", {}).get("contracts", {})]  # one that was tested when it was recorded has only stopped counting
        out += [f"evidence.json: {e['scenario']}, {e['campaign']}: {c} was broken in {n[1]} runs, and not each has a note" for c, n in e["contracts"].items()
                if n[1] != sum(a["verdict"] == "broken" and a.get("contract") == c and bool(a["note"]) for a in e["audit"])]
        if e["runs"] and not e["guidance"]: out.append(f"evidence.json: {e['scenario']}, {e['campaign']} lists no skill file")
        if set(e.get("uncertain", [])) - set(e["guidance"]): out.append(f"evidence.json: {e['scenario']}, {e['campaign']} calls a file uncertain that it doesn't list")
    out += [f"evidence.json: unknown request {e['request']}" for e in ev["requests"] if e["request"] not in activation.ALL]
    out += [f"evidence.json: request {e['request']}, {e['campaign']}: {e['unexpected']} of its runs went wrong, and not each has a note" for e in ev["requests"]
            if e["unexpected"] != len({a["run"] for a in e["audit"] if a["verdict"] == "broken" and a["note"]})]
    out += [f"evidence.json: unknown campaign {e['campaign']}" for e in ev["scenarios"] + ev["requests"] + ev["reuse"] + ev.get("excluded", []) if e["campaign"] not in ev["campaigns"]]
    out += [f"evidence.json: {e['run']} is excluded without a reason" for e in ev.get("excluded", []) if not e.get("reason")]
    out += [f"evidence.json: campaign {n} has no {k}" for n, v in ev["campaigns"].items() for k in ("date", "build", "model", "runtime") if not v.get(k)]
    out += [f"evidence.json: a reuse decision without a reason" for r in ev["reuse"] if not r.get("reason")]
    failures = {(e["campaign"], e["scenario"], a["contract"], a["run"]) for e in ev["scenarios"] for a in e["audit"] if a["verdict"] == "broken" and a.get("contract")}
    for x in ev.get("accepted", []):
        if (x["campaign"], x["scenario"], x["contract"], x["run"]) not in failures: out.append(f"evidence.json: an accepted limitation names no recorded failure: {x['contract']} in {x['run']}")
        if not x.get("reason"): out.append(f"evidence.json: {x['contract']} in {x['run']} is accepted without a reason")
    out += [f"evidence.json: {r} is recorded twice" for r, n in collections.Counter(recorded(ev)).items() if n > 1]
    known = set(recorded(ev)); mine = owned(ev); began = collections.defaultdict(set); graded = collections.Counter()
    for r, ss in mine.items():
        for s in ss: began[s].add(r)
    out += [f"evidence.json: {r} is recorded with {len(ss)} different sessions" for r, ss in mine.items() if len(ss) > 1]
    out += [f"evidence.json: a session is recorded for {r}, which has no result" for r in mine if r not in known]
    for e in ev["scenarios"] + ev["requests"] + ev.get("excluded", []):
        b = ev["campaigns"].get(e["campaign"], {}).get("build")
        graded.update((f"{b}/{r}", c, h) for r in e.get("runs", []) for c, h in e.get("tested", {}).get("contracts", {}).items())
        if e.get("again"): out += [f"evidence.json: {e['scenario']}, {e['campaign']}: {c} is graded again without its promise" for c in e["contracts"] if c not in e.get("tested", {}).get("contracts", {})]
        if e.get("again"): out += [f"evidence.json: {b}/{r} is graded again, and was never recorded" for r in e["runs"] if f"{b}/{r}" not in known]
        if e.get("again"): out += [f"evidence.json: {b}/{r} is graded again without its session" for r in e["runs"] if r not in e.get("sessions", {})]
    out += [f"evidence.json: {r} is graded {n} times by the same promise and check of {c}" for (r, c, _), n in graded.items() if n > 1]
    out += [f"evidence.json: {' and '.join(sorted(rs))} are one session" for rs in began.values() if len(rs) > 1]
    out += [f"coverage.py: handoff {a} → {b} names the unknown scenario {l}" for a, b, _, where, _ in HANDOFFS for l in where if l not in catalog.ALL and l not in activation.ALL]
    if re.search(r"/Users/|/home/|@[\w-]+\.\w", json.dumps(ev)): out.append("evidence.json: holds a local path or an address")
    return out


def recorded(ev):
    """Every run the file already knows, counted or set aside, as BUILD/EXPERIMENT/RUN; once, also when some of its contracts were graded again."""
    return [ev["campaigns"][e["campaign"]]["build"] + "/" + r for k in ("scenarios", "requests") for e in ev[k] if e["campaign"] in ev["campaigns"] and not e.get("again")
            for r in e["runs"] + [a["run"] for a in e["audit"] if a["verdict"] in ("discard", "inconclusive")]] \
        + [ev["campaigns"][e["campaign"]]["build"] + "/" + e["run"] for e in ev.get("excluded", []) if e["campaign"] in ev["campaigns"]]


def why_excluded(name, spec, asked):
    """Why a stored run answers nothing the suite asks now: `spec` is what it was asked, `asked` the suite's requests by name."""
    now = asked.get(name)
    if spec is None: return "it stopped without a result"
    if "expect" not in spec: return "the suite no longer has this scenario"
    if now is None: return "the suite no longer has this request"
    say = lambda s, k: json.dumps(s.get(k) or "none", ensure_ascii=False)
    diff = [f"{what} was {say(spec, k)} and is now {say(now, k)}" for k, what in (("prompt", "its wording"), ("scenario", "its project"), ("setup", "its project's preparation"), ("before", "what comes before it"))
            if (spec.get(k) or None) != (now.get(k) or None)]
    return "the request changed since: " + "; ".join(diff)


def owned(ev):
    """{BUILD/EXPERIMENT/RUN: {its sessions}} as recorded, in every result that names one. A sound file has one for each run."""
    out = collections.defaultdict(set)
    for k in ("scenarios", "requests", "excluded"):
        for e in ev.get(k, []):
            for r, s in e.get("sessions", {}).items(): out[f"{ev['campaigns'].get(e['campaign'], {}).get('build')}/{r}"].add(s)
    return out


def sessions(ev, runs_folder):
    """{session: BUILD/EXPERIMENT/RUN} of every recorded run. A result from before sessions were recorded has them only while its runs are on this computer."""
    kept = owned(ev)
    for r in set(recorded(ev)) - set(kept):
        build, exp, one = r.split("/", 2); p = os.path.join(runs_folder, exp, build, one, "meta.json")
        if os.path.exists(p) and (s := identity.session(json.load(open(p)))): kept[r] = {s}
    return {s: r for r, ss in kept.items() for s in ss}


def lapsed(ev, build, run, label):
    """The contracts of a recorded run whose promise or check changed after every time it was graded."""
    mine = [e for e in ev["scenarios"] if e["scenario"] == label and run in e["runs"] and ev["campaigns"][e["campaign"]]["build"] == build]
    current = {c for e in mine for c, h in e.get("tested", {}).get("contracts", {}).items() if h == identity.contract(c, label)}
    return {c for e in mine for c in e.get("tested", {}).get("contracts", {}) if identity.contract(c, label)} - current


ON_REQUEST = ("broken", "passed", "note", "discard", "inconclusive")  # what a person can say of an activation request, always under "run"


def record(run, exps, skills, name, audit, only=None, path=EVIDENCE):
    """Add the audited results of stored runs as a new campaign. Earlier results are never changed, and a run is counted once. Every flag and
    unfinished run needs a verdict in `audit` first: {"EXP/RUN": {CONTRACT or "run": [verdict, "what the transcript shows"]}}, where the verdict
    is "broken" or "passed" for a contract ("unreached" when an earlier broken promise kept the run from getting there), and "discard" or "inconclusive" for a whole run. "note" under "run" keeps an observation and changes no count.
    A request's verdict goes under "run" too: one of ON_REQUEST, and any other stops the recording. "broken" and "passed" decide, whatever the script judged.
    A run that answers nothing the suite asks now is kept under `excluded` with its result and the reason, and named in the output: nothing is left out in silence.
    A recorded run is graded again, for the contracts whose promise or check changed since and for no other; its earlier result stays, and
    `again` numbers its later grades. `unreached` names the runs without a verdict on a contract. A session recorded
    under another name is refused, and so is another session under the name of a recorded run."""
    import activation as A
    import runner
    from paths import H
    yes, no = (lambda t: print(f"\n  {ui.good(ui.YES)} {t}")), (lambda t: print(f"\n  {ui.bad(ui.NO)} {t}"))
    ev = load(path); root = os.path.join(H, "skills", skills); known_runs = set(recorded(ev))
    if name in ev["campaigns"]:
        no(f"Nothing recorded. {name!r} is already recorded, and recorded results are not replaced. Choose another name for new runs."); return 1
    rds = {f"{x}/{os.path.basename(os.path.dirname(m))}": os.path.dirname(m) for x in exps for m in sorted(glob.glob(os.path.join(H, "runs", x, skills, "*", "meta.json")))}
    meta = {t: json.load(open(os.path.join(rd, "meta.json"))) for t, rd in rds.items()}
    stopped = {f"{x}/{os.path.basename(d.rstrip('/'))}": d for x in exps for d in sorted(glob.glob(os.path.join(H, "runs", x, skills, "*", ""))) if not os.path.exists(os.path.join(d, "meta.json"))}
    if set(audit) - set(rds):
        no("Nothing recorded. The audit file names runs that are not in these experiments: " + ", ".join(sorted(set(audit) - set(rds)))); return 1
    key = lambda s: (s["scenario"], s["prompt"], s.get("setup") or "", tuple(s.get("before", []))); known = {key(s): i for i, s in A.ALL.items()}
    probe = {t: "verdict" in (M["turns"] or [{}])[-1] for t, M in meta.items()}
    if wrong := [(t, c, v) for t, say in audit.items() if probe[t] for c, v in say.items() if c != "run" or (v or [""])[0] not in ON_REQUEST]:
        no(f"Nothing recorded. The audit file gives {ui.count(len(wrong), 'verdict')} that an activation request can't have. Use {', '.join(ON_REQUEST[:-1])} or {ON_REQUEST[-1]}, under \"run\":")
        print("\n".join(f"    {t}: " + (f"\"{(v or [''])[0]}\"" if c == "run" else f"a verdict under \"{c}\"") for t, c, v in wrong)); return 1
    label = {t: known.get(key(meta[t]["spec"])) if probe[t] else run.label_of(rd) for t, rd in rds.items()}
    old = [t for t in rds if f"{skills}/{t}" in known_runs]; excluded = []; day_of = lambda p: datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()
    unasked = {t: rd for t, rd in {**rds, **stopped}.items() if not label.get(t) and f"{skills}/{t}" not in known_runs}; skipped = [t for t in rds if t not in old and label[t] and only and label[t] not in only]
    for t, rd in unasked.items():
        about, M = re.sub(r"-\d+$", "", t.split("/", 1)[1]), meta.get(t); ok, saw = A.verdict(M) if M and probe[t] else (None, "")
        if M and probe[t]: ok = {"broken": False, "passed": True}.get(audit.get(t, {}).get("run", [""])[0], ok)
        excluded.append(dict(run=t, about=about, campaign=name, date=day_of(os.path.join(rd, "meta.json") if M else rd), result={True: "as expected", False: "not as expected", None: "no result"}[ok] + (f" ({saw})" if saw else ""),
                             reason=why_excluded(about, M and M["spec"], A.ALL), **({"note": audit[t]["run"][1]} if audit.get(t, {}).get("run") else {})))
    mine = owned(ev); other = [t for t in old if (not only or label[t] in only) and f"{skills}/{t}" in mine and mine[f"{skills}/{t}"] != {identity.session(meta[t])}]
    if other:
        no(f"Nothing recorded. {ui.count(len(other), 'folder')} {'holds' if len(other) == 1 else 'hold'} another session than the run recorded under that name: {', '.join(other)}. Record new runs from an experiment of their own."); return 1
    again = {t: cs for t in old if label[t] and not probe[t] and (not only or label[t] in only) and (cs := lapsed(ev, skills, t, label[t]))}
    if lost := [t for t in again if f"{skills}/{t}" not in mine]:
        no(f"Nothing recorded. No session is on file for {', '.join(lost)}, so nothing shows that this is the run to grade again."); return 1
    old = [t for t in old if t not in again]
    rds = {t: rd for t, rd in rds.items() if t not in old and label[t] and (not only or label[t] in only)}
    began = {t: identity.session(meta[t]) for t in [*rds, *unasked] if t in meta}; seen, copies = sessions(ev, os.path.join(H, "runs")), []
    for t, s in began.items():
        if s and seen.setdefault(s, f"{skills}/{t}") != f"{skills}/{t}": copies.append((t, seen[s]))
    for x in excluded: x.update({"sessions": {x["run"]: began[x["run"]]}} if began.get(x["run"]) else {})
    if copies:
        no(f"Nothing recorded. {ui.count(len(copies), 'run')} {'is a copy' if len(copies) == 1 else 'are copies'}: the same session has another name, and counts once."); print("\n".join(f"    {t} is {was}" for t, was in copies)); return 1
    aside = lambda t: audit.get(t, {}).get("run", [""])[0] in ("discard", "inconclusive")  # never scored: the scorers may even refuse it
    held = runner.skills_hash(root)  # what the checks below accept; everything read from the snapshot later must still be this
    used = [t for t in [*rds, *unasked] if t in meta]; off = {t: why for t in used if (why := runner.drifted(meta[t], skills))}
    if off and not (all(map(aside, off)) and len(off) < len(used)):  # a run set aside is no obstacle, while another one shows what the snapshot held
        no(f"Nothing recorded. {len(off)} of {ui.count(len(used), 'run')} can't be shown to have used the skills now in {skills}:"); print("\n".join(f"    {t}: {why}" for t, why in off.items())); return 1
    if (rds or unasked) and (why := runner.altered(skills)):
        no(f"Nothing recorded. {why}"); return 1
    if skills in ev["builds"] and os.path.isdir(root) and ev["builds"][skills]["skills"] != whole(root):
        no(f"Nothing recorded. Earlier results are recorded on {skills} with other content than it holds now. Give the changed skills a snapshot of their own."); return 1
    with cf.ThreadPoolExecutor(6) as ex:  # scoring starts Git processes, so it is worth sharing out
        ready = dict(ex.map(lambda x: (x[0], None if probe[x[0]] or aside(x[0]) else (run.contracts_of(x[1], fresh=True), run.loaded_files(x[1], root))), rds.items()))
    found, asked, open_, dates, sure = {}, {}, [], [], {}
    for t, rd in rds.items():
        M, l, say = meta[t], label[t], audit.get(t, {}); day = day_of(os.path.join(rd, "meta.json")); dates.append(day)
        with_ = obtained(M, l, root, probe[t]); l_ = (l, t if t in again else "", json.dumps(with_))  # runs that were asked or given something else are another result, and so is each run graded again
        if probe[t]: e = asked.setdefault(l_, dict(request=l, campaign=name, date=day, runs=[], as_expected=0, unexpected=0, descriptions=descriptions(root), audit=[], tested=with_, sessions={}))
        else: e = found.setdefault(l_, dict(scenario=l, campaign=name, date=day, runs=[], contracts={}, guidance={}, audit=[], tested=with_, sessions={}, **({"again": 1 + max(x.get("again", 0) for x in ev["scenarios"] if t in x["runs"] and ev["campaigns"][x["campaign"]]["build"] == skills)} if t in again else {})))
        if began.get(t): e["sessions"][t] = began[t]
        e["date"] = max(e["date"], day); whole_run = say.get("run", ["", ""])
        if whole_run[0] in ("discard", "inconclusive", "note"): e["audit"].append(dict(run=t, verdict=whole_run[0], note=whole_run[1]))
        if whole_run[0] in ("discard", "inconclusive"): continue
        if probe[t]:
            ok, seen = A.verdict(dict(M, spec=A.ALL[l]))
            decided = whole_run[0] in ("broken", "passed")  # a person's verdict counts, also where the script saw nothing wrong
            if ok is not True and not decided: open_.append(f"{t}: {'no answer' if ok is None else 'not as expected'}, {seen}"); continue
            if decided: e["audit"].append(dict(run=t, verdict=whole_run[0], note=whole_run[1]))
            good = whole_run[0] == "passed" if decided else ok; e["runs"].append(t); e["as_expected"] += good; e["unexpected"] += not good; continue
        (s, js), files = ready[t]
        if t in again: js = [j for j in js if j[0] in again[t]]
        if s["unfinished"]: open_.append(f"{t}: unfinished"); continue
        e["runs"].append(t); worst = {}
        if {c for c in say if c != "run"} - {c for c, _, _ in js}: open_.append(f"{t}: the audit names a contract " + ("that doesn't need grading again" if t in again else "this scenario doesn't test"))
        open_ += [f"{t}: {c}, which the scripts can't decide: {why}" for c, why in (s.get("needs_verdict") or {}).items() if c not in say and c in [x[0] for x in js]]
        for c, chk, v in js:
            v = "FAIL" if v == "missing" else v; verdict = say.get(c, [""])[0]
            if verdict == "unreached" and "broken" not in [x[0] for x in say.values()]: open_.append(f"{t}: {c} is unreached, and the audit names no broken promise that explains it")
            if v == "FAIL" and verdict not in ("broken", "passed", "unreached"): open_.append(f"{t}: {c} ({chk})")
            worst[c] = v if v == "FAIL" or worst.get(c) in (None, "n/a") else worst[c]
        for c, v in worst.items():
            if c in say:  # the auditor decides, also where the scorer saw nothing wrong
                e["audit"].append(dict(run=t, contract=c, verdict=say[c][0], note=say[c][1])); v = {"passed": "pass", "broken": "FAIL", "unreached": "n/a"}[say[c][0]]
            if v == "n/a": e.setdefault("unreached", {}).setdefault(c, []).append(t)
            e["contracts"].setdefault(c, [0, 0, 0])[{"pass": 0, "FAIL": 1, "n/a": 2}[v]] += 1
        e["guidance"].update({f: fingerprint(root, f) for f in sorted(files)}); sure.setdefault(l_, set()).update(f for f, x in files.items() if x["state"] != "ambiguous")
    if open_:
        no(f"Nothing recorded. {len(open_)} results need a verdict in the audit file first:"); print("\n".join("    " + x for x in open_)); return 1
    if not found and not asked and not excluded:
        no("Nothing recorded: " + ("every matching run is already recorded." if old else "no run matches.")); return 1
    for l, e in found.items():
        if doubt := sorted(set(e["guidance"]) - sure.get(l, set())): e["uncertain"] = doubt  # kept, so at worst the result is called outdated too early
        e["guidance"] = dict(sorted(e["guidance"].items())) or {"descriptions": descriptions(root)}
        e["tested"]["contracts"] = {c: identity.contract(c, e["scenario"]) for c in sorted(e["contracts"])}
    ev["scenarios"] = sorted(ev["scenarios"] + list(found.values()), key=lambda e: (e["scenario"], e["date"])); ev["requests"] = sorted(ev["requests"] + list(asked.values()), key=lambda e: (e["request"], e["date"]))
    ev["excluded"] = sorted(ev["excluded"] + excluded, key=lambda e: (e["about"], e["date"], e["run"])); dates += [e["date"] for e in excluded]
    each = lambda f: ", ".join(sorted({f(meta[t]) for t in [*rds, *unasked] if t in meta})) or "unknown"
    ev["builds"].setdefault(skills, {"skills": whole(root), "commit": run.commit_of(root)})
    ev["campaigns"][name] = {"date": max(dates), "build": skills, "model": each(lambda M: M["model"]), "runtime": each(lambda M: M["cli"].split()[0]), **({"partial": True} if only else {})}
    ev["campaigns"] = dict(sorted(ev["campaigns"].items(), key=lambda b: (b[1]["date"], b[0]), reverse=True))
    if runner.skills_hash(root) != held:
        no(f"Nothing recorded. {skills} changed while its results were being recorded. Restore the original snapshot first."); return 1
    save(ev, path)
    fresh, redone = ([e for e in found.values() if bool(e.get("again")) == x] for x in (False, True))
    yes(f"Recorded {sum(len(e['runs']) for e in fresh)} runs of {len({e['scenario'] for e in fresh})} scenarios and {sum(len(e['runs']) for e in asked.values())} requests on {skills}"
          + (f"; {len(old)} runs were already recorded and stay as they are" if old else "") + ".")
    same = collections.defaultdict(list)
    for e in redone:
        if e["runs"]: same[e["scenario"], ", ".join(e["contracts"])] += e["runs"]
        else: print(f"\n  - {e['scenario']}: {e['audit'][0]['run']} was not graded again, because the audit sets it aside. Its earlier result stays.")
    for (l, cs), rs in same.items(): print(f"\n  {ui.good(ui.YES)} {l}: graded again, because the promise or its check changed: {cs}. The earlier results stay, with {', '.join(rs)}.")
    for (l, *_), e in found.items():
        if e.get("uncertain"): print(f"\n  {ui.warn('!')} {l}: the transcripts don't settle whether its runs were shown {', '.join(e['uncertain'])}. Kept as files the result depends on, and marked uncertain.")
    if excluded:
        print(f"\n  {ui.warn('!')} {ui.count(len(excluded), 'run')} kept on file, but not counted:"); print("\n".join(f"    {e['run']}: {e['result']}. Not counted because {e['reason']}." for e in excluded))
    if skipped: print(f"\n  {ui.warn('!')} {ui.count(len(skipped), 'run')} not recorded, because --only leaves them out: " + ", ".join(skipped))
    return 0


def obtained(meta, label, root, request):
    """What a run's result was obtained with, as far as it is known. The question and the project are those the run kept when it started: nothing can
    show them afterwards. A run from before that keeps none, and its graders are not known in full either, since they include its project's answers."""
    was = meta.get("tested", {}); out = {k: was[k] for k in ("question", "project") if was.get(k)}
    graders = identity.judged(was.get("observer")) if request else identity.graders(meta["spec"], was.get("answers"))
    return {**out, **({"graders": graders} if graders else {}), **({} if request else {"descriptions": descriptions(root, meta["spec"].get("install"))})}


def save(ev, path=EVIDENCE):
    """One result per line, so a change reads well in a diff."""
    row = lambda x: json.dumps(x, ensure_ascii=False)
    parts = [f' "{p}": {{\n' + ",\n".join(f"  {row(k)}: {row(v)}" for k, v in ev[p].items()) + "\n }" for p in ("builds", "campaigns")]
    parts += [f' "{k}": [\n' + ",\n".join("  " + row(x) for x in ev[k]) + "\n ]" for k in ("reuse", "accepted", "requests", "scenarios", "excluded")]
    open(path, "w", encoding="utf-8").write("{\n" + ",\n".join(parts) + "\n}\n")

#!/usr/bin/env python3
"""No-model self-test of coverage.py: how far a result applies, whether the promise held, and that recording
only ever adds. Usage: selftest_coverage.py"""
import contextlib, io, json, os, re, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import H  # noqa: E402
import contracts, coverage as C, runner  # noqa: E402
from describe import describe, finish, it  # noqa: E402

T = tempfile.mkdtemp(prefix="coverage-"); ROOT = os.path.join(T, "skills")
F = ["implement-it/SKILL.md", "implement-it/rules/delivery.md", "ship-it/SKILL.md"]


def write(f, text):
    p = os.path.join(ROOT, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)


def skill(name, description="d", body="one"): write(f"{name}/SKILL.md", f"---\nname: {name}\ndescription: {description}\n---\n{body}\n")


skill("implement-it"); skill("ship-it"); write(F[1], "rule\n")
mark = {f: C.fingerprint(ROOT, f) for f in F}
SNAP = {"then": C.whole(ROOT)}
META = {"date": "2026-01-01", "model": "m", "runtime": "1"}


def result(scenario="closure-declined", campaign="first", files=F[:2], held=(3, 0, 0), contract="closure-decided", audit=(), date="2026-01-01"):
    return dict(scenario=scenario, campaign=campaign, date=date, runs=[f"{campaign}/{scenario}-{i}" for i in range(sum(held))], contracts={contract: list(held)},
                guidance={f: mark[f] for f in files}, audit=list(audit))


def evidence(*scenarios, reuse=(), requests=()):
    return {"builds": {"b1": {"skills": SNAP["then"], "commit": ""}, "b2": {"skills": "other", "commit": ""}},
            "campaigns": {"first": dict(META, build="b1"), "second": dict(META, build="b1"), "elsewhere": dict(META, build="b2")},
            "scenarios": list(scenarios), "requests": list(requests), "reuse": list(reuse)}


def state(ev, contract="closure-decided"):
    cv = C.Coverage(ev, ROOT); return cv.contract(next(c for c in contracts.C if c[0] == contract))[0]


describe("A result says which skills it applies to")
it(state(evidence()) == "untested", "a contract with a scenario and no result is untested")
it(state(evidence(result(held=(0, 0, 3)))) == "untested", "runs that never reached the contract don't count as testing it")
it(state(evidence(result())) == "exact", "a result on exactly these skills is called exact")
it(state(evidence(result(campaign="elsewhere"))) == "unchanged", "a result on another version that read the same files is called unchanged, not exact")
skill("ship-it", body="changed"); it(state(evidence(result())) == "unchanged", "a change to a file the runs never read makes it unchanged, no longer exact")
write(F[1], "new rule\n"); it(state(evidence(result())) == "older", "a change to a file the runs read makes it older")
why = {"campaign": "first", "scenarios": ["closure-declined"], "files": {F[1]: [mark[F[1]], C.fingerprint(ROOT, F[1])]}, "reason": "r", "accepted": "the owner"}
it(state(evidence(result(), reuse=[why])) == "reused", "an accepted decision about exactly that change makes it reused")
it(state(evidence(result(), reuse=[dict(why, accepted="")])) == "older", "a proposal nobody accepted changes nothing")
it(state(evidence(result("push-fresh", contract="plain-push"), reuse=[why]), "plain-push") == "older", "a scenario the decision doesn't name stays older")
it(state(evidence(result(campaign="second"), reuse=[why])) == "older", "a decision about one campaign says nothing about another")
write(F[1], "newer rule\n"); it(state(evidence(result(), reuse=[why])) == "older", "one more change to the same file ends the reuse")
os.remove(os.path.join(ROOT, F[1])); it(state(evidence(result())) == "older", "a deleted file makes it older")
write(F[1], "rule\n")
none = dict(result("at-plain-none", contract="trailer-convention"), guidance={"descriptions": C.descriptions(ROOT)})
it(state(evidence(none), "trailer-convention") == "unchanged", "a run that rightly loaded no skill still applies while no description changes")
skill("ship-it", "other"); it(state(evidence(none), "trailer-convention") == "older", "a changed description makes it older")
skill("ship-it")

describe("Whether a promise held is a separate question")
note = lambda i: {"run": f"first/closure-declined-{i}", "contract": "closure-decided", "verdict": "broken", "note": "it closed the issue"}
bad = evidence(result(held=(9, 1, 0), audit=[note(0)]))
wrong = lambda ev, **k: [(c, n[1], e["campaign"]) for c, _, n, e in C.Coverage(ev, ROOT).broken(**k)]
it(state(bad) == "exact" and wrong(bad) == [("closure-decided", 1, "first")], "a result can be exact and broken at the same time", wrong(bad))
both = evidence(*bad["scenarios"], result(campaign="second", date="2026-01-02"))
it(wrong(both) == [("closure-decided", 1, "first")], "a later clean campaign on the same skills doesn't hide it", wrong(both))
write(F[1], "new rule\n"); it(not wrong(bad) and wrong(bad, older=True) == [("closure-decided", 1, "first")], "once the skills change it is listed as broken on an earlier version")
write(F[1], "rule\n")
it(any("not each has a note" in p for p in C.problems(evidence(result(held=(8, 2, 0), audit=[note(0)])))), "every broken run needs its own explanation")
it(any("local path" in p for p in C.problems(evidence(result(audit=[dict(note(0), note="see /Users/someone/run")])))), "a local path is refused")
it(any("unknown scenario" in p for p in C.problems(evidence(result("no-such")))), "a result for a scenario that no longer exists is refused")
it(any("recorded twice" in p for p in C.problems(evidence(result(), result()))), "the same run can't count twice")
it(any("has no runtime" in p for p in C.problems(dict(evidence(result()), campaigns={"first": dict(META, build="b1", runtime="")}))), "a campaign says which model and which Claude Code version it used")

describe("Accepting a failure covers one recorded run, and changes no count")
twice = lambda **k: dict(evidence(result(held=(8, 2, 0), audit=[note(0), note(1)])), **k)
ok = lambda i, **k: dict(dict(campaign="first", scenario="closure-declined", contract="closure-decided", run=f"first/closure-declined-{i}", reason="harmless here", accepted="the owner"), **k)
left = lambda ev: (lambda cv: [(n, cv.unresolved(c, e)) for c, _, n, e in cv.broken()])(C.Coverage(ev, ROOT))
it(left(twice()) == [([8, 2, 0], 2)], "without a decision every failure is unresolved")
it(left(twice(accepted=[ok(0)])) == [([8, 2, 0], 1)], "one accepted run leaves the other unresolved, and both stay counted", left(twice(accepted=[ok(0)])))
it(left(twice(accepted=[ok(0), ok(0), ok(1)])) == [([8, 2, 0], 0)], "a decision counts once")
it(left(twice(accepted=[ok(0, accepted="")])) == [([8, 2, 0], 2)], "a proposal nobody accepted changes nothing")
new = twice(accepted=[ok(0), ok(1)]); new["scenarios"].append(result(campaign="second", held=(0, 1, 0), audit=[dict(note(0), run="second/closure-declined-0")], date="2026-01-02"))
it(sorted(x[1] for x in left(new)) == [0, 1], "the same failure in a later run is unresolved again", left(new))
it(not [p for p in C.problems(twice(accepted=[ok(0)])) if "accept" in p] and any("names no recorded failure" in p for p in C.problems(twice(accepted=[ok(7)]))) and any("without a reason" in p for p in C.problems(twice(accepted=[ok(0, reason="")]))), "a decision names a recorded failure and gives a reason")
kept = os.path.join(T, "accepted.json"); C.save(dict(C.load(os.path.join(T, "none.json")), **new), kept); it(C.load(kept)["accepted"] == new["accepted"], "saving the file keeps the decisions")

describe("Requests depend on every skill's description")
ask = lambda ev: C.Coverage(ev, ROOT).scenario("start")
skill("ship-it"); req = dict(request="start", campaign="elsewhere", date="2026-01-01", runs=["x/start-1"], as_expected=1, unexpected=0, descriptions=C.descriptions(ROOT), audit=[])
it(ask(evidence(requests=[req])) == "unchanged", "a result still applies while no description changes")
skill("ship-it", "other"); it(ask(evidence(requests=[req])) == "older", "a change to any skill's description makes it older")
skill("ship-it")

describe("How often a request goes as expected is measured, not judged")
D = C.descriptions(ROOT); META2 = dict(META, date="2026-01-02")
def tried(campaign, right, wrong=0, aside=0, first=1, state=D):
    names = [f"{campaign}/start-{i}" for i in range(first, first + right + wrong + aside)]
    return dict(request="start", campaign=campaign, date="2026-01-01", runs=names[:right + wrong], as_expected=right, unexpected=wrong, descriptions=state,
                audit=[dict(run=n, verdict="broken", note="no skill loaded") for n in names[right:right + wrong]] + [dict(run=n, verdict="inconclusive", note="the network failed") for n in names[right + wrong:]])
def measured(*requests, **campaigns):
    ev = evidence(requests=requests); ev["campaigns"].update(campaigns); return C.Coverage(ev, ROOT)
rate = lambda *r, **c: (lambda cv: (cv.trials("start")[0], cv.reliability("start")))(measured(*r, **c))
it(rate(tried("first", 10, 1)) == ([("b1", 10, 11)], "reached"), "10 of 11 reaches the target, and the failure stays in the count", rate(tried("first", 10, 1)))
it([C.rating(*x) for x in ((9, 10), (8, 10), (18, 20), (17, 20), (9, 9), (0, 3), (0, 10))] == ["reached", "below", "reached", "below", "limited", "limited", "below"], "exactly 90% is enough, and fewer than 10 runs are never classified")
it(rate(tried("first", 9, aside=3)) == ([("b1", 9, 9)], "limited"), "a run without an answer doesn't help to reach 10")
it(rate(tried("first", 6), tried("second", 5, 1)) == ([("b1", 11, 12)], "reached"), "two campaigns on identical skills are added up")
same = dict(tried("second", 5), runs=tried("first", 5)["runs"]); it(rate(tried("first", 6), same)[0] == [("b1", 6, 6)], "a run found in two campaigns counts once", rate(tried("first", 6), same))
two = measured(tried("first", 6), tried("elsewhere", 5, 1), elsewhere=dict(META2, build="b2"))
it(two.trials("start") == ([("b2", 5, 6), ("b1", 6, 6)], ["skills"]) and two.reliability("start") == "limited", "different skills are never added up, and the newest comes first", two.trials("start"))
it(measured(tried("first", 6), tried("second", 6), second=dict(META, build="b1", model="m2")).trials("start")[1] == ["model"], "nor are different models")
it(rate(tried("first", 10), tried("elsewhere", 5, 5))[1] == "below", "one large group below the target isn't hidden by another that reaches it")
it(rate(tried("elsewhere", 10, state="old")) == ([], None), "an outdated result says nothing about the rate now")
it(any("not each has a note" in p for p in C.problems(measured(dict(tried("first", 2, 1), audit=[])).ev)), "every failure of a request needs its own explanation")
behind = C.Coverage(evidence(result(held=(2, 1, 0), audit=[note(0)])), ROOT).handed(["closure-declined"])
it([len(x) for x in behind] == [2, 3], "a run behind a handoff that failed any contract is not counted as clean", behind)
import coverage_view as V
def printed(cv, *asked):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): V.reliable(cv, "start", list(asked)); V.attention(cv, "start", [], list(asked))
    return " ".join(out.getvalue().split())
good_one, weak_one = printed(measured(tried("first", 10, 1)), "start"), printed(two, "start")
it("90.9%, target reached" in good_one and "Unresolved" not in good_one and "Also failed in some runs, but reached the target: start" in good_one, "a request at the target is not listed as unresolved, and its failure is still named", good_one)
it("83.3%, limited evidence" in weak_one and "100%, limited evidence" in weak_one and "not added up: the skills changed between these groups" in weak_one and "Limited evidence, with recorded misses (1)" in weak_one and "Unresolved" not in weak_one, "too few runs are not called a failed result, and groups that can't be added up are shown apart, with the reason", weak_one)

it("Unresolved: requests below the target (1)" in printed(measured(tried("first", 8, 2)), "start"), "a request below the target is unresolved")

describe("Recording adds, and never replaces")
shutil.copytree(ROOT, os.path.join(H, "skills", "snap")); HASH = runner.skills_hash(os.path.join(H, "skills", "snap"))
SEEN = {}  # what a run was shown, when that is not simply the first file
SCORES = {"a-1": ("pass", False), "a-2": ("FAIL", False), "a-3": ("pass", True), "b-1": ("pass", False), "b-2": ("pass", False)}


def played(exp, *names):
    for n in names:
        d = os.path.join(H, "runs", exp, "snap", n); os.makedirs(d)
        json.dump({"model": "m", "cli": "1.2 (Claude Code)", "skills_hash": HASH, "spec": {"scenario": "x", "prompt": "p"}, "turns": [{"k": 1}]}, open(os.path.join(d, "meta.json"), "w"))


class Run:  # the parts of results.py that record() uses
    label_of = staticmethod(lambda rd: "closure-declined"); loaded_files = staticmethod(lambda rd, root: {f: {"state": s, "by": ["the main session"]} for f, s in SEEN.get(os.path.basename(rd), {F[0]: "complete"}).items()}); commit_of = staticmethod(lambda root: "")

    @staticmethod
    def contracts_of(rd, fresh=False):
        v, unfinished = SCORES[os.path.basename(rd)]; return {"unfinished": unfinished}, [] if unfinished else [("closure-decided", "x", v), ("content-verified", "y", "n/a")]


def rec(name, audit, exp="one", path=os.path.join(T, "ev.json")):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): rc = C.record(Run, [exp], "snap", name, audit, path=path)
    return rc, out.getvalue(), C.load(path)


played("one", "a-1", "a-2", "a-3")
rc, out, ev = rec("One", {})
it(rc and not ev["scenarios"] and "a-2: closure-decided" in out and "a-3: unfinished" in out, "a flag or an unfinished run without a verdict stops the recording", out)
audit = {"one/a-3": {"run": ["inconclusive", "the network failed"]}, "one/a-2": {"closure-decided": ["broken", "it closed the issue"]}}
rc, out, _ = rec("One", {**audit, "one/a-9": {"run": ["discard", "x"]}}); it(rc and "a-9" in out, "a verdict about a run that doesn't exist is refused", out)
rc, out, ev = rec("One", audit); e = ev["scenarios"][0]
it(not rc and e["contracts"] == {"closure-decided": [1, 1, 0], "content-verified": [0, 0, 2]} and e["runs"] == ["one/a-1", "one/a-2"], "a confirmed problem is counted, and an inconclusive run is not", e)
it({(a["run"], a["verdict"], a["note"]) for a in e["audit"]} == {("one/a-2", "broken", "it closed the issue"), ("one/a-3", "inconclusive", "the network failed")}, "both explanations are kept", e["audit"])
it(ev["campaigns"]["One"] == {"date": ev["campaigns"]["One"]["date"], "build": "snap", "model": "m", "runtime": "1.2"}, "the model and the Claude Code version are kept", ev["campaigns"])
it(e["guidance"] == {F[0]: mark[F[0]]}, "the files the runs read are kept as fingerprints", e)
first = json.dumps(e); played("one", "b-1")
rc, out, ev = rec("One", audit); it(rc and len(ev["scenarios"]) == 1, "a campaign name is used once", out)
rc, out, ev = rec("Two", audit)
it(not rc and [len(x["runs"]) for x in ev["scenarios"]] == [2, 1] and "already recorded" in out, "a second recording adds only the runs that are new", (out, ev["scenarios"]))
played("two", "b-2"); rc, out, ev = rec("Three", {}, "two")
it(not rc and json.dumps(ev["scenarios"][0]) == first and len(ev["scenarios"]) == 3, "a clean campaign on the same skills leaves the earlier failure as it was", ev["scenarios"])
SCORES.update({"c-1": ("pass", False), "c-2": ("pass", False), "c-3": ("pass", False)}); played("three", *[n for n in SCORES if n[0] == "c"])
rc, out, _ = rec("Four", {"three/c-1": {"no-such": ["broken", "x"]}}, "three"); it(rc and "doesn't test" in out, "a verdict about a contract the scenario doesn't test is refused", out)
rc, out, ev = rec("Four", {"three/c-1": {"closure-decided": ["broken", "the scorer missed it"]}, "three/c-2": {"closure-decided": ["passed", "flagged until the scorer was corrected"]}, "three/c-3": {"run": ["note", "asked twice"]}}, "three")
e = next(x for x in ev["scenarios"] if x["campaign"] == "Four")
it(not rc and e["contracts"]["closure-decided"] == [2, 1, 0], "a problem the auditor found counts, even when the scorer saw nothing", e)
it([a["verdict"] for a in e["audit"]] == ["broken", "passed", "note"], "a false alarm and an observation stay on record", e["audit"])
played("four", "d-1")  # d-1 has no score: scoring it raises, as for a run the scorers refuse
try: rec("Five", {}, "four"); refused = False
except KeyError: refused = True
rc, out, ev = rec("Five", {"four/d-1": {"run": ["discard", "it shared a temporary file"]}}, "four"); e = next(x for x in ev["scenarios"] if x["campaign"] == "Five")
it(refused and not rc and not e["runs"] and e["audit"][0]["verdict"] == "discard", "a run the scorers refuse stops the recording, until the audit sets it aside", (out, e))
SCORES["e-1"] = ("FAIL", False); played("five", "e-1"); late = {"closure-decided": ["unreached", "the work was never delivered"]}
rc, out, _ = rec("Six", {"five/e-1": late}, "five"); it(rc and "explains it" in out, "a promise can't be called unreached when no broken one explains it", out)
rc, out, ev = rec("Six", {"five/e-1": {**late, "content-verified": ["broken", "it stopped half way"]}}, "five"); e = next(x for x in ev["scenarios"] if x["campaign"] == "Six")
it(not rc and e["contracts"] == {"closure-decided": [0, 0, 1], "content-verified": [0, 1, 0]} and len(e["audit"]) == 2, "a promise the run never got to is counted as not tested, with its reason", (out, e))
describe("What a result depends on, when the transcript can't settle it")
SEEN.update({"g-1": {F[0]: "ambiguous", F[1]: "partial"}, "g-2": {F[1]: "ambiguous"}, "h-1": {F[0]: "ambiguous"}, "h-2": {F[0]: "partial"}}); SCORES.update({n: ("pass", False) for n in SEEN})
played("eight", "g-1", "g-2"); rc, out, ev = rec("Uncertain", {}, "eight", os.path.join(T, "doubt.json")); e = ev["scenarios"][0]
it(not rc and set(e["guidance"]) == set(F[:2]) and e["uncertain"] == [F[0]], "an uncertain file is kept and marked, and one run that was surely shown a file settles it", e)
it(F[0] in out and "uncertain" in out, "the recording says so", out)
kept = open(os.path.join(ROOT, F[0])).read(); open(os.path.join(ROOT, F[0]), "a").write("changed\n"); now = C.Coverage(ev, ROOT).applies(e); open(os.path.join(ROOT, F[0]), "w").write(kept)
it(now["state"] == "older" and now["changed"] == [F[0]], "a later change to an uncertain file still makes the result outdated", now)
kept = open(os.path.join(ROOT, F[1])).read(); open(os.path.join(ROOT, F[1]), "a").write("changed\n"); now = C.Coverage(ev, ROOT).applies(e); open(os.path.join(ROOT, F[1]), "w").write(kept)
it(now["state"] == "older" and now["changed"] == [F[1]], "and so does a change to a file that was only partly shown", now)
played("nine", "h-1", "h-2"); rc, out, ev2 = rec("Settled", {}, "nine", os.path.join(T, "settled.json")); it(not rc and "uncertain" not in ev2["scenarios"][0] and "uncertain" not in out, "nothing is marked when nothing is uncertain", (out, ev2["scenarios"]))
it(not C.problems(ev) and any("doesn't list" in p for p in C.problems(dict(ev, scenarios=[dict(e, uncertain=["x/y.md"])]))), "only a listed file can be uncertain", C.problems(ev))
describe("A result that no longer fits what the suite asks")
import activation as A
probes = lambda exp, **runs: [(os.makedirs(d := os.path.join(H, "runs", exp, "snap", n.replace("_", "-"))), json.dump({"model": "m", "cli": "1.2", "skills_hash": HASH, "spec": s, "turns": [{}] * len(s.get("before", [])) + [{"verdict": v}]}, open(os.path.join(d, "meta.json"), "w"))) for n, (s, v) in runs.items()]
now, no_skill = A.ALL["push-pr-close"], {"composition": "not-composed", "missing": ["ship-it"]}; hit = {"composition": "composed", "missing": []}
probes("six", push_pr_close_1=(dict(now, setup="no-planted-trailer"), no_skill), push_pr_close_2=(dict(now, setup=None), hit), push_pr_close_3=(now, hit), gone_1=(dict(now, prompt="never asked"), hit))
os.makedirs(os.path.join(H, "runs", "six", "snap", "push-pr-close-4"))
before = json.dumps([C.load(os.path.join(T, "ev.json"))[k] for k in ("scenarios", "requests")]); rc, out, ev = rec("Seven", {}, "six"); left = {x["run"]: x for x in ev["excluded"]}
it(not rc and [e["runs"] for e in ev["requests"]] == [["six/push-pr-close-3"]], "only the result of the request as it is now is counted", (out, ev["requests"]))
it(set(left) == {"six/push-pr-close-1", "six/push-pr-close-2", "six/push-pr-close-4", "six/gone-1"} and all(t in out for t in left), "every other one is named in the output and kept on file", (out, left))
it('preparation was "no-planted-trailer" and is now "last-issue"' in left["six/push-pr-close-1"]["reason"] and "no longer has this request" in left["six/gone-1"]["reason"] and "without a result" in left["six/push-pr-close-4"]["reason"], "with what changed", left)
it(left["six/push-pr-close-1"]["result"].startswith("not as expected") and left["six/push-pr-close-2"]["result"].startswith("as expected"), "and with what it showed, good or bad", left)
it(json.dumps([[e for e in ev[k] if e["campaign"] != "Seven"] for k in ("scenarios", "requests")]) == before, "earlier results are untouched")
rc, out, ev = rec("Eight", {}, "six"); it(rc and len(ev["excluded"]) == 4, "they are kept once", out)
probes("seven", push_pr_close_1=(dict(now, setup="no-planted-trailer"), no_skill)); rc, out, ev = rec("Nine", {"seven/push-pr-close-1": {"run": ["note", "It stopped on a question."]}}, "seven")
it(not rc and len(ev["excluded"]) == 5 and "not counted" in out, "an experiment with no other result still records them", out)
seen = lambda *a: (lambda o: [contextlib.redirect_stdout(o).__enter__(), V.overview(C.Coverage(ev, ROOT), *a), setattr(sys, "stdout", sys.__stdout__), o.getvalue()][-1])(io.StringIO())
it("5 results kept on file but not counted" in " ".join(seen(False).split()) and "seven/push-pr-close-1" in seen(True), "the coverage report says so, and names them in full")
it([x.get("note") for x in ev["excluded"] if x["run"].startswith("seven/")] == ["It stopped on a question."] and "It stopped on a question." in " ".join(seen(True).split()), "what the auditor wrote about one is kept and shown")
it(any("without a reason" in p for p in C.problems(dict(ev, excluded=[dict(ev["excluded"][0], reason="")]))), "a reason is required")
it(not C.problems(ev), "what was recorded passes its own checks", C.problems(ev))
describe("A person's verdict on a request decides, whatever the script judged")
JUDGED = {"as expected": hit, "not as expected": no_skill, "no answer": {"composition": "inconclusive", "missing": []}}
STOPS = None  # nothing is recorded; else (as expected, unexpected, what is kept in the audit)
def said(word): return {"run": [word, "why it is so"]}
SAID = {"broken": (said("broken"), (0, 1, "broken"), (0, 1, "broken")), "passed": (said("passed"), (1, 0, "passed"), (1, 0, "passed")), "note": (said("note"), (1, 0, "note"), STOPS),
        "discard": (said("discard"), (0, 0, "discard"), (0, 0, "discard")), "inconclusive": (said("inconclusive"), (0, 0, "inconclusive"), (0, 0, "inconclusive")), "no verdict": ({}, (1, 0, None), STOPS),
        "unreached": (said("unreached"), STOPS, STOPS), "a misspelled verdict": (said("brokn"), STOPS, STOPS), "an empty verdict": (said(""), STOPS, STOPS), "a verdict under a contract": ({"closure-decided": ["broken", "why it is so"]}, STOPS, STOPS)}
for i, (script, judged) in enumerate(JUDGED.items()):
    for j, (what, (say, right, wrong_)) in enumerate(SAID.items()):
        exp, want = f"v{i}{j}", right if script == "as expected" else wrong_; probes(exp, push_pr_close_1=(now, judged), push_pr_close_2=(now, hit))  # the second run went well and needs no verdict
        path = os.path.join(T, exp + ".json"); rc, out, ev = rec("V", {f"{exp}/push-pr-close-1": say} if say else {}, exp, path); e = (ev["requests"] or [None])[0]
        if want is STOPS: it(rc == 1 and not os.path.exists(path) and f"{exp}/push-pr-close-1" in out and f"{exp}/push-pr-close-2" not in out, f"{script}, {what}: nothing is recorded, and the run is named", (rc, out))
        else:
            kept = [dict(run=f"{exp}/push-pr-close-1", verdict=want[2], note="why it is so")] if want[2] else []
            it(not rc and (e["as_expected"], e["unexpected"], e["audit"]) == (want[0] + 1, want[1], kept) and len(e["runs"]) == want[0] + want[1] + 1 and not C.problems(ev), f"{script}, {what}: {want[0]} success, {want[1]} failure" + (", with the explanation" if kept else ""), (out, e, C.problems(ev)))
for script, v in (("held", "pass"), ("broken", "FAIL")):
    for word, want in (("broken", [0, 1, 0]), ("passed", [1, 0, 0])):
        n = f"k-{script}-{word}"; SCORES[n] = (v, False); played(n, n); rc, out, ev = rec("K", {f"{n}/{n}": {"closure-decided": [word, "why it is so"]}}, n, os.path.join(T, n + ".json")); e = ev["scenarios"][0]
        it(not rc and e["contracts"]["closure-decided"] == want and e["audit"] == [dict(run=f"{n}/{n}", contract="closure-decided", verdict=word, note="why it is so")], f"as for a contract that the scorer calls {script}, {word}", (out, e))
probes("w", push_pr_close_1=(dict(now, setup="no-planted-trailer"), hit)); rc, out, ev = rec("W", {"w/push-pr-close-1": said("broken")}, "w", os.path.join(T, "w.json"))
it(not rc and ev["excluded"][0]["result"].startswith("not as expected") and ev["excluded"][0]["note"] == "why it is so", "it also decides what is kept of a run that isn't counted", (out, ev["excluded"]))
shutil.rmtree(T, ignore_errors=True)
if "/ae-selftest-" in H:
    shutil.rmtree(H, ignore_errors=True)

describe("A fingerprint recovered afterwards is never shown as one the run recorded")
import identity, coverage_view  # noqa: E402
real, known = identity.projects, C.recovered
mark.update({f: C.fingerprint(ROOT, f) for f in F}); SNAP["then"] = C.whole(ROOT)  # earlier cases changed the skills: these results are of the skills as they are
def seen_as(result_, found, today="p1"):
    """(what came of comparing the project, the result's state), when the project prepared now is `today` and `found` was recovered."""
    identity.projects = lambda specs: {identity.place(x): {"project": today} for x in specs}; C.recovered = lambda path=None: {("scenarios", "closure-declined", "first"): found} if found else {}
    try: e = C.Coverage(evidence(result_), ROOT).runs["closure-declined"][0]; return e["project"], e["state"], coverage_view.beside(e)
    finally: identity.projects, C.recovered = real, known
none, own = result(), dict(result(), tested={"project": "p1"})
it(seen_as(none, None)[:2] == ("unrecorded", "exact") and seen_as(none, "p1")[:2] == ("recovered", "exact"), "a result without one says so, and with a recovered one it says recovered", (seen_as(none, None), seen_as(none, "p1")))
it("not recorded by the run" in seen_as(none, "p1")[2], "the report says it in words too", seen_as(none, "p1"))
def summary(result_, found):
    identity.projects = lambda specs: {identity.place(x): {"project": "p1"} for x in specs}; C.recovered = lambda path=None: {("scenarios", "closure-declined", "first"): found} if found else {}; o = io.StringIO()
    try:
        cv = C.Coverage(evidence(result_), ROOT)
        with contextlib.redirect_stdout(o): coverage_view.verified(cv, cv.runs["closure-declined"])
        return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", o.getvalue()).split())
    finally: identity.projects, C.recovered = real, known
it("was not verified" in summary(none, "p1") and "only by a recovered fingerprint" in summary(none, "p1") and "not verified" not in summary(own, None), "the counts don't include it among the verified, and give it a line of its own", (summary(none, "p1"), summary(own, None)))
it(seen_as(none, "p0")[:2] == ("changed", "older"), "a recovered one that differs from today's project makes the result older", seen_as(none, "p0"))
it(seen_as(own, "p0")[:2] == ("matches", "exact") and seen_as(dict(own, tested={"project": "p0"}), "p1")[:2] == ("changed", "older"), "where the run recorded its own, a recovered one changes nothing, for better or for worse")
rows = lambda **k: [dict({"kind": "scenarios", "about": "closure-declined", "campaign": "first", "project": "p1", "how": "strict"}, **k)]
it(C.recovery_problems(rows(), evidence(none)) == [] and all(C.recovery_problems(rows(**k), evidence(e)) for k, e in (({"how": "log"}, none), ({"campaign": "second"}, none), ({}, own))), "the file can't hold one of a weaker kind, of no result, or beside a recorded one")
finish()

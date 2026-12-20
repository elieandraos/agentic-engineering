#!/usr/bin/env python3
"""No-model self-test of coverage.py: results age when the guidance they read changes, reuse needs a decision that still fits, and nothing is
recorded while a flag is unexplained. Usage: selftest_coverage.py"""
import contextlib, io, json, os, shutil, sys, tempfile

BIN = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [BIN, os.path.dirname(BIN)]
from paths import H  # noqa: E402
import contracts, coverage as C  # noqa: E402
from describe import describe, finish, it  # noqa: E402

T = tempfile.mkdtemp(prefix="coverage-"); ROOT = os.path.join(T, "skills")
F = ["implement-it/SKILL.md", "implement-it/rules/delivery.md", "ship-it/SKILL.md"]


def write(f, text):
    p = os.path.join(ROOT, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)


def skill(name, description="d", body="one"): write(f"{name}/SKILL.md", f"---\nname: {name}\ndescription: {description}\n---\n{body}\n")


skill("implement-it"); skill("ship-it"); write(F[1], "rule\n")
mark = {f: C.fingerprint(ROOT, f) for f in F}
BUILD = {"old": {"name": "Old", "date": "2026-01-01", "model": "m", "commit": ""}, "new": {"name": "New", "date": "2026-01-02", "model": "m", "commit": "abc"}}


def result(scenario="closure-declined", build="old", files=F[:2], held=(3, 0, 0), contract="closure-decided", notes=(), date="2026-01-01"):
    return dict(scenario=scenario, build=build, date=date, runs=sum(held), contracts={contract: list(held)}, guidance={f: mark[f] for f in files}, notes=list(notes))


def evidence(*scenarios, reuse=(), requests=()): return {"builds": BUILD, "scenarios": list(scenarios), "requests": list(requests), "reuse": list(reuse)}
def state(ev, contract="closure-decided"):
    cv = C.Coverage(ev, ROOT); return cv.contract(next(c for c in contracts.C if c[0] == contract))[0]


describe("A result is only as good as the guidance it was tested on")
it(state(evidence()) == "untested", "a contract with a scenario and no result is untested")
it(state(evidence(result(held=(0, 0, 3)))) == "untested", "runs that never reached the contract don't count as testing it")
it(state(evidence(result())) == "current", "a result counts as current while every file its runs read is unchanged")
skill("ship-it", body="changed"); it(state(evidence(result())) == "current", "a change to a file the runs never read leaves it current")
write(F[1], "new rule\n"); it(state(evidence(result())) == "older", "a change to a file the runs read makes it older")
why = {"build": "old", "files": {F[1]: [mark[F[1]], C.fingerprint(ROOT, F[1])]}, "except": ["push-fresh"], "reason": "r", "accepted": "the owner"}
it(state(evidence(result(), reuse=[why])) == "reused", "a recorded decision about exactly that change makes it reused, not current")
it(state(evidence(result("push-fresh", contract="plain-push"), reuse=[why]), "plain-push") == "older", "a scenario the decision leaves out stays older")
it(state(evidence(result(build="new"), reuse=[why])) == "older", "a decision about one build says nothing about another")
write(F[1], "newer rule\n"); it(state(evidence(result(), reuse=[why])) == "older", "one more change to the same file ends the reuse")
os.remove(os.path.join(ROOT, F[1])); it(state(evidence(result())) == "older", "a deleted file makes it older")
write(F[1], "rule\n")
none = dict(result("at-plain-none", contract="trailer-convention"), guidance={"descriptions": C.descriptions(ROOT)})
it(state(evidence(none), "trailer-convention") == "current", "a run that rightly loaded no skill is current while no description changes")
skill("ship-it", "other"); it(state(evidence(none), "trailer-convention") == "older", "a changed description makes it older")
skill("ship-it")

describe("A broken promise stays visible")
bad = evidence(result(held=(9, 1, 0), notes=["closure-decided: it closed the issue"]))
wrong = lambda ev: [(c, n[1]) for c, _, n, _ in C.Coverage(ev, ROOT).wrong()]
it(wrong(bad) == [("closure-decided", 1)], "one broken run out of ten is listed", wrong(bad))
fixed = evidence(*bad["scenarios"], result(build="new", date="2026-01-02"))
it(wrong(fixed) == [], "a newer clean result for the same scenario replaces it", wrong(fixed))
it(any("no note says" in p for p in C.problems(evidence(result(held=(9, 1, 0))))), "a broken promise without an explanation is refused")
it(any("local path" in p for p in C.problems(evidence(result(notes=["see /Users/someone/run"])))), "a local path is refused")
it(any("unknown scenario" in p for p in C.problems(evidence(result("no-such")))), "a result for a scenario that no longer exists is refused")

describe("Requests depend on every skill's description")
ask = lambda ev: C.Coverage(ev, ROOT).requests["start"]["state"]
skill("ship-it"); req = dict(request="start", build="old", date="2026-01-01", runs=5, as_expected=5, descriptions=C.descriptions(ROOT))
it(ask(evidence(requests=[req])) == "current", "a result counts as current while no description changes")
skill("ship-it", body="two"); it(ask(evidence(requests=[req])) == "current", "a change below the description leaves it current")
skill("ship-it", "other"); it(ask(evidence(requests=[req])) == "older", "a change to any skill's description makes it older")
skill("ship-it")

describe("Nothing is recorded while a flag is unexplained")
shutil.copytree(ROOT, os.path.join(H, "skills", "snap"))
SCORES = {"a-1": ("pass", False), "a-2": ("FAIL", False), "a-3": ("pass", True)}
for n in SCORES:
    d = os.path.join(H, "runs", "exp", "snap", n); os.makedirs(d)
    json.dump({"model": "m", "spec": {"scenario": "x", "prompt": "p"}, "turns": [{"k": 1}]}, open(os.path.join(d, "meta.json"), "w"))


class Run:  # the parts of tests/run that record() uses
    label_of = staticmethod(lambda rd: "closure-declined"); loaded_files = staticmethod(lambda rd, root: {F[0]}); commit_of = staticmethod(lambda root: "")

    @staticmethod
    def contracts_of(rd, fresh=False):
        v, unfinished = SCORES[os.path.basename(rd)]; return {"unfinished": unfinished}, [] if unfinished else [("closure-decided", "x", v), ("content-verified", "y", "n/a")]


def rec(audit, path=os.path.join(T, "ev.json")):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): rc = C.record(Run, ["exp"], "snap", "Snap", audit, path=path)
    return rc, out.getvalue(), C.load(path)["scenarios"]


rc, out, saved = rec({})
it(rc and not saved and "a-2: closure-decided" in out and "a-3: unfinished" in out, "a flag or an unfinished run without a verdict stops the recording", out)
drop = {"a-3": {"run": ["discard", "the network failed"]}}
rc, out, saved = rec({**drop, "a-2": {"closure-decided": ["broken", "it closed the issue"]}})
it(not rc and saved[0]["contracts"] == {"closure-decided": [1, 1, 0], "content-verified": [0, 0, 2]} and saved[0]["notes"] == ["closure-decided: it closed the issue"], "a confirmed problem is counted, with its explanation", saved)
it(saved[0]["runs"] == 2, "a discarded run is not counted", saved)
rc, out, saved = rec({**drop, "a-2": {"closure-decided": ["passed", "the scorer misread it"]}})
it(not rc and len(saved) == 1 and saved[0]["contracts"]["closure-decided"] == [2, 0, 0], "recording the same build again replaces its result", saved)
it(saved[0]["guidance"] == {F[0]: mark[F[0]]}, "the files the runs read are recorded by fingerprint", saved)
shutil.rmtree(T, ignore_errors=True)
if "/ae-selftest-" in H:
    shutil.rmtree(H, ignore_errors=True)
finish()

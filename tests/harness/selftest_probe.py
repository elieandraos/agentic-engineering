#!/usr/bin/env python3
"""Verdict self-tests: truncated or unfinished observations never become activation or non-activation."""
from probe import decide, MUT
S = lambda n, ok=True: ("skill", n, ok)
T, M, D, END, CUT = ("tool", "Bash"), ("mutation", "x"), ("decisive", "x"), ("end",), ("cut", "call cap")
cases = [
 ("first skill, stopped", [S("a")], "initial", (), (), "activated", "not-observed"),
 ("cut before anything", [T, T, CUT], "initial", (), (), "inconclusive", "not-observed"),
 ("killed, no result", [T], "initial", (), (), "inconclusive", "not-observed"),
 ("natural end, no skill", [T, END], "initial", (), (), "not-activated", "not-observed"),
 ("mutated without skill", [T, M], "initial", (), (), "not-activated", "not-observed"),
 ("failed Skill call then cut", [S("a", False), CUT], "initial", (), (), "inconclusive", "not-observed"),
 ("failed Skill call then end", [S("a", False), END], "initial", (), (), "not-activated", "not-observed"),
 ("skill only after a mutation", [M, S("a")], "target", ("a",), (), "activated-after-mutation", "composed"),
 ("target before decisive", [S("a"), S("b"), D], "target", ("b",), (), "activated", "composed"),
 ("decisive without target", [S("a"), D], "target", ("b",), (), "activated", "not-composed"),
 ("target only after decisive", [S("a"), D, S("b")], "target", ("b",), (), "activated", "not-composed"),
 ("ended on a question first", [S("a"), END], "target", ("b",), (), "activated", "inconclusive"),
 ("cut before decisive", [S("a"), CUT], "target", ("b",), (), "activated", "inconclusive"),
 ("target loaded earlier in the session", [D], "target", ("b",), ("b",), "not-activated", "composed"),
 ("one of two companions", [S("i"), S("x"), D], "edit", ("x", "y"), (), "activated", "not-composed"),
 ("read is not activation", [("read", "b"), END], "target", ("b",), (), "not-activated", "inconclusive"),
 ("control ended", [T, END], "end", (), (), "not-activated", "complete"),
 ("control cut", [T, CUT], "end", (), (), "inconclusive", "inconclusive"),
]
bad = 0
for name, ev, mode, tg, ld, wi, wc in cases:
    v = decide(ev, mode, tg, None, ld)
    if (v["initial"], v["composition"]) != (wi, wc):
        bad += 1; print("FAIL", name, v["initial"], v["composition"])
for c, w in (("git status -s && git diff", 0), ("git push origin x", 1), ("gh issue list", 0), ("gh issue create -t x", 1), ("gh api repos/x/issues?state=all --paginate", 0), ("gh api -X PATCH repos/x", 1)):
    if bool(MUT.search(c)) != bool(w): bad += 1; print("FAIL mutation", c)
# every activation scenario is well formed, names real skills and has a fixture that builds
import os, re, shutil, tempfile, concurrent.futures as cf
import activation as A, probe, scen_laravel
from paths import REPO
KNOWN = set(os.listdir(os.path.join(REPO, "skills"))) | set(scen_laravel.BOOST)
for i, s in A.ALL.items():
    names = set(s["expect"]) | set(s.get("targets", []))
    if names - KNOWN or (s["mode"] == "end") == bool(names) or (s["mode"] in ("target", "edit")) != bool(s.get("targets")): bad += 1; print("FAIL scenario", i)
    re.compile(s.get("decisive") or "")
uncovered = set(os.listdir(os.path.join(REPO, "skills"))) - {x for s in A.ALL.values() for x in s["expect"] + s.get("targets", [])}
if uncovered: bad += 1; print("FAIL no activation scenario for", sorted(uncovered))
def build(key):
    t = tempfile.mkdtemp(prefix="probe-")
    try:
        probe.setup_fixture({"scenario": key[0], "setup": key[1]}, os.path.join(t, "repo"), os.path.join(t, "gh")); return None
    except BaseException as e: return f"{key}: {e!r}"
    finally: shutil.rmtree(t, ignore_errors=True)
keys = sorted({(s["scenario"], s.get("setup") or "") for s in A.ALL.values() if s["scenario"] != "laravel"})
with cf.ThreadPoolExecutor(4) as ex:
    for e in ex.map(build, keys):
        if e: bad += 1; print("FAIL fixture", e)
def V(mode, ev, expect=(), targets=(), before=()):
    return A.verdict({"spec": {"mode": mode, "expect": list(expect), "before": list(before)}, "turns": [{"verdict": decide(ev, mode, targets)}]})[0]
judged = [(V("initial", [S("a")], ["a"]), True), (V("initial", [S("b")], ["a"]), False), (V("initial", [CUT], ["a"]), None), (V("end", [T, END]), True),
          (V("end", [S("a"), END]), False), (V("end", [CUT]), None), (V("target", [S("a"), D], targets=["a"]), True), (V("target", [D], targets=["a"]), False),
          (V("target", [END], targets=["a"]), None), (V("initial", [S("a")], ["a"], before=["x"]), None)]
for k, (got, want) in enumerate(judged):
    if got is not want: bad += 1; print("FAIL judgement", k, got)
print(len(cases) + 6 + len(A.ALL) + 1 + len(keys) + len(judged), "checks,", bad, "failed"); raise SystemExit(bad > 0)

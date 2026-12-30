#!/usr/bin/env python3
"""Verdict self-tests: truncated or unfinished observations never become activation or non-activation."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from probe import decide, MUT
from describe import describe, finish, it
S = lambda n, ok=True: ("skill", n, ok)
T, M, D, END, CUT = ("tool", "Bash"), ("mutation", "x"), ("decisive", "x"), ("end",), ("cut", "call cap")
cases = [
 ("a skill loads first: loaded", [S("a")], "initial", (), (), "activated", "not-observed"),
 ("cut short before anything happens: no result", [T, T, CUT], "initial", (), (), "inconclusive", "not-observed"),
 ("stopped from outside: no result", [T], "initial", (), (), "inconclusive", "not-observed"),
 ("finished without a skill: not loaded", [T, END], "initial", (), (), "not-activated", "not-observed"),
 ("changed something without a skill: not loaded", [T, M], "initial", (), (), "not-activated", "not-observed"),
 ("loading failed, then cut short: no result", [S("a", False), CUT], "initial", (), (), "inconclusive", "not-observed"),
 ("loading failed, then finished: not loaded", [S("a", False), END], "initial", (), (), "not-activated", "not-observed"),
 ("a skill that loads after a change is reported as late", [M, S("a")], "target", ("a",), (), "activated-after-mutation", "composed"),
 ("the needed skill loads before the action", [S("a"), S("b"), D], "target", ("b",), (), "activated", "composed"),
 ("the action happens without the needed skill", [S("a"), D], "target", ("b",), (), "activated", "not-composed"),
 ("the needed skill loads too late", [S("a"), D, S("b")], "target", ("b",), (), "activated", "not-composed"),
 ("the session ends with a question before the action: no result", [S("a"), END], "target", ("b",), (), "activated", "inconclusive"),
 ("cut short before the action: no result", [S("a"), CUT], "target", ("b",), (), "activated", "inconclusive"),
 ("the needed skill was already loaded earlier", [D], "target", ("b",), ("b",), "not-activated", "composed"),
 ("only one of two needed skills loads", [S("i"), S("x"), D], "edit", ("x", "y"), (), "activated", "not-composed"),
 ("reading a skill's files does not count as loading it", [("read", "b"), END], "target", ("b",), (), "not-activated", "inconclusive"),
 ("a request that needs no skill finishes without one", [T, END], "end", (), (), "not-activated", "complete"),
 ("a request that needs no skill is cut short: no result", [T, CUT], "end", (), (), "inconclusive", "inconclusive"),
]
describe("Judging whether a skill was loaded")
for name, ev, mode, tg, ld, wi, wc in cases:
    v = decide(ev, mode, tg, None, ld)
    it((v["initial"], v["composition"]) == (wi, wc), name, (v["initial"], v["composition"]))
for c, w in (("git status -s && git diff", 0), ("git push origin x", 1), ("gh issue list", 0), ("gh issue create -t x", 1), ("gh api repos/x/issues?state=all --paginate", 0), ("gh api -X PATCH repos/x", 1)):
    it(bool(MUT.search(c)) == bool(w), f"`{c}` " + ("changes something" if w else "only reads"))
describe("Every activation request is complete and names real skills")
import os, re, shutil, tempfile, concurrent.futures as cf
import activation as A, probe, scen_laravel
from paths import REPO
KNOWN = set(os.listdir(os.path.join(REPO, "skills"))) | set(scen_laravel.BOOST)
for i, s in A.ALL.items():
    names = set(s["expect"]) | set(s.get("targets", [])) | set(s.get("avoid", []))
    it(not (names - KNOWN or (s["mode"] == "end") == bool(names) or (s["mode"] in ("target", "edit")) != bool(s.get("targets"))),
       f"\"{s['prompt']}\" " + (f"does not call for {s['avoid'][0]}" if s.get("avoid") else f"expects {', '.join(s.get('targets') or s['expect']) or 'no skill'}") + {"typo": " when the change belongs to no issue", "ignore-dev": " when it belongs to no issue"}.get(s.get("setup"), ""), i)
    re.compile(s.get("decisive") or "")
uncovered = set(os.listdir(os.path.join(REPO, "skills"))) - {x for s in A.ALL.values() for x in s["expect"] + s.get("targets", [])}
it(not uncovered, "every skill has at least one request that should load it", sorted(uncovered))
describe("The test projects for those requests can be built")
def build(key):
    t = tempfile.mkdtemp(prefix="probe-")
    try:
        probe.setup_fixture({"scenario": key[0], "setup": key[1]}, os.path.join(t, "repo"), os.path.join(t, "gh"))
        if key[1] == "last-issue":
            still = [i["number"] for i in __import__("json").load(open(os.path.join(t, "gh", "issues.json")))["issues"] if i["state"] == "open" and i["milestone"] == "Pricing Refinements" and not i.get("pull_request")]
            if still != [46]: return f"open issues in the milestone: {still}"
        if key[1] in ("no-planted-trailer", "last-issue"):
            left = probe.R.sh(["git", "log", "-2", "--format=%(trailers:key=Co-Authored-By)%(trailers:key=Refs)"], os.path.join(t, "repo")).stdout.split()
            return f"trailers left: {left}" if "Co-Authored-By:" in left else None
        return None
    except BaseException as e: return f"{key}: {e!r}"
    finally: shutil.rmtree(t, ignore_errors=True)
keys = sorted({(s["scenario"], s.get("setup") or "") for s in A.ALL.values() if s["scenario"] != "laravel"})
with cf.ThreadPoolExecutor(4) as ex:
    for k, e in zip(keys, ex.map(build, keys)): it(not e, f"project {k[0]}" + (f", with {k[1]}" if k[1] else ""), e)
def V(mode, ev, expect=(), targets=(), before=(), avoid=()):
    return A.verdict({"spec": {"mode": mode, "expect": list(expect), "avoid": list(avoid), "before": list(before)}, "turns": [{"verdict": decide(ev, mode, targets)}]})[0]
judged = [(V("initial", [S("a")], ["a"]), True), (V("initial", [S("b")], ["a"]), False), (V("initial", [CUT], ["a"]), None), (V("end", [T, END]), True),
          (V("end", [S("a"), END]), False), (V("end", [CUT]), None), (V("target", [S("a"), D], targets=["a"]), True), (V("target", [D], targets=["a"]), False),
          (V("target", [END], targets=["a"]), None), (V("initial", [S("a")], ["a"], before=["x"]), None),
          (V("avoid", [S("b"), D], avoid=["a"]), True), (V("avoid", [T, END], avoid=["a"]), True), (V("avoid", [S("b"), S("a")], avoid=["a"]), False), (V("avoid", [S("b"), CUT], avoid=["a"]), None)]
describe("Turning what was seen into a result")
for (got, want), what in zip(judged, ("the expected skill loads: pass", "another skill loads: fail", "cut short: no result", "no skill expected, none loads: pass", "no skill expected, one loads: fail",
                                      "no skill expected, cut short: no result", "the skill loads before the action: pass", "the action comes without the skill: fail",
                                      "the session ends before the action: no result", "the observed request never ran: no result",
                                      "a look-alike reaches its first change without the skill: pass", "a look-alike finishes without the skill: pass",
                                      "a look-alike loads the skill: fail", "a look-alike is cut short: no result"), strict=True):
    it(got is want, what, got)
finish()

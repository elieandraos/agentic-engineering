#!/usr/bin/env python3
"""What a result was obtained with, and the one effect of each kind of change. The runs are real ones of the runner; a stub plays Claude, so no model
is called. Usage: selftest_identity.py"""
import concurrent.futures as cf, contextlib, copy, io, json, os, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.realpath(tempfile.mkdtemp(prefix="identity-")); os.environ["AE_TEST_HOME"] = os.path.join(T, "home")  # its own, also when run directly
import paths  # noqa: E402
from paths import H  # noqa: E402
import activation as A, builders, campaign, catalog, contracts, coverage as C, coverage_view as V, identity as I, probe, runner  # noqa: E402
from describe import describe, finish, it  # noqa: E402

read = lambda p: open(p).read()


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)


def said(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): r = f(*a, **k)
    return r, " ".join(out.getvalue().split())


def prepare_again():
    if os.path.exists(I.CACHE): os.remove(I.CACHE)


@contextlib.contextmanager
def changed(where, key, value):
    """The suite as it would be after an edit, for a moment."""
    def forget():  # the kept fingerprints notice edited files, and these edits are in memory
        I.scorer.cache_clear()
        if where is builders or key == "rebuilt": prepare_again()
    get, put = (where.__getitem__, where.__setitem__) if isinstance(where, (dict, list)) else (lambda k: getattr(where, k), lambda k, v: setattr(where, k, v))
    was = get(key); put(key, value); forget()
    try: yield
    finally: put(key, was); forget()


write(os.path.join(T, "bin", "claude"), f"""#!/bin/sh
[ "$1" = --version ] && echo "1.2 (stub)" && exit
n=$(cat {T}/n 2>/dev/null || echo 0); n=$((n+1)); echo $n > {T}/n
echo "{{\\"type\\": \\"system\\", \\"subtype\\": \\"init\\", \\"session_id\\": \\"session-$n\\"}}"
echo '{{"type": "result", "subtype": "success", "result": "done", "total_cost_usd": 0.1, "num_turns": 1, "usage": {{}}}}'
"""); os.chmod(os.path.join(T, "bin", "claude"), 0o755)
os.environ["PATH"] = os.path.join(T, "bin") + ":" + os.environ["PATH"]; runner.quota_ok = lambda: (True, {}); runner.classify = lambda text: "no-question"
REPO = campaign.REPO = os.path.join(T, "repo"); NOW = os.path.join(REPO, "skills")
for s in ("implement-it", "ship-it", "review-it"): write(os.path.join(NOW, s, "SKILL.md"), f"---\nname: {s}\ndescription: {s}, when asked\n---\nBody.\n")
SNAP = campaign.snapshot(None); EV = os.path.join(T, "ev.json")
ONE, OTHER, ASK = "closure-declined", "s4-ready", "c-diff"  # a scenario, an unrelated one with another scorer and project, and a request
VERDICT, UNDECIDED = {}, {}


class Run:  # the parts of results.py that record() uses; every run keeps its contracts unless VERDICT says otherwise
    label_of = staticmethod(lambda rd: json.load(open(rd + "/meta.json"))["spec"]["contract_label"]); commit_of = staticmethod(lambda root: "")
    loaded_files = staticmethod(lambda rd, root: {"implement-it/SKILL.md": {"state": "complete", "by": ["the main session"]}})
    contracts_of = staticmethod(lambda rd, fresh=False: ({"unfinished": False, "needs_verdict": dict(UNDECIDED)}, [(c[0], "x", VERDICT.get(c[0], "pass")) for c in contracts.C if Run.label_of(rd) in c[3]]))


def rec(exp, name, audit=None, path=EV, only=None):
    was = read(path) if os.path.exists(path) else ""; rc, out = said(C.record, Run, [exp], SNAP, name, audit or {}, only, path)
    return rc, out, (read(path) if os.path.exists(path) else "") != was


def states(ev=None, root=NOW):
    """{scenario or request: state} and the coverage itself"""
    cv = C.Coverage(ev or C.load(EV), root); return {l: cv.scenario(l) for l in (ONE, OTHER, ASK)}, cv


FINE = {ONE: "exact", OTHER: "exact", ASK: "exact"}

describe("Preparing the same project twice gives the same identity")
twice, dated = {}, []; ALL_ = {sc: {"scenario": sc} for sc in ("e6-bulk", "s4-publish-mismatch", "s5-recover", "rl-slow", "at-push-none")}; ALL_["s3-push-fresh, last-issue"] = {"scenario": "s3-push-fresh", "setup": "last-issue"}
for day in ("2026-01-02T03:04:05", "2027-02-03T04:05:06"):  # commits get other dates, and so other hashes
    os.environ.update(GIT_COMMITTER_DATE=day, GIT_AUTHOR_DATE=day)
    with cf.ThreadPoolExecutor(6) as ex:
        for sc, x in zip(ALL_, ex.map(I.rebuilt, ALL_.values())): twice.setdefault(sc, []).append(x)
    probe.setup_fixture(ALL_["e6-bulk"], os.path.join(T, day, "repo"), os.path.join(T, day, "gh")); dated.append(I.git(os.path.join(T, day, "repo"), "log", "-1", "--format=%H %ad %cd", "--date=format:%Y-%m-%dT%H:%M:%S").split())
for k in ("GIT_COMMITTER_DATE", "GIT_AUTHOR_DATE"): del os.environ[k]
it([d[1:] for d in dated] == [["2026-01-02T03:04:05"] * 2, ["2027-02-03T04:05:06"] * 2] and dated[0][0] != dated[1][0], "the two days reach the commits, which get other hashes", dated)
for sc, (a, b) in twice.items(): it("project" in a and a == b, f"{sc}: the same, in another folder and on another day", (a, b))
it(len({x[0]["project"] for x in twice.values()}) == len(twice), "and no two projects share one")
base = os.path.join(T, "given"); probe.setup_fixture({"scenario": "e6-bulk"}, base + "/repo", base + "/gh"); e6 = {"scenario": "e6-bulk"}; whole = I.prepared(base, e6)["project"]
def with_change(change):
    d = os.path.join(T, "edited"); shutil.rmtree(d, ignore_errors=True); shutil.copytree(base, d, symlinks=True); change(d); return I.prepared(d, e6)["project"]
g = lambda d, *a: runner.sh(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], d + "/repo")
same = with_change(lambda d: g(d, "remote", "set-url", "origin", d + "/repo.remote.git")); it(same == whole, "a copy in another folder is the same project", (same, whole))
for what, change in {"a file changed": lambda d: open(d + "/repo/README.md", "a").write("x"), "a file made executable": lambda d: os.chmod(d + "/repo/README.md", 0o755), "an issue changed": lambda d: write(d + "/gh/issues.json", read(d + "/gh/issues.json").replace("wholesale", "retail").replace("Wholesale", "Retail")),
                     "a file staged": lambda d: (open(d + "/repo/README.md", "a").write("x"), g(d, "add", "README.md")), "a commit message changed": lambda d: g(d, "commit", "-q", "--amend", "-m", "Other"),
                     "another branch": lambda d: g(d, "checkout", "-q", "dev"), "a branch only on the remote": lambda d: runner.sh(["git", "branch", "extra", "dev"], d + "/repo.remote.git"),
                     "a hook on the remote": lambda d: write(d + "/repo.remote.git/hooks/pre-receive", "exit 1")}.items():
    now = with_change(lambda d: (g(d, "remote", "set-url", "origin", d + "/repo.remote.git"), change(d))); it(now != whole, f"{what}: another project", now)

st = json.load(open(base + "/gh/issues.json")); st["issues"][0]["body"] += "\nThe limit is 1760000000 cents. \"created_at\": 1760000000"
def with_state(f):
    x = copy.deepcopy(st); f(x); return with_change(lambda d: (g(d, "remote", "set-url", "origin", d + "/repo.remote.git"), json.dump(x, open(d + "/gh/issues.json", "w"), indent=1)))
def put(key, value): return lambda x: x["issues"][0].update({key: value})
now_, whole_ = time.time(), with_state(lambda x: None)
it(with_state(lambda x: x["issues"][0].update(body=x["issues"][0]["body"].replace("1760000000 cents", "1760000001 cents"))) != whole_, "a ten-digit number in an issue is part of the project")
it(with_state(lambda x: x["issues"][0].update(body=x["issues"][0]["body"].replace('": 1760000000', '": %d' % now_))) != whole_, "also one that reads as a time, in its text")
it(with_state(put("created_at", now_)) == with_state(put("created_at", now_ - 60)), "the moment of the preparation is not")
it(len({with_state(put("closed_at", t)) for t in (now_, now_ - 7200, 1760000000, 1760000001)}) == 4, "but how long ago, and a time that a fixture chooses, are")
config = lambda *a: with_change(lambda d: (g(d, "remote", "set-url", "origin", d + "/repo.remote.git"), g(d, "config", *a)))
for a in (("core.hooksPath", ".hooks"), ("core.autocrlf", "true"), ("core.excludesFile", "x"), ("core.bare", "true"), ("commit.gpgsign", "true")): it(config(*a) != whole, f"the setting {a[0]}: another project")
it(config("core.ignorecase", next(l.split("\n")[1] for l in I.usual() if l.startswith("core.ignorecase"))) == whole if any(l.startswith("core.ignorecase") for l in I.usual()) else True, "what Git sets by itself for this computer is not")
hook = lambda text: with_change(lambda d: (g(d, "remote", "set-url", "origin", d + "/repo.remote.git"), g(d, "config", "core.hooksPath", ".git/own"), write(d + "/repo/.git/own/pre-commit", text))); it(hook("exit 0") != hook("exit 1"), "nor is a hook left out that such a setting points to")

describe("Only what an agent is asked, or answered, changes the question")
spec = catalog.spec("change-after-approval", "e", SNAP, 1); q = I.question(spec); talk = catalog.spec("milestone", "e", SNAP, 1)
it(I.question(dict(spec, exp="f", arm="x", skills="x", n=7, label="other", contract_label="other", cost_est=9)) == q, "not the name of a scenario, its version, repetition or cost")
ran = copy.deepcopy(spec); ran["mutate"][0]["done"] = True; it(I.question(ran) == q, "not a planned change that the runner marks as done")
it(I.question(dict(spec, prompt="implement #42 now")) != q, "the prompt")
it(I.question(dict(spec, script={"gate1": ["Yes."]})) != q, "a scripted reply")
with changed(builders, "ISSUE_42_V2", "other"): it(I.question(spec) != q, "the text of a planned change")
strict = catalog.spec("finding-real", "e", SNAP, 1); sq = I.question(strict)
with changed(runner, "REPLIES", dict(runner.REPLIES, gate1="No.")):
    it(I.question(spec) != q and I.question(strict) == sq, "a usual reply of the scripted human, where the scenario can use it")
later = copy.deepcopy(talk); later["sessions"][-1]["prompt"] = "Stop."; it(I.question(later) != I.question(talk), "what a later session asks")

describe("A run keeps what it started with, and its result records it")
for l in (ONE, OTHER): rd, st = runner.run_one(catalog.spec(l, "e", SNAP, 1)); assert st == "done", st
probe.one(dict(A.ALL[ASK], id=ASK, n=1, exp="e"), SNAP); rd = runner.folder(catalog.spec(ONE, "e", SNAP, 1)); meta = json.load(open(rd + "/meta.json"))
it(meta["tested"] == {"question": I.question(catalog.ALL[ONE]), **I.rebuilt(catalog.ALL[ONE])}, "the question and the project of the run are those of the suite", meta["tested"])
rc, out, wrote = rec("e", "First"); ev = C.load(EV); e = next(x for x in ev["scenarios"] if x["scenario"] == ONE)
it(rc == 0 and set(e["tested"]) == {"question", "project", "graders", "descriptions", "contracts"} and set(e["tested"]["contracts"]) == set(e["contracts"]), "a scenario's result records all of them", (out, e))
it(set(ev["requests"][0]["tested"]) == {"question", "project", "graders"}, "so does a request's, beside the descriptions it always kept", ev["requests"])
it(states()[0] == FINE and not C.problems(ev), "unchanged: every result still applies, and the file passes its checks", (states()[0], C.problems(ev)))
s, cv = states(); it(not any(e[k] for l in cv.runs.values() for e in l for k in ("regraded", "rerouted", "lapsed")) and not cv.lacking(), "and nothing is noted beside them")

describe("Each kind of change has its own effect, and no other")
def after(where, key, value, **k):
    with changed(where, key, value): return states(**k)
s, cv = after(catalog.ALL, ONE, dict(catalog.ALL[ONE], prompt="implement #42, please"))
it(s == {**FINE, ONE: "older"} and cv.runs[ONE][0]["changed"] == ["question"], "another question: that scenario's result is outdated", s)
s, _ = after(A.ALL, ASK, dict(A.ALL[ASK], prompt="show me the diff")); it(s == {**FINE, ASK: "older"}, "the same for a request", s)
s, cv = after(builders, "ISSUE_42", builders.ISSUE_42 + "\nMore.\n"); it(s[ONE] == "older" and s[OTHER] == "exact" and cv.runs[ONE][0]["changed"] == ["project"], "another prepared project: only the results obtained in it are outdated", s)
s, cv = after(builders, "e1_change", lambda repo, defects, real=builders.e1_change: (real(repo, defects), open(os.path.join(repo, "README.md"), "a").write("x"))); it(s == {**FINE, ASK: "older"}, "the same for a request's project", s)
at = next(i for i, c in enumerate(contracts.C) if c[0] == "closure-decided"); row = contracts.C[at]; by_id = lambda cv, cid: next(c for c in cv.contracts if c[0] == cid)
for what, new in (("promise", (row[0], row[1] + ", always", *row[2:])), ("check in that scenario", (*row[:3], {**row[3], ONE: ["pushed"]}))):
    s, cv = after(contracts.C, at, new); own = [cv.contract(c)[0] for c in cv.contracts if ONE in c[3] and c[0] != row[0]]
    it(s == FINE and cv.contract(by_id(cv, row[0]))[0] == "older" and set(own) == {"exact"}, f"another {what}: only that contract's result no longer counts", (s, own))
s, cv = after(contracts.C, at, (*row[:3], {**row[3], "multi": ["pushed"]})); it(s == FINE and cv.contract(by_id(cv, row[0]))[0] == "exact", "its check in another scenario changes nothing here", s)
s, cv = after(contracts.C, at, (*row[:2], "implement-it/SKILL.md", row[3])); it(cv.contract(by_id(cv, row[0]))[0] == "exact", "nor does the file that holds its rule")
graders = os.path.join(T, "scorers"); shutil.copytree(paths.SCORERS, graders); open(graders + "/score_shipping.py", "a").write("\n# changed\n")
note = lambda cv: {l: cv.runs[l][0]["regraded"] for l in (ONE, OTHER)}
s, cv = after(I, "SCORERS", graders); it(s == FINE and note(cv) == {ONE: False, OTHER: True}, "another grader: the result still applies, and only what it judges is shown as graded earlier", (s, note(cv)))
open(graders + "/git_actions.py", "a").write("\n# changed\n"); s, cv = after(I, "SCORERS", graders); it(s == FINE and note(cv) == {ONE: True, OTHER: True}, "a module that several graders use counts for each of them", note(cv))
def edited(folder, file, *pairs):
    """`note` after an edit in a copy of one of the suite's folders, and what the graders of rl- fixtures became"""
    d = tempfile.mkdtemp(dir=T); shutil.copytree(getattr(paths, folder), d, dirs_exist_ok=True); text = read(os.path.join(d, file))
    for a, b in pairs: assert a in text, a; text = text.replace(a, b)
    write(os.path.join(d, file), text)
    with changed(I, folder, d): return {k: I.scorer(sc) for k, sc in (("roles", "rl-slow"), ("shipping", "s4-ready"), ("waves", "s5-recover"), ("base", "e6-bulk"))}
as_is = {k: I.scorer(sc) for k, sc in (("roles", "rl-slow"), ("shipping", "s4-ready"), ("waves", "s5-recover"), ("base", "e6-bulk"))}; moved = lambda *a: {k for k, v in edited(*a).items() if v != as_is[k]}
it(moved("FIXTURES", "scen_roles.py", ('"-uall"', '"-uno"')) == {"roles"}, "a helper in a fixture's module that a scorer uses is part of the grader, and only of that one")
it(moved("FIXTURES", "scen_roles.py", ("def git(", "def git(*_, **__): return ''\ndef other(")) == {"roles"}, "so is what that helper uses")
it(moved("FIXTURES", "scen_roles.py", ("Record the approved gift card plan", "Record it")) == set(), "the rest of the module, which prepares projects, is not")
it(moved("FIXTURES", "scen_recovery.py", ("SPIKE =", "SPIKE = None or")) == {"waves"}, "a constant there counts too")
it(moved("SCENARIOS", "ship_it.py", ("BRANCH_ASK =", "BRANCH_ASK = None or")) == {"shipping"}, "also one that a pattern is made of")
it(moved("SAGE", "runner.py", ('turn.get("rc") == 0', 'turn.get("rc") != 9')) == {"roles", "shipping", "waves", "base"} and moved("SAGE", "runner.py", ("MAX_WAIT =", "MAX_WAIT = 1 +")) == set(), "of the runner, only what scoring uses")
s, cv = after(contracts, "judge", lambda label, score: []); it(s == FINE and all(note(cv).values()), "so does the code that reads a score", note(cv))
s, cv = after(A, "verdict", lambda meta: None); it(s == FINE and cv.requests[ASK][0]["regraded"] and not any(note(cv).values()), "a request has graders of its own")
root = os.path.join(T, "later"); shutil.copytree(NOW, root); write(root + "/ship-it/SKILL.md", "---\nname: ship-it\ndescription: ship-it, always\n---\nBody.\n"); s, cv = states(root=root)
it(s == {ONE: "unchanged", OTHER: "unchanged", ASK: "older"} and cv.runs[ONE][0]["rerouted"], "another description, of a skill the run never loaded: the result still applies and routing is shown as changed; a request is outdated", s)
shown = lambda cv, *a: said(V.remarks, cv, V.results(cv), *a)[1]
it("routing changed" in V.beside(cv.runs[ONE][0]) and "2 current results were obtained with other skill descriptions" in shown(cv), "the report says so, once for all and beside the result", (V.beside(cv.runs[ONE][0]), shown(cv)))
write(root + "/ship-it/SKILL.md", "---\nname: ship-it\ndescription: ship-it, when asked\n---\nOther.\n"); s, cv = states(root=root); it(set(s.values()) == {"unchanged"} and not cv.runs[ONE][0]["rerouted"], "another line of that skill changes nothing", s)
one_skill = {**catalog.ALL[ONE], "install": ["implement-it"]}
it(C.descriptions(NOW, ["implement-it"]) != C.descriptions(NOW) and C.obtained({"spec": one_skill}, ONE, NOW, False)["descriptions"] == C.descriptions(NOW, ["implement-it"]), "where only some skills are installed, only their descriptions count")

describe("Coverage says which test projects it could not verify, and why")
import scen_laravel  # noqa: E402
def broken(*_, **__): raise ValueError("planted: no such file")
def git_fails(repo, *_, **__): subprocess.run(["git", "checkout", "-q", "no-such-branch"], cwd=repo, check=True, capture_output=True)
said_of = lambda cv: {l: cv.scenario(l) for l in (*cv.runs, *cv.requests)}; project = lambda cv, l: (cv.runs.get(l) or cv.requests.get(l))[0]
def report(e, *a):
    """What `./sage coverage` prints about the results `e`, on one line, and its exit status."""
    path = os.path.join(T, "shown.json"); C.save(e, path)
    with changed(C, "SKILLS", NOW), changed(V, "Coverage", lambda ev=None, root=NOW: C.Coverage(ev, root)): rc, out = said(V.show, *(a or (None,)), ev=C.load(path))
    return rc, out
s, cv = states(); rc, out = report(ev)
it({l: project(cv, l)["project"] for l in FINE} == dict.fromkeys(FINE, "matches") and rc == 0 and "The test project of these 3 current results was prepared again, and is the same." in out and "Problems to correct" not in out and "not verified" not in out, "every project matches: the report says so beside the counts", out)
with changed(builders, "e1_change", broken): s, cv = states(); rc, out = report(ev); one = report(ev, ASK)[1]; full = report(ev, ASK, True)[1]; whole_ = report(ev, None, True)[1]
it(s == FINE and project(cv, ASK)["project"] == "failed" and project(cv, ONE)["project"] == "matches", "a fixture broken on purpose: its result is neither matching nor outdated, and still counts", s)
it(rc == 0 and "Only 2 of these 3 current results were verified" in out and "1 not verified: preparing the project failed" in out, "the number is beside the counts, and the report still exits with 0", (rc, out))
for what, text in (("the overview", out), ("a query", one), ("a query with --verbose", full), ("the overview with --verbose", whole_)): it("Problems to correct: test projects that can't be prepared (1)" in text and "ValueError: planted: no such file" in text and f"needed by {ASK}" in text and "nothing is unresolved" not in text, f"{what} shows it as a problem to correct, with its cause", text)
it("This current result was not verified" in one and "This current result was not verified" in full and "because preparing it failed: ValueError" in full, "and a query counts only its own results", one)
with changed(I, "projects", lambda specs, real=I.projects: (real(specs), json.load(open(I.CACHE))["projects"])[0]), changed(builders, "e1_change", broken): states(); kept = json.load(open(I.CACHE))["projects"]
it(I.place(A.ALL[ASK]) not in kept and len(kept) == 2, "the failed one is not kept with the fingerprints", kept)
write(I.CACHE, json.dumps({"made_with": "x", "projects": {}})); real = builders.e1_change; builders.e1_change = broken; first = project(states()[1], ASK)["project"]; builders.e1_change = real; then = project(states()[1], ASK)["project"]
it((first, then) == ("failed", "matches"), "so once it is corrected, the next report verifies it", (first, then))
with changed(builders, "e1_change", git_fails): why = project(states()[1], ASK)["why"]
it("no-such-branch" in why and "CalledProcessError" in why and T not in why, "when Git failed, the cause holds what Git said", why)
with tempfile.TemporaryDirectory() as d: why = {I.cause(ValueError(f"no {x}/repo"), d) for x in (d, os.path.realpath(d))}
it(why == {"ValueError: no {RUN}/repo"}, "the temporary folder is left out, however the system spells it, so one problem is listed once", why)
def program_fails(*_, **__): subprocess.run([sys.executable, "-c", "import no_such_module" + " " * 400], check=True, capture_output=True)
with changed(builders, "e1_change", program_fails): why = project(states()[1], ASK)["why"]
it("ModuleNotFoundError: No module named 'no_such_module'" in why, "when another program failed, it holds the error of that program, however long the command", why)
files = os.path.join(T, "no-base", "tests", "fixtures"); shutil.copytree(paths.FIXTURES, files); os.symlink(os.path.dirname(paths.SAGE), os.path.join(T, "no-base", "tools")); text = read(files + "/make_base.py"); assert '"init", "-q"' in text; write(files + "/make_base.py", text.replace('"init", "-q"', '"init", "-q", "--planted"'))
with changed(runner, "FIXTURES", files): why = I.rebuilt(catalog.ALL[ONE]).get("failed", "")
it("unknown option `planted'" in why and "CalledProcessError" in why, "also when it failed in the base project, which a program of its own prepares", why)
with changed(I, "rebuilt", lambda spec: {"failed": "ValueError: none"}): s, cv = states(); rc, out = report(ev)
it(s == FINE and rc == 0 and "None of these 3 current results was verified against the test project" in out and "Reached." not in out, "when no project can be prepared, the counts can't be taken for a complete verification", out)
mixed = copy.deepcopy(ev); boost = dict(copy.deepcopy(next(x for x in mixed["scenarios"] if x["scenario"] == ONE)), scenario="review-stack", runs=["e/review-stack-1"], audit=[], sessions={}, contracts={"defects-found": [1, 0, 0]})
boost["tested"] = {**boost["tested"], "question": I.question(catalog.ALL["review-stack"]), "contracts": {"defects-found": I.contract("defects-found", "review-stack")}}; old = dict(copy.deepcopy(boost), scenario="multi", runs=["e/multi-1"], contracts={"closure-decided": [1, 0, 0]}); del old["tested"]
mixed["scenarios"] += [boost, old]; next(x for x in mixed["scenarios"] if x["scenario"] == OTHER)["tested"]["project"] = "another"
with changed(scen_laravel, "SRC", ""), changed(builders, "e1_change", broken): cv = C.Coverage(mixed, NOW); rc, out = report(mixed); full = report(mixed, None, True)[1]; each = report(mixed, "review-stack", True)[1]; other = report(mixed, OTHER, True)[1]
it({l: project(cv, l)["project"] for l in (ONE, OTHER, "review-stack", ASK, "multi")} == {ONE: "matches", OTHER: "changed", "review-stack": "missing", ASK: "failed", "multi": "unrecorded"}, "the five cases are told apart in one report", {l: project(cv, l)["project"] for l in said_of(cv)})
it(said_of(cv) == {ONE: "exact", OTHER: "older", "review-stack": "exact", ASK: "exact", "multi": "exact"}, "only the changed one is outdated", said_of(cv))
it(rc == 0 and all(x in out for x in ("Only 1 of these 4 current results was verified", "1 not verified: preparing the project failed", "1 not verified: this computer lacks something", "1 not verified: the result recorded no fingerprint")), "each reason has its own number beside the counts", out)
it("LARAVEL_BOOST_SKILLS must name" in out and "LARAVEL_BOOST_SKILLS must name" in each and "Problems to correct" not in each and "test projects that can't be prepared (1)" in out, "a missing Laravel Boost is named, and is not a problem to correct", (out, each))
it("its test project is the same as now" in report(ev, ONE, True)[1] and "changed since: the prepared project" in other, "--verbose says which one matches and which one changed", other)
passed = copy.deepcopy(ev); passed["scenarios"].append(dict(copy.deepcopy(boost), scenario="review-hard", runs=["e/review-hard-1"])); passed["scenarios"][-1]["tested"].update(question=I.question(catalog.ALL["review-hard"]), contracts={})
for what, answer, text in (("failed", {"failed": "ValueError: planted"}, "Problems to correct: test projects that can't be prepared (1)"), ("missing", {"missing": "planted need"}, "would not show: review-hard. planted need.")):
    with changed(I, "rebuilt", lambda spec, real=I.rebuilt, answer=answer: answer if spec["scenario"] == catalog.ALL["review-hard"]["scenario"] else real(spec)): seen = [report(passed, *a)[1] for a in ((None,), ("document-it",), ("document-it", True))]
    it(all(text in x and "1 not verified: " + ("preparing" if what == "failed" else "this computer") in x and (what == "missing" or "nothing is unresolved" not in x) for x in seen), f"a project that is {what}, behind a handoff only: the overview, the skill's query and --verbose all say so", seen[1])
fake = os.path.join(T, "boost"); [write(f"{fake}/{s}/SKILL.md", "no routes") for s in scen_laravel.BOOST]
with changed(scen_laravel, "SRC", fake): other = I.rebuilt(catalog.ALL["review-stack"])
it("no longer routes" in other.get("failed", ""), "a Laravel Boost that doesn't fit the answer key is a problem to correct, not a missing one", other)

describe("A project is prepared again only when something that prepares it changed")
prepare_again(); built = []; real = I.rebuilt; I.rebuilt = lambda spec: built.append(spec["scenario"]) or real(spec); states(); first = len(built); states()
it(first == 3 and len(built) == 3, "asked again, the kept fingerprints are used", built)
files = os.path.join(T, "fixtures"); shutil.copytree(paths.FIXTURES, files); open(files + "/scen_roles.py", "a").write("\n"); was, I.FIXTURES = I.FIXTURES, files; states(); I.FIXTURES = was
it(len(built) == 6, "after an edit to a fixture's file, they are not", built); I.rebuilt = real

describe("A result for a contract its scenario does not test is refused")
bad = copy.deepcopy(ev); e = next(x for x in bad["scenarios"] if x["scenario"] == ONE); e["contracts"]["defects-found"] = [1, 0, 0]
it(any("defects-found, which this scenario does not test" in p for p in C.problems(bad)), "with what a result records now", C.problems(bad))
without = (*row[:3], {l: x for l, x in row[3].items() if l != ONE})
with changed(contracts.C, at, without): s, cv = states(); it(not C.problems(ev) and s == FINE and cv.contract(by_id(cv, row[0]))[0] == "untested", "one that was tested when it was recorded only stops counting", C.problems(ev))
del e["tested"]; it(any("does not test" in p for p in C.problems(bad)), "and for a result from before")

describe("A session counts once, whatever name its runs have")
runs = lambda *p: os.path.join(H, "runs", *p)
def copied(exp, name=None):
    shutil.copytree(runs("e", SNAP, f"{ONE}-1"), runs(exp, SNAP, name or f"{ONE}-1"), symlinks=True)
copied("again"); rc, out, wrote = rec("again", "Copy"); it(rc == 1 and not wrote and f"again/{ONE}-1 is {SNAP}/e/{ONE}-1" in out, "recorded under a second experiment name, it is refused, and both names are given", (rc, out))
shutil.copytree(runs("e", SNAP, f"{ASK}-1"), runs("again2", SNAP, f"{ASK}-1")); rc, out, wrote = rec("again2", "Copy"); it(rc == 1 and not wrote and "is a copy" in out, "so is a request's", (rc, out))
copied("both", f"{ONE}-1"); copied("both", f"{ONE}-2"); rc, out, wrote = rec("both", "Both", path=os.path.join(T, "both.json")); it(rc == 1 and not wrote, "and one of two copies in the same recording", (rc, out))
old = copy.deepcopy(ev)
for x in old["scenarios"] + old["requests"]: x.pop("tested"); x.pop("sessions")
C.save({**C.load(os.path.join(T, "none")), **old}, os.path.join(T, "old.json")); rc, out, wrote = rec("again", "Copy", path=os.path.join(T, "old.json"))
it(rc == 1 and not wrote and "is a copy" in out, "a result from before is recognized by its run, while that is on this computer", (rc, out))
twin = copy.deepcopy(ev); x = copy.deepcopy(next(x for x in twin["scenarios"] if x["scenario"] == ONE)); x.update(runs=["z/one-1"], sessions={"z/one-1": next(iter(x["sessions"].values()))}); twin["scenarios"].append(x)
it(any("are one session" in p for p in C.problems(twin)), "the check finds one added by hand", C.problems(twin))
UNDECIDED["closure-decided"] = "whose tests were these"; undecided = runner.run_one(catalog.spec(ONE, "doubt", SNAP, 1)); rc, out, wrote = rec("doubt", "Doubt", path=os.path.join(T, "doubt.json"))
it(rc == 1 and not wrote and "whose tests were these" in out, "what the scripts can't decide is not recorded without a person's verdict", (rc, out))
rc, out, wrote = rec("doubt", "Doubt", {f"doubt/{ONE}-1": {"closure-decided": ["passed", "read"]}}, path=os.path.join(T, "doubt.json")); UNDECIDED.clear(); it(rc == 0, "and with one it is", (rc, out))
rd, st = runner.run_one(catalog.spec(ONE, "more", SNAP, 1)); rc, out, wrote = rec("more", "More"); it(rc == 0 and wrote, "a new session of the same scenario is recorded", (rc, out))

describe("A contract whose promise or check changed can be graded again")
before = C.load(EV); VERDICT["closure-decided"] = "FAIL"
rc, out, wrote = rec("e", "Idle"); it(rc == 1 and not wrote and "already recorded" in out, "while nothing changed, a recorded run is not graded again", (rc, out))
with changed(contracts.C, at, (row[0], row[1] + ", always", *row[2:])):
    rc, out, wrote = rec("e", "Graded again"); it(rc == 1 and not wrote and f"e/{ONE}-1: closure-decided" in out, "a flag needs a verdict, as for a new run", (rc, out))
    broken = {f"e/{ONE}-1": {"closure-decided": ["broken", "it closed the issue"]}}
    rc, out, wrote = rec("e", "Graded again", {f"e/{ONE}-1": {**broken[f"e/{ONE}-1"], "plain-push": ["passed", "x"]}}); it(rc == 1 and "doesn't need grading again" in out, "a verdict on another contract is refused", (rc, out))
    rc, out, wrote = rec("e", "Graded again", broken); now = C.load(EV); new = [x for x in now["scenarios"] if x.get("again")]
    it(rc == 0 and len(new) == 1 and new[0]["contracts"] == {"closure-decided": [0, 1, 0]} and "graded again" in out, "only that contract is judged again", (rc, out, new))
    it([x for x in now["scenarios"] if not x.get("again")] == before["scenarios"] and not C.problems(now), "the earlier result stays as it was, and the run still counts once", C.problems(now))
    cv = C.Coverage(now, NOW); it(cv.contract(by_id(cv, row[0]))[0] == "exact" and [(c, l) for c, l, *_ in cv.broken()] == [(row[0], ONE)], "the new verdict counts, good or bad", cv.broken())
    rc, out, wrote = rec("e", "Twice"); it(rc == 1 and not wrote, "and is given once", (rc, out))
orphan = copy.deepcopy(now); next(x for x in orphan["scenarios"] if x.get("again"))["runs"] = ["e/none-1"]; it(any("never recorded" in p for p in C.problems(orphan)), "a run nobody recorded can't be graded again")
VERDICT.clear()

failed = copy.deepcopy(before); newer = copy.deepcopy(failed); failed["scenarios"] = [e for e in failed["scenarios"] if e["campaign"] == "First"]; x = next(x for x in failed["scenarios"] if x["scenario"] == ONE and x["campaign"] == "First"); x["contracts"][row[0]] = [0, 1, 0]
x["audit"] = [dict(run=f"e/{ONE}-1", contract=row[0], verdict="broken", note="it closed the issue")]; path = os.path.join(T, "failed.json"); C.save(failed, path)
with changed(contracts.C, at, (row[0], row[1] + ", always", *row[2:])):
    cv = C.Coverage(failed, NOW); was = len(cv.broken(older=True)); rc, out, _ = rec("e", "Held after all", path=path); cv = C.Coverage(C.load(path), NOW)
    it((rc, was, cv.broken(), cv.broken(older=True), V.later(cv, row[0], ONE, x)) == (0, 1, [], [], 0), "graded again as held, the same run is neither a past failure nor a later success", (out, was, cv.broken(older=True)))
    it([len(s) for s in cv.handed([ONE])] == [1, 1], "and it counts as a run without a failure", cv.handed([ONE]))
    C.save(failed, path); cv = C.Coverage(failed, NOW); it([len(s) for s in cv.handed([ONE])] == [0, 0], "until then it counts neither as a success nor as a failure", cv.handed([ONE]))
    VERDICT[row[0]] = "n/a"; rc, out, _ = rec("e", "No verdict", path=path); VERDICT.clear(); cv = C.Coverage(C.load(path), NOW); new = next(e for e in cv.runs[ONE] if e.get("again"))
    it((rc, new["contracts"][row[0]], len(cv.broken(older=True)), [len(s) for s in cv.handed([ONE])]) == (0, [0, 0, 1], 1, [0, 0]), "a new grade without a verdict leaves the failure in the history", (out, new, cv.handed([ONE])))
C.save({**newer, "scenarios": failed["scenarios"] + [e for e in newer["scenarios"] if e["campaign"] == "More"]}, path); past = lambda cv: [V.later(cv, *b[:2], b[3]) for b in cv.broken(older=True)]
with changed(contracts.C, at, (row[0], row[1] + ", always", *row[2:])):
    rc, out, _ = rec("more", "Newer, again", path=path); cv = C.Coverage(C.load(path), NOW); it(rc == 0 and past(cv) == [1], "another, newer run that held it still counts as a later success once graded again", (out, past(cv)))
    C.save(failed, path); VERDICT[row[0]] = "FAIL"
    rec("e", "Broken again", {f"e/{ONE}-1": {row[0]: ["broken", "it closed the issue"]}}, path=path); VERDICT.clear(); cv = C.Coverage(C.load(path), NOW)
    it(len(cv.broken()) == 1 and [len(s) for s in cv.handed([ONE])] == [0, 1], "graded again as broken, it is a current failure and a failed run", (cv.broken(), cv.handed([ONE])))
    write(root + "/implement-it/SKILL.md", "---\nname: implement-it\ndescription: implement-it, when asked\n---\nOther.\n"); f = "implement-it/SKILL.md"
    kept = {"campaign": "First", "scenarios": [ONE], "files": {f: [C.fingerprint(NOW, f), C.fingerprint(root, f)]}, "reason": "r", "accepted": "the owner"}
    cv = C.Coverage(dict(C.load(path), reuse=[kept]), root); it(sorted(e["state"] for e in cv.runs[ONE]) == ["older", "reused"] and [len(s) for s in cv.handed([ONE])] == [0, 0], "a new grade that no longer applies doesn't turn that run into a success, when only the first result is reused", ([e["state"] for e in cv.runs[ONE]], cv.handed([ONE])))

describe("One run counts once for a contract, however often it is graded")
twice_ = os.path.join(T, "twice.json"); C.save(failed, twice_); bad_ = {f"e/{ONE}-1": {row[0]: ["broken", "it closed the issue"]}}
times = lambda cv, old: [r for c, l, n, e in cv.broken(older=old) if c == row[0] for r in e["runs"]]; wording = lambda x: changed(contracts.C, at, (row[0], row[1] + x, *row[2:])); r1 = [f"e/{ONE}-1"]
def again_as(name, verdict):
    VERDICT[row[0]] = verdict; rc, out, _ = rec("e", name, bad_ if verdict == "FAIL" else {}, path=twice_); VERDICT.clear(); assert rc == 0, out
with wording(", always"):
    again_as("Second", "FAIL"); cv = C.Coverage(C.load(twice_), NOW); it((times(cv, False), times(cv, True)) == (r1, []), "graded twice as broken: one failure, and it is the current one", (times(cv, False), times(cv, True)))
cv = C.Coverage(C.load(twice_), NOW); it((times(cv, False), times(cv, True), [len(x) for x in cv.handed([ONE])]) == (r1, [], [0, 1]), "the first wording again: the first grade speaks, and the second isn't added to the history", (times(cv, False), times(cv, True)))
with wording(", ever"):
    cv = C.Coverage(C.load(twice_), NOW); it((times(cv, False), times(cv, True), [len(x) for x in cv.handed([ONE])]) == ([], r1, [0, 0]), "changed once more: one failure in the history, not two", (times(cv, False), times(cv, True)))
    again_as("Third", "pass"); cv = C.Coverage(C.load(twice_), NOW); now = [r for l, e, n in cv.contract(by_id(cv, row[0]))[1] if e["state"] != "older" for r in e["runs"]]
    it((now, times(cv, False), times(cv, True), [len(x) for x in cv.handed([ONE])]) == (r1, [], [], [1, 1]) and not C.problems(C.load(twice_)), "a third grade, as held: the run counts once, and no earlier grade is added", (now, times(cv, True)))
x = C.load(twice_); extra = copy.deepcopy(next(e for e in x["scenarios"] if e["campaign"] == "First")); extra.update(again=True, campaign="Second"); x["scenarios"].append(extra)
it(any("is graded 2 times by the same promise and check of closure-decided" in p for p in C.problems(x)), "a second grade by the same promise, added by hand, fails the check", C.problems(x))

describe("A run is graded again only when its folder still holds the session that was recorded")
own_ = os.path.join(T, "own.json"); C.save(C.load(os.path.join(T, "none")), own_); runner.run_one(catalog.spec(ONE, "swap", SNAP, 1)); rc, out, _ = rec("swap", "Original", path=own_); assert rc == 0, out
mine_ = runs("swap", SNAP, f"{ONE}-1"); shutil.move(mine_, os.path.join(T, "original")); runner.run_one(catalog.spec(ONE, "swap", SNAP, 1))
rc, out, wrote = rec("swap", "Same", path=own_); it(rc == 1 and not wrote and "holds another session" in out, "another run under the name of a recorded one is refused, also when nothing needs a new grade", (rc, out))
with wording(", always"):
    rc, out, wrote = rec("swap", "Swapped", path=own_); it(rc == 1 and not wrote and "holds another session" in out and f"swap/{ONE}-1" in out, "and it can't be graded in its place", (rc, out))
    shutil.copytree(os.path.join(T, "original"), runs("copied", SNAP, f"{ONE}-1"), symlinks=True); rc, out, wrote = rec("copied", "Copied", path=own_); it(rc == 1 and not wrote and "is a copy" in out, "a copy of the original stays a copy", (rc, out))
    shutil.move(mine_, os.path.join(T, "other")); shutil.copytree(os.path.join(T, "original"), mine_, symlinks=True); rc, out, wrote = rec("swap", "Restored", path=own_); it(rc == 0 and wrote and not C.problems(C.load(own_)), "with the original back, it is graded again", (rc, out))
    rc, out, wrote = rec("copied", "Copied", path=own_); it(rc == 1 and not wrote, "and its copy is still refused afterwards", (rc, out))
good_ = C.load(own_)
def spoiled(f):
    x = copy.deepcopy(good_); f(next(e for e in x["scenarios"] if e.get("again"))["sessions"]); return x, C.problems(x)
key_ = f"swap/{ONE}-1"; x, p = spoiled(lambda s: s.update({key_: "0" * 12})); it(any("2 different sessions" in y for y in p), "the check refuses two sessions for one run", p)
it({C.sessions(x, T)[s] for s in C.owned(x)[f"{SNAP}/{key_}"]} == {f"{SNAP}/{key_}"} and len(C.owned(x)[f"{SNAP}/{key_}"]) == 2, "and even then each session keeps its owner")
x, p = spoiled(lambda s: s.clear()); it(any("without its session" in y for y in p), "a new grade without its session", p)
x, p = spoiled(lambda s: s.update({"swap/none-1": "1" * 12})); it(any("which has no result" in y for y in p), "and a session of a run that has no result", p)
x = copy.deepcopy(good_); x["scenarios"] = [e for e in x["scenarios"] if not e.get("again")]; x["scenarios"][0].pop("sessions"); C.save(x, own_)
with wording(", always"): rc, out, wrote = rec("swap", "Unknown", path=own_); it(rc == 1 and not wrote and "No session is on file" in out, "without a recorded session, nothing shows that it is the same run", (rc, out))

describe("Runs that are graded again together keep their own verdicts")
rd2, st = runner.run_one(catalog.spec(ONE, "e", SNAP, 2)); assert st == "done"; many = os.path.join(T, "many.json"); C.save({**C.load(os.path.join(T, "none"))}, many); plain = Run.contracts_of; SAYS = {}
Run.contracts_of = staticmethod(lambda rd, fresh=False: ({"unfinished": False}, [(c, x, SAYS.get((rd[-1], c), "pass")) for c, x, _ in plain(rd)[1]])); X, Y = row[0], "plain-push"; aty = next(i for i, c in enumerate(contracts.C) if c[0] == Y); rowy = contracts.C[aty]
def grade(name, says, gone=()):
    SAYS.clear(); SAYS.update(says); aud = {}; away = [shutil.move(runs("e", SNAP, f"{ONE}-{n}"), os.path.join(T, f"away-{n}")) for n in gone]
    for (n, c), v in says.items():
        if v == "FAIL": aud.setdefault(f"e/{ONE}-{n}", {})[c] = ["broken", "x"]
    rc, out, _ = rec("e", name, aud, path=many)
    for n in gone: shutil.move(os.path.join(T, f"away-{n}"), runs("e", SNAP, f"{ONE}-{n}"))
    SAYS.clear(); assert rc == 0, out; return C.Coverage(C.load(many), NOW)
fails = lambda cv, old: sorted((c, e["campaign"], n[1]) for c, l, n, e in cv.broken(older=old))
grade("One", {("1", X): "FAIL"})
with wording(", always"): cv = grade("Two", {("1", X): "FAIL", ("2", X): "n/a"}); it((fails(cv, False), fails(cv, True)) == ([(X, "Two", 1)], []), "one broken again and one not reached: the first is one failure, not two", (fails(cv, False), fails(cv, True)))
os.remove(many); grade("One", {("1", X): "FAIL"}, gone="2"); grade("Two", {}, gone="1")
with wording(", always"):
    cv = grade("Three", {("1", X): "n/a"}); past_ = cv.broken(older=True)
    it([V.later(cv, *b[:2], b[3]) for b in past_] == [1], "a failed run without a new verdict doesn't hide that another, newer run held", [(b[:3], V.later(cv, *b[:2], b[3])) for b in past_])
os.remove(many); grade("One", {}, gone="2")
with wording(", always"):
    grade("Two", {("2", X): "FAIL"}, gone="1")
    with changed(contracts.C, aty, (rowy[0], rowy[1] + ", always", *rowy[2:])): cv = grade("Three", {}); it(not C.problems(C.load(many)) and fails(cv, False) == [(X, "Two", 1)], "each is graded for its own contracts only, and the file passes its checks", (C.problems(C.load(many)), fails(cv, False)))
with wording(", ever"): cv = C.Coverage(C.load(many), NOW); it(fails(cv, True) == [(X, "Two", 1)], "so a failure nobody graded again stays in the history", fails(cv, True))
os.remove(many); os.utime(runs("e", SNAP, f"{ONE}-1", "meta.json"), (1e9, 1e9)); grade("One", {})
with wording(", always"): grade("Two", {("1", X): "FAIL"}, gone="2")
with wording(", ever"): cv = C.Coverage(C.load(many), NOW); it(fails(cv, True) == [(X, "Two", 1)], "the latest grade is the one recorded last, whatever the dates of the runs", fails(cv, True))
os.remove(many); grade("One", {("1", X): "FAIL"})
with wording(", always"):
    rc, out, _ = rec("e", "Aside", {f"e/{ONE}-{n}": {"run": ["discard", "x"]} for n in "12"}, path=many); it(rc == 0 and f"e/{ONE}-1 was not graded again" in out and "changed: ." not in out, "a run set aside is not announced as graded again", out)
    ev_ = C.load(many); ev_["scenarios"].append({**copy.deepcopy(ev_["scenarios"][0]), "runs": [], "contracts": {}, "again": 0, "audit": [{"run": "e/lost-1", "verdict": "inconclusive", "note": "y"}]}); cv = C.Coverage(ev_, NOW)
    out = " ".join(said(V.history, cv, cv.set_aside())[1].split()); nothing, regraded = out.split("Runs that count for nothing")[1].split("New grades that count for nothing"); regraded = regraded.split("Campaigns")[0]
    it("e/lost-1, inconclusive: y" in nothing and "discard" not in nothing and all(f"e/{ONE}-{n}, discard: x" in regraded for n in "12") and "lost-1" not in regraded and "earlier results stay" in regraded,
       "when only a new grade was set aside, the report says so, apart from the runs that count for nothing", out)
    it([e["runs"] for e in ev_["scenarios"] if e["scenario"] == ONE and e["runs"]] == [[f"e/{ONE}-1", f"e/{ONE}-2"]] and sum(e["runs"] != [] for e in cv.runs[ONE]) == 1, "and the earlier result is still counted", [(e["campaign"], e["runs"]) for e in cv.runs[ONE]])
    grade("Two", {("2", X): "FAIL"}, gone="1")
with wording(", ever"):
    cv = C.Coverage(C.load(many), NOW); total = [sum(x) for x in zip(*(n for c, l, n, e in cv.broken(older=True) if c == X))]
    with changed(V, "Coverage", lambda ev=None: cv): out = said(V.attention, cv, ONE, [by_id(cv, X)], [])[1]
    it(total == [0, 2, 0] and "2 of 2 runs" in out, "held once and broken once, a run is one run in the total too", (total, out))
Run.contracts_of = plain

describe("A corrected answer key belongs to the moment of scoring")
runner.run_one(catalog.spec("review-defects", "key", SNAP, 1)); key = builders.ANSWER_KEYS["e1-defects"]; path = os.path.join(T, "key.json"); rec("key", "Before", path=path)
flag = lambda: C.Coverage(C.load(path), NOW).runs["review-defects"][0]["regraded"]
with changed(builders.ANSWER_KEYS, "e1-defects", dict(key, defects={})): before_, _ = flag(), os.remove(path); rec("key", "After", path=path); after_ = flag()
it((before_, after_) == (True, False), "changed after the recording, the result is shown as graded earlier; changed before it, not", (before_, after_))

describe("Runs that were asked something else are another result")
with changed(catalog.ALL, ONE, dict(catalog.ALL[ONE], prompt="implement #42, please")): runner.run_one(catalog.spec(ONE, "mixed", SNAP, 1))
runner.run_one(catalog.spec(ONE, "mixed", SNAP, 2)); mixed = os.path.join(T, "mixed.json"); rc, out, _ = rec("mixed", "Mixed", path=mixed); cv = C.Coverage(C.load(mixed), NOW)
it(rc == 0 and [(e["state"], e["runs"]) for e in cv.runs[ONE]] == [("exact", [f"mixed/{ONE}-2"]), ("older", [f"mixed/{ONE}-1"])], "they are not added up with the others, and only they are outdated", (out, [(e["state"], e["runs"]) for e in cv.runs[ONE]]))

describe("Results from before keep what they had")
s, cv = states(old); it(s == FINE and len(cv.lacking()) == 3 and not any(e["regraded"] or e["rerouted"] or e["lapsed"] for l in cv.runs.values() for e in l), "they apply as before, and nothing is assumed about what they lack", s)
it("Not recorded for any of the 3 results: the question, project, graders and routing (scenarios only). Each counts as before" in shown(cv), "the report says what they lack", shown(cv))
s, _ = after(catalog.ALL, ONE, dict(catalog.ALL[ONE], prompt="other"), ev=old); it(s == FINE, "a change to what they don't record is not detected", s)
write(root + "/implement-it/SKILL.md", "---\nname: implement-it\ndescription: implement-it, when asked\n---\nOther.\n"); f = "implement-it/SKILL.md"
why = {"campaign": "First", "scenarios": [ONE], "files": {f: [C.fingerprint(NOW, f), C.fingerprint(root, f)]}, "reason": "r", "accepted": "the owner"}
s, _ = states(old, root); it(s[ONE] == "older", "a changed skill file makes one outdated, as before", s)
s, _ = states(dict(old, reuse=[why]), root); it(s[ONE] == "reused", "an accepted reuse decision still holds", s)
s, _ = states(dict(ev, reuse=[why]), root); it(s[ONE] == "reused", "also for a new result", s)
s, _ = after(catalog.ALL, ONE, dict(catalog.ALL[ONE], prompt="other"), ev=dict(ev, reuse=[why]), root=root); it(s[ONE] == "older", "and says nothing about another question", s)
with changed(catalog.ALL, ONE, dict(catalog.ALL[ONE], prompt="other")): asks = {"question": [next(x for x in ev["scenarios"] if x["scenario"] == ONE)["tested"]["question"], I.question(catalog.ALL[ONE])]}; s, _ = states(dict(ev, reuse=[dict(why, files=asks)]))
it(s[ONE] == "older", "which no reuse decision can cover", s)
m = json.load(open(runs("more", SNAP, f"{ONE}-1", "meta.json"))); del m["tested"]; m["session"] = "unique"; copied("plain"); write(runs("plain", SNAP, f"{ONE}-1", "meta.json"), json.dumps(m))
rc, out, _ = rec("plain", "Plain"); e = next(x for x in C.load(EV)["scenarios"] if x["campaign"] == "Plain"); it(rc == 0 and set(e["tested"]) == {"descriptions", "contracts"}, "a run made before that, recorded now, gets only what is certain", (out, e))

describe("A snapshot named for a run is compared with the working tree, and never refused for it")
heads = lambda f, *a, **k: said(f, *a, **k)[1]; campaign.child = lambda cmd: 0
specs = lambda exp: [catalog.spec(ONE, exp, SNAP, 1)]
it("Working tree the same skills" in heads(campaign.campaign, specs("s1"), True), "the same: it says so")
it("Working tree" not in heads(campaign.campaign, specs("s1"), True, versions=[f"{SNAP} (the working tree)"]), "the working tree itself needs no comparison")
write(NOW + "/ship-it/rules/new.md", "A new rule.\n"); rc, out = said(campaign.campaign, specs("s2")); it(rc == 0 and "DIFFERENT skills: 1 file not as in" in out and "ship-it/rules/new.md" in out, "different: it names the files, before anything starts, and goes on", out)
out = heads(campaign.activation, [ASK, "--skills", SNAP, "--exp", "s3", "--preflight"]); it("DIFFERENT skills" in out and "ship-it/rules/new.md" in out, "the same for activation requests", out)
out = heads(campaign.activation, [ASK, "--exp", "s4", "--preflight"]); it("Working tree" not in out, "which are not compared when no snapshot is named", out)
other = campaign.snapshot(None); out = heads(campaign.campaign, specs("s5") + [catalog.spec(ONE, "s5", other, 1)], True); it(f"Working tree / {SNAP} DIFFERENT" in out and f"Working tree / {other} the same" in out, "each version of a comparison has its own line", out)
shutil.rmtree(T, ignore_errors=True)
finish()

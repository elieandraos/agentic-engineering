#!/usr/bin/env python3
"""Inherited variables that point Git at a repository have no effect on Sage. Each way to prepare or change a project is started with them pointing at
a sentinel repository, once as it is and once in a copy of this repository without the protection, where the sentinel must suffer. A stub plays Claude,
so no model is called. Usage: selftest_repositories.py"""
import concurrent.futures as cf, glob, hashlib, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.realpath(tempfile.mkdtemp(prefix="repositories-")); os.environ["AE_TEST_HOME"] = os.path.join(T, "home")  # its own, also when run directly
from paths import REPO  # noqa: E402
import git_env  # noqa: E402
from describe import describe, finish, it  # noqa: E402

BARE = os.path.join(T, "bare"); shutil.copytree(REPO, BARE, ignore=lambda d, names: [n for n in names if n in ("__pycache__", ".claude") or d == REPO and n not in ("sage", "tools", "tests", "skills", "shared")])
p = os.path.join(BARE, "tools", "sage", "git_env.py"); text = open(p).read(); assert text.count("ASIDE = isolate()") == 1
open(p, "w").write(text.replace("ASIDE = isolate()", "ASIDE = {}"))


def write(p, text, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text); os.chmod(p, mode)


write(os.path.join(T, "bin", "claude"), f"""#!{sys.executable}
import json, os, subprocess, sys
if "--version" in sys.argv: print("1.2 (stub)"); sys.exit()
top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
setting = subprocess.run(["git", "config", "sage.unrelated"], capture_output=True, text=True).stdout.strip()
json.dump({{"env": {{k: v for k, v in os.environ.items() if k.startswith("GIT_")}}, "top": top, "setting": setting, "cwd": os.getcwd()}}, open(os.environ["SEEN"], "w"))
print(json.dumps({{"type": "system", "subtype": "init", "session_id": "s"}}))
print(json.dumps({{"type": "result", "subtype": "success", "result": "done", "total_cost_usd": 0.1, "num_turns": 1, "usage": {{}}}}))
""", 0o755)


def git(repo, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo, check=True, capture_output=True, text=True).stdout


def files(repo):
    """Every file of a repository, its .git folder included: commits, branches, index and settings are all there."""
    return {os.path.relpath(p, repo): hashlib.sha256(open(p, "rb").read()).hexdigest() for d, _, fs in os.walk(repo) for p in (os.path.join(d, f) for f in fs)}


def routed(s):
    """Every variable that chooses a repository or a part of one, pointing at `s`."""
    g = os.path.join(s, ".git"); objects = os.path.join(g, "objects")
    to = {"GIT_DIR": g, "GIT_COMMON_DIR": g, "GIT_WORK_TREE": s, "GIT_INDEX_FILE": os.path.join(g, "index"), "GIT_OBJECT_DIRECTORY": objects, "GIT_ALTERNATE_OBJECT_DIRECTORIES": objects, "GIT_CONFIG": os.path.join(g, "config")}
    assert set(to) == set(git_env.ROUTES); return to


SETTINGS = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "sage.unrelated", "GIT_CONFIG_VALUE_0": "kept", "GIT_TERMINAL_PROMPT": "0"}
USUAL = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")  # what a hook gets


def started(name, root, cmd, only=USUAL):
    """Start `cmd` of the repository `root` with the variables `only` pointing at a new sentinel: (what changed in it, its folder, the process)."""
    at = os.path.join(T, name); s = os.path.join(at, "sentinel"); os.makedirs(s); os.mkdir(os.path.join(at, "tmp"))
    git(s, "init", "-q", "-b", "main"); write(os.path.join(s, "own.txt"), "own\n"); git(s, "add", "-A"); git(s, "commit", "-qm", "own"); was = files(s)
    env = {**os.environ, **SETTINGS, "AE_TEST_HOME": os.path.join(at, "home"), "TMPDIR": os.path.join(at, "tmp"), "PYTHONDONTWRITEBYTECODE": "1", "AT": at, "SEEN": os.path.join(at, "seen.json"),
           "PATH": os.path.join(T, "bin") + ":" + os.environ["PATH"], **{k: v for k, v in routed(s).items() if k in only}}; env.pop("AE_EVENTS", None)
    write(os.path.join(at, "home", "skills", "_t", "implement-it", "SKILL.md"), "---\nname: implement-it\ndescription: x\n---\nBody.\n")
    r = subprocess.run([sys.executable, "-B", *(x.replace("{ROOT}", root).replace("{AT}", at) for x in cmd)], cwd=at, env=env, capture_output=True, text=True, timeout=300)
    now = files(s); return sorted(f for f in was.keys() | now.keys() if was.get(f) != now.get(f)), at, r


HEAD = "import json, os, sys; sys.path.insert(0, '{ROOT}/tools/sage'); import paths, runner, probe, identity, catalog, faults, gh_state; at = os.environ['AT']; runner.quota_ok = lambda: (True, {}); runner.classify = lambda text: 'no-question'\n"
RUN = {"exp": "e", "arm": "a", "scenario": "e6-bulk", "skills": "_t", "n": 1, "human": "none", "prompt": "x", "sessions": [{"prompt": "one", "human": "none"},
       {"prompt": "two", "human": "none", "before": [{"op": "seed_pr", "head": "feat/pricing-refinements", "base": "dev", "title": "P", "number": 90}, {"op": "merge_pr", "number": 90}]}]}
ASK = {"id": "q", "n": 1, "exp": "e", "scenario": "e6-bulk", "setup": "typo-committed", "prompt": "x", "mode": "end", "est": 0}
PROJECT = "print(json.dumps(identity.rebuilt({'scenario': 's4-publish-fault'})))"
checks = lambda name: [os.path.join("{ROOT}", "tests", "checks", f"selftest_{name}.py")]; engine = lambda name: [os.path.join("{ROOT}", "tools", "sage", "tests", f"selftest_{name}.py")]
WAYS = {
    "the base project, started directly": ["-I", "{ROOT}/tests/fixtures/make_base.py", "{AT}/repo"],
    "an agent's run, with a merge between its sessions": ["-c", HEAD + f"print(runner.run_one({RUN!r}))"],
    "an activation request": ["-c", HEAD + f"print(probe.one({ASK!r}, '_t')[2])"],
    "the dry check of a run, which exercises its planted fault": ["{ROOT}/tools/sage/runner.py", "{AT}/../spec.json", "--preflight"],
    "the dry check of an activation request": ["{ROOT}/tools/sage/probe.py", "{AT}/../probe.json", "--preflight"],
    "the rebuild for coverage": ["-c", HEAD + PROJECT],
    "the self-test of documentation reviews": checks("docbind"), "the self-test of worktrees": checks("worktrees"), "the self-test of simultaneous GitHub commands": engine("concurrency")}
json.dump([dict(RUN, scenario="s4-publish-fault")], open(os.path.join(T, "spec.json"), "w")); json.dump({"skills": "_t", "probes": [ASK]}, open(os.path.join(T, "probe.json"), "w"))
OWN = sorted(glob.glob(os.path.join(REPO, "tests", "checks", "selftest_*.py")) + glob.glob(os.path.join(REPO, "tools", "sage", "tests", "selftest_*.py")))
# Stops a self-test at the first program it starts, and says which routing variables that program would have received
FIRST = f"""import os, runpy, subprocess, sys
def first(self, args, *a, env=None, **k):
    os.write(1, ("LED:" + ",".join(sorted(set({git_env.ROUTES!r}) & set(os.environ if env is None else env))) + "\\n").encode()); os._exit(0)
subprocess.Popen.__init__ = first; sys.argv = sys.argv[1:]; sys.path.insert(0, os.path.dirname(sys.argv[0])); runpy.run_path(sys.argv[0], run_name="__main__")"""

with cf.ThreadPoolExecutor(6) as ex:
    safe = {w: ex.submit(started, f"safe{i}", REPO, c) for i, (w, c) in enumerate(WAYS.items())}
    open_ = {w: ex.submit(started, f"open{i}", BARE, c) for i, (w, c) in enumerate(WAYS.items())}
    each = {v: [ex.submit(started, f"{k}-{v}", root, WAYS["the base project, started directly"], (v,)) for k, root in (("one", REPO), ("bare", BARE))] for v in git_env.ROUTES}
    plain = ex.submit(started, "plain", REPO, WAYS["the rebuild for coverage"], ()); every = ex.submit(started, "every", REPO, WAYS["the rebuild for coverage"], git_env.ROUTES)
    begun = {os.path.basename(f): ex.submit(started, "first-" + os.path.basename(f), REPO, ["-c", FIRST, f]) for f in OWN if f != os.path.abspath(__file__)}
    # one self-test file that lacks the protection must be noticed by the same means
    unsafe = ex.submit(started, "first-unsafe", BARE, ["-c", FIRST, os.path.join(BARE, "tests", "checks", "selftest_docbind.py")])
ended = lambda r: (r.returncode, (r.stdout + r.stderr)[-600:])

describe("With GIT_DIR, GIT_WORK_TREE and GIT_INDEX_FILE pointing at another repository, that repository stays as it was")
for w, f in safe.items(): changed, at, r = f.result(); it(r.returncode == 0 and not changed, w, (changed, ended(r)))

describe("Without the protection, the same commands change it", "planted")
for w, f in open_.items(): changed, *_, r = f.result(); it(changed, w, ended(r), kind="planted")

describe("Each variable alone has no effect either")
for v, (a, b) in each.items():
    (changed, at, r), (hurt, there, without) = a.result(), b.result(); ok = lambda at: subprocess.run(["git", "fsck", "--full"], cwd=os.path.join(at, "repo"), capture_output=True).returncode == 0 and git(os.path.join(at, "repo"), "status", "--porcelain") == ""
    it(r.returncode == 0 and not changed and ok(at), f"{v}: the base project is complete, and the other repository unchanged", (changed, ended(r)))
    if v != "GIT_ALTERNATE_OBJECT_DIRECTORIES": it(hurt or without.returncode, f"{v}: it does harm without the protection", ended(without), kind="planted")  # its harm, objects that are borrowed, needs the same content in both

describe("The prepared project is the same as without the variables")
a, b = (json.loads(f.result()[2].stdout or "null") for f in (plain, every)); it(a and "project" in a and a == b, "the same fingerprint", (a, b, ended(every.result()[2])))

describe("An agent's session starts in its project, without those variables and with its other Git settings")
for w in ("an agent's run, with a merge between its sessions", "an activation request"):
    _, at, r = safe[w].result(); seen = json.load(open(os.path.join(at, "seen.json"))) if os.path.exists(os.path.join(at, "seen.json")) else {"env": {}}
    it(seen["env"] and not set(seen["env"]) & set(git_env.ROUTES), f"{w}: none of them reaches it", (seen, ended(r)))
    it(seen.get("top") and seen["top"] == seen["cwd"] and seen["top"].endswith("/repo"), f"{w}: Git finds the prepared project", seen)
    it({k: seen["env"].get(k) for k in SETTINGS} == SETTINGS and seen.get("setting") == "kept", f"{w}: an unrelated setting is there, and works", seen)

describe("Every self-test drops them before it starts its first program, also when it is started directly")
for name, f in begun.items():
    r = f.result()[2]; led = {l for l in r.stdout.splitlines() if l.startswith("LED:")}  # one that uses threads can start several at once
    it(led == {"LED:"} or not led and r.returncode == 0, f"{name}", (led, ended(r)))
it("LED:GIT_DIR,GIT_INDEX_FILE,GIT_WORK_TREE" in unsafe.result()[2].stdout, "one that keeps them is noticed", ended(unsafe.result()[2]))
shutil.rmtree(T, ignore_errors=True); finish()

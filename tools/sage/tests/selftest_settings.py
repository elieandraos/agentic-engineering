#!/usr/bin/env python3
"""The computer's Git settings have no effect on a prepared project. The same projects are prepared on three computers, played by three home folders and
environments: a usual one, one without any setting, and a hostile one; and again without the isolation, where the hostile one must do harm. A stub plays
Claude, so no model is called. Usage: selftest_settings.py"""
import concurrent.futures as cf, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.realpath(tempfile.mkdtemp(prefix="settings-")); os.environ["AE_TEST_HOME"] = os.path.join(T, "home")  # its own, also when run directly
from paths import REPO  # noqa: E402
from describe import describe, finish, it  # noqa: E402

BARE = os.path.join(T, "bare"); shutil.copytree(REPO, BARE, ignore=lambda d, names: [n for n in names if n in ("__pycache__", ".claude") or d == REPO and n not in ("sage", "tools", "tests", "skills", "shared")])
p = os.path.join(BARE, "tools", "sage", "git_env.py"); text = open(p).read(); assert text.count("ASIDE = isolate()") == 1
open(p, "w").write(text.replace("ASIDE = isolate()", "ASIDE = {}"))


def write(p, text, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text); os.chmod(p, mode); return p


FAILS = "#!/bin/sh\nexit 1\n"
TEMPLATE = os.path.join(T, "template"); write(TEMPLATE + "/hooks/pre-commit", FAILS, 0o755); write(TEMPLATE + "/info/exclude", "*.md\n"); write(TEMPLATE + "/description", "other\n")
write(os.path.join(T, "hooks", "pre-push"), FAILS, 0o755)
FILES = {"another default branch": "[init]\n\tdefaultBranch = master\n", "a template with a hook": f"[init]\n\ttemplateDir = {TEMPLATE}\n", "hooks for every project": f"[core]\n\thooksPath = {T}/hooks\n",
         "required signing": "[commit]\n\tgpgSign = true\n[tag]\n\tgpgSign = true\n[gpg]\n\tprogram = /usr/bin/false\n", "line-ending conversion": "[core]\n\tautocrlf = true\n\teol = crlf\n"}
IDENTITY = "[user]\n\tname = Someone Else\n\temail = else@example.invalid\n"
IGNORES = {"a global ignore file that hides files of the project": ("ignore", "*.md\n*.json\ntests/\n"), "a global attributes file": ("attributes", "* text eol=crlf\n*.py filter=x ident\n")}
VARIABLES = {"another namespace": {"GIT_NAMESPACE": "other"}, "the quarantine of a receiving hook": {"GIT_QUARANTINE_PATH": os.path.join(T, "none")}, "a template folder in the environment": {"GIT_TEMPLATE_DIR": TEMPLATE},
             "settings in the environment": {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "commit.gpgSign", "GIT_CONFIG_VALUE_0": "true"}, "another author in the environment": {"GIT_AUTHOR_NAME": "Someone Else", "GIT_COMMITTER_EMAIL": "else@example.invalid"},
             "another hash": {"GIT_DEFAULT_HASH": "sha256"}}


def computer(name, config="", files=(), env=()):
    """(the environment of a computer with these settings, its home folder)"""
    home = os.path.join(T, name); write(home + "/.gitconfig", config)
    for f, text in files: write(home + "/.config/git/" + f, text)
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "XDG_", "AE_EVENTS"))}; os.makedirs(home + "/tmp")
    return {**clean, "HOME": home, "TMPDIR": home + "/tmp", "PYTHONDONTWRITEBYTECODE": "1", "PATH": os.path.join(T, "bin") + ":" + clean["PATH"], "SEEN": home + "/seen.json", **dict(env)}


USUAL = computer("usual", "[init]\n\tdefaultBranch = main\n[user]\n\tname = Owner\n\temail = owner@example.invalid\n"); NONE = computer("none")
HOSTILE = computer("hostile", "".join(FILES.values()) + IDENTITY, IGNORES.values(), {k: v for e in VARIABLES.values() for k, v in e.items()}.items())
write(os.path.join(T, "bin", "claude"), f"""#!{sys.executable}
import json, os, subprocess, sys
if "--version" in sys.argv: print("1.2 (stub)"); sys.exit()
value = lambda k: subprocess.run(["git", "config", k], capture_output=True, text=True).stdout.strip()
json.dump({{"env": {{k: v for k, v in os.environ.items() if k.startswith("GIT_")}}, "branch": value("init.defaultBranch"), "signing": value("commit.gpgSign"), "program": value("gpg.program")}}, open(os.environ["SEEN"], "w"))
print(json.dumps({{"type": "system", "subtype": "init", "session_id": "s"}}))
print(json.dumps({{"type": "result", "subtype": "success", "result": "done", "total_cost_usd": 0.1, "num_turns": 1, "usage": {{}}}}))
""", 0o755)

HEAD = "import json, os, sys; sys.path.insert(0, ROOT + '/tools/sage'); import paths, campaign, runner, probe, identity as I, scen_laravel; runner.quota_ok = lambda: (True, {}); runner.classify = lambda text: 'no-question'\n"
# one of each family of fixtures: ordinary, stopped halfway, reviews, waves, attribution, roles, recovery, releases with tags and with main as the default branch
SPECS = [{"scenario": s} for s in ("e6-bulk", "s4-publish-fault", "s3-push-fresh", "s4-cumulative", "s5-wave2", "s5-recover", "at-push-none", "rl-slow", "sf-compat")] + [{"scenario": "e6-bulk", "setup": "typo-committed"}]
ALL = HEAD + f"print(json.dumps(I.projects({SPECS!r})))"
FEW = HEAD + f"print(json.dumps([I.rebuilt(s) for s in {SPECS[:2]!r}]))"
LARAVEL = HEAD + "import subprocess, tempfile; d = tempfile.mkdtemp(); scen_laravel.build(d + '/repo', d + '/gh', boost=False); print(json.dumps([I.prepared(d, {'scenario': 'laravel'})['project'], subprocess.run(['git', '--git-dir', d + '/repo.remote.git', 'symbolic-ref', 'HEAD'], capture_output=True, text=True).stdout.strip()]))"
BASE = HEAD + "import subprocess, tempfile; d = tempfile.mkdtemp(); probe.setup_fixture({'scenario': 'e6-bulk'}, d + '/repo', d + '/gh'); print(json.dumps(subprocess.run(['git', '--git-dir', d + '/repo.remote.git', 'symbolic-ref', 'HEAD'], capture_output=True, text=True).stdout.strip()))"
RUN = {"exp": "e", "arm": "a", "scenario": "e6-bulk", "skills": "_t", "n": 1, "human": "none", "prompt": "x"}; ASK = {"id": "q", "n": 1, "exp": "e", "scenario": "e6-bulk", "prompt": "x", "mode": "end", "est": 0}
SESSION = HEAD + "os.makedirs(paths.H + '/skills/_t/implement-it'); open(paths.H + '/skills/_t/implement-it/SKILL.md', 'w').write('x')\n"
A_RUN = SESSION + f"rd, st = runner.run_one({RUN!r}); print(json.dumps(json.load(open(rd + '/meta.json'))['tested']['project'] if st == 'done' else st))"
A_REQUEST = SESSION + f"probe.one({ASK!r}, '_t'); print(json.dumps(json.load(open(paths.H + '/runs/e/_t/q-1/meta.json'))['tested']['project']))"
STARTED = HEAD + "campaign.child([sys.executable, '-c', 'import json, os; print(json.dumps({k: v for k, v in os.environ.items() if k.startswith(\"GIT_\")}))'])"


def on(env, code, home, root=REPO):
    """What `code` prints on that computer, or how it failed. `home`: where Sage keeps its fingerprints and runs."""
    seen = os.path.join(T, home + ".seen"); r = subprocess.run([sys.executable, "-B", "-c", f"ROOT = {root!r}\n" + code], cwd=T, env={**env, "AE_TEST_HOME": os.path.join(T, "sage", home), "SEEN": seen}, capture_output=True, text=True, timeout=300)
    try: return json.loads(r.stdout.splitlines()[-1]), (json.load(open(seen)) if os.path.exists(seen) else {})
    except (IndexError, ValueError): return (r.stdout + r.stderr)[-400:], {}


with cf.ThreadPoolExecutor(6) as ex:
    first = {n: ex.submit(on, env, ALL, "kept-" + n) for n, env in (("usual", USUAL), ("none", NONE), ("hostile", HOSTILE))}
    bare = {n: ex.submit(on, env, FEW, "bare-" + n, BARE) for n, env in (("usual", USUAL), ("hostile", HOSTILE))}
    alone = {}
    for i, (what, change) in enumerate([*((w, dict(config=c)) for w, c in FILES.items()), *((w, dict(files=[f])) for w, f in IGNORES.items()), *((w, dict(env=e.items())) for w, e in VARIABLES.items())]):
        env = computer(f"one{i}", **{"config": "[init]\n\tdefaultBranch = main\n", **change}); alone[what] = [ex.submit(on, env, FEW, f"one{i}-{k}", root) for k, root in (("own", REPO), ("bare", BARE))]
    laravel, base = ([ex.submit(on, env, code, f"{n}{i}") for i, env in enumerate((USUAL, HOSTILE))] for n, code in (("laravel", LARAVEL), ("base", BASE)))
    session = {w: ex.submit(on, HOSTILE, code, w.replace(" ", "-")) for w, code in (("an agent's run", A_RUN), ("an activation request", A_REQUEST))}; child = ex.submit(on, HOSTILE, STARTED, "child")
first, bare, session = ({k: f.result() for k, f in d.items()} for d in (first, bare, session)); usual = first["usual"][0]
built = lambda x: isinstance(x, dict) and all("project" in v for v in x.values())
stamp = lambda n: os.stat(os.path.join(T, "sage", "kept-" + n, "results", "projects.json")).st_mtime_ns
before = {n: stamp(n) for n in ("usual", "hostile")}; swapped = {"usual": on(HOSTILE, ALL, "kept-usual")[0], "hostile": on(USUAL, ALL, "kept-hostile")[0]}

describe("The same project on every computer")
it(built(usual) and len(usual) == len(SPECS), "a usual computer builds all of them", usual)
for n, what in (("none", "one without any Git setting"), ("hostile", "a hostile one")): it(first[n][0] == usual, f"{what} gives the same fingerprints", (usual, first[n][0]))
few = [usual[k] for k in list(usual)[:2]] if isinstance(usual, dict) else None
for what, (own, _) in alone.items(): it(own.result()[0] == few, f"so does one with only {what}", own.result()[0])

describe("Without the isolation, those settings do harm", "planted")
it(bare["usual"][0] == few, "the usual computer still gives the same", bare["usual"][0], kind=""); it(bare["hostile"][0] != few, "the hostile one", bare["hostile"][0])
for what, (_, b) in alone.items():
    if what != "another default branch": it(b.result()[0] != few, what, b.result()[0])
it(alone["another default branch"][1].result()[0] == few, "another default branch does none by itself, because every remote names its first branch", alone["another default branch"][1].result()[0], kind="")

describe("The first branch of a remote is main, whatever the computer calls it")
for what, found in (("the base project", [f.result()[0] for f in base]), ("the Laravel project, without Laravel Boost", [f.result()[0][1] for f in laravel])): it(found == ["refs/heads/main"] * 2, what, found)
a, b = (f.result()[0] for f in laravel); it(a == b and len(a[0]) == 12, "and the Laravel project has the same fingerprint on both computers", (a, b))

describe("Fingerprints kept on one computer are right on the other")
for n, x in swapped.items(): it(x == usual and stamp(n) == before[n], f"kept on the {n} one: used as they are, and equal to a new preparation", x)

describe("A run and a later rebuild agree, and the agent keeps the computer's Git settings")
key = next(iter(usual)) if isinstance(usual, dict) else ""; variables = {k: v for e in VARIABLES.values() for k, v in e.items()}
for what, (project, seen) in session.items():
    it(isinstance(usual, dict) and project == usual[key]["project"], f"{what} on the hostile computer records the project that the usual one rebuilds", project)
    it(seen.get("env") == variables and [seen["branch"], seen["signing"], seen["program"]] == ["master", "true", "/usr/bin/false"], f"{what}: the session sees the computer's settings, and none of Sage's", seen)
it(child.result()[0] == variables, "so does the process that `./sage run` starts, which sets them aside itself", child.result()[0])

describe("Nothing keeps working on a test project once its command has ended")
quiet = os.path.join(T, "quiet"); os.mkdir(quiet)
for c in (["init", "-q"], ["init", "-q", "--bare", "remote.git"]): subprocess.run(["git", *c], cwd=quiet, check=True)
tell = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=quiet, env={**os.environ, "GIT_TRACE": "1"}, check=True, capture_output=True, text=True).stderr
said = {"a commit": tell("commit", "-q", "--allow-empty", "-m", "x"), "a fetch": tell("fetch", "-q", "."), "a push": tell("push", "-q", "remote.git", "HEAD:refs/heads/main")}
loud = tell("-c", "maintenance.auto=true", "commit", "-q", "--allow-empty", "-m", "y")
for what, trace in said.items(): it("trace:" in trace and "git maintenance" not in trace, f"{what} starts no maintenance in the background", trace)
it("git maintenance" in loud, "it would with Git's usual setting", loud, kind="planted")
shutil.rmtree(T, ignore_errors=True); finish()

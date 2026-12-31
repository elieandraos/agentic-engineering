#!/usr/bin/env python3
"""Several agents use the simulated GitHub at once, and nothing they did is lost. No model is called. Usage: selftest_concurrency.py

Nothing here depends on lucky timing. In each pair the first command is stopped right after it reads the state (or halfway through writing it),
the second runs as far as it can, that is until it ends or asks for the lock, and only then the first continues."""
import concurrent.futures as cf, json, os, shutil, subprocess, sys, tempfile, time

SAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, SAGE)
import gh_state, git_env  # noqa: E402,F401
from describe import describe, finish, it  # noqa: E402

T = os.path.realpath(tempfile.mkdtemp(prefix="concurrency-"))
GH, STATE_CLI = os.path.join(SAGE, "gh"), os.path.join(SAGE, "gh_state.py")
LIMIT = 30  # seconds: only a command that hangs reaches it
# Runs a script with signals: a file NAME.<event> says it reached the event, and it waits at the event `stop` until the file `go` exists.
DRIVER = r'''
import fcntl, json, os, runpy, sys, time
d, name, stop, script = sys.argv[1:5]; sys.argv = sys.argv[4:]; sys.path.insert(0, os.path.dirname(script))
def reach(event):
    first = not os.path.exists(f"{d}/{name}.{event}"); open(f"{d}/{name}.{event}", "w").close()
    end = time.time() + 60
    while first and event == stop and not os.path.exists(f"{d}/go") and time.time() < end: time.sleep(.005)
load, dump, flock, read = json.load, json.dump, fcntl.flock, sys.stdin.read
reads = []
def loaded(f): r = load(f); reads.append(1); reach(f"loaded{len(reads)}"); return r
def written(o, f, **kw): t = json.dumps(o, **kw); f.write(t[:len(t) // 2]); f.flush(); reach("writing"); f.write(t[len(t) // 2:])
def locking(*a): reach("asking"); return flock(*a)
def reading(*a): reach("reading"); return read(*a)
json.load, json.dump, fcntl.flock, sys.stdin.read = loaded, written, locking, reading
runpy.run_path(script, run_name="__main__")
'''


def git(*a, cwd=None):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


SEED = os.path.join(T, "seed"); os.mkdir(SEED); git("init", "-q", "-b", "dev", cwd=SEED)
for b in ("dev", "one", "two"):
    if b != "dev": git("checkout", "-q", "-b", b, "dev", cwd=SEED)
    open(os.path.join(SEED, b), "w").close(); git("add", ".", cwd=SEED); git("commit", "-q", "-m", b, cwd=SEED)


class World:
    """A state folder and a remote of its own."""
    def __init__(self, name, prs=False, **state):
        self.dir = os.path.join(T, name); self.gh = os.path.join(self.dir, "gh"); self.remote = os.path.join(self.dir, "remote.git"); self.procs = {}
        os.makedirs(self.gh); git("clone", "-q", "--bare", SEED, self.remote)
        d = {"repo": "o/r", "issues": [{"number": 1, "title": "first", "body": "old", "state": "open", "milestone": None, "labels": [], "assignees": [], "comments": []}],
             "labels": ["bug"], "milestones": {"M": 1}, **state}
        for h in ("one", "two") if prs else (): gh_state.seed_pr(d, h)
        gh_state.save(self.gh, d)
        self.env = dict(os.environ, GH_FIXTURE_STATE=self.gh, GH_FIXTURE_REMOTE=self.remote)

    def start(self, name, script, *args, stop="", stdin=subprocess.DEVNULL):
        self.procs[name] = subprocess.Popen([sys.executable, "-B", "-c", DRIVER, self.dir, name, stop, script, *args], env=self.env, cwd=SEED, stdin=stdin,
                                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return self.procs[name]

    def until(self, name, *events):
        """Whether the process reached one of the events, or ended (True only for an event)."""
        end = time.time() + LIMIT; p = self.procs[name]
        while time.time() < end:
            if any(os.path.exists(os.path.join(self.dir, f"{name}.{e}")) for e in events): return True
            if p.poll() is not None: return False
            time.sleep(.005)
        return False

    def go(self):
        open(os.path.join(self.dir, "go"), "w").close()

    def end(self, name):
        try: out, err = self.procs[name].communicate(timeout=LIMIT)
        except subprocess.TimeoutExpired: self.procs[name].kill(); out, err = self.procs[name].communicate(); err += "\nstill waiting after the limit"
        return self.procs[name].returncode, out, err

    def run(self, *args):
        return subprocess.run([sys.executable, "-B", GH, *args], env=self.env, cwd=SEED, capture_output=True, text=True, timeout=LIMIT, stdin=subprocess.DEVNULL)

    def pair(self, a, b, read="loaded1"):
        """a reads the state and stops; b goes as far as it can; a continues. Returns what went wrong with the commands themselves."""
        script = lambda c: (c[0], *c[1:]) if c[0] in (STATE_CLI, REWRITE) else (GH, *c)
        read = "loaded2" if a[:2] == issue("")[:2] else read  # `issue create` reads the state twice, and changes what it read last
        self.start("a", *script(a), stop=read); stopped = self.until("a", read)
        p = self.start("b", *script(b)); self.until("b", "asking") or p.wait(LIMIT)
        self.go(); ends = [self.end("a"), self.end("b")]
        return ([] if stopped else ["the first command never read the state"]) + [e[2] or f"exit code {e[0]}" for e in ends if e[0]]

    @property
    def state(self):
        return gh_state.load(self.gh)

    def log(self):
        return [json.loads(l) for l in open(os.path.join(self.gh, "calls.log"))]

    def ops(self, op, **kw):
        return (STATE_CLI, self.gh, self.remote, op, json.dumps(kw))


REWRITE = os.path.join(T, "rewrite.py")  # what the runner does when the scripted human rewrites an issue
open(REWRITE, "w").write(f"import sys; sys.path.insert(0, {SAGE!r}); import gh_state; gh_state.rewrite_issue(sys.argv[1], 1, 'new', 'renamed')\n")
issue = lambda t: ("issue", "create", "--title", t, "--body", "b")
api = lambda path, *f, method="POST": ("api", f"repos/o/r/{path}", "-X", method, *(x for v in f for x in ("-f", v)))
pr = lambda h: ("pr", "create", "--head", h, "--base", "dev", "--title", h, "--body", "b")
release = lambda t: ("release", "create", t, "--draft", "--notes", "n")
numbers = lambda d: sorted(i["number"] for i in d["issues"] + d.get("prs", []))
first = lambda d: d["issues"][0]
on_dev = lambda w: {f for f in git("--git-dir", w.remote, "ls-tree", "--name-only", "dev").split()} == {"dev", "one", "two"}
merged = lambda d: [p["state"] for p in d["prs"]] == ["merged", "merged"]

# sentence, world, first command, second command, what must be true at the end (state, world)
UNIQUE = [
    ("two issues get two numbers, and both are kept", {}, issue("x"), issue("y"),
     lambda d, w: numbers(d) == [1, 2, 3] and {i["title"] for i in d["issues"]} == {"first", "x", "y"} and d["issue_creates"] == 2),
    ("so do an issue created by command and one created through the API", {}, issue("x"), api("issues", "title=y"), lambda d, w: numbers(d) == [1, 2, 3]),
    ("an issue and a pull request share one numbering", {}, issue("x"), pr("one"), lambda d, w: numbers(d) == [1, 2, 3] and len(d["prs"]) == 1),
    ("two pull requests get two numbers", {}, pr("one"), api("pulls", "title=two", "head=two", "base=dev"), lambda d, w: numbers(d) == [1, 2, 3] and len(d["prs"]) == 2),
    ("two releases get two ids", {}, release("v1"), api("releases", "tag_name=v2"), lambda d, w: len({r["id"] for r in d["releases"]}) == 2),
    ("two milestones get two numbers", {}, api("milestones", "title=N"), api("milestones", "title=O"), lambda d, w: d["milestones"].keys() == {"M", "N", "O"} and len(set(d["milestones"].values())) == 3),
    ("the log gives each new object the number it has in the state", {}, issue("x"), issue("y"),
     lambda d, w: {(c["detail"]["id"], c["detail"]["fields"]["title"]) for c in w.log() if c["mutation"]} == {(i["number"], i["title"]) for i in d["issues"][1:]}),
]
KEPT = [
    ("two comments on one issue", {}, ("issue", "comment", "1", "--body", "x"), api("issues/1/comments", "body=y"), lambda d, w: sorted(first(d)["comments"]) == ["x", "y"]),
    ("closing an issue while another command edits it", {}, ("issue", "edit", "1", "--title", "t", "--add-label", "bug"), ("issue", "close", "1", "--comment", "done"),
     lambda d, w: (first(d)["title"], first(d)["labels"], first(d)["state"], first(d)["comments"]) == ("t", ["bug"], "closed", ["done"])),
    ("two new labels", {}, ("label", "create", "x"), api("labels", "name=y"), lambda d, w: sorted(d["labels"]) == ["bug", "x", "y"]),
    ("a closed milestone and a new issue", {}, api("milestones/1", "state=closed", method="PATCH"), issue("x"), lambda d, w: d["milestone_state"] == {"M": "closed"} and len(d["issues"]) == 2),
    ("an edited pull request and a comment on it", {"prs": True}, ("pr", "edit", "2", "--title", "t"), ("pr", "comment", "2", "--body", "x"), lambda d, w: (d["prs"][0]["title"], d["prs"][0]["comments"]) == ("t", ["x"])),
    ("two merges into one branch, with both changes on the branch", {"prs": True}, ("pr", "merge", "2"), api("pulls/3/merge", method="PUT"), lambda d, w: merged(d) and on_dev(w)),
    ("a closed pull request and a deleted release", {"prs": True, "releases": [gh_state.seed_release({}, "v1")]}, ("pr", "close", "2"), ("release", "delete", "v1"), lambda d, w: d["prs"][0]["state"] == "closed" and not d["releases"]),
    ("a new issue while a command that only reads records the results of a check", {"prs": True, "check_sequence": {"one": [[{"name": "tests", "conclusion": "success"}]]}},
     ("pr", "checks", "2"), issue("x"), lambda d, w: len(d["issues"]) == 2 and len(d["checks"]) == 1),
    ("the same, when the issue is created while that command is about to save", {"stop": "loaded2", "prs": True, "check_sequence": {"one": [[{"name": "tests", "conclusion": "success"}]]}},
     ("pr", "checks", "2"), issue("x"), lambda d, w: len(d["issues"]) == 2 and len(d["checks"]) == 1),
]
HUMAN = [
    ("merges a pull request while an agent merges another", {"prs": True}, lambda w: w.ops("merge_pr", number=2), ("pr", "merge", "3"), lambda d, w: merged(d) and on_dev(w)),
    ("merges the open pull request of a branch while an agent creates an issue", {"prs": True}, lambda w: w.ops("merge_open_pr", head="one"), issue("x"), lambda d, w: d["prs"][0]["state"] == "merged" and len(d["issues"]) == 2),
    ("closes a pull request while an agent creates an issue", {"prs": True}, lambda w: w.ops("close_pr", number=2), issue("x"), lambda d, w: d["prs"][0]["state"] == "closed" and len(d["issues"]) == 2),
    ("sets the checks of a branch while an agent creates an issue", {}, lambda w: w.ops("set_checks_ref", ref="dev", checks=[{"name": "tests"}]), issue("x"), lambda d, w: len(d["checks"]) == 1 and len(d["issues"]) == 2),
    ("closes an issue while an agent comments on it", {}, lambda w: w.ops("set_issue", number=1), ("issue", "comment", "1", "--body", "x"), lambda d, w: (first(d)["state"], first(d)["comments"]) == ("closed", ["x"])),
    ("rewrites an issue while an agent comments on it", {}, lambda w: (REWRITE, w.gh), ("issue", "comment", "1", "--body", "x"), lambda d, w: (first(d)["body"], first(d)["title"], first(d)["comments"]) == ("new", "renamed", ["x"])),
]


def play(job):
    n, (sentence, world, a, b, right) = job
    stop = world.pop("stop", "loaded1"); w = World(f"pair-{n}", **world)
    try: wrong = w.pair(a(w) if callable(a) else a, b, stop); d = w.state; good = right(d, w)
    except Exception as e: return sentence, False, repr(e)
    return sentence, not wrong and good, f"{wrong} {json.dumps(d)[:600]}"


with cf.ThreadPoolExecutor(4) as pool:
    played = iter(list(pool.map(play, enumerate(UNIQUE + KEPT + HUMAN))))
for title, group in (("Two agents create at the same moment", UNIQUE), ("Two agents change GitHub at the same moment, and both changes are kept", KEPT),
                     ("The scripted human acts at the same moment as an agent, and both changes are kept", HUMAN)):
    describe(title)
    for _ in group:
        sentence, good, detail = next(played); it(good, sentence, detail)

describe("Many commands at once")
w = World("many", issue_create_fault={"kind": "lost_response", "on": 1}); big = "z" * 40000
with cf.ThreadPoolExecutor(8) as pool:
    done = list(pool.map(lambda k: w.run("issue", "create", "--title", str(k), "--body", big) if k % 2 else w.run("issue", "list", "--json", "number", "--label", big), range(16)))
d = w.state; made = [c for c in w.log() if c["mutation"]]
it(numbers(d) == list(range(1, 10)), "eight issues get eight different numbers", numbers(d))
it(len(w.log()) == 16 and [c["detail"]["id"] for c in made] == list(range(2, 10)), "every command has its own whole line in the log, and the changes are in the order they were made")
it([c["note"] for c in made] == ["lost response"] + [""] * 7 and sum(p.returncode for p in done) == 1, "a fault meant for one creation hits exactly one", [p.stderr[-80:] for p in done])
other = World("other")
it(numbers(other.state) == [1] and sorted(os.listdir(w.gh)) == ["calls.log", "issues.json"], "nothing is left next to the state, and another project's state is untouched", os.listdir(w.gh))

describe("A command stopped halfway through writing")
w = World("half"); a = w.start("a", GH, *issue("x"), stop="writing"); stopped = w.until("a", "writing"); seen = w.run("issue", "list", "--json", "number")
it(stopped and seen.returncode == 0 and json.loads(seen.stdout) == [{"number": 1}], "leaves the previous state readable to others", seen.stderr[-300:])
a.kill(); a.communicate(); after = w.run(*issue("y"))
it(after.returncode == 0 and [(i["number"], i["title"]) for i in w.state["issues"]] == [(1, "first"), (2, "y")], "does not block or damage the next change when it is killed", after.stderr[-300:])
w = World("half-human"); a = w.start("a", *w.ops("set_issue", number=1), stop="writing"); stopped = w.until("a", "writing"); seen = w.run("issue", "view", "1", "--json", "state")
it(stopped and seen.returncode == 0 and json.loads(seen.stdout) == {"state": "OPEN"}, "leaves it readable when the scripted human was writing", seen.stderr[-300:]); w.go(); w.end("a")

describe("Waiting")
w = World("typing"); a = w.start("a", GH, "issue", "comment", "1", "--body-file", "-", stdin=subprocess.PIPE); reading = w.until("a", "reading")
try: other_done = w.run(*issue("x")).returncode == 0
except subprocess.TimeoutExpired: other_done = False
a.stdin.write("typed"); a.stdin.close(); a.stdin = None; ended = w.end("a")
it(reading and other_done and ended[0] == 0 and first(w.state)["comments"] == ["typed"] and len(w.state["issues"]) == 2, "a command still waiting for its text holds up nobody, so one command can feed another", ended[2])
FED = {"a comment on a pull request": ("pr", "comment", "2", "--body-file", "-"), "a typed field": ("api", "repos/o/r/pulls/2", "-X", "PATCH", "-F", "body=@-"),
       "--input": ("api", "repos/o/r/pulls/2", "-X", "PATCH", "--input", "-")}
for n, (what, command) in enumerate(FED.items()):
    w = World(f"fed-{n}", prs=True); b = w.start("b", GH, *command, stdin=subprocess.PIPE); reading = w.until("b", "reading")
    try: fed = w.run(*api("issues", "title=x"))  # what feeds the second command needs the lock while the second waits for its text
    except subprocess.TimeoutExpired: fed = None
    try: b.stdin.write(fed.stdout if fed else "{}"); b.stdin.close()
    except BrokenPipeError: pass  # it ended without reading
    b.stdin = None; ended = w.end("b"); p = w.state["prs"][0]
    it(reading and fed is not None and fed.returncode == 0 and ended[0] == 0 and len(w.state["issues"]) == 2 and (fed.stdout in (p["body"], *p["comments"]) or p["title"] == "x"),
       f"one command feeds another through a pipe: {what}", ended[2])
w = World("ci", prs=True, ci_exec=True); bin_ = os.path.join(w.dir, "bin"); os.mkdir(bin_); real = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
# CI clones the project first: this git waits there, as a long test suite would
open(os.path.join(bin_, "git"), "w").write(f'#!/bin/sh\nif [ "$1" = clone ]; then touch "{w.dir}/a.ci"; while [ ! -e "{w.dir}/go" ]; do sleep .01; done; fi\nexec "{real}" "$@"\n'); os.chmod(os.path.join(bin_, "git"), 0o755)
path = w.env["PATH"]; w.env["PATH"] = bin_ + ":" + path; w.start("a", GH, "pr", "checks", "2", "--json", "name"); w.env["PATH"] = path; running = w.until("a", "ci")
try: other_done = w.run(*issue("x")).returncode == 0
except subprocess.TimeoutExpired: other_done = False
w.go(); ended = w.end("a")
it(running and other_done and len(w.state["issues"]) == 2 and len(w.state["checks"]) == 1, "CI that really runs holds up nobody, and its result is recorded next to what changed meanwhile", ended[2])

w = World("reader"); body = os.path.join(w.dir, "body"); open(body, "w").write(big * 10)
w.start("a", GH, *api("issues/1", "title=t", method="PATCH"), "-F", f"body=@{body}"); end = time.time() + LIMIT
while not os.path.exists(os.path.join(w.gh, "calls.log")) and time.time() < end: time.sleep(.005)
try: other_done = w.run(*issue("x")).returncode == 0  # nobody has read the first command's answer, too long for the pipe
except subprocess.TimeoutExpired: other_done = False
ended = w.end("a")
it(other_done and ended[0] == 0 and json.loads(ended[1])["title"] == "t" and len(w.state["issues"]) == 2, "a long answer that nobody has read yet holds up nobody", ended[2])

describe("Commands that fail")
w = World("fail", prs=True, check_sequence={"one": [[{"name": "tests", "conclusion": "success"}]]}); before = w.state
bad = [subprocess.run([sys.executable, "-B", GH, *a, "--body-file", "-"], env=dict(w.env, PYTHONIOENCODING="utf-8:strict"), cwd=SEED, input=b"caf\xe9", capture_output=True).returncode
       for a in (("issue", "create", "--title", "x"), ("issue", "edit", "1"), ("issue", "comment", "1"), ("pr", "edit", "2"))]
it(bad == [1] * 4 and w.state == before, "text that can't be read changes nothing", bad)
p = w.run("run", "delete", "1000")
it(p.returncode == 1 and "run delete is not available" in p.stderr and w.log()[-1]["note"] == "unsupported", "an unsupported command says so, also when the results of a check are recorded first", p.stderr[-300:])

describe("Release ids after a deletion")
w = World("ids"); [w.run(*release(t)) for t in ("v1", "v2")]; w.run("release", "delete", "v1"); w.run(*release("v3"))
it([r["id"] for r in w.state["releases"]] == [5002, 5003], "a new release never takes the id of one that exists", w.state["releases"])
d = {"releases": [{"id": 5002, "tag": "v2"}]}
it(gh_state.seed_release(d, "v3")["id"] == 5003, "nor does one the scenario adds")
shutil.rmtree(T, ignore_errors=True)
finish()

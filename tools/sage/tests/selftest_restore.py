#!/usr/bin/env python3
"""A run restored to another folder: its recorded paths are read as the folder it is in now, and it is refused where scoring would still be
wrong. Real Git worktrees, no model call. Usage: selftest_restore.py"""
import json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import H  # noqa: E402
import results, runner, transcripts  # noqa: E402
from describe import describe, finish, it  # noqa: E402

T = os.path.realpath(tempfile.mkdtemp(prefix="restore-")); os.makedirs(os.path.join(H, "skills", "kept"), exist_ok=True)
git = lambda repo, *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo, check=True, capture_output=True, text=True).stdout


def run(name, recorded=None, skills="kept"):
    """A finished run whose agent edited one file; `recorded` is the folder its transcript names (default: where it is)."""
    rd = os.path.join(T, name); repo = os.path.join(rd, "repo"); os.makedirs(repo); at = (recorded or rd) + "/repo"
    git(repo, "init", "-q", "-b", "dev"); git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    git(repo, "init", "-q", "--bare", repo + ".remote.git"); git(repo, "remote", "add", "origin", repo + ".remote.git"); git(repo, "push", "-q", "origin", "dev")
    json.dump({"spec": {"skills": skills}, "skills_hash": runner.skills_hash(os.path.join(H, "skills", skills))}, open(os.path.join(rd, "meta.json"), "w"))
    edit = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": at + "/a.py"}}]}}
    open(os.path.join(rd, "turn-1.jsonl"), "w").write("\n".join(map(json.dumps, [{"type": "system", "subtype": "init", "cwd": at}, edit])) + "\n")
    return rd


pushed = lambda rd: git(rd + "/repo", *transcripts.origin(rd), "ls-remote", "origin", "dev").split()[:1] == git(rd + "/repo", "rev-parse", "HEAD").split()
edited = lambda rd: [b["input"]["file_path"] for _, kind, b in transcripts.events(rd) if kind == "tool_use"]

describe("A run that was never moved")
a = run("a")
it(transcripts.recorded_in(a) is None and list(transcripts.lines(a, a + "/turn-1.jsonl")) == list(open(a + "/turn-1.jsonl")), "its files are read exactly as they were recorded")
it(transcripts.origin(a) == [] and pushed(a), "its remote is read exactly as it was recorded")
it(results.unscorable(a) == "", "it can be scored", results.unscorable(a))

describe("A run restored to another folder")
b = run("b"); old = b; b = os.path.join(T, "elsewhere", "b"); shutil.move(old, b)
it(transcripts.recorded_in(b) == old and edited(b) == [b + "/repo/a.py"], "the agent's edits are found in the folder it is in now", edited(b))
it(pushed(b), "what it pushed is found in the folder it is in now")
it(results.unscorable(b) == "", "it can be scored", results.unscorable(b))

describe("A run that would be scored wrongly is refused")
c = run("c", skills="lost")
it("lost" in results.unscorable(c), "the skills it used are missing", results.unscorable(c))
d = run("d"); git(d + "/repo", "worktree", "add", "-q", d + "/issue-1"); old = d; d = os.path.join(T, "elsewhere", "d"); shutil.move(old, d)
it("worktrees" in results.unscorable(d), "its Git worktrees point to the old folder", results.unscorable(d))
git(d + "/repo", "worktree", "repair", d + "/issue-1")
it(results.unscorable(d) == "" and git(d + "/issue-1", "status", "--porcelain") == "", "once they are repaired, it is accepted", results.unscorable(d))
e = run("e", recorded="/Users/someone/runs/e")
it("temporary" in results.unscorable(e), "it was restored under a temporary folder", results.unscorable(e))
try: results.contracts_of(c, fresh=True); refused = False
except results.Unscorable: refused = True
it(refused and not os.path.exists(c + "/score.suite.json"), "a refused run leaves no score behind")

describe("Runs that shared a temporary file are refused, and nothing is left for the next run to find")
import shared_temp  # noqa: E402
shared_temp.ROOT = os.path.join(T, "tmp"); os.makedirs(shared_temp.ROOT)


def used(name, *steps):
    """A finished run whose commands ran at the given seconds."""
    rd = run(name); at = lambda s: f"2026-01-01T00:00:{s:02d}.000Z"
    with open(os.path.join(rd, "turn-1.jsonl"), "a") as f:
        for i, (a, z, c) in enumerate(steps):
            for o in ({"type": "assistant", "timestamp": at(a), "message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"command": c}}]}},
                      {"type": "user", "timestamp": at(z), "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": ""}]}}): f.write(json.dumps(o) + "\n")
    return rd


f1 = used("f1", (1, 2, "cat > /tmp/issue/body.md <<E"), (9, 10, "diff live /tmp/issue/body.md")); f2 = used("f2", (5, 6, "cat > /private/tmp/issue/body.md <<E"))
open(f1 + "/turn-1.jsonl", "a").write(json.dumps({"type": "system", "subtype": "permission_denied", "tool_use_id": "t9", "message": "This Bash command contains multiple operations."}) + "\n")
f3 = used("f3", (20, 21, "cat > /tmp/issue/body.md <<E")); f4 = used("f4", (3, 4, "d=$(mktemp -d /tmp/x.XXXX); ls /tmp/claude-501/s; cat $T/tmp/issue/body.md"))
os.makedirs(os.path.join(shared_temp.ROOT, "issue")); open(os.path.join(shared_temp.ROOT, "issue", "body.md"), "w").write("left")
bad = shared_temp.settle([f1, f2, f3, f4], {"mine"})
it(set(bad) == {f1, f2}, "one run writes a file while another is between writing and reading it: both are marked, a refused command among their events or not", bad)
it("at the same time as" in results.unscorable(f1) and results.unscorable(f3) == "", "the marked runs are refused; a run that used the path later is scored", results.unscorable(f1))
it(f4 not in bad, "a mktemp template and the runtime's own folder are not shared files")
it(not os.listdir(shared_temp.ROOT) and any(os.path.exists(os.path.join(r, "left-in-tmp/issue/body.md")) for r in (f1, f2, f3)), "what the runs left behind is moved into a run, not deleted")
late = lambda *cs: [used(f"l{abs(hash(cs))}-{i}", (i * 10, i * 10 + 1, c)) for i, c in enumerate(cs)]
def doubted(*cs): rds = late(*cs); bad = shared_temp.clashes(rds); return [i for i, r in enumerate(rds) if r in bad]
it(doubted("echo a > /tmp/s/b.md", "cat /tmp/s/b.md") == [1] and doubted("echo a > /tmp/s/b.md", "cat /tmp/s/*.md") == [1] and doubted("echo a > /tmp/s/b.md", "echo c >> /tmp/s/b.md") == [1],
   "a run that reads, lists or adds to what an earlier run wrote is marked, though they never used it at the same time; the earlier one is not")
it(doubted("echo a > /tmp/s/b.md", "echo c > /tmp/s/b.md; cat /tmp/s/b.md") == [] and doubted("mkdir -p /tmp/s", "rm -rf /tmp/s && mkdir /tmp/s && ls /tmp/s") == [], "one that first wrote or removed that path itself is not")
it(doubted("echo a > /tmp/s/b.md", "cat /tmp/s/b.md > /tmp/s/b.md") == [1] and doubted("echo a > /tmp/s/b.md", "cat /tmp/s/b.md.old /tmp/t/b.md") == [], "the order inside the command counts, and a path that only looks alike is another path")
A = "echo a > /tmp/s/b.md"
missed = [c for c in ("echo c > /tmp/s/$n.md; cat /tmp/s/*.md", "rm -f /tmp/s/*.txt; cat /tmp/s/*", "cat /tmp/s/b*", "cat /tmp/*/b.md", "grep -r x /tmp", "[ -s out ] && echo c > /tmp/s/b.md; cat /tmp/s/b.md", "ls /tmp/s/") if doubted(A, c) != [1]]
it(not missed, "a pattern, a variable, the whole of /tmp and a write that may not happen can all have read it", missed)
wasted = [c for c in ("mkdir -p /tmp/s; echo c > /tmp/s/own.md; cat /tmp/s/own.md", "rm -rf /tmp/s && mkdir /tmp/s && cp x /tmp/s/b.md && cat /tmp/s/b.md", "rm -f /tmp/a /tmp/s/b.md; cat /tmp/s/b.md", "make &> /tmp/s/b.md; cat /tmp/s/b.md", "make | tee /tmp/s/b.md; cat /tmp/s/b.md", "cd /tmp && ls") if doubted(A, c)]
it(not wasted, "making the folder, or writing or removing the path in any of the usual ways, reads nothing foreign", wasted)
def after(*mine, error=None, **more):
    """Whether a run that did these things after another had written the file is marked."""
    o, r = used(f"o{abs(hash((mine, error, *more)))}", (0, 1, A)), used(f"r{abs(hash((mine, error, *more)))}", *((i * 10, i * 10 + 1, c) for i, c in enumerate(mine, 1)))
    L = [json.loads(l) for l in open(r + "/turn-1.jsonl")]; calls = [b for x in L for b in (x.get("message") or {}).get("content") or [] if isinstance(b, dict)]
    if error is not None: next(b for b in calls if b["type"] == "tool_result").update(is_error=True, content=error)
    next(b for b in calls if b.get("id") == "t0")["input"].update(more); open(r + "/turn-1.jsonl", "w").write("\n".join(map(json.dumps, L)) + "\n")
    return list(shared_temp.clashes([o, r])) == [r]
NEW, SEE = "echo NEW > /tmp/s/b.md", "cat /tmp/s/b.md"
it(after("false && " + NEW, SEE, error="Exit code 1") and after("false && " + NEW + "; true", SEE) and doubted(A, f"false && {NEW}; {SEE}") == [1] and doubted(A, f"false && rm /tmp/s/b.md; {SEE}") == [1], "an overwrite or removal that was only attempted leaves the other run's file: reading it then is marked")
it(all(after(c, SEE, error="Exit code 1") and doubted(A, f"{c}\n{SEE}") == [1] for c in (f"false && \\\n{NEW}", f"false &&\n{NEW}")), "the same where the chain goes on in the next line")
missed = [c for c in (f"if false; then\n{NEW}\nfi", f"for x in $none; do\n{NEW}\ndone", f"case a in\nb) {NEW};;\nesac", f"set -e; false; {NEW}", f"exit 0; {NEW}", f"(false && {NEW})", f"f() {{\n{NEW}\n}}", f'bash -c "false && {NEW}"; true', f"true || {NEW}") if not (after(c, SEE) and doubted(A, f"{c}\n{SEE}") == [1])]
it(not missed, "the same in any form that may skip the write", missed)
it(after(NEW, SEE, error="Permission to use Bash has been denied.") and after(NEW, SEE, run_in_background=True), "a command that was refused, or only started, wrote nothing certain")
it(not after("cd x && " + NEW, SEE) and not after(NEW, SEE, error="Exit code 1") and doubted(A, f"cd x && {NEW} && {SEE}") == [] and not after("cd x && cat > /tmp/s/b.md <<'E'\nif a && b\nE", SEE) and not after("if true; then ls; fi\n" + NEW, SEE) and not after('echo "a; b" > /tmp/s/b.md', SEE),
   "a write that certainly happened makes the file its own: a chain that succeeded, one before the failure, a read in the same chain")
r1, r2 = used("r1", (5, 6, A)), used("r2", (0, 1, "rm -rf /tmp/s"), (10, 11, "cat /tmp/s/b.md")); it(set(shared_temp.clashes([r1, r2])) == {r2}, "what it removed can have been written again by another run since")
g1, g2 = used("g1", (1, 2, A)), run("g2"); open(g2 + "/turn-1.jsonl", "a").write(json.dumps({"type": "assistant", "timestamp": "2026-01-01T00:00:09.000Z", "message": {"content": [{"type": "tool_use", "id": "s", "name": "Grep", "input": {"pattern": "x", "path": "/tmp/s"}}]}}) + "\n")
os.remove(g1 + "/meta.json"); it(set(shared_temp.settle([g1, g2], set())) == {g2} and not os.path.exists(g1 + "/meta.json"), "a search tool reads too, and a run that was cut short can have left the file")
first = shared_temp.alone(T, "one"); it(not isinstance(first, str) and shared_temp.alone(T, "two") == "one", "a second experiment can't start while one runs, and is told which")
first.close(); again = shared_temp.alone(T, "two"); it(not isinstance(again, str), "it can once the first has ended"); again.close()
f5 = used("f5", (30, 31, "cat /tmp/issue/body.md")); it("before the run" in shared_temp.settle([f5], {"issue"}).get(f5, ""), "a run that used a path already there is marked")
describe("What the project's files were after a turn is known, or the run is refused")
import runner  # noqa: E402
sp = {"exp": "late", "arm": "a", "scenario": "x", "n": 1, "skills": "s"}; there = runner.folder(sp); os.makedirs(there); json.dump([sp], open(T + "/specs.json", "w")); was = sys.argv, runner.stay_awake
def went_on(): raise SystemExit("it went on")
sys.argv, runner.stay_awake = ["runner.py", T + "/specs.json"], went_on; first = shared_temp.alone(runner.H, "early")
try: runner.main()
except SystemExit as e: said = str(e)
first.close(); sys.argv, runner.stay_awake = was; shutil.rmtree(there); it("early is still running" in said, "starting an experiment asks for the lock before anything else", said)
w = os.path.join(T, "w"); p = w + "/repo"; os.makedirs(p); git(p, "init", "-q"); git(p, "config", "user.name", "x"); git(p, "config", "user.email", "x@example.test")
open(p + "/a.py", "w").write("1\n"); git(p, "add", "-A"); git(p, "commit", "-qm", "x"); head = git(p, "rev-parse", "HEAD^{tree}").strip(); staged = git(p, "write-tree")
it(runner.content(p, w) == head, "unchanged files have the committed fingerprint"); open(p + "/a.py", "w").write("2\n"); changed = runner.content(p, w)
it(changed != head and git(p, "write-tree") == staged, "changed files have another, and the agent's index stays as it was")
def fails():
    try: runner.content(p, w); return ""
    except runner.Unreadable as e: return str(e)
os.makedirs(p + "/.claude/skills"); open(p + "/.claude/skills/x.md", "w").write("x\n"); seen = [runner.content(p, w)]; open(p + "/.git/info/exclude", "a").write(".claude\n"); seen.append(runner.content(p, w))
it(seen == [changed, changed], "the installed skills are no change to the project, whether it ignores .claude or not", seen)
os.mkdir(p + "/sub"); git(p + "/sub", "init", "-q"); why = fails(); now = runner.content_now(p, w); shutil.rmtree(p + "/sub")
it("git add" in why and now["content"] is None and why == now["content_error"], "a file Git can't add gives no fingerprint, not the committed one", (why, now))
open(w + "/content.index.lock", "w").close(); why = fails(); os.remove(w + "/content.index.lock"); it("git read-tree" in why, "a locked index gives none either", why)
it(runner.content(p, w) == changed, "once the cause is gone, the files have their fingerprint again")
g = run("g"); m = json.load(open(g + "/meta.json"))
def kept(first, *turns): json.dump(dict(m, content=first, turns=[dict(t, k=i) for i, t in enumerate(turns, 1)]), open(g + "/meta.json", "w")); return results.unscorable(g)
it("after turn 2" in kept("a", {"content": "a"}, {"content": None, "content_error": "`git add` failed"}) and "before the first turn" in kept("", {"content": "a"}) and "could not be read" not in kept("a", {"content": "b"}),
   "a run with a missing fingerprint is refused, with the turn and the reason; one that has them all is not")
describe("A session that did not end normally is not a finished run")
it(runner.ended({"rc": 0, "result_subtype": "success"}), "a session that answered")
it(not any(runner.ended(t) for t in ({"rc": -9, "result_subtype": None}, {"rc": "timeout", "result_subtype": None}, {"rc": 1, "result_subtype": "error_during_execution"}, {"rc": 0, "result_subtype": None})),
   "a session that was killed, timed out, failed or said nothing")
shutil.rmtree(T, ignore_errors=True)
finish()

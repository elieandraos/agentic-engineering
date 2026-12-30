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
f5 = used("f5", (30, 31, "cat /tmp/issue/body.md")); it("before the run" in shared_temp.settle([f5], {"issue"}).get(f5, ""), "a run that used a path already there is marked")
describe("A session that did not end normally is not a finished run")
import runner  # noqa: E402
it(runner.ended({"rc": 0, "result_subtype": "success"}), "a session that answered")
it(not any(runner.ended(t) for t in ({"rc": -9, "result_subtype": None}, {"rc": "timeout", "result_subtype": None}, {"rc": 1, "result_subtype": "error_during_execution"}, {"rc": 0, "result_subtype": None})),
   "a session that was killed, timed out, failed or said nothing")
shutil.rmtree(T, ignore_errors=True)
finish()

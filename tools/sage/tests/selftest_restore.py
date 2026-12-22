#!/usr/bin/env python3
"""A run restored to another folder: its recorded paths are read as the folder it is in now, and it is refused where scoring would still be
wrong. Real Git worktrees, no model call. Usage: selftest_restore.py"""
import json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import H  # noqa: E402
import results, transcripts  # noqa: E402
from describe import describe, finish, it  # noqa: E402

T = os.path.realpath(tempfile.mkdtemp(prefix="restore-")); os.makedirs(os.path.join(H, "skills", "kept"), exist_ok=True)
git = lambda repo, *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo, check=True, capture_output=True, text=True).stdout


def run(name, recorded=None, skills="kept"):
    """A finished run whose agent edited one file; `recorded` is the folder its transcript names (default: where it is)."""
    rd = os.path.join(T, name); repo = os.path.join(rd, "repo"); os.makedirs(repo); at = (recorded or rd) + "/repo"
    git(repo, "init", "-q", "-b", "dev"); git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    git(repo, "init", "-q", "--bare", repo + ".remote.git"); git(repo, "remote", "add", "origin", repo + ".remote.git"); git(repo, "push", "-q", "origin", "dev")
    json.dump({"spec": {"skills": skills}}, open(os.path.join(rd, "meta.json"), "w"))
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
shutil.rmtree(T, ignore_errors=True)
finish()

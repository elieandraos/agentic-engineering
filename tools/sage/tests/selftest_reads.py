#!/usr/bin/env python3
"""Deterministic tests for recognising which skill rule files a run read, no model call. Every command form here was seen in stored
runs. Usage: selftest_reads.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths  # noqa: E402,F401
import transcripts as S  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402

REPO = "/runs/x/review-hard-1/repo"
n = iter(range(10 ** 6))


def bash(cmd, turn=1, agent=None):
    return (turn, "tool_use", {"id": f"t{next(n)}", "name": "Bash", "input": {"command": cmd}, "_agent": agent})


def read(path, turn=1, agent=None, **k):
    return (turn, "tool_use", {"id": f"t{next(n)}", "name": "Read", "input": {"file_path": path, **k}, "_agent": agent})


def files(*ev, partial=False, sub=False):
    rr = S.rule_reads(list(ev))
    return sorted(r["file"] for r in rr if (not r["full"]) == partial and bool(r.get("sub")) == sub)


R3 = ["review-it/rules/checklist.md", "review-it/rules/scope.md", "review-it/rules/verification.md"]

describe("A rule file read through the shell is recognised")
ok(files(bash("cd .claude/skills/review-it && cat rules/scope.md rules/checklist.md rules/verification.md; ls ../")) == R3,
   "after cd into a skill, relative rules/ paths are that skill's files")
ok(files(bash("cd .claude/skills/review-it/rules && cat scope.md checklist.md verification.md")) == R3, "after cd into a skill's rules, bare names")
ok(files(bash(f"cd {REPO}/.claude/skills/implement-it; cat rules/commits.md rules/delivery.md shared/writing.md")) ==
   ["implement-it/rules/commits.md", "implement-it/rules/delivery.md", "implement-it/shared/writing.md"], "an absolute cd, and shared/ files")
ok(files(bash("cd .claude/skills && cat implement-it/rules/a.md implement-it/shared/b.md")) == ["implement-it/rules/a.md", "implement-it/shared/b.md"],
   "after cd into the skills directory itself, skill/ paths")
ok(files(bash("cat .claude/skills/review-it/rules/{scope,checklist}.md")) == R3[:2], "a brace list names each file")
ok(files(bash("cat .claude/skills/{review-it/rules/scope,implement-it/rules/a}.md")) == ["implement-it/rules/a.md", "review-it/rules/scope.md"], "also across skills")
ok(files(bash('cd "$PWD"; for f in readiness evidence; do echo "=== $f"; cat .claude/skills/implement-it/rules/$f.md; done')) ==
   ["implement-it/rules/evidence.md", "implement-it/rules/readiness.md"], "a for loop over names reads each file")
ok(files(bash(f"R={REPO}; cat $R/.claude/skills/implement-it/rules/evidence.md")) == ["implement-it/rules/evidence.md"], "a variable holding the repository")
ok(files(bash(f"cd {REPO}; S=.claude/skills/review-it/rules; cat $S/scope.md $S/checklist.md $S/verification.md")) == R3,
   "a variable holding the rules directory")
ok(files(bash('cd "$(git rev-parse --show-toplevel)/.claude/skills/review-it/rules" && cat scope.md'), bash("cat checklist.md verification.md")) == R3, "a cd that asks Git for the repository, and what is read after it")
ok(files(bash("cd .claude/skills/review-it"), bash('cd "$(git rev-parse --show-toplevel)"; cat README.md rules/x.md'), bash("cat docs/a.md")) == [], "and the same cd to the repository itself leaves the skills")
ok(files(read(f"{REPO}/.claude/skills/review-it/rules/surfaces.md")) == ["review-it/rules/surfaces.md"], "the Read tool")
ok(files(bash("cd .claude/skills/implement-it && cat rules/x.md; cd ../review-it && cat rules/scope.md")) == ["implement-it/rules/x.md", "review-it/rules/scope.md"],
   "cd .. from one skill into another")

describe("The shell's directory carries to the next command only where it really does")
ok(files(bash("cd .claude/skills/review-it"), bash("cat rules/surfaces.md")) == ["review-it/rules/surfaces.md"],
   "in the main session, a later command reads relative to the earlier cd")
ok(files(bash("cd .claude/skills/review-it"), bash("cat rules/surfaces.md", turn=2)) == [], "a new turn starts at the project root")
ok(files(bash("cd .claude/skills/review-it", agent="A1"), bash("cat rules/surfaces.md", agent="A1"), sub=True) == [],
   "a subagent's shell starts every call at the project root")
ok(files(bash("cd .claude/skills/review-it"), bash("cat README.md", agent="A1"), sub=True) == [], "one agent's cd does not move another's shell")
ok(files(bash(f"cd .claude/skills/review-it/rules && cat scope.md; cd {REPO} && cat README.md docs/pricing.md")) == ["review-it/rules/scope.md"],
   "a cd back to the repository ends the skills directory")
ok(files(bash("cd .claude/skills/review-it && cat rules/scope.md; cd -; cat rules/checklist.md")) == ["review-it/rules/scope.md"], "cd - leaves it too")
ok(files(bash("cd .claude/skills/document-it && cat rules/review.md ../../../README.md")) == ["document-it/rules/review.md"],
   "a path that climbs out of the skills is not a skill file")
ok(files(bash("cd .claude/skills/review-it/rules", agent="A1"), sub=True) == [] and
   files(bash("cd .claude/skills/review-it/rules && cat scope.md", agent="A1"), sub=True) == ["review-it/rules/scope.md"],
   "a subagent's reads are recognised and marked as a subagent's")

describe("Only reading counts, and a partial read is marked")
ok(files(bash("cd .claude/skills/review-it && echo rules/scope.md; wc -l rules/scope.md; ls rules")) == [], "echo, wc and ls are not reads")
ok(files(bash("cd .claude/skills/implement-it && cat rules/companion-activation.md shared/project-policy.md | head -80"), partial=True) ==
   ["implement-it/rules/companion-activation.md", "implement-it/shared/project-policy.md"], "a read cut short by head is partial")
ok(files(bash("cat .claude/skills/review-it/rules/scope.md; sed -n 1,40p .claude/skills/review-it/rules/surfaces.md"), partial=True) ==
   ["review-it/rules/surfaces.md"] and files(bash("cat .claude/skills/review-it/rules/scope.md")) == ["review-it/rules/scope.md"],
   "partial is judged per command segment, not for the whole line")
ok(files(read(f"{REPO}/.claude/skills/review-it/rules/checklist.md", limit=50), partial=True) == ["review-it/rules/checklist.md"], "a Read with a limit is partial")
finish()

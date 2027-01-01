#!/usr/bin/env python3
"""Deterministic tests, no model call: the content-identity command exactly as the skills print it, in the shells an agent may use, on throwaway
repositories. It names the content or fails; a failure never looks like an identity, also where another command uses the result."""
import os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
import git_env  # noqa: E402,F401
from describe import describe, finish, it as ok  # noqa: E402
from paths import SKILLS  # noqa: E402

read = lambda p: open(os.path.join(SKILLS, p), encoding="utf-8").read()
command = lambda p: next(b for b in re.findall(r"```\w*\n(.*?)```", read(p), re.S) if "write-tree" in b).strip()
COMMANDS = {p: command(p) for p in ("implement-it/rules/evidence.md", "review-it/rules/scope.md")}
BOUND = next(c for c in re.findall(r"`([^`]+)`", read("implement-it/rules/review.md")) if "<the identity command>" in c)
OLD = 't=$(mktemp -u) && GIT_INDEX_FILE=$t git read-tree HEAD && GIT_INDEX_FILE=$t git add -A && GIT_INDEX_FILE=$t git write-tree; rm -f "$t"'
OLD_BOUND = 'cat <paths>; echo "Reviewed: <paths> at $(<the identity command>)"'
SHELLS = [s for s in ("bash", "zsh", "sh", "dash") if shutil.which(s)]

top = tempfile.mkdtemp(prefix="content-"); temp = os.path.join(top, "temp"); os.mkdir(temp)
g = lambda *a, cwd: subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()
def w(root, p, t): os.makedirs(os.path.dirname(os.path.join(root, p)), exist_ok=True); open(os.path.join(root, p), "w").write(t)
def run(shell, c, cwd, **env):
    r = subprocess.run([shell, "-c", c], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, TMPDIR=temp, GIT_CEILING_DIRECTORIES=top, **env))
    return r.returncode, r.stdout.strip()
def repo(name):
    r = os.path.join(top, name); os.mkdir(r); g("init", "-q", "-b", "dev", cwd=r); g("config", "user.email", "f@example.invalid", cwd=r); g("config", "user.name", "F", cwd=r)
    for p in ("a.py", "own.py", "README.md"): w(r, p, "1\n")
    g("add", "-A", cwd=r); g("commit", "-qm", "base", cwd=r); return r
def everywhere(want, c, cwd, **env):
    """The cases, by file and shell, in which `want` does not hold for what the command returned and printed."""
    return [f"{p} in {s}: {got}" for p, x in COMMANDS.items() for s in SHELLS if not want(*(got := run(s, c(x), cwd, **env)))]
same = lambda c: c
excluded = lambda c: c.replace("git add -A", "git add -A -- . ':(exclude)own.py' ':(exclude)notes'")

describe("The identity names the content")
r = repo("r"); clean = g("rev-parse", "HEAD^{tree}", cwd=r)
ok(not (bad := everywhere(lambda rc, out: (rc, out) == (0, clean), same, r)), "on a clean checkout it is the commit's tree", bad)
w(r, "a.py", "2\n"); w(r, "own.py", "mine\n"); w(r, "notes/own.md", "mine\n"); w(r, "new.py", "new\n"); g("add", "own.py", cwd=r)
index = g("write-tree", cwd=r), g("status", "--porcelain", cwd=r)
c = repo("c")
for p, t in (("a.py", "2\n"), ("new.py", "new\n")): w(c, p, t)
g("add", "-A", cwd=c); issue = g("write-tree", cwd=c); w(c, "own.py", "mine\n"); w(c, "notes/own.md", "mine\n"); g("add", "-A", cwd=c); whole = g("write-tree", cwd=c)
ok(not (bad := everywhere(lambda rc, out: (rc, out) == (0, whole), same, r)), "changed and untracked files count", bad)
ok(not (bad := everywhere(lambda rc, out: (rc, out) == (0, issue), excluded, r)), "the owner's paths are left out when they are excluded", bad)
ok((g("write-tree", cwd=r), g("status", "--porcelain", cwd=r)) == index, "the real index keeps what the owner had staged")
g("worktree", "add", "-q", "--detach", os.path.join(top, "linked"), cwd=r); w(top, "linked/a.py", "2\n"); w(top, "linked/new.py", "new\n")
ok(not (bad := everywhere(lambda rc, out: (rc, out) == (0, issue), same, os.path.join(top, "linked"))), "it works in a linked worktree", bad)
ok(not os.listdir(temp), "no temporary file is left behind", os.listdir(temp))

describe("A failure is not an identity")
failed = lambda rc, out: rc != 0 and not out
broken = repo("broken"); lone = os.path.join(broken, "sub"); os.mkdir(lone); g("init", "-q", cwd=lone)  # a nested repository without a commit: `git add` refuses it
empty = os.path.join(top, "empty"); os.mkdir(empty); g("init", "-q", cwd=empty); plain = os.path.join(top, "plain"); os.mkdir(plain)
stub = os.path.join(top, "bin"); os.mkdir(stub); open(os.path.join(stub, "mktemp"), "w").write("#!/bin/sh\nexit 1\n"); os.chmod(os.path.join(stub, "mktemp"), 0o755)
outside = lambda c: c.replace("git add -A", "git add -A -- ../elsewhere")
CASES = {"a file Git can't add": (same, broken, {}), "a wrong path": (outside, r, {}), "no commit yet": (same, empty, {}), "no repository": (same, plain, {}),
         "no temporary file": (same, r, {"PATH": stub + os.pathsep + os.environ["PATH"]})}
for name, (c, cwd, env) in CASES.items():
    ok(not (bad := everywhere(failed, c, cwd, **env)), f"{name}: the command fails and prints nothing", bad)
ok(not os.listdir(temp), "a failure leaves no temporary file behind", os.listdir(temp))

describe("Where another command uses the identity")
fill = lambda line, c: line.replace("<paths>", "README.md").replace("<the identity command>", c)
bound = lambda c: fill(BOUND, c)
ok(not (bad := everywhere(lambda rc, out: rc == 0 and out.endswith(f"Reviewed: README.md at {whole}"), bound, r)), "the documentation line names the saved content", bad)
w(broken, "README.md", "1\n")
ok(not (bad := everywhere(lambda rc, out: rc != 0 and "Reviewed:" not in out, bound, broken)), "no documentation line is printed when the identity fails", bad)
ok(not (bad := everywhere(lambda rc, out: rc != 0 and "Reviewed:" not in out, lambda c: fill(BOUND, c).replace("README.md", "missing.md"), r)), "nor when the document can't be read", bad)

ok(not (bad := [p for p, x in COMMANDS.items() if "(exit" in x or not x.startswith("id=$(")]), "it stores its result itself: nesting one that ended in `(exit $s)` was refused by a runtime's safety check (wave-blocked, 2026-12-31)", bad)
describe("The earlier commands", "wrong")
ok(all(run(s, OLD, broken) == (0, "") for s in SHELLS), "succeeds without an identity")
ok(all(run(s, fill(OLD_BOUND, command("implement-it/rules/evidence.md")), broken)[1].endswith("Reviewed: README.md at") for s in SHELLS), "prints the line without an identity, even around the corrected command")
seen = {s: run(s, "git diff --name-only $EARLIER $NOW", r, EARLIER="", NOW=whole) for s in SHELLS}
ok(all(rc == 0 and "a.py" not in out.split() for rc, out in seen.values()) and "a.py" in g("diff", "--name-only", clean, whole, cwd=r).split(), "compares with an empty identity, and misses a changed file", seen)
shutil.rmtree(top); finish()

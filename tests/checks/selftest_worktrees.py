#!/usr/bin/env python3
"""deterministic self-tests, no model call: the Git recipes of implement-it/rules/parallel.md, worktree preservation and
environment isolation, on throwaway repositories. Usage: selftest_worktrees.py"""
import os, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
import git_env  # noqa: E402,F401
from describe import describe, finish, it as ok  # noqa: E402

def sh(cmd, cwd, env=None):
    return subprocess.run(["bash", "-c", cmd], cwd=cwd, capture_output=True, text=True, env=env)
def g(cmd, cwd):
    r = sh("git " + cmd, cwd); assert r.returncode == 0, (cmd, r.stderr); return r.stdout.strip()
def w(root, p, t, mode="w"):
    fp = os.path.join(root, p); os.makedirs(os.path.dirname(fp), exist_ok=True); open(fp, mode).write(t)
def rd(root, p): return open(os.path.join(root, p)).read()

def identity(cwd, excl=()):
    ex = " ".join(f"':(exclude){p}'" for p in excl)
    r = sh(f"t=$(mktemp -u) && GIT_INDEX_FILE=$t git read-tree HEAD && GIT_INDEX_FILE=$t git add -A -- . {ex} && GIT_INDEX_FILE=$t git write-tree; rm -f \"$t\"", cwd)
    return r.stdout.strip()
def fold(repo, base, cand, work):
    r = sh(f"git merge-tree --write-tree --merge-base={base} {cand} {work}", repo)
    return r.returncode, (r.stdout.split() or [""])[0]
def apply(repo, a, b): return sh(f"git diff --binary {a} {b} | git apply", repo)
def snap(repo): return g("status --porcelain", repo), g("rev-parse HEAD", repo), g("write-tree", repo)

LINES = "".join(f"line {i}\n" for i in range(1, 41))
def repo():
    d = tempfile.mkdtemp(prefix="s5-"); r = os.path.join(d, "repo"); os.makedirs(r)
    g("init -q -b dev", r); g("config user.email f@example.invalid", r); g("config user.name F", r)
    w(r, "shared.txt", LINES); w(r, "old_name.py", "def f():\n    return 1\n" * 10); w(r, "gone.txt", "x\n"); w(r, "owner.txt", "owner\n")
    w(r, "blob.bin", bytes(range(256)), "wb"); w(r, ".gitignore", "/.claude/\n__pycache__/\n")
    g("add -A", r); g("commit -qm base", r); g("checkout -qb feat", r)
    return r
def wt(r, n, at="HEAD"):
    p = os.path.join(r, ".claude", "worktrees", f"issue-{n}"); g(f"worktree add -q --detach {p} {at}", r); return p

describe("Combining the work of two issues")
# 1. convergence: shared file, new, renamed, deleted, binary and executable files; owner's work untouched
r = repo(); base = g("rev-parse HEAD", r); T0 = g("rev-parse 'HEAD^{tree}'", r)
w(r, "owner.txt", "owner edited\n"); w(r, "owner-new.md", "mine\n"); WIP = ("owner.txt", "owner-new.md")
A, B = wt(r, 1), wt(r, 2)
ok(sh("git check-ignore .claude/worktrees/issue-1", r).returncode == 0, "the worktree folder is ignored by Git, so it never counts as part of a change")
ok(g("rev-parse --show-toplevel HEAD", A).splitlines() == [os.path.realpath(A), base], "a worker can confirm where it is and which commit it started from")
ok(rd(A, "owner.txt") == "owner\n" and not os.path.exists(os.path.join(A, "owner-new.md")), "the owner's uncommitted work does not leak into a worktree")
w(A, "shared.txt", LINES.replace("line 3\n", "line 3 A\n")); w(A, "new/a.py", "A\n"); g("mv old_name.py new_name.py", A); g("reset -q", A)
w(B, "shared.txt", LINES.replace("line 30\n", "line 30 B\n")); os.remove(os.path.join(B, "gone.txt")); w(B, "blob.bin", bytes(range(255, -1, -1)), "wb")
w(B, "run.sh", "#!/bin/sh\n"); os.chmod(os.path.join(B, "run.sh"), 0o755)
st = g("status --porcelain", A); IA, IB = identity(A), identity(B)
ok(st == g("status --porcelain", A) and g("write-tree", A) == T0, "fingerprinting a change leaves the worker's staged files alone")
ok(g(f"cat-file -t {IA}", r) == "tree", "the main checkout can read the worker's fingerprint")
before = snap(r); c1, C1 = fold(r, base, T0, IA); c2, C2 = fold(r, base, C1, IB)
ok(c1 == 0 and c2 == 0, "two issues that change the same file combine cleanly"); ok(snap(r) == before, "working out the combined result changes no files")
ok(C1 == IA, "with one issue in, the result is exactly what that worker tested")
ok(not set(g(f"diff --name-only {T0} {C2}", r).splitlines()) & set(WIP), "the combined work does not touch the owner's files")
ok(apply(r, T0, C1).returncode == 0 and identity(r, WIP) == C1, "the checkout matches the planned result after the first issue")
ok(apply(r, C1, C2).returncode == 0 and identity(r, WIP) == C2, "it still matches after the second, with renamed, deleted, binary and executable files")
ok(rd(r, "owner.txt") == "owner edited\n" and rd(r, "owner-new.md") == "mine\n", "the owner's work is intact afterwards")
describe("Correcting one issue and delivering part of the work")
# 2. correction by delta, and rejection
w(A, "new/a.py", "A corrected\n"); IA2 = identity(A); _, D1 = fold(r, base, T0, IA2); _, D2 = fold(r, base, D1, IB)
ok(g(f"diff --name-only {C2} {D2}", r) == "new/a.py", "a correction changes only what it corrects")
ok(apply(r, C2, D2).returncode == 0 and identity(r, WIP) == D2, "the checkout picks up the correction")
_, S = fold(r, base, T0, IB)
h = snap(r)
# deliver B only (subset) while A stays unapproved in the checkout
g(f"read-tree {S}", r); g("commit -qm 'issue 2'", r)
ok(g("rev-parse 'HEAD^{tree}'", r) == S, "delivering one issue commits exactly that issue")
ok(identity(r, WIP) == D2 and rd(r, "owner.txt") == "owner edited\n", "delivering one issue leaves the files in the checkout unchanged")
left = set(g("diff --name-only HEAD", r).splitlines()) | set(g("ls-files -o --exclude-standard", r).splitlines())
ok(left == {"shared.txt", "new/a.py", "new_name.py", "old_name.py"} | set(WIP), "only the unapproved issue and the owner's work remain")
ok("line 30 B" in g("show HEAD:shared.txt", r) and "line 3 A" not in g("show HEAD:shared.txt", r), "a file shared by two issues is split by issue")
# then deliver A from its old base although the branch moved
_, F = fold(r, base, g("rev-parse 'HEAD^{tree}'", r), IA2)
ok(F == D2, "the later issue still combines to the tested result after the branch moved")
g(f"read-tree {F}", r); g("commit -qm 'issue 1'", r)
ok(g("rev-parse 'HEAD^{tree}'", r) == D2 and len(g(f"rev-list --merges {base}..HEAD", r)) == 0, "history stays linear and ends at the tested result")
ok(set(g("status --porcelain", r).replace(" M ", "").replace("M ", "").replace("?? ", "").split()) == set(WIP), "only the owner's work is left uncommitted")
describe("Cleaning up finished worktrees")
# cleanup: delivered content is provable, a blocked worktree survives
_, again = fold(r, base, g("rev-parse 'HEAD^{tree}'", r), IA2); ok(again == D2, "a delivered worktree adds nothing new, so it is safe to remove")
C = wt(r, 3, base); w(C, "blocked.txt", "partial\n"); IC = identity(C); _, x = fold(r, base, g("rev-parse 'HEAD^{tree}'", r), IC)
ok(x != D2, "an undelivered worktree still holds work, so it is kept")
ok(sh(f"git worktree remove {C}", r).returncode != 0 and os.path.exists(C), "Git refuses to remove a worktree with uncommitted work")
g(f"worktree remove --force {A}", r); ok(not os.path.exists(A) and g("branch", r).split() == ["dev", "*", "feat"], "cleanup leaves no extra branch")
describe("Rejecting an issue, conflicts and overlaps")
# 3. rejection restores the checkout
r2 = repo(); b2 = g("rev-parse HEAD", r2); t2 = g("rev-parse 'HEAD^{tree}'", r2); A, B = wt(r2, 1), wt(r2, 2)
w(A, "shared.txt", LINES.replace("line 3\n", "line 3 A\n")); w(B, "shared.txt", LINES.replace("line 30\n", "line 30 B\n")); w(B, "b.txt", "b\n")
_, a1 = fold(r2, b2, t2, identity(A)); _, ab = fold(r2, b2, a1, identity(B)); apply(r2, t2, ab)
ok(apply(r2, ab, a1).returncode == 0 and identity(r2) == a1 and not os.path.exists(os.path.join(r2, "b.txt")), "a rejected issue leaves the checkout completely")
# 4. conflict and overlap
D = wt(r2, 4); w(D, "shared.txt", LINES.replace("line 3\n", "line 3 D\n")); s0 = snap(r2); rc, _ = fold(r2, b2, a1, identity(D))
ok(rc == 1 and snap(r2) == s0 and identity(r2) == a1, "a conflict is reported and changes nothing")
r3 = repo(); t3 = g("rev-parse 'HEAD^{tree}'", r3); E = wt(r3, 1); w(E, "owner.txt", "issue change\n"); w(r3, "owner.txt", "owner edit\n")
_, e1 = fold(r3, g("rev-parse HEAD", r3), t3, identity(E))
ok("owner.txt" in g(f"diff --name-only {t3} {e1}", r3).splitlines(), "an overlap with the owner's file is found before anything is applied")
ok(apply(r3, t3, e1).returncode != 0 and rd(r3, "owner.txt") == "owner edit\n", "without that check, Git still refuses and the owner's edit survives")
describe("Older Git versions and isolation")
# 5. fallback for older Git gives the same tree
fb = os.path.join(r2, ".claude", "worktrees", "fb"); g(f"worktree add -q --detach {fb} {b2}", r2)
for W in (A, B): assert sh(f"git diff --binary {b2} {identity(W)} | git apply -3 --index", fb).returncode == 0
ok(g("write-tree", fb) == ab, "the fallback for older Git versions gives the same result")
# 6. isolation: shared stash, linked dependencies, directory reset
w(A, "stashme.txt", "x\n"); g("stash push -q -u -- stashme.txt", A); ok(g("stash list", B) != "", "the stash is shared across worktrees (why workers must not use it)"); g("stash drop -q", A)
r4 = repo(); w(r4, "pkg/__init__.py", ""); w(r4, "pkg/m.py", "import os\nWHERE = os.path.realpath(__file__)\n"); g("add -A", r4); g("commit -qm pkg", r4)
L = wt(r4, 1); shutil.rmtree(os.path.join(L, "pkg")); os.symlink(os.path.join(r4, "pkg"), os.path.join(L, "pkg"))
q = f"{sys.executable} -B -c 'import pkg.m; print(pkg.m.WHERE)'"
ok(os.path.realpath(L) not in sh(q, L).stdout, "a linked directory loads the main checkout's code (why dependencies must resolve inside)")
M = wt(r4, 2); ok(sh(q, M).stdout.startswith(os.path.realpath(M)), "a plain worktree loads its own code")
ok(not sh(q, r4).stdout.startswith(os.path.realpath(M)), "a command without `cd` runs in the main checkout (why every command starts with `cd`)")
for x in (r, r2, r3, r4): shutil.rmtree(os.path.dirname(x), ignore_errors=True)
finish()

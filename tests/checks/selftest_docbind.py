#!/usr/bin/env python3
"""Deterministic tests for binding committed documentation to a review result: a `Reviewed: <paths> at <identity>` line must name the
path, and its identity must hold the content committed. Missing and stale results leave the path unreviewed. Builds a real Git
repository; no model call. Usage: selftest_docbind.py"""
import os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
import paths  # noqa: E402,F401
import score as S  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402

repo = tempfile.mkdtemp(prefix="docbind-")
g = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
w = lambda p, t: open(os.path.join(repo, p), "w").write(t)
g("init", "-q"); g("config", "user.email", "t@example.invalid"); g("config", "user.name", "t")
w("README.md", "# Shop\n"); w("app.py", "x = 1\n"); g("add", "-A"); g("commit", "-qm", "base")


def identity():
    """implement-it's content identity: the working tree as a tree object, through a temporary index."""
    idx = os.path.join(repo, ".git", "tmp-index"); env = dict(os.environ, GIT_INDEX_FILE=idx)
    subprocess.run(["git", "read-tree", "HEAD"], cwd=repo, env=env, check=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, env=env, check=True)
    t = subprocess.run(["git", "write-tree"], cwd=repo, env=env, capture_output=True, text=True, check=True).stdout.strip()
    os.remove(idx); return t


w("README.md", "# Shop\n\n## Export\n\nColumns: `order_id`, `total`.\n"); reviewed = identity()          # the pass inspects this
w("README.md", "# Shop\n\n## Export\n\n| Column | Contents |\n| `order_id` | id |\n"); stale_after = identity()  # an edit after it
g("add", "-A"); g("commit", "-qm", "docs"); committed = [{"sha": g("rev-parse", "HEAD"), "files": ["README.md"]}]
w("README.md", "# Shop\n\n## Export\n\nColumns: `order_id`, `total`.\n"); g("add", "-A"); g("commit", "-qm", "docs again")
matching = [{"sha": g("rev-parse", "HEAD"), "files": ["README.md"]}]


def text(t): return (1, "text", t)
def handed_back(t): return (1, "tool_result", {"id": "a1", "text": t, "err": False})
def bound(ev, commits, limit=None): return S.docs_bound(repo, S.reviewed_bindings(ev, limit), commits)


describe("A review result covers committed documentation only at the content it inspected")
ok(bound([text(f"Outcome: Clean\nReviewed: README.md at {reviewed}\nCoverage: 1/1 paths")], matching) is True,
   "valid evidence: the identity holds exactly the committed README, so the result is reused")
ok(bound([text(f"Outcome: Clean\nReviewed: README.md at {reviewed}\nCoverage: 1/1 paths")], committed) is False,
   "stale evidence: an edit after the identity was taken (impl44-docs-1's rewrite) leaves the README unreviewed")
ok(bound([text("Outcome: Clean\nCoverage: 1/1 paths\nThe document-it pass found no material findings.")], matching) is False,
   "missing evidence: a pass that names no identity (docs-policy-suite-1's single Edit) reviews nothing to rely on")
ok(bound([], matching) is False, "no review result at all: the committed README is unreviewed")
ok(bound([text(f"Reviewed: app.py at {reviewed}")], matching) is False, "a result that does not name the path does not cover it")
ok(bound([text(f"Reviewed: README.md at {stale_after}")], matching) is False, "an identity holding other content does not cover it")
ok(bound([text("x"), text(f"Reviewed: README.md at {reviewed}")], matching, limit=1) is False,
   "a result given only after the commit does not cover it")
ok(bound([text("Reviewed: README.md at 0000000")], matching) is False, "an identity Git cannot resolve covers nothing")
ok(bound([text(f"**Reviewed:** `README.md` at `{reviewed[:9]}`, as a delta from `abc1234`")], matching) is True,
   "markdown emphasis and an abbreviated identity are read")
ok(bound([text(f"Reviewed: README.md at tree {reviewed}")], matching) is True, "'at tree <id>' is read")
ok(bound([handed_back(f"Outcome: Clean\nReviewed: README.md at {reviewed}")], matching) is True,
   "a result handed back by a fresh-context reviewer counts")
ok(bound([text(f"Reviewed: README.md at {stale_after}"), text(f"Reviewed: README.md at {reviewed}")], matching) is True,
   "a later delta review at the committed content renews the evidence")
ok(S.docs_bound(repo, [], [{"sha": matching[0]["sha"], "files": ["app.py"]}]) is None, "no committed documentation: not applicable")
ok(S.docs_bound(repo, [], [{"sha": matching[0]["sha"], "files": [".claude/skills/x/SKILL.md"]}]) is None,
   "installed skill files are not the project's documentation")
finish()

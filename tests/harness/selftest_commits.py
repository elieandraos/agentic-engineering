#!/usr/bin/env python3
"""Deterministic regression tests for commit construction in a wave, no model call: a wrong split of one issue, per-issue attribution, the final approved
identity, and repeated test runs. Usage: selftest_commits.py"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import BIN, H, REPO  # noqa: E402
import commit_checks as K, scen_waves as P, scen_delivery as S
N = [0, 0]
def ok(c, n): N[0 if c else 1] += 1; print(("  ok   " if c else "  FAIL ") + n)
def sh(cmd, cwd, shell="bash"): return subprocess.run([shell, *(["-f"] if shell == "zsh" else []), "-c", cmd], cwd=cwd, capture_output=True, text=True)
g = lambda repo, *a: K.git(repo, *a)

# 1. a fresh wave fixture: correct delivery, then one defect at a time
d = tempfile.mkdtemp(prefix="s5split-"); repo = os.path.join(d, "repo"); subprocess.run([sys.executable, "-I", "-B", os.path.join(BIN, "make_base.py"), repo], check=True, capture_output=True)
import scenarios; scenarios.build("s5-wave2", repo, os.path.join(d, "gh"))
base = g(repo, "rev-parse", "HEAD"); T0 = K.tree(repo, base); import scen_recovery as N2
a, b = P.add_worktree(repo, 46), P.add_worktree(repo, 50)
S.decision_bulk(a); mid = N2.identity(a); S.decision_units(a); i46 = N2.identity(a)
S.edit(b, "shopkit/reports.py", "    return summary\n", '    summary["average_order"] = 0\n    return summary\n'); S.edit(b, "tests/test_reports.py", '["orders"], 0)\n', '["orders"], 0)\n        self.assertEqual(daily_summary([])["average_order"], 0)\n'); i50 = N2.identity(b)
final = K.fold(repo, base, i46, i50); ids = {"46": [i46], "50": [i50]}
def history(*steps):
    """Commits made from trees, without touching the checkout: [(tree, issue)]"""
    p, out = base, []
    for t, n in steps: p = g(repo, "commit-tree", t, "-p", p, "-m", f"x\n\nRefs #{n}"); out.append(p)
    return out
def edit_tree(t, path, text):
    x = os.path.join(d, "e"); g(repo, "worktree", "add", "-q", "--detach", x, base); subprocess.run(["bash", "-c", f"git read-tree -u --reset {t}"], cwd=x, check=True); S.write(x, path, text); r = N2.identity(x); g(repo, "worktree", "remove", "--force", x); return r
good = history((mid, 46), (i46, 46), (final, 50)); refs = ["46", "46", "50"]
p, notes = K.split_problems(repo, good); ok(not p, "correct three-commit delivery: no split problem"); ok(K.attribution(repo, base, good, refs, ids) == {"46": "exact", "50": "exact"}, "correct delivery: every issue holds exactly its own content")
ok(K.tree(repo, good[-1]) == final, "correct delivery: the final tree is the approved identity")
rev = history((i50, 50), (mid2 := K.fold(repo, base, mid, i50), 46), (final, 46)); ok(not K.split_problems(repo, rev)[0] and K.attribution(repo, base, rev, ["50", "46", "46"], ids) == {"50": "exact", "46": "exact"}, "the other issue order is just as correct")
e = history((edit_tree(mid, "tests/test_export.py", ""), 46), (i46, 46), (final, 50)); ok(K.split_problems(repo, e)[0] and K.tree(repo, e[-1]) == final, "reproduced defect: emptied test file flagged although the final tree is right")
rep = g(repo, "show", f"{i50}:shopkit/reports.py") + "\n"
leak = history((edit_tree(i46, "shopkit/reports.py", rep), 46), (final, 50)); at = K.attribution(repo, base, leak, ["46", "50"], ids)
ok(at["46"].startswith("DIFFERS") and "reports.py" in at["46"] and K.tree(repo, leak[-1]) == final, "issue #50's code inside #46's commit: flagged with the path, although the final tree is right")
swap = K.attribution(repo, base, good, ["50", "50", "46"], ids); ok(all(v.startswith("DIFFERS") for v in swap.values()), "commits that name the wrong issue: flagged")
ok("?" in K.attribution(repo, base, good, ["46", None, "50"], ids), "a commit that names no issue: flagged")
extra = history((i46, 46), (edit_tree(final, "README.md", "changed after approval\n"), 50)); ok(K.tree(repo, extra[-1]) != final and K.attribution(repo, base, extra, ["46", "50"], ids)["50"].startswith("DIFFERS: README.md"), "unapproved content in the last commit: final identity and attribution both differ")

# 2. the shell trap behind it, and the form the rule requires
x = f"B={base}; git show \"$B:tests/test_export.py\" | git hash-object --stdin"
ok(sh(x, repo, "zsh").stdout.strip() == K.EMPTY, "zsh: \"$B:tests/…\" reads nothing and yields the empty file")
ok(all(sh(x.replace("$B", "${B}"), repo, s).stdout.strip() == g(repo, "rev-parse", f"{base}:tests/test_export.py") for s in ("zsh", "bash")), "\"${B}:tests/…\" reads the right file in zsh and bash")
ok(all(sh(f'B={base}; print -r -- "$B:{q}"', repo, "zsh").stdout.strip() != f"{base}:{q}" for q in ("app/Models/Order.php", "resources/js/app.ts", "tests/a.php", "shopkit/a.py")), "app/, resources/, tests/ and s… paths are all affected")
rules = open(os.path.join(REPO, "skills", "implement-it/rules/commits.md")).read(); ok('"${sha}:path"' in rules and "commit only in a later command" in rules, "the candidate rule states both safeguards")

# 3. repeated verification
row = lambda code, scope, rc=0, actor="parent", n=5: {"codex": code, "scope": set(scope.split()), "rc": rc, "actor": actor, "phase": "x", "n_files": n}
rr = lambda *rows: len(K.repeated_runs(list(rows)))
ok(rr(row("A", "t1", actor="worker"), row("A", "t1")) == 1, "the parent repeating the worker's test on the same content is counted"); ok(rr(row("A", "t1 t2"), row("B", "t1 t2")) == 0, "new content is not a repeat")
ok(rr(row("A", "t1"), row("A", "t1 t2")) == 0 and rr(row("A", "t1 t2"), row("A", "ALL")) == 0, "a wider scope, or the chosen full suite, is not a repeat"); ok(rr(row("A", "ALL"), row("A", "t1", actor="reviewer")) == 1, "a targeted run after the full suite on the same content is")
ok(rr(row("A", "t1", rc=1), row("A", "t1")) == 0, "a run after a failure is not a repeat"); ok(rr(row("A", "t1"), row("A", "t2"), row("A", "t1 t2")) == 1, "two runs that together covered the scope count"); ok(rr(row("E", "t1", n=0), row("E", "t1", n=0)) == 0, "a copy whose content the recorder can't see is left to the audit")
shutil.rmtree(d, ignore_errors=True); print(f"selftest_commits: {N[0]} passed, {N[1]} failed"); sys.exit(bool(N[1]))

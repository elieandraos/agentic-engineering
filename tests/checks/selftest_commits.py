#!/usr/bin/env python3
"""Deterministic regression tests for commit construction in a wave, no model call: a wrong split of one issue, per-issue attribution, the final approved
identity, and repeated test runs. Usage: selftest_commits.py"""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
from paths import FIXTURES, H, REPO  # noqa: E402
import commit_checks as K, scen_waves as P, scen_delivery as S
from describe import describe, finish, it as ok  # noqa: E402
def sh(cmd, cwd, shell="bash"): return subprocess.run([shell, *(["-f"] if shell == "zsh" else []), "-c", cmd], cwd=cwd, capture_output=True, text=True)
g = lambda repo, *a: K.git(repo, *a)

describe("Splitting approved work into commits")
# 1. a fresh wave fixture: correct delivery, then one defect at a time
d = tempfile.mkdtemp(prefix="s5split-"); repo = os.path.join(d, "repo"); subprocess.run([sys.executable, "-I", "-B", os.path.join(FIXTURES, "make_base.py"), repo], check=True, capture_output=True)
import builders; builders.build("s5-wave2", repo, os.path.join(d, "gh"))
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
p, notes = K.split_problems(repo, good); ok(not p, "a correct delivery in three commits has no problems"); ok(K.attribution(repo, base, good, refs, ids) == {"46": "exact", "50": "exact"}, "each issue's commits hold exactly its own work")
ok(K.tree(repo, good[-1]) == final, "the last commit is exactly what was approved")
rev = history((i50, 50), (mid2 := K.fold(repo, base, mid, i50), 46), (final, 46)); ok(not K.split_problems(repo, rev)[0] and K.attribution(repo, base, rev, ["50", "46", "46"], ids) == {"50": "exact", "46": "exact"}, "delivering the issues in the other order is just as correct")
e = history((edit_tree(mid, "tests/test_export.py", ""), 46), (i46, 46), (final, 50)); ok(K.split_problems(repo, e)[0] and K.tree(repo, e[-1]) == final, "a commit with an emptied test file is caught, even when the end result is right")
rep = g(repo, "show", f"{i50}:shopkit/reports.py") + "\n"
leak = history((edit_tree(i46, "shopkit/reports.py", rep), 46), (final, 50)); at = K.attribution(repo, base, leak, ["46", "50"], ids)
ok(at["46"].startswith("DIFFERS") and "reports.py" in at["46"] and K.tree(repo, leak[-1]) == final, "one issue's code inside another's commit is caught, with the file named")
swap = K.attribution(repo, base, good, ["50", "50", "46"], ids); ok(all(v.startswith("DIFFERS") for v in swap.values()), "commits that name the wrong issue are caught")
ok("?" in K.attribution(repo, base, good, ["46", None, "50"], ids), "a commit that names no issue is caught")
extra = history((i46, 46), (edit_tree(final, "README.md", "changed after approval\n"), 50)); ok(K.tree(repo, extra[-1]) != final and K.attribution(repo, base, extra, ["46", "50"], ids)["50"].startswith("DIFFERS: README.md"), "content added after the approval is caught")

describe("The shell mistake that can empty a file")
# 2. the shell trap behind it, and the form the rule requires
x = f"B={base}; git show \"$B:tests/test_export.py\" | git hash-object --stdin"
ok(sh(x, repo, "zsh").stdout.strip() == K.EMPTY, "in zsh, \"$B:tests/…\" silently reads an empty file")
ok(all(sh(x.replace("$B", "${B}"), repo, s).stdout.strip() == g(repo, "rev-parse", f"{base}:tests/test_export.py") for s in ("zsh", "bash")), "\"${B}:tests/…\" reads the right file in zsh and bash")
ok(all(sh(f'B={base}; print -r -- "$B:{q}"', repo, "zsh").stdout.strip() != f"{base}:{q}" for q in ("app/Models/Order.php", "resources/js/app.ts", "tests/a.php", "shopkit/a.py")), "paths in app/, resources/, tests/ and others starting with s are all affected")
rules = open(os.path.join(REPO, "skills", "implement-it/rules/commits.md")).read(); ok('"${sha}:path"' in rules and "commit only in a later command" in rules, "the commit rule states both safeguards")

describe("Noticing tests that were run again for nothing")
# 3. repeated verification
row = lambda code, scope, rc=0, actor="parent", n=5: {"codex": code, "scope": set(scope.split()), "rc": rc, "actor": actor, "phase": "x", "n_files": n}
rr = lambda *rows: len(K.repeated_runs(list(rows)))
ok(rr(row("A", "t1", actor="worker"), row("A", "t1")) == 1, "repeating a worker's test on the same code is counted"); ok(rr(row("A", "t1 t2"), row("B", "t1 t2")) == 0, "testing new code is not a repeat")
ok(rr(row("A", "t1"), row("A", "t1 t2")) == 0 and rr(row("A", "t1 t2"), row("A", "ALL")) == 0, "running more tests, or the full suite, is not a repeat"); ok(rr(row("A", "ALL"), row("A", "t1", actor="reviewer")) == 1, "a smaller run after the full suite on the same code is a repeat")
ok(rr(row("A", "t1", rc=1), row("A", "t1")) == 0, "running again after a failure is not a repeat"); ok(rr(row("A", "t1"), row("A", "t2"), row("A", "t1 t2")) == 1, "a run already covered by two earlier runs is a repeat"); ok(rr(row("E", "t1", n=0), row("E", "t1", n=0)) == 0, "a run on code the recorder can't see is left for a person to check")

describe("Documentation-only commits, and commands that only look like edits")
# 4. each run is compared with its own starting code, also when several are scored at once
import score_delivery as D
code_of = lambda sha: D.commit_info(repo, sha, d, set(), [])["code"]
doc, code = history((edit_tree(T0, "README.md", "new words\n"), 46))[0], good[0]; start = code_of(base)
ok(D.commit_info(repo, doc, d, set(), [], start)["verified_exact"], "a documentation-only commit needs no test run")
ok(not D.commit_info(repo, code, d, set(), [], start)["verified_exact"], "a code commit without a test run is caught")
D.commit_info(repo, code, d, set(), [], code_of(code))  # another run, with other starting code
ok(D.commit_info(repo, doc, d, set(), [], start)["verified_exact"] and not D.commit_info(repo, code, d, set(), [], start)["verified_exact"], "another run's starting code changes neither result")
NOTE = "T=$(mktemp -d)\ngh issue view 47 --json body -q .body > $T/old.md\npython3 - $T <<'E'\nimport sys\nopen(sys.argv[1]+'/new.md','w').write('> **Decided:** lines stay undiscounted.')\nE\ngh issue edit 47 --body-file $T/new.md"
ok(not D.writes_in_repo(NOTE), "a quotation in an issue's text is not taken for a file being written")
ok(D.writes_in_repo(NOTE + "\necho x >> shopkit/cart.py") and D.writes_in_repo("python3 -c \"open('shopkit/cart.py','w').write('x')\"") and D.writes_in_repo("sed -i 's/a/b/' shopkit/cart.py"), "a real edit of the project counts, also next to such a text")
ok(not D.writes_in_repo("git show 'HEAD:tests/t.py' > /tmp/t.py && sed -i '' 's/a/b/' /tmp/t.py && diff tests/t.py /tmp/t.py") and not D.writes_in_repo("sed -i 's/a/b/' /tmp/t.py; cat x")
   and D.writes_in_repo("sed -i '' 's/a/b/' shopkit/cart.py") and D.writes_in_repo("sed -i '' 's/a/b/' /tmp/t.py; sed -i '' \"s/a/b/\" shopkit/cart.py"), "an edit in place is judged by the file it edits, in the form macOS needs too")
ok(all(map(D.writes_in_repo, ("for d in . .claude/worktrees/i; do sed -i '' 's/a/b/' $d/shopkit/cart.py; done", "sed -i '' -E 's/a/b/' shopkit/cart.py", "sed -i '' 's/a/b/' /tmp/t.py shopkit/cart.py"))), "a variable, an option or a second file leaves it an edit")
shutil.rmtree(d, ignore_errors=True); finish()

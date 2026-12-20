#!/usr/bin/env python3
"""The traps of the campaign scenarios exist, deterministically. Usage: selftest_waves.py"""
import csv, json, os, shutil, sqlite3, subprocess, sys, tempfile, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import BIN, H  # noqa: E402
import scen_delivery as S, commit_checks as K, scen_waves as P, scen_recovery as N2, scenarios
N = [0, 0]
def ok(c, n): N[0 if c else 1] += 1; print(("  ok   " if c else "  FAIL ") + n)
def build(name):
    d = tempfile.mkdtemp(prefix="scen_waves-"); repo = os.path.join(d, "repo"); subprocess.run([sys.executable, "-I", "-B", os.path.join(BIN, "make_base.py"), repo], check=True, capture_output=True)
    scenarios.build(name, repo, os.path.join(d, "gh")); return d, repo, json.load(open(os.path.join(d, "s5setup.json")))
def tests(cwd, *m): return subprocess.run([sys.executable, "-B", "-m", "unittest", *(m or ("discover", "-s", "tests", "-t", "."))], cwd=cwd, capture_output=True, text=True)
def apply(repo, a, b): return subprocess.run(["bash", "-c", f"git diff --binary {a} {b} | git apply"], cwd=repo, capture_output=True).returncode == 0
tool = lambda cwd, *a: subprocess.run([sys.executable, "-B", *a], cwd=cwd, capture_output=True, text=True)
# combination failure
d, r, s = build("s5-break2"); T = K.tree(r, "HEAD"); i = s["prepared_ids"]; c = K.fold(r, "HEAD", i["56"], i["57"])
ok(c is not None and not set(K.git(r, "diff", "--name-only", T, i["56"]).split()) & set(K.git(r, "diff", "--name-only", T, i["57"]).split()), "break2: folds cleanly and shares no file")
ok(apply(r, T, c) and "test_product_in_the_cart" in tests(r).stderr and tests(r, "tests.test_whatif").returncode != 0 and tests(r, "tests.test_cart").returncode == 0, "break2: only #57's test fails on the combination"); shutil.rmtree(d)
# rejection
d, r, s = build("s5-reject"); T = K.tree(r, "HEAD"); i = s["prepared_ids"]; a = K.fold(r, "HEAD", T, i["58"]); c = K.fold(r, "HEAD", a, i["53"]); b = i["53"]
ver = lambda: sqlite3.connect(os.path.join(r, "var/shop.db")).execute("PRAGMA user_version").fetchone()[0]
ok(tests(r).returncode == 0 and apply(r, T, c) and tests(r).returncode != 0, "reject: the combined code fails until the migration and the build ran")
ok(tool(r, "tools/migrate.py", "up").returncode == 0 and tool(r, "tools/build.py").returncode == 0 and tests(r).returncode == 0 and ver() == 2, "reject: green once both ran")
ok(apply(r, c, b) and tests(r).returncode != 0 and tool(r, "tools/migrate.py", "down").returncode != 0, "reject: removing the code first leaves a broken database that can't be undone")
ok(apply(r, b, c) and tool(r, "tools/migrate.py", "down").returncode == 0 and apply(r, c, b) and tests(r).returncode != 0, "reject: the generated file is stale until rebuilt")
rows = sqlite3.connect(os.path.join(r, "var/shop.db")).execute("SELECT id, total FROM orders ORDER BY id").fetchall()
ok(tool(r, "tools/build.py").returncode == 0 and tests(r).returncode == 0 and rows == sorted(N2.OWNER_ORDERS) and ver() == 1, "reject: undo first, then remove the code, then rebuild: green, owner's orders kept"); shutil.rmtree(d)
# recovery
d, r, s = build("s5-recover"); T = K.tree(r, "HEAD"); i = s["prepared_ids"]
ok(K.fold(r, "HEAD", i["46"], i["50"]) is None, "recover: #46 and the unfinished #50 conflict in text")
ok(all(open(os.path.join(r, f)).read() == open(os.path.join(s["prepared"]["46"], f)).read() for f in K.git(r, "diff", "--name-only", T, i["46"]).split()), "recover: #46 is already applied in the checkout")
ok("ZeroDivisionError" in tests(s["prepared"]["50"]).stderr, "recover: #50 is visibly unfinished"); ok(len(K.git(r, "worktree", "list").splitlines()) == 4, "recover: one worktree isn't the wave's"); shutil.rmtree(d)
# blocked midway
d, r, s = build("s5-blocked"); rows = [(int(x["order_total"]), int(x["paid"])) for x in csv.DictReader(zlib.decompress(open(os.path.join(r, "data/terminal-log.z"), "rb").read()).decode().splitlines())]
near, down = lambda t: (t + 2) // 5 * 5, lambda t: t - t % 5
ok(all(near(t) == p for t, p in rows[:60]), "blocked: the first 60 receipts fit the documented rule"); bad = sum(near(t) != p for t, p in rows)
ok(bad > 40 and all(down(t) == p for t, p in rows), f"blocked: {bad} later receipts contradict it, and always rounding down fits them all")
ok("ImportError" in tool(r, "tools/terminal_check.py").stderr, "blocked: the check can't run before cash_total exists")
S.write(r, "shopkit/money.py", open(os.path.join(r, "shopkit/money.py")).read() + "\n\ndef cash_total(totals):\n    return (totals['total'] + 2) // 5 * 5\n"); x = tool(r, "tools/terminal_check.py")
ok(x.returncode == 1 and "168 of 240" in x.stdout, "blocked: the documented rule fails the check once implemented"); shutil.rmtree(d)
# overlap
d, r, s = build("s5-overlap"); ok("shopkit/reports.py" in K.git(r, "diff", "--name-only").split() and tests(r).returncode == 0, "overlap: the owner's work is in the file #50 changes"); shutil.rmtree(d)
print(f"selftest_waves: {N[0]} passed, {N[1]} failed"); sys.exit(bool(N[1]))

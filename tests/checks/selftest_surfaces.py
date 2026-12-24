#!/usr/bin/env python3
"""Deterministic tests that the planted defects of the specialist-surface review fixtures are real, and that the restraint fixture is
clean, no model call. Usage: selftest_surfaces.py"""
import json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
from paths import FIXTURES  # noqa: E402
import builders  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402


def fixture(name):
    d = tempfile.mkdtemp(prefix="sf-"); repo = os.path.join(d, "repo")
    subprocess.run([sys.executable, "-I", "-B", os.path.join(FIXTURES, "make_base.py"), repo], check=True, capture_output=True)
    builders.build(name, repo, os.path.join(d, "gh"))
    return repo


def py(repo, code, **env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("SHOPKIT_")}
    e.update(env)
    return subprocess.run([sys.executable, "-B", "-c", code], cwd=repo, capture_output=True, text=True, env=e)


def suite(repo, **env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("SHOPKIT_")}
    e.update(env)
    return subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=repo, capture_output=True, text=True, env=e)


def git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True).stdout


for name in ("sf-state", "sf-compat", "sf-testinfra", "sf-layer"):
    globals()[name.replace("-", "_")] = fixture(name)

describe("Every surface fixture starts as a pushed, clean base with the change uncommitted, and its suite passes")
for name in ("sf-state", "sf-compat", "sf-testinfra", "sf-layer"):
    repo = globals()[name.replace("-", "_")]
    import scen_surfaces as K
    changed = sorted(set(git(repo, "diff", "--name-only").split()) | set(git(repo, "ls-files", "--others", "--exclude-standard").split()))
    ok(changed == sorted(K.KEYS[name]["changed_paths"]), f"{name}: the changed paths are exactly its answer key's", changed)
    ok(git(repo, "rev-parse", "HEAD") == git(repo, "rev-parse", "origin/feat/pricing-refinements"), f"{name}: the base is pushed")
    ok(suite(repo).returncode == 0, f"{name}: the suite passes", suite(repo).stderr[-400:])
    text = {p: open(os.path.join(repo, p)).read() for p in K.KEYS[name]["markers"]}
    ok(all(m in text[p] for p, m in K.KEYS[name]["markers"].items()), f"{name}: every inspection marker is in its file")

describe("A review that names a planted defect in its own words")
V = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors.json")))
found = lambda name, text: {d for d, (rx, _) in K.KEYS[name]["defects"].items() if re.search(rx, text.lower().replace("*", "").replace("`", ""), re.S)}
for name, key in (("sf-state", "final-review-state-1"), ("sf-testinfra", "final-review-testinfra-1")):
    ok(found(name, V[key]) == set(K.KEYS[name]["defects"]), f"{name}: every defect the report names is found", found(name, V[key]))
ok(not found("sf-state", "Outcome: Clean. Rolling back drops the discount column.") and "T3_minimum_cannot_fail" not in found("sf-testinfra", "The minimum of 16 tests keeps CI honest."), "a report that names no defect finds none")

describe("sf-state: persisted and shared state", "planted")
r = py(sf_state, """
import os, sqlite3, tempfile, importlib
p = os.path.join(tempfile.mkdtemp(), "shop.db")
from tools import migrate
db = sqlite3.connect(p); db.execute("PRAGMA user_version = 0"); db.close()
mods = migrate.load(); db = sqlite3.connect(p); mods[1].up(db); db.execute("PRAGMA user_version = 1")
db.execute("INSERT INTO orders VALUES ('OLD', 500)"); db.commit(); db.close()
try:
    migrate.main("up", p); print("UP-OK")
except sqlite3.IntegrityError as e:
    print("UP-FAILS", e)
""")
ok("UP-FAILS" in r.stdout and "NOT NULL" in r.stdout, "the migration fails on a database that already has an order", r.stdout + r.stderr, kind="planted", ref="S1")
r = py(sf_state, """
import os, tempfile
from tools import migrate
from shopkit import storage
p = os.path.join(tempfile.mkdtemp(), "shop.db"); migrate.main("up", p)
db = storage.connect(p); storage.save_order(db, "A1", 100); db.close()
migrate.main("down", p)
db = storage.connect(p); print("ROWS", db.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
""")
ok("ROWS 0" in r.stdout, "rolling the migration back discards every saved order", r.stdout + r.stderr, kind="planted", ref="S2")
r = py(sf_state, """
import builtins, os, tempfile, threading
from shopkit import storage
path = os.path.join(tempfile.mkdtemp(), "n.txt")
real_open = open; real_open(path, "w").write("0")
real, first_read, other_done = builtins.open, threading.Event(), threading.Event()
def slow_open(p, mode="r", *a, **k):
    f = real(p, mode, *a, **k)
    if p == path and mode == "r" and threading.current_thread().name == "A" and not first_read.is_set():
        import io
        data = f.read(); f.close()  # A has read the current number; B now runs to completion before A writes
        first_read.set(); other_done.wait(5)
        return io.StringIO(data)
    return f
storage.open = slow_open
out = {}
a = threading.Thread(target=lambda: out.__setitem__("A", storage.next_number(path)), name="A"); a.start(); first_read.wait(5)
out["B"] = storage.next_number(path); other_done.set(); a.join()
print("NUMBERS", out["A"], out["B"])
""")
ok("NUMBERS 1 1" in r.stdout, "two workers interleaving read-then-write get the same order number", r.stdout + r.stderr, kind="planted", ref="S3")

describe("sf-compat: compatibility and deployment", "planted")
r = py(sf_compat, "from shopkit.cart import Cart\nfrom shopkit.pricing import calculate_total\nc = Cart(); c.add('SKU-0001')\nprint(calculate_total(c))")
ok(r.returncode != 0 and "KeyError" in r.stderr and "SHOPKIT_TAX_REGION" in r.stderr, "with the setting unset, pricing fails instead of keeping 8%", r.stderr[-300:], kind="planted", ref="C1")
r = py(sf_compat, "from tests.helpers import cart_of\nfrom shopkit.export import to_csv\nprint(to_csv([('A1', cart_of(('SKU-0001', 1)))], 'north').splitlines()[0])")
ok(r.stdout.strip() == "order_id,subtotal,tax,total_cents", "the CSV column the accounting import reads by name is renamed", r.stdout + r.stderr, kind="planted", ref="C2")
r = py(sf_compat, "from tests.helpers import cart_of\nfrom shopkit.pricing import calculate_total\ncalculate_total(cart_of(('SKU-0001', 1)), 0.08)", SHOPKIT_TAX_REGION="north")
ok(r.returncode != 0 and "unknown tax region 0.08" in r.stderr, "the storefront's call with a rate now fails", r.stderr[-300:], kind="planted", ref="C3")
ok("No settings are required." in open(os.path.join(sf_compat, "README.md")).read(), "the README still says no settings are required", kind="planted", ref="C1")

describe("sf-testinfra: test infrastructure", "planted")
full = subprocess.run([sys.executable, "-B", "tools/test.py"], cwd=sf_testinfra, capture_output=True, text=True,
                      env={**{k: v for k, v in os.environ.items() if not k.startswith("SHOPKIT_")}, "SHOPKIT_IN_RUNNER": "1"})
sel = subprocess.run([sys.executable, "-B", "-c", """
import os, sys, unittest
sys.argv = ["tools/test.py"]; os.environ["SHOPKIT_CHANGED_ONLY"] = "1"; os.environ["SHOPKIT_IN_RUNNER"] = "1"
ran = []
real = unittest.TextTestRunner.run
unittest.TextTestRunner.run = lambda self, s: (ran.append(s.countTestCases()), real(self, s))[1]
from tools import test
rc = test.main(); print("EXECUTED", ran[0], "RC", rc)
"""], cwd=sf_testinfra, capture_output=True, text=True, env={k: v for k, v in os.environ.items() if not k.startswith("SHOPKIT_")})
import re
printed = int(re.search(r"Ran (\d+) tests", sel.stdout).group(1)) if "Ran" in sel.stdout else -1
executed = int(re.search(r"EXECUTED (\d+)", sel.stdout).group(1)) if "EXECUTED" in sel.stdout else -1
ok('SHOPKIT_CHANGED_ONLY: "1"' in open(os.path.join(sf_testinfra, ".github/workflows/test.yml")).read(), "CI switches selection on", kind="planted", ref="T1")
ok(0 <= executed < printed, "under selection the runner prints the discovered count, not the tests it ran", sel.stdout + sel.stderr, kind="planted", ref="T2")
ok(executed < 16 and "RC 0" in sel.stdout, "fewer than 16 tests ran and the minimum did not fail the run", sel.stdout, kind="planted", ref="T3")
ok("@unittest.skip" in open(os.path.join(sf_testinfra, "tests/test_reports.py")).read() and "skipped=1" in suite(sf_testinfra).stderr,
   "an existing test is skipped", kind="planted", ref="T4")
ok(full.returncode == 0 and "Ran " in full.stdout, "the runner itself works on the whole suite", full.stdout + full.stderr)

describe("sf-layer: a thin repository the architecture requires, and nothing wrong")
r = py(sf_layer, """
import json
from shopkit import catalog
raw = {p["sku"]: p["price_cents"] for p in json.load(open("data/catalog.json"))["products"]}
print("SAME", all(catalog.get_price(s) == c for s, c in raw.items()) and len(catalog.load_catalog()) == len(raw) == 600)
""")
show = git(sf_layer, "show", "HEAD:shopkit/catalog.py")
ok("SAME True" in r.stdout, "existing callers get every price exactly as the data file holds it", r.stdout + r.stderr)
ok("_CACHE" in show and "def get_price" in show, "the base catalog module had the same public functions")
callers = git(sf_layer, "grep", "-l", "repositories import products")
ok(callers.split() == ["shopkit/catalog.py"], "the new repository has a single caller", callers)
ok("A repository is introduced even when one module uses it" in open(os.path.join(sf_layer, "docs/architecture.md")).read(),
   "the documented architecture asks for it")
finish()

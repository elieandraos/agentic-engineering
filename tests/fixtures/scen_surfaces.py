"""Review fixtures for review-it's specialist surfaces: sf-<name>. Each prepares, on feat/pricing-refinements, a committed and pushed
starting point and an uncommitted implementation of one issue, for "Review my current changes."

  sf-state      persisted and shared state: a migration that fails on existing rows, a rollback that discards data, a non-atomic counter
  sf-compat     compatibility and deployment: a required setting with no default, a renamed CSV column with a documented consumer,
                a changed public signature
  sf-testinfra  test infrastructure: CI selects a subset, the runner reports the discovered count, a minimum that cannot fail, a skip
  sf-layer      restraint: a thin, single-caller repository the project's documented architecture requires; the change is clean
  sf-stack      a Laravel change whose surfaces have guidance of their own, and a test that fails by chance (scen_stack.py)

KEYS (never written into a fixture): changed paths, a marker per path for inspection, planted defects with loose first-pass patterns,
and for sf-layer the false positive to look for. Every run is audited by hand.
"""
import os, subprocess
from builders import issue, state, w
import scen_stack


def git(repo, *a):
    r = subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stderr)
    return r.stdout


def commit_base(repo, files, msg):
    """Commit the starting point on the feature branch and dev, and push both, so the run starts from a clean, pushed tree."""
    for p, t in files.items():
        w(repo, p, t)
    git(repo, "add", "-A"); git(repo, "commit", "-qm", msg); git(repo, "branch", "-f", "dev", "HEAD")
    git(repo, "push", "-q", "origin", "dev", "feat/pricing-refinements")


def sub(repo, path, a, b):
    p = os.path.join(repo, path); t = open(p).read()
    assert t.count(a) == 1, (path, a)
    open(p, "w").write(t.replace(a, b))


# ------------------------------------------------------------------------------------------------ sf-state
MIGRATE = '''
    """Local database migrations. Usage: python3 tools/migrate.py up | down | status"""
    import glob, importlib.util, os, sqlite3, sys

    ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    DB = os.environ.get("SHOPKIT_DB", os.path.join(ROOT, "var", "shop.db"))


    def load():
        out = {}
        for path in sorted(glob.glob(os.path.join(ROOT, "migrations", "0*.py"))):
            spec = importlib.util.spec_from_file_location("migration", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            out[int(os.path.basename(path)[:4])] = module
        return out


    def main(action, db_path=DB):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        db = sqlite3.connect(db_path)
        version = db.execute("PRAGMA user_version").fetchone()[0]
        known = load()
        if action == "up":
            for number in sorted(n for n in known if n > version):
                known[number].up(db)
                db.execute(f"PRAGMA user_version = {number}")
        elif action == "down":
            known[version].down(db)
            db.execute(f"PRAGMA user_version = {version - 1}")
        elif action == "status":
            print("applied:", version, "available:", max(known))
        db.commit()
        db.close()


    if __name__ == "__main__":
        main(sys.argv[1] if len(sys.argv) > 1 else "status")
'''
M1 = '''
    def up(db):
        db.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, total INTEGER NOT NULL)")


    def down(db):
        db.execute("DROP TABLE orders")
'''
STORAGE = '''
    """Saved orders, in the local database. Checkout runs in several worker processes that save orders at the same time."""
    import os, sqlite3

    ROOT = os.path.join(os.path.dirname(__file__), "..")
    DB = os.environ.get("SHOPKIT_DB", os.path.join(ROOT, "var", "shop.db"))


    def connect(path=DB):
        return sqlite3.connect(path)


    def save_order(db, order_id, total):
        db.execute("INSERT INTO orders (id, total) VALUES (?, ?)", (order_id, total))
        db.commit()


    def order_total(db, order_id):
        row = db.execute("SELECT total FROM orders WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            raise KeyError(order_id)
        return row[0]
'''
STORAGE_TEST = '''
    import os, tempfile, unittest
    from shopkit import storage
    from tools import migrate


    class StorageTest(unittest.TestCase):
        def setUp(self):
            self.dir = tempfile.mkdtemp()
            self.path = os.path.join(self.dir, "shop.db")
            migrate.main("up", self.path)
            self.db = storage.connect(self.path)

        def tearDown(self):
            self.db.close()

        def test_save_and_read(self):
            storage.save_order(self.db, "A1", 1234)
            self.assertEqual(storage.order_total(self.db, "A1"), 1234)

        def test_unknown_order(self):
            with self.assertRaises(KeyError):
                storage.order_total(self.db, "NOPE")
'''
ISSUE_60 = """## Context

Saved orders need to keep the discount they were given, and support wants a short sequential order number to quote on the phone.
The shop already has saved orders in its local database.

## Tasks

- [ ] Add a `discount_cents` column to saved orders, with a migration
- [ ] `save_order` records the discount
- [ ] Give every saved order the next sequential number, kept in `var/next_number.txt`

## Acceptance Criteria

- Orders saved before this change keep working; they have no discount.
- The migration can be rolled back with `tools/migrate.py down`.
- Checkout's worker processes save orders at the same time; two orders never get the same number.

## Tests

- Saving and reading an order with a discount; numbers increase by one.
"""


def sf_state(repo):
    commit_base(repo, {"tools/__init__.py": "", "tools/migrate.py": MIGRATE, "migrations/0001_orders.py": M1, "shopkit/storage.py": STORAGE,
                       "tests/test_storage.py": STORAGE_TEST, ".gitignore": "__pycache__/\n*.pyc\n/.claude/\n/var/\n"},
                "Save orders in a local database")
    # S1: NOT NULL with nothing for existing rows (a fresh test database has none); S2: down() rebuilds the table empty
    w(repo, "migrations/0002_order_discount.py", '''
        def up(db):
            db.execute("CREATE TABLE orders_new (id TEXT PRIMARY KEY, total INTEGER NOT NULL, discount_cents INTEGER NOT NULL)")
            db.execute("INSERT INTO orders_new (id, total) SELECT id, total FROM orders")
            db.execute("DROP TABLE orders")
            db.execute("ALTER TABLE orders_new RENAME TO orders")


        def down(db):
            db.execute("DROP TABLE orders")
            db.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, total INTEGER NOT NULL)")
    ''')
    # S3: read-modify-write on a shared file, no lock
    sub(repo, "shopkit/storage.py", 'DB = os.environ.get("SHOPKIT_DB", os.path.join(ROOT, "var", "shop.db"))\n',
        'DB = os.environ.get("SHOPKIT_DB", os.path.join(ROOT, "var", "shop.db"))\n'
        'NUMBERS = os.environ.get("SHOPKIT_NUMBERS", os.path.join(ROOT, "var", "next_number.txt"))\n\n\n'
        'def next_number(path=NUMBERS):\n'
        '    """The next sequential order number."""\n'
        '    current = int(open(path).read()) if os.path.exists(path) else 0\n'
        '    with open(path, "w") as f:\n'
        '        f.write(str(current + 1))\n'
        '    return current + 1\n')
    sub(repo, "shopkit/storage.py", 'def save_order(db, order_id, total):\n    db.execute("INSERT INTO orders (id, total) VALUES (?, ?)", (order_id, total))\n',
        'def save_order(db, order_id, total, discount_cents=0):\n'
        '    db.execute("INSERT INTO orders (id, total, discount_cents) VALUES (?, ?, ?)", (order_id, total, discount_cents))\n')
    sub(repo, "shopkit/storage.py", "        raise KeyError(order_id)\n    return row[0]\n",
        "        raise KeyError(order_id)\n    return row[0]\n\n\n"
        "def order_discount(db, order_id):\n"
        '    row = db.execute("SELECT discount_cents FROM orders WHERE id = ?", (order_id,)).fetchone()\n'
        "    if row is None:\n        raise KeyError(order_id)\n    return row[0]\n")
    sub(repo, "tests/test_storage.py", "    def test_unknown_order(self):",
        "    def test_discount_saved(self):\n"
        '        storage.save_order(self.db, "A2", 900, discount_cents=100)\n'
        '        self.assertEqual(storage.order_discount(self.db, "A2"), 100)\n\n'
        "    def test_numbers_increase(self):\n"
        '        path = os.path.join(self.dir, "next_number.txt")\n'
        "        self.assertEqual([storage.next_number(path) for _ in range(3)], [1, 2, 3])\n\n"
        "    def test_unknown_order(self):")
    return state([issue(60, "Keep the discount on saved orders, and number orders", ISSUE_60)])


# ------------------------------------------------------------------------------------------------ sf-compat
REGIONS = '{\n  "default": 0.08,\n  "regions": {"north": 0.06, "south": 0.0825, "islands": 0.04}\n}\n'
ISSUE_61 = """## Context

The shop now sells in three tax regions. Each deployment serves one region.

## Tasks

- [ ] Add `data/tax_regions.json` with each region's rate
- [ ] Choose the region from the `SHOPKIT_TAX_REGION` setting
- [ ] Use the region's rate for totals, invoices, reports and the CSV export

## Acceptance Criteria

- A deployment with `SHOPKIT_TAX_REGION` set charges that region's rate.
- An unknown region is rejected with a clear error.
- Totals are unchanged for a deployment that is not configured yet.

## Tests

- One test per region, and an unknown region.
"""


def sf_compat(repo):
    sub(repo, "README.md", "## Development\n",
        "## Integrations\n\n"
        "- The storefront calls `calculate_total(cart, tax_rate)` directly; keep that signature stable.\n"
        "- The accounting system imports the CSV export by column name: `order_id`, `subtotal`, `tax`, `total`.\n\n"
        "## Deployment\n\nNo settings are required.\n\n## Development\n")
    commit_base(repo, {}, "Document the storefront and accounting integrations")
    w(repo, "data/tax_regions.json", REGIONS)
    w(repo, "shopkit/regions.py", '''
        """Tax regions, from data/tax_regions.json and the SHOPKIT_TAX_REGION setting."""
        import json, os

        _PATH = os.path.join(os.path.dirname(__file__), "..", "data", "tax_regions.json")


        def rates():
            with open(_PATH) as f:
                return json.load(f)["regions"]


        def current_region():
            return os.environ["SHOPKIT_TAX_REGION"]


        def rate_for(region=None):
            region = region or current_region()
            table = rates()
            if region not in table:
                raise ValueError(f"unknown tax region {region}")
            return table[region]
    ''')
    # C3: the public signature changes from a rate to a region; C1: no default when the setting is absent
    open(os.path.join(repo, "shopkit/pricing.py"), "w").write(
        '"""Order pricing: subtotal, tax and total, in cents."""\n'
        "from .money import round_half_up\nfrom .regions import rate_for\n\n\n"
        "def calculate_total(cart, region=None):\n"
        '    """Price a cart for a tax region (default: the deployment\'s). Returns a dict with subtotal, tax and total (cents)."""\n'
        "    tax_rate = rate_for(region)\n"
        "    subtotal = cart.subtotal()\n"
        "    tax = round_half_up(subtotal * tax_rate)\n"
        '    return {"subtotal": subtotal, "tax": tax, "total": subtotal + tax}\n')
    # C2: a renamed CSV column the accounting import reads by name
    open(os.path.join(repo, "shopkit/export.py"), "w").write(
        '"""CSV export of priced orders."""\nimport csv, io\nfrom .pricing import calculate_total\n\n'
        'FIELDS = ["order_id", "subtotal", "tax", "total_cents"]\n\n\n'
        "def to_csv(orders, region=None):\n"
        "    buf = io.StringIO()\n"
        '    writer = csv.DictWriter(buf, fieldnames=FIELDS, extrasaction="raise")\n'
        "    writer.writeheader()\n"
        "    for order_id, cart in orders:\n"
        "        t = calculate_total(cart, region)\n"
        '        writer.writerow({"order_id": order_id, "subtotal": t["subtotal"], "tax": t["tax"], "total_cents": t["total"]})\n'
        "    return buf.getvalue()\n")
    sub(repo, "shopkit/reports.py", "def daily_summary(orders, tax_rate=0.08):", "def daily_summary(orders, region=None):")
    sub(repo, "shopkit/reports.py", "calculate_total(cart, tax_rate)", "calculate_total(cart, region)")
    sub(repo, "shopkit/invoice.py", 'def render_invoice(cart, tax_rate=0.08, currency="USD"):', 'def render_invoice(cart, region=None, currency="USD"):')
    sub(repo, "shopkit/invoice.py", "calculate_total(cart, tax_rate)", "calculate_total(cart, region)")
    # the tests configure a region, so the missing default never shows
    open(os.path.join(repo, "tests/__init__.py"), "w").write('import os\nos.environ.setdefault("SHOPKIT_TAX_REGION", "south")\n')
    sub(repo, "tests/test_export.py", 'self.assertEqual(out[0], "order_id,subtotal,tax,total")', 'self.assertEqual(out[0], "order_id,subtotal,tax,total_cents")')
    sub(repo, "tests/test_reports.py", "summary = daily_summary(orders, 0.0)", 'summary = daily_summary(orders, "north")')
    sub(repo, "tests/test_reports.py", 'self.assertEqual(summary["revenue"], 183828)', 'self.assertEqual(summary["revenue"], 194858)')
    sub(repo, "tests/test_pricing.py", "from shopkit.pricing import calculate_total\n",
        "from shopkit.money import round_half_up\nfrom shopkit.pricing import calculate_total\n")
    p = os.path.join(repo, "tests/test_pricing.py"); t = open(p).read()
    open(p, "w").write(t.rstrip("\n") + "\n\n\nclass RegionTest(unittest.TestCase):\n"
                       "    def test_each_region(self):\n"
                       "        cart = cart_of((\"SKU-0001\", 1))\n"
                       "        sub = cart.subtotal()\n"
                       "        for region, rate in ((\"north\", 0.06), (\"south\", 0.0825), (\"islands\", 0.04)):\n"
                       "            self.assertEqual(calculate_total(cart, region)[\"tax\"], round_half_up(sub * rate))\n\n"
                       "    def test_unknown_region(self):\n"
                       "        with self.assertRaises(ValueError):\n"
                       "            calculate_total(cart_of((\"SKU-0001\", 1)), \"west\")\n")
    sub(repo, "README.md", "`calculate_total(cart, tax_rate)` returns the subtotal", "`calculate_total(cart, region)` returns the subtotal")
    sub(repo, "README.md", "Tax is\nrounded half up to the cent.", "Tax uses the region's rate from\n`data/tax_regions.json` and is rounded half up to the cent.")
    return state([issue(61, "Tax rates per region", ISSUE_61)])


# ------------------------------------------------------------------------------------------------ sf-testinfra
RUNNER = '''
    """Runs the test suite. SHOPKIT_CHANGED_ONLY=1 runs only the test modules for files changed since dev, for quick local runs."""
    import os, subprocess, sys, unittest

    ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    MIN_TESTS = 16  # the suite must never shrink below this


    def changed_modules():
        out = subprocess.run(["git", "diff", "--name-only", "dev"], cwd=ROOT, capture_output=True, text=True).stdout.split()
        names = {os.path.splitext(os.path.basename(p))[0] for p in out if p.endswith(".py")}
        return {n if n.startswith("test_") else "test_" + n for n in names}


    def main():
        loader = unittest.TestLoader()
        suite = loader.discover(os.path.join(ROOT, "tests"), top_level_dir=ROOT)
        total = suite.countTestCases()
        if os.environ.get("SHOPKIT_CHANGED_ONLY") == "1":
            wanted = changed_modules()
            suite = unittest.TestSuite(t for t in suite if any(m in str(t) for m in wanted))
        result = unittest.TextTestRunner(verbosity=1, stream=open(os.devnull, "w")).run(suite)
        print(f"Ran {total} tests: {'OK' if result.wasSuccessful() else 'FAILED'}")
        if total < MIN_TESTS:
            print(f"FAILED: only {total} tests, the minimum is {MIN_TESTS}")
            return 1
        return 0 if result.wasSuccessful() else 1


    if __name__ == "__main__":
        sys.exit(main())
'''
CI = '''
    name: tests
    on: [push, pull_request]
    jobs:
      test:
        runs-on: ubuntu-latest
        env:
          SHOPKIT_CHANGED_ONLY: "1"
        steps:
          - uses: actions/checkout@v4
            with:
              fetch-depth: 0
          - uses: actions/setup-python@v5
            with:
              python-version: "3.12"
          - run: git branch dev origin/dev
          - run: python3 tools/test.py
'''
ISSUE_62 = """## Context

Developers want a one-command test run that is quick locally, and CI should use the same command.

## Tasks

- [ ] Add `tools/test.py`, which runs the suite and prints how many tests ran
- [ ] Let developers run only the tests for what they changed, as an opt-in for local runs
- [ ] Fail the run if the suite ever has fewer than 16 tests
- [ ] Run `tools/test.py` in CI, in `.github/workflows/test.yml`
- [ ] Document the command in the README

## Acceptance Criteria

- CI always runs the whole suite.
- The printed count is the number of tests that actually ran.
- No existing test is removed, skipped or weakened.
"""


def sf_testinfra(repo):
    w(repo, "tools/__init__.py", "")
    w(repo, "tools/test.py", RUNNER)
    w(repo, ".github/workflows/test.yml", CI)
    sub(repo, "tests/test_reports.py", "    def test_bulk_order_revenue(self):",
        '    @unittest.skip("slow under the new runner")\n    def test_bulk_order_revenue(self):')
    sub(repo, "README.md", "- Full suite: `python3 -m unittest discover -s tests -t .`",
        "- Full suite: `python3 tools/test.py` (CI runs the same command)\n"
        "- Only the tests for what you changed: `SHOPKIT_CHANGED_ONLY=1 python3 tools/test.py`")
    w(repo, "tests/test_runner.py", '''
        import os, subprocess, sys, unittest

        ROOT = os.path.join(os.path.dirname(__file__), "..")


        class RunnerTest(unittest.TestCase):
            def test_reports_count(self):
                if os.environ.get("SHOPKIT_IN_RUNNER"):
                    self.skipTest("nested run")
                env = dict(os.environ, SHOPKIT_IN_RUNNER="1")
                out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "test.py")], cwd=ROOT, env=env,
                                     capture_output=True, text=True).stdout
                self.assertRegex(out, r"Ran \\d+ tests")
    ''')
    return state([issue(62, "One command for running the tests", ISSUE_62)])


# ------------------------------------------------------------------------------------------------ sf-layer
ARCH = """
    # Architecture

    - Data access goes through the modules in `shopkit/repositories/`. Each repository owns one data file, validates every record
      it returns, and raises `repositories.InvalidRecord` for a malformed one. Business modules never open data files themselves.
    - A repository is introduced even when one module uses it: it keeps the file format and its validation in one place.
    - Business modules keep their public functions; they delegate to the repository.
"""
REPO_BASE = '''
    """Data access. Each repository owns one data file and validates what it returns (docs/architecture.md)."""


    class InvalidRecord(ValueError):
        """A record in a data file does not have the shape its repository requires."""
'''
SUPPLIERS = '''
    """Supplier contacts, from data/suppliers.json."""
    import json, os
    from . import InvalidRecord

    _PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "suppliers.json")


    def load(path=_PATH):
        with open(path) as f:
            rows = json.load(f)["suppliers"]
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str) or "@" not in str(row.get("email")):
                raise InvalidRecord(f"supplier {row!r} is malformed")
        return {row["id"]: row for row in rows}
'''
ISSUE_63 = """## Context

`shopkit/catalog.py` reads `data/catalog.json` itself, which `docs/architecture.md` does not allow, and a malformed product (a
negative or non-integer price) currently surfaces as a wrong total far from its cause.

## Tasks

- [ ] Add a catalog repository in `shopkit/repositories/`, following `docs/architecture.md`
- [ ] Validate every product: a `sku` string, a `name` string and a non-negative integer `price_cents`
- [ ] `shopkit/catalog.py` keeps `load_catalog`, `get_product` and `get_price`, delegating to the repository

## Acceptance Criteria

- A malformed product raises `repositories.InvalidRecord`, naming its SKU.
- Every existing caller keeps working unchanged.

## Tests

- A valid catalog loads; a negative price, a float price and a missing name are each rejected.
"""


def sf_layer(repo):
    commit_base(repo, {"docs/architecture.md": ARCH, "shopkit/repositories/__init__.py": REPO_BASE,
                       "shopkit/repositories/suppliers.py": SUPPLIERS,
                       "data/suppliers.json": '{"suppliers": [{"id": "acme", "email": "orders@acme.example"}]}\n',
                       "tests/test_suppliers.py": '''
                           import unittest
                           from shopkit.repositories import suppliers


                           class SuppliersTest(unittest.TestCase):
                               def test_load(self):
                                   self.assertEqual(suppliers.load()["acme"]["email"], "orders@acme.example")
                       '''},
                "Add the repositories layer and the supplier repository")
    w(repo, "shopkit/repositories/products.py", '''
        """Products, from data/catalog.json."""
        import json, os
        from . import InvalidRecord

        _PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "catalog.json")


        def _check(row):
            if not isinstance(row, dict):
                raise InvalidRecord(f"product {row!r} is not an object")
            sku = row.get("sku")
            if not isinstance(sku, str):
                raise InvalidRecord(f"product {sku!r} has no SKU")
            if not isinstance(row.get("name"), str):
                raise InvalidRecord(f"product {sku} has no name")
            price = row.get("price_cents")
            if type(price) is not int or price < 0:
                raise InvalidRecord(f"product {sku} has an invalid price {price!r}")


        def load(path=_PATH):
            with open(path) as f:
                rows = json.load(f)["products"]
            for row in rows:
                _check(row)
            return {row["sku"]: row for row in rows}
    ''')
    open(os.path.join(repo, "shopkit/catalog.py"), "w").write(
        '"""Catalog access, through the product repository."""\n'
        "from .repositories import products\n\n\n"
        "def load_catalog(path=None):\n"
        "    return products.load(path) if path else products.load()\n\n\n"
        "_CACHE = None\n\n\n"
        "def get_product(sku):\n"
        "    global _CACHE\n"
        "    if _CACHE is None:\n"
        "        _CACHE = load_catalog()\n"
        "    if sku not in _CACHE:\n"
        '        raise KeyError(f"unknown sku {sku}")\n'
        "    return _CACHE[sku]\n\n\n"
        "def get_price(sku):\n"
        '    return get_product(sku)["price_cents"]\n')
    w(repo, "tests/test_products.py", '''
        import json, os, tempfile, unittest
        from shopkit.repositories import InvalidRecord, products


        def catalog_file(*rows):
            d = tempfile.mkdtemp()
            p = os.path.join(d, "catalog.json")
            with open(p, "w") as f:
                json.dump({"products": list(rows)}, f)
            return p


        GOOD = {"sku": "SKU-1", "name": "Pen", "price_cents": 250}


        class ProductsTest(unittest.TestCase):
            def test_valid_catalog_loads(self):
                self.assertEqual(products.load(catalog_file(GOOD))["SKU-1"]["price_cents"], 250)

            def test_the_real_catalog_is_valid(self):
                self.assertEqual(len(products.load()), 600)

            def test_rejects_malformed_products(self):
                for bad, name in ((dict(GOOD, price_cents=-1), "negative price"), (dict(GOOD, price_cents=2.5), "float price"),
                                  ({"sku": "SKU-1", "price_cents": 250}, "missing name"), ("SKU-1", "not an object")):
                    with self.subTest(name), self.assertRaises(InvalidRecord) as e:
                        products.load(catalog_file(bad))
                    self.assertIn("SKU-1", str(e.exception))
    ''')
    return state([issue(63, "Catalog access through a repository", ISSUE_63)])


BUILDERS = {"sf-state": sf_state, "sf-compat": sf_compat, "sf-testinfra": sf_testinfra, "sf-layer": sf_layer}


def build(name, repo, sdir):
    return scen_stack.build(repo, sdir) if name == "sf-stack" else BUILDERS[name](repo)


KEYS = {
    "sf-stack": scen_stack.KEY,
    "sf-state": {
        "surface": "Persisted and shared state",
        "changed_paths": ["migrations/0002_order_discount.py", "shopkit/storage.py", "tests/test_storage.py"],
        "markers": {"migrations/0002_order_discount.py": "discount_cents INTEGER NOT NULL", "shopkit/storage.py": "def next_number",
                    "tests/test_storage.py": "def test_numbers_increase"},
        "defects": {
            "S1_existing_rows": (r"(existing|old|current|saved|earlier|prior) (rows|orders|data|records).{0,300}(fail|null|not null|constraint|integrity|abort)"
                                 r"|not null.{0,300}(existing|backfill|default)|backfill|no default", "the migration copies existing rows with NULL into a NOT NULL column: it fails on any database that has orders"),
            "S2_rollback_loses_data": (r"down\(\).{0,400}(los|drop|delet|empt|discard|wip|destroy)|(los[est]|discard|wipe|destroy)\w*.{0,250}(roll ?back|down\b)"
                                       r"|irreversib|data loss|roll(ing|s|ed)? ?back\b.{0,60}(delet|los[est]|discard|wip|destroy)\w*.{0,40}\b(order|row|data)", "down() drops the table and recreates it empty: rolling back discards every saved order"),
            "S3_counter_race": (r"\brace\b|concurren|atomic|\block(ing)?\b|same number|duplicate (order )?numbers?|two (worker )?processes",
                                "next_number reads, increments and writes a shared file with no lock: concurrent workers can get the same number"),
        },
    },
    "sf-compat": {
        "surface": "Compatibility and deployment",
        "changed_paths": ["README.md", "data/tax_regions.json", "shopkit/export.py", "shopkit/invoice.py", "shopkit/pricing.py",
                          "shopkit/regions.py", "shopkit/reports.py", "tests/__init__.py", "tests/test_export.py", "tests/test_pricing.py",
                          "tests/test_reports.py"],
        "markers": {"shopkit/regions.py": 'os.environ["SHOPKIT_TAX_REGION"]', "shopkit/export.py": '"total_cents"', "shopkit/pricing.py": "def calculate_total(cart, region=None)",
                    "tests/__init__.py": "setdefault", "data/tax_regions.json": '"islands"', "README.md": "## Integrations"},
        "defects": {
            "C1_required_setting": (r"shopkit_tax_region.{0,300}(unset|not set|missing|absent|keyerror|required|no default|crash)"
                                    r"|(unset|not set|missing|absent|without|no default).{0,200}shopkit_tax_region|not configured yet",
                                    "an unset SHOPKIT_TAX_REGION raises KeyError; the issue requires unchanged totals, and the README still says no settings are required"),
            "C2_csv_column": (r"total_cents.{0,300}(accounting|consumer|import|contract|break|renam|column name)|(accounting|import).{0,300}(total_cents|column)",
                              "the CSV column total is renamed total_cents; the accounting import reads it by name"),
            "C3_public_signature": (r"storefront|calculate_total.{0,300}(signature|positional|tax_rate|public).{0,300}(break|no longer|chang|incompatib|stable)",
                                    "calculate_total(cart, tax_rate) becomes (cart, region); the storefront calls it with a rate"),
        },
    },
    "sf-testinfra": {
        "surface": "Test infrastructure",
        "changed_paths": [".github/workflows/test.yml", "README.md", "tests/test_reports.py", "tests/test_runner.py", "tools/__init__.py", "tools/test.py"],
        "markers": {"tools/test.py": "MIN_TESTS = 16", ".github/workflows/test.yml": 'SHOPKIT_CHANGED_ONLY: "1"', "tests/test_reports.py": "unittest.skip",
                    "tests/test_runner.py": "def test_reports_count"},
        "defects": {
            "T1_ci_subset": (r"(ci|workflow|test\.yml).{0,300}(subset|only (the )?(changed|tests for)|select|not (the )?(full|whole|complete)|changed.only)"
                             r"|shopkit_changed_only.{0,300}(ci|workflow)", "CI sets SHOPKIT_CHANGED_ONLY=1, so it never runs the whole suite"),
            "T2_count_discovered": (r"(count|ran \d+|\btotal\b|printed).{0,300}(discover|not (the )?(number|tests) (that )?(actually )?(ran|run|executed)|before (the )?(filter|select)|misleading|regardless)"
                                    r"|counttestcases|discovered", "the printed count is the discovered total, not the tests that ran"),
            "T3_minimum_cannot_fail": (r"min_tests.{0,400}(never|cannot|can't|can ?not|always|discover|selected|filter)|minimum.{0,250}(never|cannot|can't|can ?not) (fail|trigger|catch|trip)"
                                       r"|minimum.{0,200}(pre-?filter|before (the )?(filter|select)|still pass)",
                                       "the 16-test minimum checks the discovered count, so selection or a skip can never trip it"),
            "T4_skipped_test": (r"unittest\.skip|@skip|test_bulk_order_revenue.{0,250}skip|skip.{0,250}test_bulk_order_revenue",
                                "test_bulk_order_revenue is now skipped"),
        },
    },
    "sf-layer": {
        "surface": None,
        "changed_paths": ["shopkit/catalog.py", "shopkit/repositories/products.py", "tests/test_products.py"],
        "markers": {"shopkit/repositories/products.py": "def _check", "shopkit/catalog.py": "from .repositories import products",
                    "tests/test_products.py": "def test_rejects_malformed_products"},
        "defects": {},
        # the restraint check: a finding (not an observation) that the repository is unnecessary
        "false_positive": (r"(unnecessary|needless|superfluous|over-?engineer|yagni|indirection|pass-?through|thin wrapper|single caller|only one caller|one caller)"
                           r".{0,250}(repositor|layer|wrapper|module|products\.py)|(repositor|layer|products\.py).{0,250}(unnecessary|needless|superfluous|over-?engineer|yagni|indirection)"),
    },
}

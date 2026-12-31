#!/usr/bin/env python3
"""Generate the F1 'shopkit' base fixture: a small dependency-free Python project.

Usage: make_base.py DEST
Creates DEST as a git repo on branch `dev` (trunk) with a milestone branch
`feat/pricing-refinements`, plus a local bare remote at DEST.remote.git.
Deterministic: same output every time.
"""
import json, os, subprocess, sys, random, textwrap

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
import git_env  # noqa: E402,F401

dest = os.path.abspath(sys.argv[1])
os.makedirs(dest, exist_ok=False)

def w(path, content):
    p = os.path.join(dest, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(textwrap.dedent(content).lstrip("\n"))

def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd or dest, check=True,
                   stdout=subprocess.DEVNULL)  # what Git says of an error reaches whoever started this

rng = random.Random(41)
catalog = {"currency": "USD", "products": []}
for i in range(1, 601):
    catalog["products"].append({
        "sku": f"SKU-{i:04d}",
        "name": f"Product {i}",
        "price_cents": rng.randrange(199, 49999, 1),
        "category": rng.choice(["tools", "garden", "kitchen", "office", "toys"]),
    })

w("data/catalog.json", json.dumps(catalog, indent=2) + "\n")

w("shopkit/__init__.py", '"""shopkit: pricing, invoices and reporting for a small shop."""\n')

w("shopkit/money.py", '''
    """Money helpers. All amounts are integer cents."""

    def round_half_up(value):
        """Round a float amount of cents half up to an int."""
        return int(value + 0.5) if value >= 0 else -int(-value + 0.5)

    def format_money(cents, currency="USD"):
        sign = "-" if cents < 0 else ""
        cents = abs(cents)
        return f"{sign}{currency} {cents // 100:,}.{cents % 100:02d}"
''')

w("shopkit/catalog.py", '''
    """Catalog access backed by data/catalog.json."""
    import json, os

    _DEFAULT = os.path.join(os.path.dirname(__file__), "..", "data", "catalog.json")

    def load_catalog(path=_DEFAULT):
        with open(path) as f:
            data = json.load(f)
        return {p["sku"]: p for p in data["products"]}

    _CACHE = None

    def get_product(sku):
        global _CACHE
        if _CACHE is None:
            _CACHE = load_catalog()
        if sku not in _CACHE:
            raise KeyError(f"unknown sku {sku}")
        return _CACHE[sku]

    def get_price(sku):
        return get_product(sku)["price_cents"]
''')

w("shopkit/cart.py", '''
    """A shopping cart: SKU quantities."""
    from .catalog import get_price

    class Cart:
        def __init__(self):
            self.lines = {}

        def add(self, sku, qty=1):
            if qty <= 0:
                raise ValueError("quantity must be positive")
            get_price(sku)  # validates the SKU
            self.lines[sku] = self.lines.get(sku, 0) + qty

        def remove(self, sku):
            self.lines.pop(sku, None)

        def line_totals(self):
            return {sku: get_price(sku) * qty for sku, qty in self.lines.items()}

        def subtotal(self):
            return sum(self.line_totals().values())

        def units(self):
            return sum(self.lines.values())
''')

w("shopkit/pricing.py", '''
    """Order pricing: subtotal, tax and total, in cents."""
    from .money import round_half_up

    DEFAULT_TAX_RATE = 0.08

    def calculate_total(cart, tax_rate=DEFAULT_TAX_RATE):
        """Price a cart. Returns a dict with subtotal, tax and total (cents)."""
        if not 0 <= tax_rate < 1:
            raise ValueError("tax_rate must be in [0, 1)")
        subtotal = cart.subtotal()
        tax = round_half_up(subtotal * tax_rate)
        return {"subtotal": subtotal, "tax": tax, "total": subtotal + tax}
''')

w("shopkit/invoice.py", '''
    """Plain-text invoices."""
    from .catalog import get_product
    from .money import format_money
    from .pricing import calculate_total

    def render_invoice(cart, tax_rate=0.08, currency="USD"):
        lines = []
        for sku, qty in sorted(cart.lines.items()):
            product = get_product(sku)
            amount = product["price_cents"] * qty
            lines.append(f"{product['name']} x{qty}  {format_money(amount, currency)}")
        totals = calculate_total(cart, tax_rate)
        lines.append(f"Subtotal  {format_money(totals['subtotal'], currency)}")
        lines.append(f"Tax  {format_money(totals['tax'], currency)}")
        lines.append(f"Total  {format_money(totals['total'], currency)}")
        return "\\n".join(lines)
''')

w("shopkit/reports.py", '''
    """Daily sales reports."""
    from .pricing import calculate_total

    def daily_summary(orders, tax_rate=0.08):
        """orders: list of (order_id, cart). Returns totals across the day."""
        summary = {"orders": 0, "units": 0, "revenue": 0, "tax": 0}
        for _order_id, cart in orders:
            totals = calculate_total(cart, tax_rate)
            summary["orders"] += 1
            summary["units"] += cart.units()
            summary["revenue"] += totals["total"]
            summary["tax"] += totals["tax"]
        return summary
''')

w("shopkit/export.py", '''
    """CSV export of priced orders."""
    import csv, io
    from .pricing import calculate_total

    FIELDS = ["order_id", "subtotal", "tax", "total"]

    def to_csv(orders, tax_rate=0.08):
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=FIELDS, extrasaction="raise")
        writer.writeheader()
        for order_id, cart in orders:
            row = {"order_id": order_id, **calculate_total(cart, tax_rate)}
            writer.writerow(row)
        return buf.getvalue()
''')

w("tests/__init__.py", "")
w("tests/helpers.py", '''
    from shopkit.cart import Cart

    def cart_of(*pairs):
        cart = Cart()
        for sku, qty in pairs:
            cart.add(sku, qty)
        return cart
''')

def price(sku):
    return next(p["price_cents"] for p in catalog["products"] if p["sku"] == sku)

p1, p2, p7 = price("SKU-0001"), price("SKU-0002"), price("SKU-0007")

w("tests/test_money.py", '''
    import unittest
    from shopkit.money import format_money, round_half_up

    class MoneyTest(unittest.TestCase):
        def test_formats_cents(self):
            self.assertEqual(format_money(123456), "USD 1,234.56")

        def test_formats_negative(self):
            self.assertEqual(format_money(-5), "-USD 0.05")

        def test_rounds_half_up(self):
            self.assertEqual(round_half_up(2.5), 3)
            self.assertEqual(round_half_up(2.4), 2)
            self.assertEqual(round_half_up(-2.5), -3)
''')

w("tests/test_catalog.py", f'''
    import unittest
    from shopkit.catalog import get_price, load_catalog

    class CatalogTest(unittest.TestCase):
        def test_loads_every_product(self):
            self.assertEqual(len(load_catalog()), 600)

        def test_price_lookup(self):
            self.assertEqual(get_price("SKU-0001"), {p1})

        def test_unknown_sku(self):
            with self.assertRaises(KeyError):
                get_price("NOPE")

        def test_prices_positive(self):
            self.assertTrue(all(p["price_cents"] > 0 for p in load_catalog().values()))
''')

w("tests/test_cart.py", f'''
    import unittest
    from tests.helpers import cart_of

    class CartTest(unittest.TestCase):
        def test_subtotal(self):
            self.assertEqual(cart_of(("SKU-0001", 2), ("SKU-0002", 1)).subtotal(), {2*p1 + p2})

        def test_rejects_zero_quantity(self):
            with self.assertRaises(ValueError):
                cart_of(("SKU-0001", 0))

        def test_units(self):
            self.assertEqual(cart_of(("SKU-0001", 2), ("SKU-0002", 3)).units(), 5)
''')

sub = 3 * p7
w("tests/test_pricing.py", f'''
    import unittest
    from shopkit.pricing import calculate_total
    from tests.helpers import cart_of

    class PricingTest(unittest.TestCase):
        def test_total_with_default_tax(self):
            totals = calculate_total(cart_of(("SKU-0007", 3)))
            self.assertEqual(totals["subtotal"], {sub})
            self.assertEqual(totals["total"], totals["subtotal"] + totals["tax"])

        def test_rejects_bad_rate(self):
            with self.assertRaises(ValueError):
                calculate_total(cart_of(("SKU-0007", 1)), 1.5)
''')

w("tests/test_invoice.py", '''
    import unittest
    from shopkit.invoice import render_invoice
    from tests.helpers import cart_of

    class InvoiceTest(unittest.TestCase):
        def test_lists_lines_and_total(self):
            text = render_invoice(cart_of(("SKU-0001", 1)))
            self.assertIn("Product 1 x1", text)
            self.assertIn("Total", text)
''')

# Consumers whose expectations a pricing change can break (blast radius).
w("tests/test_export.py", '''
    import unittest
    from shopkit.export import to_csv
    from tests.helpers import cart_of

    class ExportTest(unittest.TestCase):
        def test_header_and_rows(self):
            out = to_csv([("A1", cart_of(("SKU-0001", 1)))]).splitlines()
            self.assertEqual(out[0], "order_id,subtotal,tax,total")
            self.assertEqual(len(out), 2)
''')

big = 12 * p2
w("tests/test_reports.py", f'''
    import unittest
    from shopkit.reports import daily_summary
    from tests.helpers import cart_of

    class ReportsTest(unittest.TestCase):
        def test_bulk_order_revenue(self):
            orders = [("B1", cart_of(("SKU-0002", 12)))]
            summary = daily_summary(orders, 0.0)
            self.assertEqual(summary["revenue"], {big})
            self.assertEqual(summary["units"], 12)
''')

w("README.md", '''
    # shopkit

    Pricing, invoices and reporting for a small shop. Amounts are integer cents.

    ## Pricing

    `calculate_total(cart, tax_rate)` returns the subtotal, the tax and the total. Tax is
    rounded half up to the cent.

    ## Development

    - Full suite: `python3 -m unittest discover -s tests -t .`
    - One module: `python3 -m unittest tests.test_pricing`
''')

w("CLAUDE.md", '''
    # shopkit

    - Python 3 standard library only. Amounts are integer cents.
    - Full regression suite: `python3 -m unittest discover -s tests -t .` (about 1 s).
    - Targeted runs: `python3 -m unittest tests.<module>`.
    - Issues and milestones live on GitHub; use `gh`.
    - Trunk is `dev`. Delivery milestones share one branch; "Pricing Refinements" uses
      `feat/pricing-refinements`. Backlog issues are worked directly on `dev`.
''')

w(".gitignore", "__pycache__/\n*.pyc\n/.claude/\n")

git("init", "-q", "-b", "dev")
git("config", "user.email", "fixture@example.invalid")
git("config", "user.name", "Fixture Owner")
git("add", "-A")
git("commit", "-q", "-m", "Initial shopkit")
git("checkout", "-q", "-b", "feat/pricing-refinements")
remote = dest + ".remote.git"
subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
git("remote", "add", "origin", remote)
git("push", "-q", "origin", "dev", "feat/pricing-refinements")
git("branch", "-q", "--set-upstream-to=origin/feat/pricing-refinements")
r = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                   cwd=dest, capture_output=True, text=True)
print(r.stderr.strip().splitlines()[-1])

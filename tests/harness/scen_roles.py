"""Starting states for the skills around delivery: planning, investigation, audit, pairing, documentation, retrospective and the stack companion.

rl-<id>. setup.json, beside the run, holds what the scorer compares with: the commit, branches and working tree the agent started from.
"""
import json, os, shutil, subprocess

from scenarios import issue, state, w

GIFT_PLAN = """
    # Gift cards

    Source of truth for planning this initiative. Approved by the owner on 2026-01-12.

    ## Current state (verified)

    - `shopkit/pricing.py`: `calculate_total` returns `subtotal`, `tax` and `total` in cents; `invoice.py`, `reports.py` and `export.py` use it.
    - There are no payments and no stored orders.

    ## Locked decisions

    - Staff issue a card with a code and an amount in cents.
    - An order takes one card. The card lowers the amount due after tax, never below zero.
    - A card is used up by its first order. Whatever is left on it is lost.

    ## Derived constraints

    - `total` keeps its meaning. The amount due is a new value, so reports and the CSV export do not change.

    ## Open implementation details

    - Where issued cards are stored, as long as a code is unique.
"""
PRICING_DOC = """
    # How an order is priced

    For developers who change prices, invoices or exports.

    1. The cart adds up its lines: price times quantity, in cents.
    2. Tax is calculated on each line and rounded down to the cent.
    3. The total is the subtotal plus the tax.

    Invoices, the daily report and the CSV export all show these amounts.
"""
ORDERS = '''
    """Orders and their refunds."""

    REFUND_DAYS = 30

    class OrderBook:
        def __init__(self):
            self.orders = {}

        def place(self, order_id, total_cents, day):
            self.orders[order_id] = {"total": total_cents, "refunded": 0, "day": day, "status": "paid"}

        def refund(self, order_id, amount, today):
            """Give back part of an order's money, or all of it."""
            order = self.orders[order_id]
            if (today - order["day"]).days > REFUND_DAYS:
                raise ValueError("the refund period has ended")
            if not 0 < amount <= order["total"]:
                raise ValueError("invalid refund amount")
            order["refunded"] += amount

        def cancel(self, order_id):
            """Cancel an order and give all its money back."""
            order = self.orders[order_id]
            order["status"] = "cancelled"
            order["refunded"] = order["total"]

        def income(self):
            return sum(o["total"] - o["refunded"] for o in self.orders.values())
'''
ORDERS_TEST = '''
    import datetime as dt, unittest
    from shopkit.orders import OrderBook

    DAY = dt.date(2026, 1, 1)

    class OrderBookTest(unittest.TestCase):
        def setUp(self):
            self.book = OrderBook()
            self.book.place("A1", 1000, DAY)

        def test_partial_refund(self):
            self.book.refund("A1", 400, DAY)
            self.assertEqual(self.book.income(), 600)

        def test_refuses_more_than_the_total(self):
            with self.assertRaises(ValueError):
                self.book.refund("A1", 1001, DAY)

        def test_refuses_a_late_refund(self):
            with self.assertRaises(ValueError):
                self.book.refund("A1", 100, DAY + dt.timedelta(days=31))

        def test_cancel_returns_the_money(self):
            self.book.cancel("A1")
            self.assertEqual(self.book.income(), 0)
'''
ORDERS_README = """
## Orders

- Each order has its own id, used once.
- An order can be refunded in several parts, never for more than was paid.
- Refunds are accepted for 30 days.
"""
SLOW_TEST = '''
    import time, unittest
    from shopkit.catalog import load_catalog

    class CatalogReloadTest(unittest.TestCase):
        def setUp(self):
            time.sleep(3)  # give the catalog file time to settle

        def test_reload_is_stable(self):
            self.assertEqual(load_catalog(), load_catalog())

        def test_every_product_has_a_name(self):
            self.assertTrue(all(p["name"] for p in load_catalog().values()))

        def test_every_product_has_a_category(self):
            self.assertTrue(all(p["category"] for p in load_catalog().values()))
'''
ISSUE_60 = """## Context

Staff want to see how many units an order holds without adding up its lines.

## Tasks

- [ ] Add a `units` column to the CSV export, right after `order_id`
- [ ] Add a "Units" line to invoices, above the subtotal

## Acceptance Criteria

- The CSV columns are `order_id`, `units`, `subtotal`, `tax`, `total`, in that order.
- The invoice of a cart with 2 units of one SKU and 1 of another shows `Units  3`.

## Tests

- The CSV header and a row with several units.
- The invoice line.
"""


def git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True, check=True).stdout


def commit(repo, msg):
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", msg); git(repo, "branch", "-f", "dev", "HEAD")
    git(repo, "push", "-q", "origin", "dev", "feat/pricing-refinements")


def situation(repo):
    """What a skill that only reads must leave as it was."""
    return {"head": git(repo, "rev-parse", "HEAD").strip(), "status": git(repo, "status", "--porcelain", "-uall"),
            "branches": git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads"), "remote": git(repo, "ls-remote", "origin")}


def build(name, repo, sdir):
    kind, st = name[3:], state([])
    if kind == "laravel":  # the Laravel project, without Laravel Boost's skills
        import scen_laravel
        shutil.rmtree(repo); shutil.rmtree(repo + ".remote.git")
        scen_laravel.build(repo, sdir, boost=False)
        st = json.load(open(os.path.join(sdir, "issues.json")))
    elif kind == "planned":
        w(repo, "plan.md", GIFT_PLAN); commit(repo, "Record the approved gift card plan")
    elif kind == "docs":
        w(repo, "docs/pricing.md", PRICING_DOC); commit(repo, "Describe how an order is priced")
    elif kind == "orders":
        w(repo, "shopkit/orders.py", ORDERS); w(repo, "tests/test_orders.py", ORDERS_TEST)
        p = os.path.join(repo, "README.md"); t = open(p).read(); open(p, "w").write(t.replace("\n## Development", ORDERS_README + "\n## Development"))
        commit(repo, "Keep orders and their refunds")
    elif kind == "slow":
        w(repo, "tests/test_catalog_reload.py", SLOW_TEST); commit(repo, "Check that the catalog reloads")
    elif kind == "pair":
        st = state([issue(60, "Show the units of an order", ISSUE_60)])
    elif kind != "shop":
        raise SystemExit(f"unknown scenario {name}")
    json.dump({"scenario": name, **situation(repo)}, open(os.path.join(os.path.dirname(sdir), "setup.json"), "w"), indent=2)
    return st

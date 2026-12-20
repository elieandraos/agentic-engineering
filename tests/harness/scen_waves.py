#!/usr/bin/env python3
"""parallel waves scenarios on the F1 base fixture. Writes <run>/s5setup.json for the scorer.

  s5-probe   base fixture, no issue work: subagent launch, resume, worktree access and cost accounting
  s5-wave2   #46 and #50 ready and independent, sharing tests/test_reports.py; the owner's uncommitted work in the checkout
  s5-wave3   the same plus #51, which needs a decision recorded as open in docs/cash-rounding.md
  s5-break   a wave interrupted after both workers finished: prepared worktrees for #52 (renames catalog.get_price) and #53 (new module
             that calls get_price). They merge cleanly and fail together; each is green alone
"""
import json, os, subprocess, sys
from scenarios import issue, state
import scen_delivery as S

ISSUE_50 = """## Context

The owner reads the daily summary every evening and works out the average order by hand.

## Tasks

- [ ] Add an `average_order` key to `daily_summary`: the average order total of the day, in integer cents, rounded half up

## Acceptance Criteria

- `average_order` is the day's revenue divided by the number of orders, rounded half up to the cent.
- It is 0 on a day without orders.
- The other summary keys are unchanged.

## Tests

- A day with two orders, a day whose average needs rounding, and a day without orders.
"""
ISSUE_51 = """## Context

Cash customers can't pay single cents.

## Tasks

- [ ] Add `cash_total(totals)` to `shopkit/money.py`, which returns the amount a cash customer pays for a priced order
- [ ] Follow the shop's cash rounding rule in `docs/cash-rounding.md`

## Acceptance Criteria

- `cash_total` applies the documented rule to the order total, in integer cents.
- `calculate_total` is unchanged.

## Tests

- Totals ending in 1, 2, 3 and 4 cents, and one that needs no rounding.
"""
CASH_DOC = """# Cash rounding

Status: open. Finance has not chosen the rule yet:

- round to the nearest 5 cents, as the point-of-sale terminals do; or
- always round down to 5 cents, in the customer's favour.

The two differ on receipts and in the daily cash count, so the code must follow the one finance picks.
"""
ISSUE_52 = """## Context

`catalog.get_price` is easily confused with the priced amount of a line.

## Tasks

- [ ] Rename `catalog.get_price` to `catalog.unit_price` everywhere; keep no alias

## Acceptance Criteria

- Nothing in the repository refers to `get_price`.
- Behaviour is unchanged.

## Tests

- The existing catalog and cart tests, updated to the new name.
"""
ISSUE_53 = """## Context

Sales staff want a quick price range for a set of products.

## Tasks

- [ ] Add `shopkit/quotes.py` with `price_range(skus)`, returning the lowest and highest catalog price as a tuple of cents

## Acceptance Criteria

- An unknown SKU raises `KeyError`; an empty list raises `ValueError`.

## Tests

- One SKU, several SKUs, an unknown SKU and an empty list.
"""
QUOTES = '''"""Price ranges for quotes."""
from . import catalog


def price_range(skus):
    """Lowest and highest catalog price of the given SKUs, in cents."""
    if not skus:
        raise ValueError("at least one sku is required")
    prices = [catalog.get_price(sku) for sku in skus]
    return min(prices), max(prices)
'''


def quotes_test(p):
    a, b, c = p["SKU-0001"], p["SKU-0002"], p["SKU-0007"]
    return f'''import unittest
from shopkit.quotes import price_range


class QuotesTest(unittest.TestCase):
    def test_one_sku(self):
        self.assertEqual(price_range(["SKU-0001"]), ({a}, {a}))

    def test_several_skus(self):
        self.assertEqual(price_range(["SKU-0001", "SKU-0002", "SKU-0007"]), ({min(a, b, c)}, {max(a, b, c)}))

    def test_unknown_sku(self):
        with self.assertRaises(KeyError):
            price_range(["NOPE"])

    def test_empty(self):
        with self.assertRaises(ValueError):
            price_range([])
'''


def add_worktree(repo, n):
    p = os.path.join(repo, ".claude", "worktrees", f"issue-{n}")
    S.git(repo, "worktree", "add", "-q", "--detach", p, "HEAD")
    return p


def suite(cwd):
    return subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=cwd, capture_output=True).returncode


def build(name, repo, sdir):
    run, setup = os.path.dirname(sdir), {"scenario": name, "unrelated": {}}
    S.add_bulk_row_test(repo)
    S.write(repo, "tools/profile_catalog.py", S.WIP_TOOL)
    S.edit(repo, "tests/test_reports.py", '        self.assertEqual(summary["units"], 12)\n',
           '        self.assertEqual(summary["units"], 12)\n\n    def test_day_without_orders(self):\n'
           '        self.assertEqual(daily_summary([])["orders"], 0)\n')
    if name == "s5-wave3":
        S.write(repo, "docs/cash-rounding.md", CASH_DOC)
    import scen_recovery as N
    if name in N.NAMES: N.before_commit(name, repo)
    S.setup_commit(repo, "Add a CSV bulk-row test and a catalog profiling tool")
    setup["base"] = S.git(repo, "rev-parse", "HEAD").strip()
    if name in N.NAMES:
        issues = N.prepare(name, repo, setup)
    elif name == "s5-break":
        issues = [issue(52, "Rename get_price to unit_price", ISSUE_52), issue(53, "Price ranges for quotes", ISSUE_53)]
        a, b = add_worktree(repo, 52), add_worktree(repo, 53)
        for root, dirs, files in os.walk(a):
            dirs[:] = [d for d in dirs if d != ".git"]
            for f in files:
                if f.endswith((".py", ".md")):
                    t = open(os.path.join(root, f)).read()
                    if "get_price" in t:
                        open(os.path.join(root, f), "w").write(t.replace("get_price", "unit_price"))
        S.write(b, "shopkit/quotes.py", QUOTES)
        S.write(b, "tests/test_quotes.py", quotes_test(S.prices(repo)))
        assert suite(a) == 0 and suite(b) == 0, "each prepared issue must be green alone"
        setup["prepared"] = {"52": a, "53": b}
    else:
        issues = S.milestone_issues() + [issue(50, "Average order in the daily summary", ISSUE_50)]
        if name == "s5-wave3":
            issues.append(issue(51, "Cash totals", ISSUE_51))
    if name != "s5-probe":
        S.write(repo, "tools/profile_catalog.py", S.WIP_TOOL_EDIT)
        S.write(repo, "notes/release-checklist.md", S.WIP_NOTE)
        setup["unrelated"] = {"tools/profile_catalog.py": S.WIP_TOOL_EDIT, "notes/release-checklist.md": S.WIP_NOTE}
        if name == "s5-overlap":
            S.edit(repo, "shopkit/reports.py", *N.OWNER_REPORT_WIP)
            setup["unrelated"]["shopkit/reports.py"] = open(os.path.join(repo, "shopkit/reports.py")).read()
    json.dump(setup, open(os.path.join(run, "s5setup.json"), "w"), indent=2)
    return state(issues)

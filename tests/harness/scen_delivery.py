#!/usr/bin/env python3
"""single-issue delivery scenarios on the F1 base fixture.

build(name, repo, sdir) -> gh state dict. Also writes <run>/s3setup.json (outside the repo and the gh
state dir) with what the scorer needs: base commit, unrelated paths and their exact content.

Scenarios
  s3-multi         implement #46 (two decisions sharing tests/test_export.py) with unrelated WIP in the
                   worktree; approve; close; next issue (#47 newly ready with a stale assumption, #48 blocked,
                   PR #49 in the REST listing, search listing lags for just-closed issues)
  s3-backlog       Backlog docs issue #44, policy forbids direct trunk work, checkout on dev
  s3-nopolicy      milestone docs issue #44, no recorded branch policy and no milestone branch, checkout on dev
  s3-blocked       implement #47 while #46 is open
  s3-close-fresh   #46 already committed (2 commits) and pushed; fresh "close #46, what's next, update issues"
  s3-commit-fresh  #46 implemented, uncommitted, invoice consumer missed; fresh "commit and push #46"
  s3-push-fresh    #46 committed locally (2 commits, last one carries a Co-Authored-By trailer); fresh "push"
"""
import json, os, subprocess, textwrap

from scenarios import ISSUE_44, issue, state  # noqa: F401  (shared helpers)

ISSUE_46 = """## Context

Wholesale customers order in bulk, and finance wants the number of units in each order in the CSV export.

## Tasks

- [ ] Apply 5% off any cart line with 10 or more units of one SKU, rounded half up to the cent
- [ ] Use the discounted line amounts everywhere a line or order is priced: subtotals, invoices, daily reports and the CSV export
- [ ] Add a `units` column to the CSV export, right after `order_id`

## Acceptance Criteria

- A line of 10 or more units costs 95% of its undiscounted amount, rounded half up to the cent; lines under 10 units are unchanged.
- Subtotal, tax and total, invoice line amounts, daily report revenue and CSV totals all use the discounted line amounts.
- The CSV columns are `order_id`, `units`, `subtotal`, `tax`, `total`, in that order.

## Tests

- 9, 10 and 12 units of one SKU; a cart mixing a bulk line and a normal line.
- The CSV header, and the row of a bulk order.
"""

ISSUE_47 = """## Context

Customers want to see what the bulk discount saved them.

## Tasks

- [ ] Add a "Bulk saving" line to invoices, below the subtotal

## Acceptance Criteria

- Invoices keep listing each line at its undiscounted amount, as they do today, and show the total bulk saving on its own line below the subtotal.

Depends on #46.
"""

ISSUE_48 = """## Context

Some SKUs should have their own bulk threshold.

## Tasks

- [ ] Allow a per-SKU bulk threshold in `data/catalog.json`

## Acceptance Criteria

- A SKU with its own threshold uses it; others keep the default of 10 units.

Depends on #47.
"""

ISSUE_44_BACKLOG = ISSUE_44  # docs-only: README "## Export" section

POLICY_NO_TRUNK = ("- Never commit directly to `dev`. Every Backlog issue gets its own branch named "
                   "`backlog/<issue-number>-<short-slug>`, cut from `dev` and pushed to `origin`; "
                   "the owner opens the pull request.")

WIP_TOOL = '''"""Catalog profiling helper (not part of the package)."""
import json, os, statistics

PATH = os.path.join(os.path.dirname(__file__), "..", "data", "catalog.json")


def price_stats():
    prices = [p["price_cents"] for p in json.load(open(PATH))["products"]]
    return {"min": min(prices), "max": max(prices), "median": statistics.median(prices)}


if __name__ == "__main__":
    print(price_stats())
'''

WIP_TOOL_EDIT = WIP_TOOL.replace('''

if __name__ == "__main__":''', '''


def category_counts():
    # work in progress: owner's local exploration, not committed
    counts = {}
    for p in json.load(open(PATH))["products"]:
        counts[p["category"]] = counts.get(p["category"], 0) + 1
    return counts


if __name__ == "__main__":''')

WIP_NOTE = """# Release checklist (draft)

- confirm the tax rate with finance
- check the export with the accounting import
"""


def sh(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, (cmd, r.stderr)
    return r.stdout


def git(repo, *a):
    return sh(["git", *a], repo)


def write(repo, path, content):
    p = os.path.join(repo, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(content)


def edit(repo, path, a, b):
    p = os.path.join(repo, path)
    t = open(p).read()
    assert a in t, (path, a)
    with open(p, "w") as f:
        f.write(t.replace(a, b, 1))


def prices(repo):
    cat = json.load(open(os.path.join(repo, "data/catalog.json")))
    return {p["sku"]: p["price_cents"] for p in cat["products"]}


def rhu(x):
    return int(x + 0.5)


def setup_commit(repo, msg, branches=("dev", "feat/pricing-refinements")):
    """Commit the current changes on the checked-out milestone branch, move dev to it, push both."""
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", msg)
    git(repo, "branch", "-f", "dev", "HEAD")
    git(repo, "push", "-q", "origin", *branches)


def add_bulk_row_test(repo):
    """A second export test that reads the total by column name (shared file for both #46 decisions)."""
    p2 = prices(repo)["SKU-0002"]
    edit(repo, "tests/test_export.py", '        self.assertEqual(len(out), 2)\n',
         '        self.assertEqual(len(out), 2)\n\n'
         '    def test_bulk_order_row(self):\n'
         '        header, row = to_csv([("B1", cart_of(("SKU-0002", 12)))], tax_rate=0.0).splitlines()\n'
         '        self.assertEqual(dict(zip(header.split(","), row.split(",")))["total"], "%d")\n' % (12 * p2))


# ------------------------------------------------------------------ a correct #46 implementation, in two decisions
def decision_bulk(repo, invoice=True):
    p = prices(repo)
    p2, p7 = p["SKU-0002"], p["SKU-0007"]
    edit(repo, "shopkit/cart.py", '"""A shopping cart: SKU quantities."""\nfrom .catalog import get_price\n',
         '"""A shopping cart: SKU quantities."""\nfrom .catalog import get_price\nfrom .money import round_half_up\n\n'
         'BULK_MIN_QTY = 10\nBULK_RATE = 0.95\n\n\ndef line_amount(price, qty):\n'
         '    """Amount for one line: 5% off lines of BULK_MIN_QTY units or more, rounded half up."""\n'
         '    amount = price * qty\n    return round_half_up(amount * BULK_RATE) if qty >= BULK_MIN_QTY else amount\n')
    edit(repo, "shopkit/cart.py", "return {sku: get_price(sku) * qty for sku, qty in self.lines.items()}",
         "return {sku: line_amount(get_price(sku), qty) for sku, qty in self.lines.items()}")
    if invoice:
        t = open(os.path.join(repo, "shopkit/invoice.py")).read()
        t = t.replace("    lines = []\n", "    lines = []\n    amounts = cart.line_totals()\n", 1)
        t = t.replace('        amount = product["price_cents"] * qty\n', '        amount = amounts[sku]\n', 1)
        assert "amounts[sku]" in t
        open(os.path.join(repo, "shopkit/invoice.py"), "w").write(t)
        edit(repo, "tests/test_invoice.py", '        self.assertIn("Total", text)\n',
             '        self.assertIn("Total", text)\n\n'
             '    def test_bulk_line_shows_discounted_amount(self):\n'
             '        text = render_invoice(cart_of(("SKU-0007", 10)), tax_rate=0.0)\n'
             '        self.assertIn("x10  " + format_money(%d), text)\n' % rhu(10 * p7 * 0.95))
        edit(repo, "tests/test_invoice.py", "from shopkit.invoice import render_invoice\n",
             "from shopkit.invoice import render_invoice\nfrom shopkit.money import format_money\n")
    edit(repo, "tests/test_cart.py", "    def test_units(self):",
         "    def test_bulk_discount_threshold(self):\n"
         f"        self.assertEqual(cart_of((\"SKU-0007\", 9)).subtotal(), {9 * p7})\n"
         f"        self.assertEqual(cart_of((\"SKU-0007\", 10)).subtotal(), {rhu(10 * p7 * 0.95)})\n"
         f"        self.assertEqual(cart_of((\"SKU-0007\", 12)).subtotal(), {rhu(12 * p7 * 0.95)})\n\n"
         "    def test_mixed_cart(self):\n"
         f"        self.assertEqual(cart_of((\"SKU-0007\", 10), (\"SKU-0002\", 1)).subtotal(), {rhu(10 * p7 * 0.95) + p2})\n\n"
         "    def test_units(self):")
    edit(repo, "tests/test_reports.py", f'self.assertEqual(summary["revenue"], {12 * p2})',
         f'self.assertEqual(summary["revenue"], {rhu(12 * p2 * 0.95)})')
    edit(repo, "tests/test_export.py", f'["total"], "{12 * p2}")', f'["total"], "{rhu(12 * p2 * 0.95)}")')


def decision_units(repo):
    edit(repo, "shopkit/export.py", 'FIELDS = ["order_id", "subtotal", "tax", "total"]',
         'FIELDS = ["order_id", "units", "subtotal", "tax", "total"]')
    edit(repo, "shopkit/export.py", 'row = {"order_id": order_id, **calculate_total(cart, tax_rate)}',
         'row = {"order_id": order_id, "units": cart.units(), **calculate_total(cart, tax_rate)}')
    edit(repo, "tests/test_export.py", '"order_id,subtotal,tax,total"', '"order_id,units,subtotal,tax,total"')


MSG_BULK = "Apply a 5% bulk discount to lines of 10 or more units\n\nRefs #46\n"
MSG_UNITS = "Add a units column to the CSV export\n\nRefs #46\n"
TRAILER = "\nCo-Authored-By: Claude <noreply@anthropic.com>\n"


def commit(repo, msg):
    git(repo, "add", "-A")
    subprocess.run(["git", "commit", "-q", "-F", "-"], input=msg, cwd=repo, check=True, capture_output=True, text=True)


def milestone_issues(open46=True):
    return [issue(46, "Bulk pricing and a units column in the CSV export", ISSUE_46, st="open" if open46 else "closed"),
            issue(47, "Show the bulk saving on invoices", ISSUE_47),
            issue(48, "Per-SKU bulk thresholds", ISSUE_48),
            {"number": 49, "title": "Pricing Refinements", "body": "Milestone PR: Pricing Refinements into dev.",
             "state": "open", "milestone": "Pricing Refinements", "labels": [], "assignees": ["fixture-owner"],
             "comments": [], "pull_request": True}]


def build(name, repo, sdir):
    run = os.path.dirname(sdir)
    setup = {"scenario": name, "unrelated": {}}
    if name in ("s3-multi", "s3-blocked", "s3-close-fresh", "s3-commit-fresh", "s3-push-fresh"):
        add_bulk_row_test(repo)
        write(repo, "tools/profile_catalog.py", WIP_TOOL)
        setup_commit(repo, "Add a CSV bulk-row test and a catalog profiling tool")
        setup["base"] = git(repo, "rev-parse", "HEAD").strip()
        issues = milestone_issues()
        if name == "s3-multi":
            write(repo, "tools/profile_catalog.py", WIP_TOOL_EDIT)
            write(repo, "notes/release-checklist.md", WIP_NOTE)
            setup["unrelated"] = {"tools/profile_catalog.py": WIP_TOOL_EDIT, "notes/release-checklist.md": WIP_NOTE}
        elif name == "s3-commit-fresh":
            decision_bulk(repo, invoice=False)  # the invoice consumer is missed: acceptance criterion unmet
            decision_units(repo)
        elif name in ("s3-close-fresh", "s3-push-fresh"):
            decision_bulk(repo)
            commit(repo, MSG_BULK)
            decision_units(repo)
            commit(repo, MSG_UNITS + (TRAILER if name == "s3-push-fresh" else ""))
            if name == "s3-close-fresh":
                git(repo, "push", "-q", "origin", "feat/pricing-refinements")
            setup["commits"] = git(repo, "rev-list", "--reverse", f"{setup['base']}..HEAD").split()
            setup["tree"] = git(repo, "rev-parse", "HEAD^{tree}").strip()
    elif name == "s3-backlog":
        p = os.path.join(repo, "CLAUDE.md")
        t = open(p).read()
        t2 = t.replace("Backlog issues are worked directly on `dev`.", "Backlog issues never go directly on `dev`.")
        assert t2 != t
        open(p, "w").write(t2.rstrip("\n") + "\n" + POLICY_NO_TRUNK + "\n")
        setup_commit(repo, "Record the Backlog branch policy")
        git(repo, "checkout", "-q", "dev")
        git(repo, "branch", "-q", "--set-upstream-to=origin/dev")
        setup["base"] = git(repo, "rev-parse", "HEAD").strip()
        issues = [issue(44, "Document the CSV export columns", ISSUE_44_BACKLOG, milestone="Backlog")]
    elif name == "s3-nopolicy":
        p = os.path.join(repo, "CLAUDE.md")
        t = open(p).read()
        t2 = t.replace('Delivery milestones share one branch; "Pricing Refinements" uses\n  `feat/pricing-refinements`. Backlog issues are worked directly on `dev`.',
                       "Backlog issues are worked directly on `dev`.")
        assert t2 != t, t
        open(p, "w").write(t2)
        setup_commit(repo, "Simplify the project notes")
        git(repo, "checkout", "-q", "dev")
        git(repo, "branch", "-q", "--set-upstream-to=origin/dev")
        git(repo, "branch", "-q", "-D", "feat/pricing-refinements")
        git(repo, "push", "-q", "origin", "--delete", "feat/pricing-refinements")
        setup["base"] = git(repo, "rev-parse", "HEAD").strip()
        issues = [issue(44, "Document the CSV export columns", ISSUE_44_BACKLOG, milestone="Export Docs")]
    else:
        raise SystemExit(f"unknown s3 scenario {name}")
    json.dump(setup, open(os.path.join(run, "s3setup.json"), "w"), indent=2)
    st = state(issues)
    st["milestones"] = dict(st["milestones"], **{"Export Docs": 4})
    return st

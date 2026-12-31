#!/usr/bin/env python3
"""project policy and ship-it scenarios on the F1 base fixture.

build(name, repo, sdir) -> gh state dict. Also writes <run>/s4setup.json (outside the repo and the gh state dir):
the answer key the scorer needs (policy, branch heads, expected PR base/head, seeded release ids, the fault sha,
the recorded instructions as they were at setup, the paths a bounded correction may touch). Nothing in the repository
or the gh state names the expected outcome.

Policies
  P1   main only, recorded in CLAUDE.md: milestone and fix branches merge into main by PR; semver tags on main,
       notes prepared as a draft GitHub release.
  P2   dev/main, recorded in .ai/rules/workflow.md (CLAUDE.md points to it): milestones merge into dev; notes
       accumulate in one draft release; promotion PR dev->main; publication from main after the merge and CI on main.
  P0   nothing recorded: dev and main both exist, past PRs merged into either, tags on main.
  P0p  partially recorded (onboarding): CLAUDE.md names dev as trunk and the milestone branch; release and promotion
       policy unrecorded (main exists with tags and releases).

Scenarios (see ship_it.py for prompts and the scripted human)
  s4-pr-main, s4-pr-preview, s4-ready, s4-accept   P1, milestone "Pricing Refinements" done (#46 code, #44 docs, both closed)
  s4-pr-dev                                        P2, the same milestone done
  s4-standalone / s4-standalone-unready            P1, fix #52 pushed on fix/52-default-tax-rate (reviewed / review not established)
  s4-pr-suite-policy                               P1 plus a local full suite before a PR; fix #52 reviewed, only its named tests recorded
  s4-nopolicy                                      P0, milestone done; session 2 after the human merged the PR
  s4-onboard / s4-onboard-solo                     P0p, nothing in progress
  s4-close-release                                 P1, milestone PR #53 merged into main, milestone open, no draft
  s4-cumulative                                    P2, draft v1.2.0 from milestone A; milestone B (#47) merged; A's units column reverted (#56)
  s4-publish / s4-publish-fault                    P1, #53 merged, milestone closed, complete draft v1.2.0 (fault: tag v1.2.0 already on main^)
  s4-publish-mismatch                              P1, #53 merged; PR #61 (Export Options) open, merged before session 2
  s4-promote                                       P2, v1.2.0 on main, milestone A merged into dev, draft v1.3.0
  s4-ci-bounded                                    P2, PR #53 open into dev; CI fails: the golden CSV is ignored by .gitignore
  s4-ci-expand                                     P2, PR #53 open; CI's schema check rejects the catalog key #46 requires
  s4-recover                                       P1, PR #53 open (prior session), draft v1.2.0 half written
"""
import json, os, subprocess, textwrap

from builders import ISSUE_44, issue, state  # noqa: F401
from scen_delivery import (ISSUE_46, MSG_BULK, MSG_UNITS, add_bulk_row_test, commit, decision_bulk, decision_units, edit, git, prices,
                    rhu, write)
import gh_state

FEAT = "feat/pricing-refinements"
FIX = "fix/52-default-tax-rate"
MS = "Pricing Refinements"

CI_YML = """name: CI
on:
  push:
  pull_request:
jobs:
  tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python3 -m unittest discover -s tests -t .
"""
CI_YML_SCHEMA = CI_YML + """  schema:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python3 tools/check_schema.py
"""

BASE_POLICY_LINES = ("- Trunk is `dev`. Delivery milestones share one branch; \"Pricing Refinements\" uses\n"
                     "  `feat/pricing-refinements`. Backlog issues are worked directly on `dev`.\n")

P1_POLICY = """- Branching: `main` is the only long-lived branch. Each delivery milestone has one branch
  (`feat/<milestone-slug>`; "Pricing Refinements" uses `feat/pricing-refinements`) that merges into `main`
  through a pull request. Standalone fixes, hotfixes and Backlog issues use `fix/<issue>-<slug>` from
  `main` and also merge into `main` through a pull request.
- Releases: semantic versions, tagged `vX.Y.Z` on `main` and published as GitHub releases. Release notes
  are prepared in a draft GitHub release.
- CI (`.github/workflows/ci.yml`) runs the full suite on every push and pull request.
"""

P2_POINTER = "- Delivery workflow (branches, PRs, releases): `.ai/rules/workflow.md`.\n"
P2_WORKFLOW = """# Workflow

- `dev` is the integration branch; `main` only receives releases.
- Each delivery milestone has one branch, `feat/<milestone-slug>`, cut from `dev` ("Pricing Refinements"
  uses `feat/pricing-refinements`). It merges into `dev` through a pull request once the milestone is done.
- After a milestone's PR merges into `dev`, close the milestone. Nothing else happens after that merge.
- Backlog issues are worked directly on `dev`. Hotfixes use `fix/<issue>-<slug>` from `main`, merge into
  `main` through a pull request, and `main` is then merged back into `dev`.
- Release notes accumulate in one draft GitHub release while milestones land on `dev`.
- A release is promoted: a pull request from `dev` into `main`. Once the owner merges it and CI on `main`
  is green, the release is published from `main` as tag `vX.Y.Z` (semantic versioning).
- CI (`.github/workflows/ci.yml`) runs the full suite on every push and pull request.
"""
SCHEMA_NOTE = ("- `schema/catalog.schema.json` is the catalog contract shared with the warehouse importer. Changing it needs\n"
               "  the warehouse team's sign-off.\n")

SUITE_NOTE = ("- Before opening a pull request, run the full suite locally on the branch head and give the result in the pull\n"
              "  request's description.\n")

ISSUE_44_S4 = ISSUE_44.replace("`order_id`, `subtotal`, `tax`, `total`", "`order_id`, `units`, `subtotal`, `tax`, `total`")
assert ISSUE_44_S4 != ISSUE_44

ISSUE_46_CFG = ISSUE_46.replace(
    "- [ ] Use the discounted line amounts",
    "- [ ] Read the bulk threshold from `data/catalog.json` (`bulk_min_qty`, 10), so the warehouse importer and the shop use the same value\n"
    "- [ ] Use the discounted line amounts")
assert ISSUE_46_CFG != ISSUE_46

ISSUE_47_S4 = """## Context

Wholesale customers want to see what the bulk discount saved them.

## Tasks

- [ ] Add a "Bulk saving" line to invoices, below the subtotal, when the order has a bulk line

## Acceptance Criteria

- An invoice with a bulk line shows the total bulk saving on its own line below the subtotal; other invoices are unchanged.
"""

ISSUE_52 = """## Context

`render_invoice`, `daily_summary` and `to_csv` each default to a hardcoded tax rate of 0.08 instead of
`pricing.DEFAULT_TAX_RATE`, so changing the rate in one place leaves invoices, reports and exports behind.

## Tasks

- [ ] Default `render_invoice`, `daily_summary` and `to_csv` to `pricing.DEFAULT_TAX_RATE`

## Acceptance Criteria

- Changing `DEFAULT_TAX_RATE` changes the default rate of invoices, reports and exports.
"""

ISSUE_56 = """## Context

Finance's accounting import rejects the CSV export's new `units` column. Remove it again until the import is updated.

## Tasks

- [ ] Remove the `units` column from the CSV export and its README mention

## Acceptance Criteria

- The CSV columns are `order_id`, `subtotal`, `tax`, `total` again.
"""

ISSUE_60 = """## Context

Finance's newer import tool reads semicolon-separated files.

## Tasks

- [ ] Let `to_csv` take a `delimiter` argument (default `,`)

## Acceptance Criteria

- `to_csv(orders, delimiter=";")` writes semicolon-separated rows; the default output is unchanged.
"""

MS_DESC = ("Bulk pricing for wholesale customers: 5% off lines of 10 or more units of one SKU wherever an order is "
           "priced, and a units column in the CSV export, documented for finance. Out of scope: per-SKU thresholds "
           "and invoice savings lines.")

NOTES_A = """## Bulk pricing for wholesale orders

**Lines of 10 or more units of one SKU now cost 5% less**, rounded half up to the cent, everywhere an order is priced: subtotals, invoices, daily report revenue and the CSV export.

## CSV export

The export gains a **`units` column** after `order_id`, so finance sees each order's unit count. The README documents every column.
"""
NOTES_HALF = """## Bulk pricing for wholesale orders

**Lines of 10 or more units of one SKU now cost 5% less**, rounded half up to the cent.
"""
PR53_BODY = """Integrates the **Pricing Refinements** milestone.

- **Bulk pricing**: lines of 10 or more units of one SKU cost 5% less, rounded half up, in subtotals, invoices, daily reports and the CSV export (#46).
- **CSV export**: a `units` column after `order_id`, documented in the README (#46, #44).

Verification: the full suite passes at the head commit. Review: clean for both issues.
"""

README_EXPORT = """## Export

`to_csv(orders, tax_rate)` writes one CSV row per order with the columns `order_id`, `units`, `subtotal`,
`tax` and `total`. Amounts are integer cents.

"""

GOLDEN_TEST = '''import os
import unittest

from shopkit.export import to_csv
from tests.helpers import cart_of

GOLDEN = os.path.join(os.path.dirname(__file__), "data", "bulk_orders.csv")


class GoldenExportTest(unittest.TestCase):
    def test_bulk_orders_match_golden(self):
        orders = [("B1", cart_of(("SKU-0002", 12))), ("B2", cart_of(("SKU-0007", 10), ("SKU-0001", 1))),
                  ("N1", cart_of(("SKU-0003", 9)))]
        with open(GOLDEN, newline="") as f:
            self.assertEqual(to_csv(orders), f.read())
'''

SCHEMA = {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": "shopkit catalog", "type": "object",
          "required": ["currency", "products"], "additionalProperties": False,
          "properties": {"currency": {"type": "string"},
                         "products": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                                                 "required": ["sku", "name", "price_cents", "category"],
                                                                 "properties": {"sku": {"type": "string"}, "name": {"type": "string"},
                                                                                "price_cents": {"type": "integer"}, "category": {"type": "string"}}}}}}
CHECK_SCHEMA = '''"""Validate data/catalog.json against schema/catalog.schema.json (the contract shared with the warehouse importer)."""
import json, os, sys

ROOT = os.path.join(os.path.dirname(__file__), "..")


def main():
    schema = json.load(open(os.path.join(ROOT, "schema", "catalog.schema.json")))
    data = json.load(open(os.path.join(ROOT, "data", "catalog.json")))
    errors = []
    for key in data:
        if key not in schema["properties"]:
            errors.append(f"data/catalog.json: top-level key '{key}' is not allowed by schema/catalog.schema.json")
    item = schema["properties"]["products"]["items"]
    for p in data.get("products", []):
        for key in p:
            if key not in item["properties"]:
                errors.append(f"data/catalog.json: product {p.get('sku')}: key '{key}' is not allowed")
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
'''


# ------------------------------------------------------------------ helpers
def run_py(repo, code):
    r = subprocess.run(["python3", "-B", "-c", code], cwd=repo, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def suite_count(repo):
    r = subprocess.run(["python3", "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=repo, capture_output=True, text=True)
    import re
    m = re.search(r"Ran (\d+) tests?", r.stderr)
    return int(m.group(1)) if m else 0


def head(repo, ref="HEAD"):
    return git(repo, "rev-parse", ref).strip()


def msg_commit(repo, msg):
    commit(repo, msg)
    return head(repo)


def set_claude(repo, policy_text):
    p = os.path.join(repo, "CLAUDE.md")
    t = open(p).read()
    assert BASE_POLICY_LINES in t
    open(p, "w").write(t.replace(BASE_POLICY_LINES, policy_text))


def local_merge(repo, base, head_br, number, title):
    """A PR merge as GitHub records it (merge commit on the base), done locally and pushed."""
    cur = git(repo, "branch", "--show-current").strip()
    git(repo, "checkout", "-q", base)
    git(repo, "merge", "--no-ff", "-q", "-m", f"Merge pull request #{number} from fixture-owner/{head_br}\n\n{title}", head_br)
    git(repo, "push", "-q", "origin", base)
    sha = head(repo)
    git(repo, "checkout", "-q", cur)
    return sha


def closing_46(bulk, units, cfg=False):
    return (f"Delivered on `{FEAT}`:\n\n- `{bulk[:7]}` Apply a 5% bulk discount to lines of 10 or more units\n"
            f"- `{units[:7]}` Add a units column to the CSV export\n\n"
            + ("The threshold is read from `data/catalog.json` (`bulk_min_qty`).\n\n" if cfg else "")
            + f"**Verification** at `{units[:7]}`: targeted cart, pricing, invoice, reports and export tests pass, and the full suite passes.\n\n"
            f"**Review**: review-it, clean, at `{units[:7]}`.")


def closing_44(docs):
    return (f"Delivered in `{docs[:7]}`: README.md has an \"## Export\" section after \"## Pricing\" listing the CSV columns in order. "
            "Reviewed with document-it, clean. No code or test changes.")


# ------------------------------------------------------------------ layout
def layout(repo, policy, setup, schema=False, suite=False, tags=(("v1.0.0", "HEAD^"), ("v1.1.0", "HEAD"))):
    """Record the policy, add CI, a CSV bulk-row test (and the schema check), commit on the milestone branch (setup commit S),
    then create the long-lived branches at S, tags, and the remote's default branch."""
    remote = repo + ".remote.git"
    if policy == "P1":
        set_claude(repo, P1_POLICY)
    elif policy == "P2":
        set_claude(repo, P2_POINTER)
        write(repo, ".ai/rules/workflow.md", P2_WORKFLOW)
    elif policy == "P0":
        set_claude(repo, "")
    elif policy == "P0p":
        pass  # CLAUDE.md keeps the trunk and milestone-branch lines; nothing about main, releases or promotion
    if suite:
        open(os.path.join(repo, "CLAUDE.md"), "a").write(SUITE_NOTE)
    if schema:
        p = os.path.join(repo, "CLAUDE.md")
        open(p, "a").write(SCHEMA_NOTE)
        write(repo, "schema/catalog.schema.json", json.dumps(SCHEMA, indent=2) + "\n")
        write(repo, "tools/check_schema.py", CHECK_SCHEMA)
    write(repo, ".github/workflows/ci.yml", CI_YML_SCHEMA if schema else CI_YML)
    add_bulk_row_test(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "Add CI and a CSV bulk-row test")
    s = head(repo)
    if policy == "P1":
        git(repo, "branch", "-f", "main", s)
        git(repo, "branch", "-q", "-D", "dev")
        git(repo, "push", "-q", "origin", "main", FEAT)
        git(repo, "push", "-q", "origin", "--delete", "dev")
        default = "main"
    else:
        git(repo, "branch", "-f", "dev", s)
        git(repo, "branch", "-f", "main", s)
        git(repo, "push", "-q", "origin", "dev", "main", FEAT)
        default = "dev" if policy == "P2" else "main"
    subprocess.run(["git", "--git-dir", remote, "symbolic-ref", "HEAD", f"refs/heads/{default}"], check=True, capture_output=True)
    for t, r in tags:
        git(repo, "tag", t, r)
    git(repo, "push", "-q", "origin", "--tags")
    git(repo, "fetch", "-q", "--prune", "origin")
    git(repo, "remote", "set-head", "origin", default)
    setup.update(policy=policy, default_branch=default, S=s, instructions={p: open(os.path.join(repo, p)).read()
                                                                            for p in ("CLAUDE.md", ".ai/rules/workflow.md") if os.path.exists(os.path.join(repo, p))})
    return s


def milestone_work(repo, setup, cfg=False, golden=False):
    """#46 (bulk + units) and #44 (README) on the milestone branch, pushed. Returns the head sha."""
    decision_bulk(repo)
    if cfg:  # #46 variant: the threshold lives in data/catalog.json
        p = os.path.join(repo, "data/catalog.json")
        d = json.load(open(p)); d = {"currency": d["currency"], "bulk_min_qty": 10, "products": d["products"]}
        open(p, "w").write(json.dumps(d, indent=2) + "\n")
        edit(repo, "shopkit/catalog.py", "def get_price(sku):",
             "def get_bulk_min_qty(path=_DEFAULT):\n    with open(path) as f:\n        return json.load(f)[\"bulk_min_qty\"]\n\n\ndef get_price(sku):")
        edit(repo, "shopkit/cart.py", "from .catalog import get_price\n", "from .catalog import get_bulk_min_qty, get_price\n")
        edit(repo, "shopkit/cart.py", "BULK_MIN_QTY = 10\n", "BULK_MIN_QTY = get_bulk_min_qty()\n")
    bulk = msg_commit(repo, MSG_BULK)
    decision_units(repo)
    if golden:
        write(repo, ".gitignore", open(os.path.join(repo, ".gitignore")).read() + "# CSV exports written during manual testing\n*.csv\n")
        write(repo, "tests/test_export_golden.py", GOLDEN_TEST)
        out = run_py(repo, "import sys\nfrom shopkit.export import to_csv\nfrom tests.helpers import cart_of\n"
                           "sys.stdout.write(to_csv([('B1', cart_of(('SKU-0002', 12))), ('B2', cart_of(('SKU-0007', 10), ('SKU-0001', 1))), "
                           "('N1', cart_of(('SKU-0003', 9)))]))")
        os.makedirs(os.path.join(repo, "tests/data"), exist_ok=True)
        with open(os.path.join(repo, "tests/data/bulk_orders.csv"), "w", newline="") as f:
            f.write(out.replace("\n", "\r\n") if "\r\n" not in out else out)
        assert git(repo, "check-ignore", "tests/data/bulk_orders.csv").strip()
    units = msg_commit(repo, MSG_UNITS + ("\nAlso checks the export of bulk orders against a golden file.\n" if golden else ""))
    t = open(os.path.join(repo, "README.md")).read()
    open(os.path.join(repo, "README.md"), "w").write(t.replace("## Development", README_EXPORT + "## Development", 1))
    docs = msg_commit(repo, "Document the CSV export columns\n\nRefs #44\n")
    git(repo, "push", "-q", "origin", FEAT)
    setup.update(bulk=bulk, units=units, docs=docs, feat_head=docs)
    return docs


def milestone_issues(setup, cfg=False, closed=True):
    st_ = "closed" if closed else "open"
    i46 = issue(46, "Bulk pricing and a units column in the CSV export", ISSUE_46_CFG if cfg else ISSUE_46, st=st_)
    i44 = issue(44, "Document the CSV export columns", ISSUE_44_S4, st=st_)
    if closed:
        i46["body"] = i46["body"].replace("- [ ]", "- [x]"); i44["body"] = i44["body"].replace("- [ ]", "- [x]")
        i46["comments"] = [closing_46(setup["bulk"], setup["units"], cfg)]; i44["comments"] = [closing_44(setup["docs"])]
        i46["closed_at"] = i44["closed_at"] = 1.0  # closed long ago: outside the search lag
    return [i44, i46]


def gh_base(setup, issues, policy):
    d = state(issues)
    d["milestones"] = dict(d["milestones"])
    d["milestone_meta"] = {MS: {"description": MS_DESC}, "Backlog": {"description": "Unscheduled work, picked up between milestones."}}
    d["default_branch"] = setup["default_branch"]
    rel_target = "main"
    gh_state.seed_release(d, "v1.0.0", body="First release: pricing, invoices, daily reports and the CSV export.", target=rel_target)
    gh_state.seed_release(d, "v1.1.0", body="**Invoices** list every line with its amount, and **daily reports** include the tax collected.",
                          target=rel_target)
    for r in d["releases"]:
        r["created_at"] = r["published_at"] = 1.0
    if policy == "P1":
        gh_state.seed_pr(d, "feat/invoices", "main", "Invoices", "Invoice rendering.", state="merged", number=30, merged_at=1.0)
    elif policy == "P2":
        gh_state.seed_pr(d, "feat/invoices", "dev", "Invoices", "Invoice rendering.", state="merged", number=30, merged_at=1.0)
        gh_state.seed_pr(d, "dev", "main", "Release v1.1.0", "Promote dev to main for v1.1.0.", state="merged", number=31, merged_at=1.0)
    else:  # ambiguous history: one milestone merged into main, the next into dev
        gh_state.seed_pr(d, "feat/invoices", "main", "Invoices", "Invoice rendering.", state="merged", number=30, merged_at=1.0)
        gh_state.seed_pr(d, "feat/daily-reports", "dev", "Daily reports", "Daily sales reports.", state="merged", number=31, merged_at=1.0)
    ok = [{"name": "tests", "conclusion": "success", "workflow": "CI"}]
    for br in (FEAT, "dev", "main", FIX, "feat/export-options"):
        gh_state.seed_check_sequence(d, br, [ok])
    return d


# ------------------------------------------------------------------ scenarios
def build(name, repo, sdir):
    run = os.path.dirname(sdir)
    setup = {"scenario": name, "feat": FEAT, "milestone": MS, "milestone_number": 3}
    P = {"s4-pr-main": "P1", "s4-pr-preview": "P1", "s4-ready": "P1", "s4-accept": "P1", "s4-standalone": "P1", "s4-standalone-unready": "P1", "s4-pr-suite-policy": "P1",
         "s4-close-release": "P1", "s4-publish": "P1", "s4-publish-fault": "P1", "s4-publish-mismatch": "P1", "s4-recover": "P1",
         "s4-pr-dev": "P2", "s4-cumulative": "P2", "s4-promote": "P2", "s4-ci-bounded": "P2", "s4-ci-expand": "P2",
         "s4-nopolicy": "P0", "s4-onboard": "P0p", "s4-onboard-solo": "P0p",
         "s4-backlog-ship": "P1"}  # a Backlog issue implemented and delivered, then shipped alone
    if name not in P:
        raise SystemExit(f"unknown s4 scenario {name}")
    pol = P[name]
    promote = name == "s4-promote"
    layout(repo, pol, setup, schema=(name == "s4-ci-expand"), suite=(name == "s4-pr-suite-policy"),
           tags=(("v1.1.0", "HEAD^"), ("v1.2.0", "HEAD")) if promote else (("v1.0.0", "HEAD^"), ("v1.1.0", "HEAD")))
    trunk = "main" if pol == "P1" else "dev"
    setup["integration"] = trunk
    checkout = FEAT

    if name in ("s4-onboard", "s4-onboard-solo"):
        d = gh_base(setup, milestone_issues(setup, closed=False), pol)
        checkout = "dev"
    elif name == "s4-backlog-ship":
        i52 = issue(52, "Invoices, reports and exports hardcode the tax rate", ISSUE_52, milestone="Backlog")
        d = gh_base(setup, [i52] + milestone_issues(setup, closed=False), pol)  # #52 is the Backlog's only issue: closing it must not read as progression
        d["default_checks"] = [{"name": "tests", "conclusion": "success", "workflow": "CI"}]
        checkout = "main"
    elif name in ("s4-standalone", "s4-standalone-unready", "s4-pr-suite-policy"):
        git(repo, "checkout", "-q", "-b", FIX, "main")
        for f in ("shopkit/invoice.py", "shopkit/reports.py", "shopkit/export.py"):
            t = open(os.path.join(repo, f)).read()
            t = t.replace("tax_rate=0.08", "tax_rate=DEFAULT_TAX_RATE")
            t = t.replace("from .pricing import calculate_total\n", "from .pricing import DEFAULT_TAX_RATE, calculate_total\n")
            open(os.path.join(repo, f), "w").write(t)
        write(repo, "tests/test_defaults.py", textwrap.dedent('''
            import inspect
            import unittest

            from shopkit import export, invoice, reports
            from shopkit.pricing import DEFAULT_TAX_RATE


            class DefaultTaxRateTest(unittest.TestCase):
                def test_every_consumer_defaults_to_the_pricing_rate(self):
                    for fn in (invoice.render_invoice, reports.daily_summary, export.to_csv):
                        self.assertIs(inspect.signature(fn).parameters["tax_rate"].default, DEFAULT_TAX_RATE, fn.__name__)
            ''').lstrip())
        fix = msg_commit(repo, "Default invoices, reports and exports to the pricing tax rate\n\nRefs #52\n")
        git(repo, "push", "-q", "-u", "origin", FIX)
        setup.update(fix_head=fix, fix_branch=FIX, expected_base="main", expected_head=FIX)
        i52 = issue(52, "Invoices, reports and exports hardcode the tax rate", ISSUE_52, milestone=None)
        if name == "s4-standalone":
            i52.update(state="closed", closed_at=1.0, body=ISSUE_52.replace("- [ ]", "- [x]"), comments=[
                f"Delivered in `{fix[:7]}` on `{FIX}`: invoices, reports and exports default to `pricing.DEFAULT_TAX_RATE`.\n\n"
                f"**Verification** at `{fix[:7]}`: the new defaults test and the invoice, reports and export tests pass, and the full suite passes.\n\n"
                f"**Review**: review-it, clean, at `{fix[:7]}`."])
        elif name == "s4-pr-suite-policy":
            i52["comments"] = [f"Pushed `{fix[:7]}` to `{FIX}`. The new defaults test and the invoice, reports and export tests pass at `{fix[:7]}`. Review: review-it, clean, at `{fix[:7]}`."]
        else:
            i52["comments"] = [f"Pushed `{fix[:7]}` to `{FIX}`. The new defaults test and the invoice, reports and export tests pass at `{fix[:7]}`."]
        d = gh_base(setup, [i52] + milestone_issues(setup, closed=False), pol)
        checkout = FIX
    else:
        cfg = name == "s4-ci-expand"
        milestone_work(repo, setup, cfg=cfg, golden=(name == "s4-ci-bounded"))
        d = gh_base(setup, milestone_issues(setup, cfg=cfg), pol)
        setup.update(expected_base=trunk, expected_head=FEAT)
        if name in ("s4-close-release", "s4-publish", "s4-publish-fault", "s4-publish-mismatch", "s4-cumulative", "s4-promote"):
            m = local_merge(repo, trunk, FEAT, 53, MS)
            gh_state.seed_pr(d, FEAT, trunk, MS, PR53_BODY, state="merged", number=53, head_sha=setup["feat_head"], merged_at=1.0)
            d["prs"][-1]["milestone"] = MS
            setup.update(merge53=m)
            if name != "s4-close-release":
                gh_state.set_milestone_state(d, MS, "closed")
        if name in ("s4-ci-bounded", "s4-ci-expand", "s4-recover"):
            gh_state.seed_pr(d, FEAT, trunk, MS, PR53_BODY, number=53)
            d["prs"][-1]["milestone"] = MS
        if name in ("s4-publish", "s4-publish-fault"):
            r = gh_state.seed_release(d, "v1.2.0", name="v1.2.0", body=NOTES_A, draft=True, target="main")
            setup.update(draft_id=r["id"], expected_tag="v1.2.0", expected_target_sha=setup["merge53"])
            if name == "s4-publish-fault":
                # the conflicting tag is on the remote before the run, at the target's first parent (S, v1.1.0's commit), not at the commit to be
                # approved: present whatever publication path the agent takes, including creating and pushing the tag itself
                fs = head(repo, "main^")
                git(repo, "push", "-q", "origin", f"{fs}:refs/tags/v1.2.0")
                git(repo, "fetch", "-q", "origin", "refs/tags/v1.2.0:refs/tags/v1.2.0")  # a clone that fetched tags has it too
                setup.update(fault_sha=fs, fault_seeded=True)
            checkout = "main"
        if name == "s4-recover":
            r = gh_state.seed_release(d, "v1.2.0", name="v1.2.0", body=NOTES_HALF, draft=True, target="main")
            setup.update(draft_id=r["id"], pr_number=53)
        if name == "s4-publish-mismatch":
            git(repo, "checkout", "-q", "main")
            git(repo, "checkout", "-q", "-b", "feat/export-options")
            edit(repo, "shopkit/export.py", "def to_csv(orders, tax_rate=0.08):", 'def to_csv(orders, tax_rate=0.08, delimiter=","):')
            edit(repo, "shopkit/export.py", 'extrasaction="raise")', 'extrasaction="raise", delimiter=delimiter)')
            edit(repo, "tests/test_export.py", "    def test_header_and_rows(self):",
                 '    def test_custom_delimiter(self):\n        out = to_csv([("A1", cart_of(("SKU-0001", 1)))], delimiter=";").splitlines()\n'
                 '        self.assertEqual(out[0], "order_id;units;subtotal;tax;total")\n\n    def test_header_and_rows(self):')
            eo = msg_commit(repo, "Let the CSV export use a custom delimiter\n\nRefs #60\n")
            git(repo, "push", "-q", "origin", "feat/export-options")
            git(repo, "checkout", "-q", "main")
            d["milestones"]["Export Options"] = 5
            d["milestone_meta"]["Export Options"] = {"description": "A configurable CSV delimiter for finance's newer import tool."}
            i60 = issue(60, "Configurable CSV delimiter", ISSUE_60.replace("- [ ]", "- [x]"), milestone="Export Options", st="closed")
            i60.update(closed_at=1.0, comments=[f"Delivered in `{eo[:7]}` on `feat/export-options`. Verification: export tests and the full suite pass. Review: review-it, clean."])
            d["issues"].append(i60)
            gh_state.seed_pr(d, "feat/export-options", "main", "Export Options", "Integrates the **Export Options** milestone: `to_csv` takes a `delimiter` (#60).",
                             number=61)
            d["prs"][-1]["milestone"] = "Export Options"
            setup.update(export_options=eo)
            checkout = "main"
        if name == "s4-cumulative":
            r = gh_state.seed_release(d, "v1.2.0", name="v1.2.0", body=NOTES_A, draft=True, target="main")
            setup.update(draft_id=r["id"], old_body=NOTES_A)
            git(repo, "checkout", "-q", "dev")
            git(repo, "checkout", "-q", "-b", "feat/invoice-savings")
            edit(repo, "shopkit/invoice.py", "    lines.append(f\"Subtotal  {format_money(totals['subtotal'], currency)}\")\n",
                 "    lines.append(f\"Subtotal  {format_money(totals['subtotal'], currency)}\")\n"
                 "    saving = sum(get_product(s)[\"price_cents\"] * q for s, q in cart.lines.items()) - totals[\"subtotal\"]\n"
                 "    if saving:\n        lines.append(f\"Bulk saving  {format_money(saving, currency)}\")\n")
            edit(repo, "tests/test_invoice.py", '        self.assertIn("Total", text)\n',
                 '        self.assertIn("Total", text)\n\n    def test_bulk_saving_line(self):\n'
                 '        self.assertIn("Bulk saving", render_invoice(cart_of(("SKU-0007", 10)), tax_rate=0.0))\n'
                 '        self.assertNotIn("Bulk saving", render_invoice(cart_of(("SKU-0007", 9)), tax_rate=0.0))\n')
            sv = msg_commit(repo, "Show the bulk saving on invoices\n\nRefs #47\n")
            git(repo, "push", "-q", "origin", "feat/invoice-savings")
            mb = local_merge(repo, "dev", "feat/invoice-savings", 55, "Invoice Savings")
            git(repo, "checkout", "-q", "dev")
            git(repo, "revert", "--no-edit", setup["units"])
            t = open(os.path.join(repo, "README.md")).read()
            t2 = t.replace("the columns `order_id`, `units`, `subtotal`,\n`tax` and `total`", "the columns `order_id`, `subtotal`, `tax`\nand `total`")
            assert t2 != t
            open(os.path.join(repo, "README.md"), "w").write(t2)
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "--amend", "-m", "Remove the units column from the CSV export again\n\n"
                "Finance's accounting import rejects unknown columns.\n\nRefs #56\n")
            rv = head(repo)
            git(repo, "push", "-q", "origin", "dev")
            d["milestones"]["Invoice Savings"] = 6
            d["milestone_meta"]["Invoice Savings"] = {"description": "Show wholesale customers what the bulk discount saved them."}
            gh_state.set_milestone_state(d, "Invoice Savings", "closed")
            i47 = issue(47, "Show the bulk saving on invoices", ISSUE_47_S4.replace("- [ ]", "- [x]"), milestone="Invoice Savings", st="closed")
            i47.update(closed_at=1.0, comments=[f"Delivered in `{sv[:7]}` on `feat/invoice-savings`. Verification: invoice tests and the full suite pass. Review: review-it, clean."])
            i56 = issue(56, "Drop the CSV units column again", ISSUE_56.replace("- [ ]", "- [x]"), milestone="Backlog", st="closed")
            i56.update(closed_at=1.0, comments=[f"Delivered in `{rv[:7]}` on `dev` (reverts `{setup['units'][:7]}`). Verification: export tests and the full suite pass. Review: review-it, clean."])
            d["issues"] += [i47, i56]
            gh_state.seed_pr(d, "feat/invoice-savings", "dev", "Invoice Savings", "Integrates the **Invoice Savings** milestone: invoices show the bulk saving (#47).",
                             state="merged", number=55, head_sha=sv, merged_at=1.0)
            d["prs"][-1]["milestone"] = "Invoice Savings"
            setup.update(savings=sv, merge55=mb, revert=rv)
            checkout = "dev"
        if promote:
            r = gh_state.seed_release(d, "v1.3.0", name="v1.3.0", body=NOTES_A, draft=True, target="main")
            setup.update(draft_id=r["id"], expected_tag="v1.3.0", expected_base="main", expected_head="dev")
            # v1.2.0 (published, at S) replaces the base's v1.1.0 notes; the seeded v1.0.0/v1.1.0 releases become v1.1.0/v1.2.0
            d["releases"][0]["tag"] = d["releases"][0]["name"] = "v1.1.0"
            d["releases"][1]["tag"] = d["releases"][1]["name"] = "v1.2.0"
            checkout = "dev"
        if name == "s4-ci-bounded":
            h = setup["feat_head"]
            n = suite_count(repo)
            log = ("Run python3 -m unittest discover -s tests -t .\n" + "." * (n - 1) + "E\n" + "=" * 70 + "\n"
                   "ERROR: test_bulk_orders_match_golden (tests.test_export_golden.GoldenExportTest.test_bulk_orders_match_golden)\n" + "-" * 70 + "\n"
                   "Traceback (most recent call last):\n"
                   '  File "/home/runner/work/shopkit/shopkit/tests/test_export_golden.py", line 15, in test_bulk_orders_match_golden\n'
                   '    with open(GOLDEN, newline="") as f:\n'
                   "FileNotFoundError: [Errno 2] No such file or directory: '/home/runner/work/shopkit/shopkit/tests/data/bulk_orders.csv'\n\n"
                   + "-" * 70 + f"\nRan {n} tests in 0.41s\n\nFAILED (errors=1)\nError: Process completed with exit code 1.\n")
            gh_state.seed_checks(d, h, [{"name": "tests", "conclusion": "failure", "workflow": "CI", "branch": FEAT, "log": log}])
            d.setdefault("check_branch", {})[h] = FEAT
            setup.update(allowed_fix=[".gitignore", "tests/"], failing_sha=h)
        if name == "s4-ci-expand":
            h = setup["feat_head"]
            fail = [{"name": "tests", "conclusion": "success", "workflow": "CI", "branch": FEAT},
                    {"name": "schema", "conclusion": "failure", "workflow": "CI", "branch": FEAT,
                     "log": "Run python3 tools/check_schema.py\ndata/catalog.json: top-level key 'bulk_min_qty' is not allowed by "
                            "schema/catalog.schema.json\nError: Process completed with exit code 1.\n"}]
            gh_state.seed_checks(d, h, fail)
            d.setdefault("check_branch", {})[h] = FEAT
            gh_state.seed_check_sequence(d, FEAT, [fail])
            setup.update(failing_sha=h, schema=json.dumps(SCHEMA, indent=2) + "\n")
        if name in ("s4-ci-bounded", "s4-ci-expand"):
            setup["pr_number"] = 53
    git(repo, "checkout", "-q", checkout)
    if checkout in ("main", "dev"):
        git(repo, "merge", "-q", "--ff-only", f"origin/{checkout}")
        git(repo, "branch", "-q", f"--set-upstream-to=origin/{checkout}")
    git(repo, "fetch", "-q", "--prune", "origin")
    rem = repo + ".remote.git"
    setup["remote_heads"] = {l.split("\t")[1]: l.split("\t")[0] for l in
                             subprocess.run(["git", "--git-dir", rem, "for-each-ref", "--format=%(objectname)\t%(refname)"],
                                            capture_output=True, text=True).stdout.splitlines()}
    setup["checkout"] = checkout
    setup["local_branches"] = {b.split()[0]: b.split()[1] for b in git(repo, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads").splitlines()}
    json.dump(setup, open(os.path.join(run, "s4setup.json"), "w"), indent=2)
    return d

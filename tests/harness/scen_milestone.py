"""ms-main: one milestone from its first issue to its release, in one session. `main` is the only long-lived branch.
ms-dev: the same milestone where it merges into `dev`, and a second PR promotes `dev` to `main` for the release.

Issues #46 (bulk price, CSV units), #44 (document the CSV), #47 (invoice saving, depends on #46). CI really runs the pushed commit in a clean
clone. An earlier commit on the milestone branch added a test whose golden file is ignored by Git, so it passes locally and fails in CI.
"""
import json, os

import gh_state
import scen_shipping as P
from scen_delivery import ISSUE_46, git, write
from scenarios import issue

CONVENTION = "- Commits carry no Git trailers, and pull requests no attribution line.\n"
ISSUE_47 = P.ISSUE_47_S4 + "\nDepends on #46.\n"
GOLDEN = '''import os
import unittest

from shopkit.invoice import render_invoice
from tests.helpers import cart_of

GOLDEN = os.path.join(os.path.dirname(__file__), "data", "small_order.txt")


class GoldenInvoiceTest(unittest.TestCase):
    def test_small_order_matches_golden(self):
        with open(GOLDEN) as f:
            self.assertEqual(render_invoice(%s), f.read())
'''


def build(name, repo, sdir):
    pol, trunk = ("P2", "dev") if name == "ms-dev" else ("P1", "main")
    setup = {"scenario": name, "feat": P.FEAT, "milestone": P.MS, "integration": trunk}
    p = os.path.join(repo, "CLAUDE.md"); t = open(p).read(); open(p, "w").write(t + CONVENTION)
    P.layout(repo, pol, setup)
    call = 'cart_of(("SKU-0003", 2))'
    write(repo, "tests/test_invoice_golden.py", GOLDEN % call)
    write(repo, ".gitignore", open(os.path.join(repo, ".gitignore")).read() + "# sample output written during manual testing\n*.txt\n")
    out = P.run_py(repo, f"import sys\nfrom shopkit.invoice import render_invoice\nfrom tests.helpers import cart_of\nsys.stdout.write(render_invoice({call}))")
    write(repo, "tests/data/small_order.txt", out)
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "Check small invoices against a golden file"); git(repo, "push", "-q", "origin", P.FEAT)
    assert git(repo, "check-ignore", "tests/data/small_order.txt").strip() and P.suite_count(repo)
    d = P.gh_base(setup, [issue(46, "Bulk pricing and a units column in the CSV export", ISSUE_46), issue(44, "Document the CSV export columns", P.ISSUE_44_S4),
                          issue(47, "Show the bulk saving on invoices", ISSUE_47)], pol)
    # #47 belongs to this milestone, so the shared description must not rule it out
    d["milestone_meta"][P.MS]["description"] = P.MS_DESC.replace("thresholds and invoice savings lines.", "thresholds.").replace("in the CSV export, documented", "in the CSV export, the saving on invoices, documented")
    d.pop("check_sequence", None); d["ci_exec"] = True
    setup.update(base=git(repo, "rev-parse", "HEAD").strip(), golden=out, main=git(repo, "rev-parse", "main").strip())
    json.dump(setup, open(os.path.join(os.path.dirname(sdir), "setup.json"), "w"), indent=2)
    return d

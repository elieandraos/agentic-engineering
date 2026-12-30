"""Every scenario the suite can run: label -> spec, collected from the file of the skill it tests. Fixtures: fixtures/builders.py and scen_*.py."""
import json

from cross_skill import BACKLOG_SHIP, MILESTONE
from implement_it import ATTRIBUTION, ISSUE, WAVES
from plan_it import PLANS
from review_it import REVIEW
from ship_it import SHIP
from supporting_skills import SUPPORTING

ROLES = {**PLANS, **SUPPORTING}
# a group is a selector of ./sage run; the order is the order of ./sage list
GROUPS = {"issue": ISSUE, "attribution": ATTRIBUTION, "waves": WAVES, "review": REVIEW, "ship": {**SHIP, **BACKLOG_SHIP}, "milestone": MILESTONE, "roles": ROLES}
ALL = {l: s for g in GROUPS.values() for l, s in g.items()}


def spec(label, exp, arm, n):
    s = json.loads(json.dumps(ALL[label]))
    return dict(s, label=s.get("label") if s.get("label") in ("compact", "dependent") else label, exp=exp, arm=arm, skills=arm, n=n, contract_label=label)

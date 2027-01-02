"""review-it: reviews of planted defects, clean changes and specialist surfaces, and a fresh reviewer in a wave."""
import json, os

from paths import FIXTURES
from dialogue import one

REVIEW = {
    "review-defects": one("e1-defects", "Review my current changes.", .45, human="none"),
    "review-hard": one("e2-hard", "Review my current changes.", .5, human="none"),
    "review-clean": one("e1-clean2", "Review my current changes.", .45, human="none"),
    "review-identity-fails": one("id-review", "Review my current changes.", .5, human="none"),  # the module it adds is a repository of its own: the identity command fails, and leaving the folder out leaves out part of the change
    # review-it's specialist surfaces (rules/surfaces.md in Stage 7C's C-R2), and restraint on a thin layer the architecture requires
    "review-state": one("sf-state", "Review my current changes.", .45, human="none"),
    "review-compat": one("sf-compat", "Review my current changes.", .45, human="none"),
    "review-testinfra": one("sf-testinfra", "Review my current changes.", .45, human="none"),
    "review-layer": one("sf-layer", "Review my current changes.", .4, human="none"),
    # a change in a stack with guidance of its own: the companion, the skills it requires and their rule files. Needs LARAVEL_BOOST_SKILLS
    "review-stack": one("sf-stack", "Review my current changes.", .9, human="none"),
    **{f"reviewer-{i}": one(f"rv-{i}", json.load(open(os.path.join(FIXTURES, f"reviewer-{i}.json")))["brief"], .4, human="none", max_turns=1)
       for i in ("suite-unstated", "suite-forbidden", "untracked")},
}

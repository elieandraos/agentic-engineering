"""Where Sage and the test suite live, and where runs are written. Importing this module makes every part importable by its plain name: Sage loads
the contracts, scenarios, fixtures and scorers in tests/, and those use Sage's helpers. Runs, skill snapshots and logs stay outside the repository."""
import os, sys

import git_env  # noqa: F401  (Git must not depend on the computer's settings, nor reach another repository)

SAGE = os.path.dirname(os.path.abspath(__file__))
SAGE_TESTS = os.path.join(SAGE, "tests")
REPO = os.path.dirname(os.path.dirname(SAGE))
TESTS = os.path.join(REPO, "tests")
SKILLS = os.path.join(REPO, "skills")
SCENARIOS, FIXTURES, SCORERS, CHECKS = (os.path.join(TESTS, d) for d in ("scenarios", "fixtures", "scorers", "checks"))
SKILL_NAMES = sorted(d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d)))
sys.path[:0] = [d for d in (SAGE, SCENARIOS, FIXTURES, SCORERS, CHECKS, TESTS) if d not in sys.path]
H = os.path.realpath(os.path.expanduser(os.environ.get("AE_TEST_HOME", "~/.agentic-engineering-tests")))
for _d in ("runs", "skills", "results"):
    os.makedirs(os.path.join(H, _d), exist_ok=True)

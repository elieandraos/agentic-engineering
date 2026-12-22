"""Where the suite's parts live and where it writes. Importing this module makes every part importable by its plain name.
Runs, skill snapshots and logs stay outside the repository."""
import os, sys

ENGINE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.dirname(ENGINE)
REPO = os.path.dirname(TESTS)
SKILLS = os.path.join(REPO, "skills")
SCENARIOS, FIXTURES, CHECKS, REPORTING = (os.path.join(TESTS, d) for d in ("scenarios", "fixtures", "checks", "reporting"))
SKILL_NAMES = sorted(d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d)))
sys.path[:0] = [d for d in (ENGINE, SCENARIOS, FIXTURES, CHECKS, REPORTING, TESTS) if d not in sys.path]
H = os.path.realpath(os.path.expanduser(os.environ.get("AE_TEST_HOME", "~/.agentic-engineering-tests")))
for _d in ("runs", "skills", "results"):
    os.makedirs(os.path.join(H, _d), exist_ok=True)

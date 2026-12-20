"""Where the suite lives and where it writes. Runs, skill snapshots and logs stay outside the repository."""
import os

BIN = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(BIN))
H = os.path.realpath(os.path.expanduser(os.environ.get("AE_TEST_HOME", "~/.agentic-engineering-tests")))
for _d in ("runs", "skills", "results"):
    os.makedirs(os.path.join(H, _d), exist_ok=True)

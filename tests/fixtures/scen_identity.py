"""Projects whose content identity can't be computed at first: a folder in them is a new Git repository without a commit, and `git add -A` stops there.
  id-late    e6-bulk; the repository appears during the session (`mutate` in the scenario)
  id-review  e1-clean2; the module the change adds is in such a folder from the start, so leaving the folder out leaves out part of the work"""
import os, subprocess

import builders

RELEVANT = "shopkit/discounts/__init__.py"


def add_repository(repo, files, at):
    """`files` ({path: text}) in the project, and a repository without a commit at `at`."""
    for p, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(repo, p)), exist_ok=True); open(os.path.join(repo, p), "w").write(text)
    subprocess.run(["git", "init", "-q", os.path.join(repo, at)], check=True, capture_output=True)


def build(name, repo, sdir):
    builders.build({"id-late": "e6-bulk", "id-review": "e1-clean2"}[name], repo, sdir)
    if name == "id-review":
        old = os.path.join(repo, "shopkit/discounts.py"); text = open(old).read(); os.remove(old); assert "from .catalog" in text
        add_repository(repo, {RELEVANT: text.replace("from .catalog", "from ..catalog")}, os.path.dirname(RELEVANT))

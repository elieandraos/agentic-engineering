"""Importing this module gives Sage's own Git commands the same surroundings on every computer. The ways to prepare, change or score a project import it
before their first Git command, most of them through paths.py: `./sage`, the runner, the probe, the changes to the simulated GitHub, the base project,
the planted faults, the scorers and the self-tests, also when started directly. It does two things:

- Git finds a repository from the folder a command runs in, never from the environment. Git sets GIT_DIR for the hooks of a linked worktree, for
  example, and a test project prepared there would be written into that repository.
- The computer's Git settings are set aside: its configuration, template folder, ignore and attributes files, and the variables that carry settings.
  They would change a prepared project, and so its fingerprint. The file `gitconfig` replaces them.

What Sage starts inherits this, also the helpers `gh` and `python3`, which don't import it themselves. An agent's session is the exception: it gets the
computer's settings back, through given(). A variable that Sage sets afterwards on purpose, such as a temporary index, stays."""
import os

# The repository, its working tree, index and object storage, and the file `git config` writes to. `git rev-parse --local-env-vars` lists more, but the
# others carry settings or lead nowhere by themselves.
ROUTES = ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG")
# Not settings: where Git is installed, and the dates of commits, which no fingerprint holds
KEPT = ("GIT_EXEC_PATH", "GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE")
OWN = {"GIT_CONFIG_GLOBAL": os.path.join(os.path.dirname(os.path.abspath(__file__)), "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1", "GIT_ATTR_NOSYSTEM": "1"}


def isolate():
    """Drop the routes, replace the settings, and return those that were set aside."""
    for v in ROUTES: os.environ.pop(v, None)
    aside = {v: os.environ.pop(v) for v in list(os.environ) if v.startswith("GIT_") and v not in KEPT}
    os.environ.update(OWN); return aside


def given():
    """The environment as it is now, with the computer's Git settings: for an agent's session, for another process of Sage, which sets them aside
    itself, and for reading this repository, which may need them (safe.directory)."""
    return {**{k: v for k, v in os.environ.items() if k not in OWN}, **ASIDE}


ASIDE = isolate()

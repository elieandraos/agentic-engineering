"""Importing this module makes Git find a repository from the folder a command runs in, never from the environment Sage was started with. Git sets
GIT_DIR for the hooks of a linked worktree, for example, and a test project prepared there would be written into that repository.

The ways to prepare, change or score a project import it before their first Git command, most of them through paths.py: `./sage`, the runner, the
probe, the changes to the simulated GitHub, the base project, the planted faults, the scorers and the self-tests, also when started directly. What
they start inherits the clean environment: an agent's session, and the helpers `gh` and `python3`, which don't import it themselves. A variable that
Sage sets afterwards on purpose, such as a temporary index, stays."""
import os

# The repository, its working tree, index and object storage, and the file `git config` writes to. `git rev-parse --local-env-vars` lists more, but the
# others carry settings or lead nowhere by themselves.
ROUTES = ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG")
for _v in ROUTES: os.environ.pop(_v, None)

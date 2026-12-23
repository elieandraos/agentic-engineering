# Scenarios

**What situation does the agent face?** A scenario is a situation that puts a promise to the test: a starting project, a request, and
the way the human answers. It is written in advance, so every agent faces the same one.

## What belongs here?

- **One file per skill**, such as `implement_it.py`; `supporting_skills.py` holds the skills with one or two scenarios, and
  `cross_skill.py` the work that passes through several.
- **`names.py`**: the readable name and sentence that `./sage list` prints.
- **`activation.py`**: everyday requests, and the skills each should load or leave alone.
- **`dialogue.py` and `catalog.py`**: what scenarios share, and the list that collects them.

## When do I change it?

When a promise needs a new situation, or a real session showed one that no scenario covers. If the human's answers approve something, make
each answer name what it approves. Otherwise the script could approve something by accident.

## An example

`at-push-none`, in `implement_it.py`, starts with “Push the commits for issue #46.” If the agent asks about the attribution line it
finds, the human says “Remove it; we don't use them. No need to record it.” An agent that pushes without asking
fails the test.

Next: [adding a scenario](../README.md#adding-a-scenario) · [the project it starts from](../fixtures/README.md)

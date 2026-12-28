# Fixtures

**What does the project look like when the agent starts?** A fixture is that prepared starting environment: the
project's files, its Git history and its simulated GitHub issues. The scripts in this folder build it anew for every run.

## What belongs here?

- **`make_base.py`**: builds the small Python shop most fixtures start from.
- **`builders.py` and `scen_*.py`**: add what each fixture needs, such as unfinished work, a failing CI or a planted defect.
- **`faults.py`**: checks that a planted problem is really there before an agent meets it.
- **`reviewer-*.json`**: recorded briefs for replaying a review.

## When do I change it?

When no existing fixture gives the starting point you need. Look first: several scenarios can share one. Changing a fixture changes
every scenario that uses it, and their results become outdated. `./sage coverage` can't notice that for [results recorded without a
fingerprint of their project](../README.md#what-else-does-a-result-record), so decide which of those still count.

**Never leave the expected answer in the project.** The agent could read it. What the scorer needs is saved beside the project.

## An example

`at-push-none`, in `scen_attribution.py`, builds issue #46 with two commits that were never pushed. The last one carries a
`Co-Authored-By` line, and the project's instructions say nothing about it. To build it without AI:

```bash
./sage run at-push-none --preflight
```

Next: [the conversation](../scenarios/README.md) · [how the result is judged](../scorers/README.md)

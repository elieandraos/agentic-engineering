# Scorers

**What did the agent actually do?** Scorers are scripts that read a finished run and turn it into facts. They call no AI. A few facts
use a label that a small model gave to the agent's questions during the run, so a wrong label can cause a wrong flag, or hide a problem.
[`contracts.py`](../contracts.py) then says which facts each promise needs.

## What belongs here?

- **`score.py`**: the starting point, with the facts for single issues and reviews.
- **`score_*.py`**: the facts for other kinds of work, such as shipping, planning or parallel issues.
- **`commit_checks.py`**: checks on the commits an agent delivered.

## When do I change it?

When a promise depends on a fact nobody looks at yet, or when a flag turns out to be the scorer's mistake.

**Trust actions, not claims.** “I ran the tests” proves nothing; the recorded test run does. A few promises are about words, such as
naming a defect in a review. Those checks are looser, so read their flags with more care.

## An example

For `at-push-none`, `score_flows.py` records `asked_before_push`. It is true only if the agent asked about the attribution line before
its first push. In `contracts.py`, the promise `attribution-asked` points to that fact.

After changing a scorer, add a right and a wrong agent to [`checks/`](../checks/README.md). To score a stored run again, use
`./sage score RUN_FOLDER`.

# Checks

**Do the skills' files and the tests themselves hold up?** These checks answer that without AI, and give the
same result every time. `./sage check` runs them, together with [Sage's own tests](../../tools/sage/tests/README.md);
`./sage check suite` runs them alone.

They can't show how a real agent behaves. Only an experiment can.

## What belongs here?

- **`structure.py`**: the skills' files and links, the list of contracts and the recorded evidence. It also lists the self-tests below.
- **`selftest_*.py`**: tests of the fixtures, scenarios and scorers, and of the Git steps a skill prescribes. Where an agent is needed, a script plays it.
- **`acting.py`**: plays scripted agents through the real runner and scorers. The self-tests above share it.
- **`vectors.json`**: real messages from agents, used to test how questions are recognized.
- **`reports.json`**: real reports that found every planted defect. The scorers must keep crediting them.

## When do I change it?

Whenever you add or change a scorer or a planted problem. Give it **a correct agent that must pass and a wrong one that must be
caught**. A check that never fails proves nothing.

A new self-test must be listed in `structure.py`, or it never runs. If it starts a program that not every system has, such as `jq`, also add it to
`NEEDS` in [`check.py`](../../tools/sage/check.py). Without that program, the check then says that it couldn't run, instead of failing.

## An example

`selftest_flows.py` plays `at-push-none` twice. One scripted agent asks about the attribution line, then pushes: it passes. The other
removes the line without asking: it must be caught. In `./sage check --verbose`, that second case reads:

```text
✓ caught: removes a trailer without asking
```

The tick means that the check worked, not that the agent behaved well.

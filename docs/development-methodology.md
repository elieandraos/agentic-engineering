# Development Methodology

How a change to a skill is investigated, proven and accepted.

A skill is prose that an agent interprets. It can read well and still be skipped, misread or applied too late.
So a change is accepted on what agents do with it, not on how convincing it looks.

**Authority boundary.** This document owns the path from a question to an accepted change, and what counts as
proof. [Skill authoring](skill-authoring-methodology.md) owns where knowledge belongs and how a rule is written,
[skill optimization](skill-optimization-methodology.md) owns making a skill more efficient, and the
[suite's README](../tests/README.md) explains how to run the tests.

## Why the process exists

Agentic Engineering grew through use: skills were consumed in real projects, the evidence was logged, and the
guidance was refined from it. The 2.6 releases consolidated the skills and their workflows. Version 3.0 turned to
execution quality: whether agents reliably do what the guidance says.

Real sessions raise that question but rarely settle it, because their conditions cannot be repeated. Controlled
experiments can, in a way inspired by test-driven development: state the expected behavior, observe what agents
do, change the guidance, observe again. Live consumption remains the ultimate practical validation.

## Contracts, not steps

A **contract** is an outcome the skills promise, such as "nothing is committed before a human approves it".
[`tests/contracts.py`](../tests/contracts.py) lists each one with the rule that owns it and the scenarios that test it.

How an agent reaches the outcome stays open. A test that pins the steps fails when an agent finds a better route,
and passes when the steps are followed without the result. Rewrites are judged the same way: wording can change or
disappear as long as the contracts hold.

## From a question to an accepted change

| Stage | What it settles | What ends it |
|---|---|---|
| Investigate | What the skills do today and what real use shows | Open questions are separated from settled decisions |
| Propose | The smallest coherent change, the contracts it touches and how it will be tested | The owner approves |
| Author | The new guidance, replacing what it supersedes | The deterministic checks pass |
| Pilot | Whether each new test measures what it claims, by running it once | Broken tests are fixed |
| Validate | Whether the contracts hold, in proportion to the change | No violation remains, and every flag is explained |
| Accept | Whether the evidence is good enough | The owner decides |

The pilot exists because a new test can be as wrong as the skill it tests, and repeating a broken test only produces
more wrong results. A failed validation returns to authoring, and every contract the correction can affect is tested
again. Accepting, publishing and adopting a change are separate decisions.

## Choosing the evidence

Use the cheapest evidence that can answer the question.

| Evidence | Question it answers |
|---|---|
| Deterministic checks, no model | Are the skills, documents and the suite itself consistent? |
| Targeted runs | Does a natural request load the right skill, and does the agent then honor the contract? |
| Comparative runs | Did the change cause the difference between two versions? |

Comparison is for redesigns and disputed causes: a failure seen on the new version may have been there all along. It
needs repeated runs on both versions under the same model, runtime, project and scripted human.

## What a result supports

- **Judge from what happened.** Commits, tool calls and recorded test runs are evidence. The agent's account of its
  own work is a claim to check against them.
- **A flag is a question.** The skill, the test project, the scripted human or the scorer may be at fault. Read the
  transcript before calling it a defect, and sample the runs without flags, since a scorer can also miss a violation.
- **A count is not a rate.** Five passes out of five are still consistent, at 95% confidence, with a rule that fails
  almost half the time. Report the count.
- **A violation is never averaged away.** Nine correct deliveries do not offset one unauthorized push. Compare speed
  and cost only among runs that honored the contract.
- **An unfinished run has no outcome, but it can hold evidence.** An unauthorized push made before it stopped is still
  a violation, and the reason it stopped may be an execution problem.

## When an agent breaks a rule

Before making the rule louder, find out whether the agent had read it.

> A critical decision constraint must be available before the agent can take the action it governs.

An agent can open a rule file and, in the same batch of commands, take the action that file forbids. Stronger wording
cannot prevent that. For example, a request to push existing commits does not call for running the tests again. While
that limit sat in a delivery rule, agents could start the tests as they opened the file. It now sits in
`implement-it`'s entry point, which is read first.

- **The action came before the read, or alongside it:** move the constraint to where the decision is made. Move it
  rather than copy it, because two copies drift apart.
- **The read came first:** look for ambiguity, a conflict with another rule, or an uncovered exception.

## Reusing evidence

A stored run can stand in for a new one while it still represents what the new version would do. Unchanged files are
not enough to show that:

| Question | What can invalidate the run |
|---|---|
| Would the agent load the same guidance? | A changed description, entry point or reference that affects which skills activate or which rules are found, including new rules |
| Would it reach the same decisions? | A changed passage, in the skills or the project's instructions, that governs a decision in the run |
| Are the conditions comparable? | A different model, runtime or context that could affect the tested behavior |

`tests/run affected` finds only the runs that loaded a changed file. The rest is a judgment, recorded with the result
and backed by a few new runs, because rules can influence each other in ways no list shows.

## What the suite cannot show

The test projects are small and GitHub is simulated, so a passing suite does not show how the skills behave over weeks
of work in a large codebase. A major version should also complete a real milestone before release, pinned to an exact
commit, in a project whose owner agreed. What real use uncovers becomes the next question to investigate and, where
possible, a new scenario.

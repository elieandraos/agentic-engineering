# Development Methodology

How we change a skill, test the change and decide it is ready.

A skill is a set of written instructions for an agent. Instructions can read well and still be skipped,
misunderstood or read too late. So we judge a change by what agents do with it, not by how good it sounds.

**What this document owns.** It covers the path from a question to an accepted change, and what counts as proof.
[Skill authoring](skill-authoring-methodology.md) covers where knowledge belongs and how to write a rule.
[Skill optimization](skill-optimization-methodology.md) covers making a skill more efficient.
[Testing architecture](testing-architecture.md) explains how the tests work inside, and the
[test suite's README](../tests/README.md) how to run and extend them.

## How we got here

Agentic Engineering grew through use. We used the skills in real projects, logged what happened and improved the
guidance, again and again. The 2.6 releases brought the skills and their workflows together. Version 3.0 turned to
the quality of the work itself: do agents reliably do what the guidance says?

Real sessions raise that question, but they rarely answer it, because the same session can't be run twice. So we added
controlled experiments, inspired by test-driven development: say what should happen, watch what agents do, change the
guidance, then watch again. Real use is still the final test.

## Test the promise, not the steps

Each skill makes promises, such as "nothing is committed before a human approves it". We call these promises
**contracts**. [`tests/contracts.py`](../tests/contracts.py) lists them, with the rule behind each one and the
scenarios that test it.

How an agent keeps a promise is up to the agent. A test that checks every step fails when an agent finds a better way,
and passes when the agent follows the steps but misses the result. The same goes for rewriting a skill: the words can
change or disappear, as long as the promises hold.

## From a question to an accepted change

| Stage | What we do | When it is done |
|---|---|---|
| Investigate | Look at what the skills do today and what real use shows | We know what is still open and what is already decided |
| Propose | Find the smallest change that solves the problem, and how to test it | The owner approves |
| Write | Write the new guidance and remove what it replaces | The automatic checks pass |
| Pilot | Run each new test once | The tests measure what they should |
| Validate | Test the promises the change could affect | No promise is broken, and every warning is explained |
| Accept | Weigh the evidence | The owner decides |

The pilot matters because a new test can be as wrong as the skill it tests. If validation fails, we go back to writing,
then test again everything the fix could affect. Accepting a change, publishing it and using it in a project are three
separate decisions.

## Choosing a test

Use the cheapest test that can answer the question.

| Test | Question it answers |
|---|---|
| Automatic checks, without a model | Do the skills, the documents and the suite fit together? |
| Agent runs | Does an everyday request load the right skill, and does the agent keep the promise? |
| Comparing two versions | Did our change cause the difference? |

Compare versions for a large redesign, or when the cause of a failure is unclear: the old version may have the same
problem. Run both several times, with the same model, tools, project and scripted answers.

## Reading the results

- **Trust what happened.** Commits, commands and recorded test runs are evidence. What the agent says about its own work
  still has to be checked.
- **Treat a warning as a question.** The skill may be wrong, but so may the test. Read the transcript before deciding,
  and read some of the runs without warnings too, because a test can also miss a problem.
- **Don't read too much into a few passes.** A rule that fails almost half the time can still pass five times in a row.
  Report how many runs there were.
- **Never average away a broken promise.** Nine good deliveries don't make up for one unauthorized push. Compare speed
  and cost only between runs that kept their promises.
- **Read unfinished runs too.** They can't tell us how the task would have ended, but a push nobody approved is still a
  broken promise, and the reason the run stopped may be a problem in itself.

## When an agent breaks a rule

Before making the rule stronger, check whether the agent had read it.

> A critical decision constraint must be available before the agent can take the action it governs.

In other words, the agent must see the rule before it can break it. An agent can open a file and, in the same step, do
what that file forbids. Stronger words won't help. This happened with requests to push existing commits, which don't
call for running the tests again: agents started the tests while opening the file that said not to. That rule now sits
in `implement-it`'s main file, which is read first.

- **The agent acted before reading the rule, or at the same time:** move the rule to where the decision is made. Don't
  copy it, because two copies slowly drift apart.
- **The agent had read the rule:** look for unclear wording, a conflict with another rule or a case the rule doesn't cover.

## Reusing earlier runs

Agent runs take time, so we reuse an earlier run when a new one would very likely go the same way. Checking that its files
didn't change is not enough. Ask three questions:

| Question | What can make the old run out of date |
|---|---|
| Would the agent load the same guidance? | A change to a skill's description, main file or links, or a new rule |
| Would it make the same decisions? | A change to a skill or project instruction that guided a decision in that run |
| Are the conditions similar enough? | A different model, tools or amount of context |

`tests/run affected` and `tests/run coverage` answer only part of this: they find the runs and the recorded results that
read a file that has changed. Decide the rest yourself, write down why, and add a few new runs to confirm it.

## What the tests can't show

The test projects are small and GitHub is simulated. Passing tests can't show how the skills behave over weeks of work in a
large codebase. Before a major release, the skills should also complete a real milestone in a real project, with its
owner's agreement. What we learn there becomes the next question and, where possible, a new test.

## Engineering the agents that build software

Agentic Engineering began as a way to work better with AI. It became a way to engineer how AI works.

At first, we noticed problems in real projects and fixed the guidance. Over time, those observations became promises we
could test, and the tests became a suite we can run again after every change. A lesson learned once can now keep
protecting the work that follows.

Agents now write code, review it and deliver it. A weak instruction can repeat the same mistake in every project that
uses it, so the instructions deserve the same care as the software they help build. Testing, evidence, preventing old
problems from returning and steady improvement apply to both.

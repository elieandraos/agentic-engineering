# Sage basics

**Your coding agent uses a skill, and still does something you didn't want. What now?** This first tutorial follows one real example, from
your first sentence to a result that protects the skill later. [Sage](../../tools/sage/README.md) is the tool that tests skills on real agents.

## 1. You describe the problem

You asked *whether* two issues could be built in parallel. The agent didn't answer: it started building them. Open your coding agent in
this repository and say so:

> *“I asked if two issues could run in parallel, and the agent started them. It should answer and ask me first. Fix this.”*

That is your part. The agent follows the [development methodology](../developing-skills/development-methodology.md) and runs Sage for you. ◆ marks
the decisions it brings back to you.

## 2. The agent investigates and proposes

It reads the skill and what is already tested. Nothing there says that a question isn't a request, so it proposes:

- **A refinement**, the smallest change to the skill: answer, show the plan, and ask before starting.
- **A contract**, the promise to test: *a question starts nothing; a request starts the work.*
- **A scenario**, a situation that tests the promise: the human asks *“Can we implement #46 and #50 in parallel?”* It starts from a **fixture**, a small
  project prepared for the test. Here it is a shop written in Python, with a simulated GitHub. Two of its open issues are ready to start: #46 adds
  a bulk discount and a CSV column, and #50 adds an average to the daily summary. Neither depends on another issue.
- **A grader**, a script that checks what the agent did, not what it says: did it create a worktree (a separate copy of
  the project) or start a worker?
- **A matrix**, the plan of what to run. A **run** is one real agent going through one scenario:

| Scenario | Why | Old skill | New skill |
|---|---|:---:|:---:|
| `wave-question` | The problem itself | 3 runs | 4 runs |
| `wave` | A clear request must still start the work | – | 1 run |
| `wave-dependent` | An issue that depends on another must still wait | – | 1 run |

The last two are **regression checks**: they look for something the change could break.

**◆ You approve the change and the matrix.** Real agents use your Claude account.

## 3. The agent tests it

Once you approve, the agent edits the skill's guidance and prepares the scenario and its grader. Then it runs commands like these:

```bash
./sage run wave-question --preflight                 # does the fixture build? No AI
./sage run wave-question --exp pilot                 # one real run
./sage compare HEAD SNAPSHOT wave-question --n 1 3   # old and new skill, side by side
./sage run wave wave-dependent                       # the regression checks
```

The second command is the **pilot**: one run, to see that the test measures the right thing. The rest of the matrix is the **campaign**. A substantial change is
[reviewed by somebody new](../developing-skills/development-methodology.md#why-review-before-the-campaign-and-not-after) between the two. This one is small, so it isn't.
`SNAPSHOT` is Sage's copy of the new skill. Runs are repeated because agents don't act the same way every time.

## 4. It reports to you

First comes the **audit**: the agent reads the runs with you, and explains anything a grader flagged. Then you see the result:

| | Old skill | New skill |
|---|:---:|:---:|
| Asked before starting | **0 of 3** | **4 of 4** |
| Regression checks passed | – | 2 of 2 |

That is a clear difference. It is not a guarantee: these are few runs, with one model.

**◆ You accept the result, or send it back.**

## 5. The result is kept

`./sage record` saves the new skill's audited results, failures included, in [`evidence.json`](../../tests/evidence.json):

```bash
./sage record EXPERIMENT --skills SNAPSHOT --name "NAME"
```

- `EXPERIMENT` is the name given to the runs with `--exp`, or `targeted` when none was given.
- `SNAPSHOT` is the copy of the new skill that those runs used. Sage prints its name when they start.
- `NAME` is a new title for these results, such as *Parallel question*.

From then on, without AI:

- **`./sage coverage wave-question`** says whether agents were tested on this promise, and whether the result still applies. Here: *current*. This is
  **applicable evidence**.
- **`./sage check`** says whether the skill files, the graders and Sage itself still work. It doesn't test agents again.

If someone later edits the file with this rule, `coverage` marks these results *outdated*. Your agent then knows which scenarios to run again,
so the old problem is less likely to return unnoticed.

## What Sage does behind the scenes

Each run of `wave-question` has three parts:

| Who | What they do |
|---|---|
| **Sage**, a Python program | Builds the fixture with a simulated GitHub, installs the skill, starts the agent and sends it the question. Records what happens, then runs the grader: was anything started, and did the agent ask first? |
| **The real agent**, Claude Code | Reads the skill and decides what to do. Nobody tells it that this is about asking first |
| **◆ People** | Decide what the skill should promise, whether the test is fair, what a flag really means, and whether the result is good enough |

Python can tell *what happened*. It can't tell whether that is *what you want*.

**Next:** the [Sage guide](guide.md), for every command and report · [adding a scenario](../../tests/README.md#adding-a-scenario) ·
[what else real use showed](../history.md#refining-the-skills-from-real-use)

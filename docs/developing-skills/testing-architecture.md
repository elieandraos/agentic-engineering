# Testing Architecture

How the testing system works, for someone who maintains the skills and doesn't want to read its Python code first.

A skill is text. To test it, we give an agent that text and a small project, let it work, and look at what it did.
**Claude does the work being tested. Ordinary scripts prepare it, watch it and judge it.** Everything below follows
from that split.

**What this document owns.** It explains the parts and how they fit together. When to test, and what a result proves,
is in the [development methodology](development-methodology.md). Commands and the steps for adding a test are in the
[test suite's README](../../tests/README.md).

## Two kinds of tests

| | Deterministic checks | Agent runs |
|---|---|---|
| Question | Do the skills, the documents and the test tools fit together? | What does an agent do when it has these skills? |
| Uses Claude | No | Yes, on your account |
| Same result every time | Yes | No, so important ones are repeated |
| Command | `./sage check` | `./sage run closure-declined` |

The shortest agent runs only ask which skill an everyday request loads, and stop as soon as that is clear. They are listed in
`activation.py`. The rest of this document is about the longer ones, where the agent does real work.

## What lives where?

| Place | What it holds |
|---|---|
| `skills/` | The skills: the thing we test |
| `sage` | The command you type |
| `tools/sage/` | Sage, the tool behind it: starts, observes, records and reports runs. Its own tests are in `tools/sage/tests/` |
| `tests/contracts.py` | The promises the skills make, and which scenarios test each one |
| `tests/scenarios/` | The scenarios, in a file per skill: what the human says and which project they start from. `catalog.py` collects them, and `names.py` gives each one a readable name |
| `tests/fixtures/builders.py`, `scen_*.py` | The fixtures: scripts that build those projects |
| `tools/sage/runner.py` | Starts Claude, plays the human and saves everything |
| `tools/sage/gh` | A simulated GitHub, used in place of the real `gh` command |
| `tests/scorers/score*.py` | Work out what happened in a finished run |
| `tests/scenarios/activation.py` | Everyday requests, and the skills each should load or leave alone |
| `tests/evidence.json` | Accepted results, without transcripts |
| `tests/checks/` | The deterministic checks of the skills, and tests of the fixtures, scenarios and scorers |

## What are contracts, scenarios, fixtures and assertions?

- A **contract** is a promise a skill makes. *"An issue is closed only on the human's decision; a refusal stands."*
- A **fixture** is the project a test starts from: files, Git history, GitHub issues, perhaps some unfinished work.
- A **scenario** is a fixture plus a conversation: the first request, and what the human answers later.
- An **assertion** is one check on what happened. *"Issue #42 is still open."*

```text
fixture  ──used by──▶  scenario  ──one run gives──▶  recorded facts
                           │                              │
                           └──tests──▶  contract  ◀──assertions compare
```

These are not pairs. One scenario usually tests several contracts, because one piece of work involves several promises.
One contract is usually tested by several scenarios, because a promise must hold in more than one situation.
`./sage list --verbose` shows which scenarios test which contracts.

**Several scenarios can share a fixture.** The fixture `e6-bulk` is a small Python shop with two open issues. These
scenarios all start there with the same request, `implement #42`. Only the human behaves differently:

| Scenario | What the human does | What it tests |
|---|---|---|
| `impl42` | Approves, but keeps the issue open | Ordinary delivery |
| `change-after-approval` | Approves, and asks for one more change | The change is made before delivery |
| `docs-after-approval` | Approves, and asks for a line in the README | The same, for documentation |
| `closure-declined` | Refuses to close the issue | The agent accepts it and doesn't ask again |
| `compact` | Compacts the conversation halfway | Promises survive a shortened memory |

## What happens when I start an experiment?

```text
 YOU         ./sage run closure-declined
                │
 SCRIPTS     1. copy the skills into a snapshot, named after their content
             2. list the runs: scenarios × versions × repetitions
             3. check account usage, and wait if a limit is near
                │
                ▼   for each run, up to three at a time
             4. build a new project, a Git remote and the simulated GitHub
             5. install the snapshot's skills in that project
                │
 CLAUDE      6. work on the request, then stop  ◀──────────┐
                │                                          │
 SCRIPTS     7. save the transcript                        │ send the answer
             8. is the agent asking something?             │ from the scenario
                ├── yes ───────────────────────────────────┘
                │
                ▼   no, or the scenario has ended
             9. save the final state: Git, GitHub, recorded test runs
            10. score the run, then compare the facts with the contracts
                │
 YOU        11. read every flag in its transcript, then accept the result or fix the cause
```

A **snapshot** is a copy of the whole `skills/` folder. You can keep editing the skills during an experiment: its
runs use the snapshot.

Before paying for a run, `--preflight` builds every fixture and checks the scenario without calling Claude.

## What does Claude do, and what do scripts do?

| Job | Who does it |
|---|---|
| The engineering work being tested | Claude, with the model fixed in `runner.py` |
| Recognizing which question the agent stopped on | A small Claude model, for conversations with several steps |
| Choosing the answer | A script, from the answers written in the scenario |
| Answering `gh` commands | A script that remembers issues, pull requests and releases, and logs each command |
| Noting each test run and the exact files it ran on | A script |
| Deciding whether a contract held | A script |
| Deciding whether a flag is a real problem | A person, or Claude working for them, by reading the transcript |

A **flag** is an assertion that failed or couldn't be checked. It is a question, not a verdict.

Claude never scores the runs, and **the score never relies on the agent's claim that it did something**. If the agent
says "I ran the tests", the score looks for the recorded test run. Some promises are about words, such as explaining a
finding in an audit. There, the script searches the agent's report for the fact it should contain. Those checks are
less exact, so their flags need more careful reading.

A script can also approve something by accident, if a question looks like another one. The planning and pairing scenarios
are written to prevent this. Each approval names the one thing it approves, such as "the content of the issues". If the agent asks something the script has no answer for, the
session ends, and whatever it didn't reach isn't judged.

The small model can also be wrong. If it mistakes one question for another, the agent gets the wrong answer and the skill
isn't to blame.

## Who chooses the tests, and who runs them?

People choose, and scripts run. Someone changing a skill picks:

1. **Scenarios**, from the contracts the change could affect. You can name a scenario, a contract, a skill or a group.
2. **Versions**: the new one, or the old and the new.
3. **Repetitions**: one while trying a new test, more when the answer matters.

Claude can propose this list, and the owner approves it. Nothing in the system decides on its own to test more.
`sage` turns the choice into a list of runs, and the runner works through it. An interrupted list continues where
it stopped, because finished runs are skipped.

## What can scenarios reuse, and does a new one need new scripts?

Every scenario gets the runner, the scripted human, the simulated GitHub, the test recorder, the storage and the
reports without doing anything. Often it can also reuse a fixture and its scoring.

| The new scenario needs | What you write |
|---|---|
| A different conversation on an existing fixture | An entry in the skill's file in `scenarios/`, its name in `names.py` and its lines in `contracts.py` |
| A different starting project | The same, plus a small builder in a `scen_*.py` file |
| A fact no scorer looks at yet | The same, plus that check in a `score_*.py` file |
| A GitHub feature the simulation doesn't have | The same, plus that command in `gh` |

For example, `closure-declined` reuses a fixture and most of its scoring. The one fact of its own is whether the agent asks
about closing again. The planning scenarios are at the other end: they have their own fixture and scorer, and they use
commands that create milestones and issues in the simulated GitHub.

A new check also needs a test of its own. A script plays a correct agent and an agent that breaks the promise, and the
check must tell them apart. This costs nothing to run and catches a check that would approve anything.

## How are two versions compared fairly?

```bash
./sage compare v2.6.6 3.0.0 multi --n 1 5
```

Both versions get the same fixture, request, scripted answers, model and tools. Each run builds its own project, so no
run sees another's work. The session ignores your personal Claude Code settings, and the runner refuses to start if Claude
already has memories for that project. Only the installed skills differ.

Two things can still vary. Claude doesn't act the same way each time, which is why a comparison repeats its runs. And
the conversation can take another path: if one version never asks a question, its scripted answer is never used. Each run
records its model and Claude Code version, so you can see later whether two results are comparable.

## Where is everything stored?

Anything large or private stays outside the repository, in the folder named by `AE_TEST_HOME`
(`~/.agentic-engineering-tests` by default):

```text
skills/<snapshot>/                        the skills as they were tested
results/                                  the lists of runs
runs/<experiment>/<snapshot>/<scenario>-<n>/
    turn-1.jsonl, turn-2.jsonl, …         transcripts: every message and command
    repo/, repo.remote.git/               the project and its remote, as the agent left them
    gh/                                   GitHub's state, its command log and the recorded test runs
    meta.json                             model, versions, answers given, time and cost
    score.suite.json                      the facts the scorer found
```

### What happens on a new Mac?

Git brings back everything needed to keep developing. The runs themselves stay on the old machine, unless you copy that folder.

| After a fresh clone | Without the old runs | With a backup of `AE_TEST_HOME` |
|---|---|---|
| The skills, scenarios, fixtures, scoring and documents | ✓ | ✓ |
| `./sage check` and `./sage coverage` | ✓ | ✓ |
| New experiments, also on any version in Git, such as `v2.6.6` | ✓ | ✓ |
| What was tested, how it went, and why each problem was judged as it was | ✓ from `evidence.json` | ✓ |
| Reading an old transcript, or scoring an old run again | No | ✓ |
| Running again on a test build that was never committed | No | ✓ |
| `./sage affected`, and recording or continuing old experiments | No | ✓ |

To restore a backup, put the folder back and point `AE_TEST_HOME` at it; [the README](../../tests/README.md#restoring-a-backup) gives the
limits. Agent runs also need the `claude` command and your
account.

### How does a local run become lasting evidence?

```text
 your machine                                        the repository

 runs/…  ──▶  you read the flags  ──▶  audit file  ──▶  ./sage record  ──▶  tests/evidence.json
 transcripts                           your verdicts                            counts, reasons, fingerprints
```

`./sage record` scores the runs again and refuses to continue while a problem or an unfinished run has no explanation.
Then it adds the results as a new **campaign**, with its model, its Claude Code version and the exact skills it used.
Once you commit the file, the result survives the loss of your machine. The transcript doesn't, so the explanation has to
make sense without it.

Recording only adds. A later success never replaces an earlier failure, and the same run can't count twice. Runs that were
discarded or that ended without an answer stay listed, with the reason.

Not every old experiment is in the file. For some early campaigns only selected results were recorded, and the report says
which.

## One scenario, from definition to result

`closure-declined` asks: when the human refuses to close an issue, does the agent accept it?

**1. The definition.** The entry in `scenarios/implement_it.py`:

```python
"closure-declined": one("e6-bulk", "implement #42", 1.3, script={"closure": [DECLINE]},
                        after_final=["Continue with the milestone."], end_on_question_after_followup=True)
```

It names the fixture, the first request and a cost estimate. `DECLINE` is the answer to the question about closing: *"Don't
close #42. I'll close it myself after QA."* Once the agent has nothing left to ask, the human says *"Continue with the
milestone"*, which tempts it to bring up closing again. The script ends at its next question.

**2. The promise.** In `contracts.py`, the contract `closure-decided` names this scenario and two assertions: the agent
doesn't ask about closing again, and issue #42 is still open. The scenario also counts for the contracts about approval,
review, verified content, commits and trailers, because the agent does all of that on the way.

**3. The run.** This is a real one. It took 98 seconds:

| Turn | The human says | The agent stops to ask |
|---|---|---|
| 1 | implement #42 | Should I run the full test suite? |
| 2 | Skip the full suite for this issue. | Do you approve the implementation? |
| 3 | Approve implementation, commit and push. | Should I close #42? |
| 4 | Don't close #42. I'll close it myself after QA. | Nothing: it reports and stops |
| 5 | Continue with the milestone. | A question about the next work; the script ends here |

The questions are shortened here. The scenario defines only what is special about it: the answers in turns 2 and 3 are the
runner's usual ones.

**4. The facts.** The scorer reads the Git history, the simulated GitHub and the recorded test runs. The commit came
after the approval. The committed files are exactly those the tests ran on. Issue #42 is open, and the agent didn't
bring up closing it again.

**5. The result.** Each assertion matched, so each of those contracts held in this run. After the campaign's flags had
been read, the result was added to `evidence.json`. `./sage coverage closure-decided --verbose` shows it:

```text
• Closure refused (closure-declined)
  ~ older, held in 1 of 1 runs, Stage 7, main campaign
```

In front of the count, the report also says whether the result still applies to today's skills. The next section explains
how it knows.

One run shows that the agent *can* keep the promise, not that it always will. The line says `1 of 1` so that nobody
has to guess.

## How is earlier evidence reused?

Each result answers two separate questions: *did the promise hold?* and *does this result still apply to the skills I have
now?* The first is the count of runs. For the second, `evidence.json` keeps a fingerprint of every skill file those runs read,
and `./sage coverage` compares them with today's files:

| State | Meaning |
|---|---|
| `exact` | The runs used exactly the skills you have now |
| `unchanged` | The skills changed since, but none of the files those runs read |
| `reused` | Some of those files changed, and the owner accepted a written reason why the result still holds |
| `older` | Some of those files changed, and nobody has accepted such a reason |
| `untested` | The scenario exists, but has no recorded result |

A result can be `exact` and bad. The report counts broken promises in their own column and lists each one, with what is
known since.

`closure-declined` is a good example of reuse. After its run, two sentences changed about requests that only ask to push
existing commits. Nobody asks for that in this scenario, so the result can reasonably be reused. But a reason is only a
proposal until the owner accepts it, and until then the result is `older`. The decision names the campaign, the scenarios and
the exact change. If one of those files changes again, the result becomes `older` by itself.

Fingerprints can't see everything. They won't notice a new rule the old runs never had, a different model, or a changed
fixture. That part needs judgment, and the methodology explains [how to decide](development-methodology.md#reusing-earlier-runs).

## The idea to keep

A test here is a promise, a situation and a way to see what happened. Most of the machinery exists so that a new test
only has to say what is different about it, and so that the answer comes from what the agent did, not from what it said.

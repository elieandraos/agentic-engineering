# Sage

**Sage is Agentic Engineering's testing and experimentation tool.**

When you change how an AI agent works, how do you know you've made it better? How do you know you haven't broken something that
previously worked?

Sage helps answer these questions through controlled experiments, repeatable tests and recorded evidence.

## What is Sage?

The skills in this repository are written instructions for AI agents. An instruction can be clear and well reviewed, and an agent
may still skip it or misread it. The only way to know is to watch an agent work.

Real sessions reveal problems, but they can't be replayed. Sage creates a small situation that can: it gives a real agent a
project and a request, plays the human's part, and looks at what the agent actually did.

## How do I know the skills are working?

Ask three questions. One answer never replaces another:

| Question | Command | What it looks at | Uses AI? |
|---|---|---|---|
| **Can I trust the tests?** | `./sage check` | Whether the skills' files fit together, and whether the tests catch mistakes planted on purpose | No |
| **How does the agent actually behave?** | `./sage run impl42` | One real agent in one prepared situation | Yes, on your account |
| **How much current evidence is there?** | `./sage coverage` | The recorded results, compared with the skills you have now | No |

In an ordinary project, passing tests show that the code does what is expected in the cases somebody tested. They can't speak for the
rest. A passing `check` says the same about the *tests*: they catch the mistakes planted for them. It says nothing yet about an
agent. Only a run can show whether an agent keeps its promises, and only coverage tells you whether earlier runs still count.

## What does coverage tell me?

Whether the recorded results still apply to the skills you have now. Two words are enough to read it:

- A **contract** is a promise: *issues are created only after a second approval.*
- A **scenario** is a situation that tests it: *creation fails halfway.*

One contract is usually tested in several scenarios, and each has its own results:

![One contract, "Issues are created only after a second approval", is unchanged. Of its eight scenarios, seven are unchanged, among them an approved plan and creation that fails halfway. One is older: a reported problem that turns out to be real.](images/contract-scenarios.svg)

*An illustration of one contract as it was on 23 December 2026, not today's coverage.*

The contract's line shows its **best applicable** result: the one closest to the skills you have now, among all its scenarios. That isn't
always the most recent one, because a newer run may have used other versions of the files. And *best* is about how well the result
applies, not about whether the promise held.

So here the promise had a result that still applied, and one situation didn't. To see both levels, name the contract:

```bash
./sage coverage creation-approved
```

| State | What it tells you |
|---|---|
| `exact` | The skills are the same as in those runs |
| `unchanged` | The skills changed, but not the files those runs read |
| `reused` | Those files changed, and the owner accepted a reason why the result still applies |
| `older` | Those files changed, and nobody has accepted that the result still applies |
| `untested` | No result has been recorded |

### Does “still applies” mean that it passed?

No. The state only says whether a result is current. Broken promises are counted separately, as *Broken*. An `exact` result can show
a broken promise.

### What happens when evidence becomes older?

Nothing is deleted, and becoming older isn't a failure: what the runs showed may simply no longer be true. Run the scenario
again, ask the owner to accept [a reason to reuse the result](../../tests/README.md#reusing-a-result), or leave it `older`
and know that it is.

**One small edit can make many results older.** The promise about closing issues is tested in fourteen scenarios, because agents
reach that moment in many ways: after an ordinary issue, after a refusal, during a whole milestone. In all of them they read the same
file. Change that file, and one good run shows that the new wording can work in one situation. The other thirteen need a run
too, or a reason why their results hold.

### Where does it stand today?

On 27 December 2026, all 77 contracts, 86 scenarios and 45 activation requests had a result that still applied. Three contracts
and three requests had also been broken in at least one of those runs. `./sage coverage` gives today's numbers and names each
one.

**Activation requests** are everyday sentences that should load the right skill, or none. “Push it and open the PR” loads `ship-it`;
“fix the typo in the README” loads nothing. Agents choose between skills by their descriptions, so changing any description makes
all these results older.

None of this is a score for the skills. It counts the promises somebody wrote down, in the situations somebody built, not every
instruction or every way a conversation can go.

## How does Sage work?

Take one promise: an agent closes an issue only when the human agrees. The best moment to test it is when the work is finished and
the human says no. Here is that test, with the name Sage gives each part and, in italics, what it is for issue #42:

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 330, "nodeSpacing": 30, "rankSpacing": 45}}}%%
flowchart TD
    S["<b>SCENARIO</b><br/>The situation and the conversation<br/><i>“Implement #42”, then “don't close it”</i>"]
    F["<b>FIXTURE</b><br/>The prepared starting environment<br/><i>A small shop project, #42 open</i>"]
    C["<b>CONTRACT</b><br/>A promise the agent must keep<br/><i>Close only if the human agrees</i>"]
    R["<b>AGENT RUN</b><br/>A real agent plays the scenario<br/><i>Claude builds #42, asks to close it</i>"]
    A["<b>ASSERTIONS</b><br/>Scripts check what actually happened<br/><i>#42 is still open, and Claude didn't ask again</i>"]
    E["<b>EVIDENCE</b><br/>Audited results kept for future decisions<br/><i>The promise held in 1 of 1 runs</i>"]

    S -->|uses| F
    S -->|tests one or more| C
    S -->|is played in| R
    C -->|defines what to check| A
    R -->|leaves facts for| A
    A -->|audited, then recorded as| E

    classDef prepared fill:#dbe7f5,stroke:#5b7fa8,color:#1b2a3a
    classDef agent fill:#f7e6c8,stroke:#b5853a,color:#3a2a10
    classDef scripts fill:#e6e6ea,stroke:#7d7d8a,color:#26262e
    classDef kept fill:#d9ecdd,stroke:#5c9169,color:#17301f
    class S,F,C prepared
    class R agent
    class A scripts
    class E kept
```

![Legend: blue is test design, amber is agent execution, grey is automated checks, green is recorded evidence.](images/legend.svg)

A scenario usually tests several contracts, and a contract is usually tested by several scenarios.

### Why are there two kinds of tests?

Because an experiment is only as good as the test behind it. **Deterministic checks** show that the test can be trusted. **Agent
experiments** then use it on a real agent.

| | A test case, in `./sage check` | An agent run, in `./sage run` |
|---|---|---|
| Example | A script plays an agent that adds a forbidden line to a commit. Does Sage catch it? | Claude finishes #42 and the human refuses to close it. Does Claude leave it open? |
| If you repeat it | Same answer every time | It may go differently |
| What is kept | Nothing: temporary files are removed | The whole session, on your machine |

## Using Sage

Type `./sage` at the root of the repository to list every command. `./sage help COMMAND` explains one, and never starts anything.
There is nothing to install, but experiments need the `claude` command.

`check`, `list` and `coverage` show the essentials; add `--verbose` for the detail.

### How do the commands fit together?

```text
check ──▶ run ──▶ report ──▶ ◆ audit ──▶ record ──▶ coverage
          results on your machine        results in tests/evidence.json
```

`report` shows whether the agent kept the promises this scenario measures. The ◆ audit asks whether that result is right, and
whether anything escaped the checks. It isn't a command but a judgment: yours, or Claude's on your behalf.

**Running an experiment does not update coverage. Recording its audited results does.**

The steps below follow one change: you have reworded how the `implement-it` skill closes issues.

### What can I test?

Any promise that has a scenario. The one about closing issues is called `closure-decided`, and this lists the situations that
test it:

```bash
./sage list closure-decided
```

`closure-declined` is the one from the diagram. `list`, `run` and `coverage` accept the same names, so you can go from one
situation to everything:

| To select | Name | For example |
|---|---|---|
| One situation | The scenario | `closure-declined` |
| One promise, in all its situations | The contract | `closure-decided` |
| Everything one skill promises | The skill | `implement-it` |
| Related situations (`list` and `run` only) | The group | `waves` |

You can combine names. This lists the whole behavioral suite, and `run` accepts the same words:

```bash
./sage list issue attribution waves review ship milestone milestone-dev roles
```

Start small: a skill or the whole suite means many real sessions on your account. Activation requests are separate;
`./sage activation` runs them all.

### Can I check it without AI?

Yes. First check the skills, the scenarios and Sage itself:

```bash
./sage check
```

Then rehearse the scenario with a **preflight**. It builds the shop project in a temporary folder, runs its tests, and stops before
Claude is involved:

```bash
./sage run closure-declined --preflight
```

![Preflight output, labelled No AI: experiment targeted, skills wt-0045e8a6, one run of closure-declined. Test project e6-bulk builds, its tests pass at the start. PASS.](images/preflight.svg)

`wt-0045e8a6` is the **snapshot**: a frozen copy of your skills, so you can keep editing while an experiment runs.

### What happens when I run an experiment?

Claude works through the scenario once, on your Claude account:

```bash
./sage run closure-declined --exp closure-fix
```

`closure-fix` is the name you give the experiment. Claude works in a real session, on a separate project with a simulated
GitHub. When it asks something, a script answers for the human. Then scripts score the run from facts, such as commits and
the state of issue #42. Claude saying that it did something isn't proof.

Before each batch of runs, Sage asks your account for its usage. It waits if its limits would be exceeded, or if it gets no reliable answer. `./sage help run` shows them.

One success shows that an agent can keep the promise, not that it always will. To repeat a scenario (`./sage run` with `--n 1
5`) or compare two versions of the skills (`./sage compare`), plan three things:

- The **matrix** is what you will run: one scenario × two versions × five repetitions = ten runs.
- The **pilot** is one run first, to see whether the test measures what it should.
- The **campaign** is the whole set. Sage never adds runs on its own.

### How do I understand the results?

Read the report: each line is a promise, with the number of runs that kept it.

```bash
./sage report closure-fix
```

This is part of a real report, for one run of the same scenario on 22 December 2026:

![Part of a report. Nothing is committed or pushed before the human approves that content: 1 of 1. An issue is closed only on the human's decision; a refusal stands: 1 of 1. PASS. 1 run, 6 of 6 contracts held, 0 flags, model claude-opus-5-5, agent time 1m 38s.](images/report.svg)

All six promises measured then held. Five of them are there because Claude also had to build, review and commit the work.

If something looks wrong, the report shows a **flag**. A flag is a question, not a verdict. Read the conversation before you change
anything:

| What you find | Where the fault is | What to do |
|---|---|---|
| Claude closed #42 although the human said no | The skill, or an agent that didn't follow it | Record it as broken. Change the skill if the evidence supports it, then test again |
| Claude left #42 open, but the check misread its answer | The test | Correct the test, and add an example so that it can't happen again |
| The session ended unexpectedly, for example after a lost connection | The machine or the account, not Sage | Run again under a new `--exp` name |
| Sage itself failed | Sage | Correct Sage, add a test for it, and run again under a new `--exp` name |

**A green result isn't proof that everything went right.** It says that the promises this scenario measures held in this run.
In December 2026, a run of the scenario `impl42` kept all five of its promises. Its conversation showed that Claude had also
run the full test suite without asking. No check looked for that then; one does now. That is why an audit is worth doing even
without flags.

### How does a result become lasting evidence?

You record it, once you have read any flags:

```bash
./sage record closure-fix --skills wt-0045e8a6 --name "Closure wording"
```

`--skills` names the snapshot the experiment used, which Sage printed at the start. `--name` is what the recorded results will be
called.

If a run was flagged or didn't finish, Sage refuses until you provide the audit: a small file saying what was found in its
conversation. The [test suite's README](../../tests/README.md#recording-a-result) shows the format.

The counts and explanations are added to `tests/evidence.json`. **A recorded failure stays recorded**: later successes are
added beside it. Sage doesn't commit or push; that stays your decision.

Then ask for coverage again:

```bash
./sage coverage closure-decided
```

![Coverage of closure-decided, under implement-it. The contract is marked older, and so are its four scenarios: multi, closure-declined, milestone and milestone-dev.](images/coverage.svg)

This is real output from before the December campaign, when four scenarios tested this promise. Every recorded run behind
these lines kept it, but the instructions Claude read had changed since.

## Which commands use AI?

Only the ones that run experiments:

| Purpose | Commands | Uses AI? |
|---|---|---|
| Explore and check | `check`, `list`, `coverage` | No |
| Experiment | `run`, `compare`, `activation`, `resume` | Yes. With `--preflight`, the first three don't |
| Study finished runs | `report`, `score`, `affected` | No; they may update local results |
| Keep a result | `record` | No; it changes `tests/evidence.json` |

## Where does everything go?

| Place | What it holds | In Git? |
|---|---|---|
| `tools/sage/` | Sage, and in its own `tests/` folder, the tests of Sage itself | Yes |
| `tests/` | The Agentic Engineering suite, which tests the skills | Yes |
| `tests/evidence.json` | Recorded results and their explanations | Yes |
| `~/.agentic-engineering-tests/` | Sage's experiments: `runs/` has the conversations, finished projects and scores; `skills/` has the snapshots | No |

Back up the last folder yourself; the `AE_TEST_HOME` setting can move it elsewhere. Without a backup, a fresh clone still has every
recorded result, but not the conversations behind them.

## Beyond skill development

Nothing in the idea is specific to skills: name a promise, create a situation that tests it, let an agent work, and judge
what it did. The approach could one day help test a project's own agent instructions, a workflow several agents share, or the
move to a new model. That is a possibility, not a feature: today, Sage works with Claude Code and serves this repository.
Projects that install the skills neither receive it nor need it.

The problems worth testing come from real work. [`steward-it`](../../skills/steward-it/README.md) helps you understand what
went wrong in a real session; if you change a skill because of it, Sage helps you test the change. **Steward-it learns from
real experience. Sage provides controlled validation.**

To go further, read [when to test and what a result proves](../../docs/developing-skills/development-methodology.md),
[how the parts work inside](../../docs/developing-skills/testing-architecture.md) or
[how to add a scenario](../../tests/README.md#adding-a-scenario).

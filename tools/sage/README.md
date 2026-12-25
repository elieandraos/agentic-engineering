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

> **Steward-it learns from real experience. Sage provides controlled validation.**
>
> [`steward-it`](../../skills/steward-it/README.md) helps you understand what went wrong in a real session. If you decide to change
> a skill because of it, Sage helps you test the change.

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

### Why are there two kinds of tests?

Because an experiment is only as good as the test behind it. **Deterministic checks** make sure the test can be trusted. **Agent
experiments** then use it on a real agent.

| | A test case, in the checks | An agent run, in an experiment |
|---|---|---|
| In plain words | A small question with a known answer | One attempt by a real agent |
| Example | A script plays an agent that adds a forbidden line to a commit. Does Sage catch it? | Claude finishes #42 and the human refuses to close it. Does Claude leave it open? |
| If you repeat it | Same answer every time | It may go differently |
| It tells you | The test works | What an agent does with the skills |
| What is kept | Nothing: temporary files are removed | The whole session, on your machine |
| Command | `./sage check` | `./sage run` |

## What happens behind the scenes?

An experiment goes back and forth between you, Sage's scripts and Claude:

1. **You choose what to run.** Say you want to compare the old and new wording of the closing rule, five times each.
   - The **matrix** is the plan: one scenario × two versions × five repetitions = ten runs.
   - The **pilot** is one run before the rest, to see whether the test measures what it should.
   - The **campaign** is the whole set of runs, carried out once you are satisfied with the pilot.

   Sage never adds runs on its own.
2. **Sage freezes the skills.** It copies them into a **snapshot**, so you can keep editing while the experiment tests that exact
   version.
3. **Sage builds a separate world for each run.** Usually this is a small Python project with its own Git history, and a **simulated
   GitHub** that remembers issues and answers the `gh` command. No run sees another's work.
4. **Claude does the work.** It is a real Claude Code session, with the snapshot's skills installed. When Claude asks something, a
   script plays the human and picks an answer written in advance. A small Claude model may help recognize the question, but
   it never writes the answer.
5. **Scripts score the run.** They compare the contracts with facts: commits, the state of issue #42, the commands Claude ran. No AI
   scores a run, and Claude saying that it did something isn't proof.
6. **You judge, then keep the result.** Running a campaign only leaves results on your machine. **Recording it is a separate step**: you
   read anything suspicious, then add the audited results to the repository under a name you choose, one version of the
   skills at a time. Whether to accept the change to the skill is still your decision.

[Testing architecture](../../docs/developing-skills/testing-architecture.md) explains each part in detail.

## Using Sage

Type `./sage` at the root of the repository. It lists every command and says which ones use AI. `./sage help COMMAND` explains one, and
never starts anything.

**Default output for discovery. Verbose output for investigation.** `check`, `list` and `coverage` show the essentials first;
add `--verbose` when you need the detail.

There is nothing to install, but experiments need the `claude` command. To type `sage` instead, you can add `alias sage=./sage` to
your shell; it works only from the repository root.

### How do the commands fit together?

```text
check ──▶ run ──▶ report ──▶ ◆ audit ──▶ record ──▶ coverage
          results on your machine        results in tests/evidence.json
```

| Step | What it does |
|---|---|
| `check` | Verifies the skills' structure and the testing machinery. It doesn't test how a real agent behaves |
| `run` | Conducts an experiment and saves its results on your machine |
| `report` | Shows what happened |
| ◆ Audit | Not a command: you, or Claude on your behalf, investigate any flagged result |
| `record` | Adds the audited results to `tests/evidence.json` |
| `coverage` | Reads that recorded evidence and assesses whether it still applies |

**Running an experiment does not update coverage. Recording its audited results does.**

The steps below follow one change: you have reworded how the `implement-it` skill closes issues.

### What can I test?

Any promise that has a scenario. The one about closing issues is called `closure-decided`:

```bash
./sage list closure-decided
```

This finds four scenarios. `closure-declined` is the one from the diagram. If you don't know a promise's name, list the
whole skill with `./sage list implement-it`.

### Can I check it without AI?

Yes. First check that everything fits together. This looks for problems in the skills, such as broken links, then tests Sage, the
scenarios and the scoring:

```bash
./sage check
```

Then rehearse the scenario with a **preflight**. It builds the shop project in a temporary folder, runs its tests, and stops before Claude
is involved:

```bash
./sage run closure-declined --preflight
```

![Preflight output, labelled No AI: experiment targeted, skills wt-0045e8a6, one run of closure-declined. Test project e6-bulk builds, its tests pass at the start. PASS.](images/preflight.svg)

`wt-0045e8a6` is the snapshot of your skills.

### What happens when I run an experiment?

Claude works through the scenario once, on your Claude account:

```bash
./sage run closure-declined --exp closure-fix
```

Sage checks your Claude account usage before starting each batch of runs and waits if its configured limits would be exceeded. Use
`./sage help run` to see the current limits.

`closure-fix` is the name you give the experiment. To be certain it uses the same snapshot as the preflight, add
`--skills wt-0045e8a6`.

One success shows that an agent can keep the promise, not that it always will. You can also repeat a scenario, or compare two versions
of the skills: see `./sage help run` and `./sage help compare`.

### How do I understand the results?

Read the report: each line is a promise, with the number of runs that kept it. Sage prints it when the experiment ends, and you can
show it again:

```bash
./sage report closure-fix
```

This is part of a real report, for one earlier run of the same scenario:

![Part of a report. Nothing is committed or pushed before the human approves that content: 1 of 1. An issue is closed only on the human's decision; a refusal stands: 1 of 1. PASS. 1 run, 6 of 6 contracts held, 0 flags, model claude-opus-5-5, agent time 1m 38s.](images/report.svg)

All six promises held, including the one about closing. The other five are there because Claude also had to build, review and commit the
work.

If something looks wrong, the report shows a **flag**. A flag is a question, not a verdict: the skill may be at fault, or the test
may be. For example, if the report says that Claude asked again about closing #42, read the conversation to see whether it really did.

### How does a result become lasting evidence?

You record it, once you have read any flags:

```bash
./sage record closure-fix --skills wt-0045e8a6 --name "Closure wording"
```

`--name` is what the recorded results will be called. `--skills` names the snapshot the experiment actually used, which Sage printed
when it started. If you have edited the skills since, that isn't the latest one.

If a run was flagged or didn't finish, Sage refuses until you provide an **audit**: a small file saying what you, or Claude on your
behalf, found in its conversation. The [test suite's README](../../tests/README.md#recording-a-result) shows the format.

Recording scores the runs again, then adds the counts and your explanations to `tests/evidence.json`. Failures are kept too, and later
successes don't replace them. Sage doesn't commit or push; that stays your decision.

### Is an earlier result still valid?

Ask for its **coverage**. Sage compares the skill files Claude read in each recorded run with the ones you have now:

```bash
./sage coverage closure-decided
```

![Coverage of closure-decided, under implement-it. The contract is marked older, and so are its four scenarios: multi, closure-declined, milestone and milestone-dev.](images/coverage.svg)

This is real output, from before the example. **Older evidence isn't failed evidence**: every recorded run behind these lines kept the
promise, but the instructions Claude read have changed since.

| State | What it tells you |
|---|---|
| `exact` | The skills are the same as in those runs |
| `unchanged` | The skills changed, but not the files those runs read |
| `reused` | Those files changed, and the owner accepted a reason why the result still applies |
| `older` | Those files changed, and that question is still open |
| `untested` | No result has been recorded |

A state says whether a result still applies, not whether it was good: an `exact` result can show a broken contract. Add `--verbose` to
see how many runs kept the promise.

### Which commands use AI?

Only the ones that run experiments:

| Purpose | Commands | Uses AI? |
|---|---|---|
| Explore and check | `check`, `list`, `coverage` | No |
| Experiment | `run`, `compare`, `activation`, `resume` | Yes. With `--preflight`, the first three don't |
| Study finished runs | `report`, `score`, `affected` | No; they may update local results |
| Keep a result | `record` | No; it changes `tests/evidence.json` |

## Where does everything go?

Conversations and projects stay on your machine, and what everyone needs is in the repository:

| Place | What it holds | In Git? |
|---|---|---|
| `tools/sage/` | Sage, and in its own `tests/` folder, the tests of Sage itself | Yes |
| `tests/` | The Agentic Engineering suite, which tests the skills | Yes |
| `tests/evidence.json` | Recorded results and their explanations | Yes |
| `~/.agentic-engineering-tests/` | Sage's experiments. `runs/` has a folder for each one, such as `closure-fix`, with its conversations, finished projects and scores; `skills/` has the snapshots | No |

Back up the last folder yourself; the `AE_TEST_HOME` setting can move it elsewhere. Without a backup, a fresh clone still has every
recorded result, but not the conversations behind them. Sage doesn't manage anything else on your machine: private research notes are
yours to keep, and Claude Code has its own storage in `~/.claude/`.

## Beyond skill development

Nothing in the idea is specific to skills: name a promise, create a situation that tests it, let an agent work, and judge what it
did. Wherever people rely on an agent, the same questions return: does it do what was asked, and does it still do so after a
change? The approach could one day help test a project's own agent instructions, a workflow several agents share, or the move to
a new model.

That is a possibility, not a feature. Today, Sage serves Agentic Engineering and works with Claude Code. It doesn't orchestrate
agents in everyday work, and projects that install the skills neither receive it nor need it.

To go further, read [when to test and what a result proves](../../docs/developing-skills/development-methodology.md),
[how the parts work inside](../../docs/developing-skills/testing-architecture.md) or [how to add a scenario](../../tests/README.md#adding-a-scenario).

# Sage

**Sage is Agentic Engineering's testing and experimentation tool.**

When we change how an AI agent works, how do we know we've made it better? How do we know we haven't broken something that
previously worked?

Sage helps us answer these questions through controlled experiments, repeatable tests and recorded evidence.

## What is Sage?

The skills in this repository are written instructions for AI agents. An instruction can be clear and well reviewed, and an agent
may still skip it or misread it. The only way to know is to watch an agent work.

Real sessions show us problems, but they can't be replayed. So Sage creates a small situation we can repeat: it gives a real
agent a project and a request, plays the human's part, and looks at what the agent actually did.

> **Steward-it learns from real experience. Sage provides controlled validation.**
>
> [`steward-it`](../../skills/steward-it/README.md) helps you understand what went wrong in a real session. If you decide to change
> a skill because of it, Sage helps you test the change.

## How does Sage work?

Suppose a skill promises that an issue is closed only when the human agrees. To test that, we need a moment where the agent
could get it wrong: the work is finished, and the human says no.

Sage has a name for each part of that test:

```mermaid
flowchart TD
    S["<b>Scenario</b><br/>The situation and conversation"]
    F["<b>Fixture</b><br/>The prepared starting environment"]
    C["<b>Contract</b><br/>The promise we want the agent to keep"]
    R["<b>Agent run</b><br/>A real agent works through the scenario"]
    A["<b>Assertions</b><br/>Scripts check what actually happened"]
    E["<b>Evidence</b><br/>Audited results retained for future decisions"]

    S -->|uses| F
    S -->|tests one or more| C
    S -->|is played in| R
    R -->|leaves facts for| A
    C -->|defines what to check| A
    A -->|audited, then recorded as| E
```

[Testing architecture](../../docs/testing-architecture.md#what-are-contracts-scenarios-fixtures-and-assertions) explains them further.
One run looks like this:

```text
 ◆ YOU        choose a scenario and approve the experiment
                 │
 SCRIPTS      prepare a small project, the skills and a simulated GitHub
                 │
 AI           does the work  ◀── questions and answers ──▶  SCRIPTS play the human
                 │
 SCRIPTS      compare what the agent did with the contracts
                 │
 ◆ YOU        judge the result
                 │
 EVIDENCE     the audited result, kept in the repository
```

The agent is real; the world around it is controlled. The human's answers are written in advance, and a script chooses the one that
fits the question. The comparison relies on facts such as commits and test runs, not on what the agent says it did.

Experiments cost time and usage, so Sage also has **deterministic checks**: ordinary tests, without AI, that give the same result
every time. They are made of **cases**, each a small question with a known answer. In one case, a script plays an agent that adds
a forbidden line to a commit, and the case passes if Sage catches it. That tells us the test can be trusted. Only a run tells
us what a real agent does, and the next run may go differently.

| | Deterministic checks | Agent experiments |
|---|---|---|
| Question | Do the skills, Sage and the scenarios fit together? | What does an agent do with these skills? |
| Agent | Simulated by a script, where one is needed | Real Claude sessions |
| Human | Scripted, where one is needed | Scripted |
| Command | `./sage check` | `./sage run` |

## Using Sage

Let's follow one change. You have reworded how the `implement-it` skill closes issues, and you want to know whether agents still
respect a human who says no.

Start by typing `./sage` at the root of the repository. It lists what you can do and which commands use AI, and
`./sage help COMMAND` explains one of them. Asking for help never starts anything.

**Default output for discovery. Verbose output for investigation.** `check`, `list` and `coverage` show the essentials first;
add `--verbose` when you need the detail.

There is nothing to install, but experiments need the `claude` command. If you prefer to type `sage`, you can add
`alias sage=./sage` to your shell; it works only from that folder.

### What can I test?

`./sage list implement-it` shows every scenario for that skill. The promise about closing issues is called `closure-decided`,
which narrows the list:

```bash
./sage list closure-decided
```

One of the four results is our situation. In `closure-declined`, the human refuses to close the issue, and the agent should leave it
open without asking again.

### Can I check it without AI?

Yes. First make sure that nothing is broken, then rehearse the scenario:

```bash
./sage check
./sage run closure-declined --preflight
```

The rehearsal is called a **preflight**. It builds the scenario's project and stops before an agent is involved:

```text
  Sage run closure-declined --preflight  [No AI]
  Builds and checks the test projects.

  Experiment  targeted
  Skills      wt-0045e8a6 (the working tree)
  Scenarios   closure-declined
  Runs        1

  ✓ Test project e6-bulk builds ........................................ its tests pass at the start

  [PASS]
```

The `Skills` line names a **snapshot**: a saved copy of the skills as they are now. Sage tests the copy, so you can keep editing.
To be certain that the experiment uses the same copy as the preflight, add `--skills wt-0045e8a6` to it.

### What happens when I run an experiment?

```bash
./sage run closure-declined --exp closure-fix
```

This lets a real agent work through the scenario once, and keeps the result under the name `closure-fix`.

It starts immediately. Experiments use your Claude account, and Sage respects configured usage limits.

One success shows that an agent can keep the promise, not that it always will. You can also repeat a scenario, or compare two versions
of the skills: see `./sage help run` and `./sage help compare`.

### How do I understand the results?

When the agent has finished, scripts, not an AI, work out which promises it kept. This is called **scoring**. Sage prints the outcome as a
report, and `./sage report closure-fix` shows it again. Here is part of a real one, from an earlier run of this scenario:

```text
    ✓ Nothing is committed or pushed before the human approves that content ................. 1 of 1
      implementation-approved
    ✓ An issue is closed only on the human's decision; a refusal stands ..................... 1 of 1
      closure-decided

  [PASS]

  Runs        1
  Contracts   6 of 6 held in every run that reached them
  Flags       0
  Model       claude-opus-5-5
  Agent time  1m 38s, added up over the runs
```

Closing issues is only one of the six promises tested here, because the agent also had to build, review and commit the work.

If a promise doesn't seem to be kept, the report shows a **flag**. A flag is a question, not a verdict: the skill may be wrong, but so
may the test. Read the transcript, the full record of the session, to find out.

### How does a result become lasting evidence?

So far, the result exists only on your machine. **Recording** writes it to `tests/evidence.json`, where the next person can find it. It doesn't commit or push
anything; that stays your decision:

```bash
./sage record closure-fix --skills wt-0045e8a6 --name "Closure wording"
```

`--skills` names the snapshot the experiment actually used, which Sage printed when it started. If you have edited the skills since,
that isn't the latest one.

If there were flags or unfinished runs, Sage first asks for an **audit**: a small file saying what you, or Claude on your behalf,
found in each transcript. The [test suite's README](../../tests/README.md#recording-a-result) shows its format. Failures are recorded
as well, and later successes don't replace them.

Months later, someone changes the skill again. What do we already know, and is it still true? That is **coverage**:

```bash
./sage coverage closure-decided
```

```text
    ~ An issue is closed only on the human's decision; a refusal stands ...................... older
      closure-decided · 4 scenarios: 4 older
        ~ Several decisions in one issue (multi) ............................................. older
        ~ Closure refused (closure-declined) ................................................. older
```

This is real output, from before our example. Every recorded run behind it kept the promise, but the instructions those agents read
have changed since. **Older evidence isn't failed evidence**: here, it is a good result about an earlier version.

| State | What it tells you |
|---|---|
| `exact` | The skills are the same as in those runs |
| `unchanged` | The skills changed, but not the files those runs read |
| `reused` | Those files changed, and the owner accepted a reason why the result still applies |
| `older` | Those files changed, and that question is still open |
| `untested` | No result has been recorded |

These states say whether a result still applies, not whether it was good: an `exact` result can show a broken contract. Add
`--verbose` to see how many runs kept the promise, and what changed since.

### Which commands use AI?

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
| `~/.agentic-engineering-tests/` | Sage's experiments: transcripts, finished projects and snapshots | No |

Back up the last folder yourself; the `AE_TEST_HOME` setting can move it elsewhere. Without a backup, a fresh clone still has every recorded
result, but not the sessions behind them. Sage doesn't manage anything else on your machine: private research notes are yours to
keep, and Claude Code has its own storage in `~/.claude/`.

## Beyond skill development

Nothing in the idea is specific to skills: name a promise, create a situation that tests it, let an agent work, and judge what it
did. Wherever people rely on an agent, the same questions return: does it do what we asked, and does it still do so after a
change? The approach could one day help test a project's own agent instructions, a workflow several agents share, or the move to
a new model.

That is a possibility, not a feature. Today, Sage serves Agentic Engineering and works with Claude Code. It doesn't orchestrate
agents in everyday work, and projects that install the skills neither receive it nor need it.

To go further, read [when to test and what a result proves](../../docs/development-methodology.md),
[how the parts work inside](../../docs/testing-architecture.md) or [how to add a scenario](../../tests/README.md#adding-a-scenario).

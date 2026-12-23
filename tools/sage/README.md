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
the human says no. Here is that test, with the name Sage gives each part:

```mermaid
flowchart TD
    S["<b>Scenario</b><br/>The situation and conversation<br/><i>The human asks for #42, then refuses to close it</i>"]
    F["<b>Fixture</b><br/>The prepared starting environment<br/><i>A small shop project with issue #42 open</i>"]
    C["<b>Contract</b><br/>A promise the agent must keep<br/><i>Close an issue only if the human agrees</i>"]
    R["<b>Agent run</b><br/>A real agent works through the scenario<br/><i>Claude builds #42 and asks about closing it</i>"]
    A["<b>Assertions</b><br/>Scripts check what actually happened<br/><i>#42 is still open, and Claude didn't ask again</i>"]
    E["<b>Evidence</b><br/>Audited results kept for future decisions<br/><i>The promise held in 1 of 1 runs</i>"]

    S -->|uses| F
    S -->|tests one or more| C
    S -->|is played in| R
    R -->|leaves facts for| A
    C -->|defines what to check| A
    A -->|audited, then recorded as| E
```

And here is the same test as it happens. **Claude does the engineering work. Scripts do the rest**, including the human's part, with
answers written in advance. The conversation is shortened here.

```mermaid
sequenceDiagram
    actor M as You, the maintainer
    participant S as Sage's scripts
    participant C as Claude
    participant H as Scripted human

    M->>S: run closure-declined
    Note over S: Prepare the shop project,<br/>a simulated GitHub<br/>and the skills
    S->>C: Implement #35;42
    C->>H: Do you approve the implementation?
    H->>C: Approve, commit and push
    C->>H: Should I close #35;42?
    H->>C: No, I'll do it after QA
    H->>C: Continue with the milestone
    C->>S: Finishes, with #35;42 still open
    Note over S: Save the session,<br/>check the facts
    S->>M: Report
    M->>S: Audit, then record
```

**Behind the scenes:** a small Claude model may help recognize which question was asked, but a script picks the answer. The checks rely
on facts, such as commits and the state of the issue, not on what Claude says it did.
[Testing architecture](../../docs/testing-architecture.md) explains every part.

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

## Using Sage

Type `./sage` at the root of the repository. It lists every command and says which ones use AI. `./sage help COMMAND` explains one, and
never starts anything.

**Default output for discovery. Verbose output for investigation.** `check`, `list` and `coverage` show the essentials first;
add `--verbose` when you need the detail.

There is nothing to install, but experiments need the `claude` command. To type `sage` instead, you can add `alias sage=./sage` to
your shell; it works only from the repository root.

The steps below follow one change: you have reworded how the `implement-it` skill closes issues.

### What can I test?

Any promise that has a scenario. The one about closing issues is called `closure-decided`:

```bash
./sage list closure-decided
```

This finds four scenarios. `closure-declined` is the one from the diagrams above. If you don't know a promise's name, list the
whole skill with `./sage list implement-it`.

**Behind the scenes:** Sage reads the contracts and scenarios in `tests/`. Nothing runs and nothing is stored.

### Can I check it without AI?

Yes. Check that everything fits together, then rehearse the scenario:

```bash
./sage check
./sage run closure-declined --preflight
```

The rehearsal is called a **preflight**. It stops before Claude is involved:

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

**Behind the scenes:** `check` looks for problems in the skills, such as broken links, then tests Sage, the scenarios and the scoring.
The preflight builds the shop project in a temporary folder, runs its tests and removes it. It also saves a **snapshot**, a copy of the skills as they are now, named `wt-0045e8a6` here. Experiments use such a copy, so you can keep
editing the originals.

### What happens when I run an experiment?

Claude works through the scenario once, on your Claude account:

```bash
./sage run closure-declined --exp closure-fix
```

It starts immediately, and Sage respects configured usage limits. `closure-fix` is the name you give the experiment. To be certain it
uses the same snapshot as the preflight, add `--skills wt-0045e8a6`.

**Behind the scenes:** Sage builds a new project, installs the snapshot's skills in it and starts Claude there. Each time Claude stops
to ask something, a script answers. The conversation, the finished project and the simulated GitHub are saved in
`~/.agentic-engineering-tests/runs/closure-fix/`.

One success shows that an agent can keep the promise, not that it always will. You can also repeat a scenario, or compare two versions
of the skills: see `./sage help run` and `./sage help compare`.

### How do I understand the results?

Read the report: each line is a promise, with the number of runs that kept it. It appears when the experiment ends, and you can show
it again:

```bash
./sage report closure-fix
```

This is part of a real report, from an earlier run of the same scenario:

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

All six promises held, including the one about closing. The other five are there because Claude also had to build, review and commit the
work.

If something looks wrong, the report shows a **flag**. A flag is a question, not a verdict: the skill may be at fault, or the test
may be. For example, if the report says that Claude asked again about closing #42, read the conversation to see whether it really did.

**Behind the scenes:** working out what held is called **scoring**. Scripts do it, not an AI: they read the Git history, the simulated
GitHub and the commands Claude ran. The score is saved next to the run.

### How does a result become lasting evidence?

You record it, once you have read any flags:

```bash
./sage record closure-fix --skills wt-0045e8a6 --name "Closure wording"
```

`--skills` names the snapshot the experiment actually used, which Sage printed when it started. If you have edited the skills since,
that isn't the latest one.

If a run was flagged or didn't finish, Sage refuses until you provide an **audit**: a small file saying what you, or Claude on your
behalf, found in its conversation. The [test suite's README](../../tests/README.md#recording-a-result) shows the format.

**Behind the scenes:** scripts score the runs again, then add the counts, your explanations and a fingerprint of each skill file Claude
read to `tests/evidence.json`. The conversations stay on your machine. Failures are kept too, and later successes don't replace them.
Sage doesn't commit or push; that stays your decision.

### Is an earlier result still valid?

Ask for its **coverage**, which shows what has been recorded and whether it still applies:

```bash
./sage coverage closure-decided
```

```text
    ~ An issue is closed only on the human's decision; a refusal stands ...................... older
      closure-decided · 4 scenarios: 4 older
        ~ Several decisions in one issue (multi) ............................................. older
        ~ Closure refused (closure-declined) ................................................. older
```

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

**Behind the scenes:** a script compares the recorded fingerprints with today's skill files. No AI is used, and nothing is stored.

### Which commands use AI?

Only the ones that run experiments:

| Purpose | Commands | Uses AI? |
|---|---|---|
| Explore and check | `check`, `list`, `coverage` | No |
| Experiment | `run`, `compare`, `activation`, `resume` | Yes. With `--preflight`, the first three don't |
| Study finished runs | `report`, `score`, `affected` | No; they may update local results |
| Keep a result | `record` | No; it changes `tests/evidence.json` |

## Where does everything go?

Conversations and projects stay on your machine. What everyone needs is in the repository:

| Place | What it holds | In Git? |
|---|---|---|
| `tools/sage/` | Sage, and in its own `tests/` folder, the tests of Sage itself | Yes |
| `tests/` | The Agentic Engineering suite, which tests the skills | Yes |
| `tests/evidence.json` | Recorded results and their explanations | Yes |
| `~/.agentic-engineering-tests/` | Sage's experiments: conversations, finished projects, scores and snapshots | No |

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

To go further, read [when to test and what a result proves](../../docs/development-methodology.md),
[how the parts work inside](../../docs/testing-architecture.md) or [how to add a scenario](../../tests/README.md#adding-a-scenario).

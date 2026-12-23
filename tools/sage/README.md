# Sage

The command that tests the Agentic Engineering skills.

**What this document owns.** It introduces Sage and walks through one experiment. To go deeper:
[how it works inside](../../docs/testing-architecture.md), [when to test and what a result proves](../../docs/development-methodology.md),
[adding a scenario](../../tests/README.md#adding-a-scenario).

## What is Sage?

A skill is text, and good text can still be ignored. Sage puts a real agent in a small project with the skills installed, then
checks what it did. It answers two different questions:

| | Deterministic checks | Agent experiments |
|---|---|---|
| Question | Do the skills, Sage and the scenarios fit together? | What does an agent do with these skills? |
| The agent | Simulated: a script plays it where one is needed | Real Claude sessions, on your account |
| The human | Scripted, where one is needed | Scripted: answers written in the scenario |
| Command | `./sage check` | `./sage run` |

A passing check says nothing about how agents behave. Only an experiment does.

A note on [`steward-it`](../../skills/steward-it/README.md), which looks back at real sessions:
**Steward-it learns from real experience. Sage provides controlled validation.**
Neither starts the other. You decide which lessons to act on.

## How Sage works

A **contract** is a promise a skill makes. A **scenario** is a situation that tests it: a project, a request and the human's answers.

```text
 ◆ YOU      choose a scenario and approve the experiment
    │
 SCRIPTS    copy the skills, build the project and a simulated GitHub
    │
 AI         does the work  ◀──▶  SCRIPTS answer as the human
    │
 SCRIPTS    compare what happened with the contracts
    │
 ◆ YOU      read the flags and judge the result
```

A small Claude model may help recognize the agent's question. The answers are always scripted, and no AI scores the run.

## Using Sage

Run `./sage`, the Python script at the repository root. There is nothing to install, but experiments need the `claude` command.
If you prefer typing `sage`, add `alias sage=./sage` to your shell. It is optional, and works only from the repository root.

Suppose you changed how `implement-it` closes issues. The contract is `closure-decided`: *an issue is closed only on the human's
decision; a refusal stands.*

### 1. Find the scenario

```bash
./sage list closure-decided
```

Four scenarios test it. In `closure-declined`, the human refuses to close the issue, and the agent must not ask again.
`./sage list closure-declined --verbose` shows its request, its project and the six contracts it tests.

### 2. Check before you pay

```bash
./sage check
./sage run closure-declined --preflight
```

`check` takes a few minutes. `--preflight` builds the scenario's project without calling an AI model:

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

`wt-0045e8a6` is the snapshot: a copy of the skills as they are now, so you can keep editing during an experiment.

### 3. Run the approved experiment

This step uses your Claude account. Agree on the scenarios and the number of runs first, because Sage doesn't ask: the command
starts the experiment.

```bash
./sage run closure-declined --exp closure-fix --n 1 3
```

That is three runs, because agents don't act the same way each time. Sage waits when your usage nears its limits, and prints the
report at the end.

### 4. Read the report

```bash
./sage report closure-fix
```

This is part of a real report, for one earlier run of the same scenario:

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

A **flag** is a question, not a verdict: the test can be wrong too. Read the run's transcript before you blame the skill.

### 5. See what is still proven

```bash
./sage coverage closure-decided
```

```text
    ~ An issue is closed only on the human's decision; a refusal stands ...................... older
      closure-decided · 4 scenarios: 4 older
        ~ Several decisions in one issue (multi) ............................................. older
        ~ Closure refused (closure-declined) ................................................. older
```

This is recorded evidence: your new runs appear only after step 6. It keeps two answers apart:

- **Does the result still apply?** `older` means that skill files those runs read have changed since. It doesn't mean failure.
- **Did the promise hold?** That is the count of runs. `--verbose` shows it for every result: here, *held in 1 of 1 runs*.

So a green mark in coverage means "still applies"; in a report it means "held". The default output shows where to look.
`--verbose`, on `check`, `list` and `coverage`, shows the detail behind it.

### 6. Record audited results

Once every flag has been read, `./sage record` adds the results to the repository. It refuses while a flag or an unfinished run
has no verdict. The verdicts are yours, or Claude's working for you, in an
[audit file](../../tests/README.md#recording-a-result).

### Which commands use AI?

| Commands | AI | What they change |
|---|---|---|
| `run`, `compare`, `activation`, `resume` | **Yes**, on your account | Add local runs |
| The first three with `--preflight` | No | Save a local snapshot and list of runs |
| `check`, `list`, `coverage` | No | Nothing |
| `report`, `score`, `affected` | No | Read local runs; may save scores or a snapshot beside them |
| `record` | No | **`tests/evidence.json`**, in the repository |

`./sage help COMMAND` explains each one, and never starts anything.

## Where work is preserved

| Place | What it holds | Committed? |
|---|---|---|
| `tools/sage/` | The tool, with its own self-tests in `tests/` | Yes |
| `tests/`, at the root | The Agentic Engineering suite: contracts, scenarios, projects, scorers and their checks | Yes |
| `tests/evidence.json` | Audited results: counts, reasons, versions | Yes |
| `AE_TEST_HOME` | Transcripts, finished projects, scores and skill snapshots | No, only on your machine |

Sage's self-tests ask whether the tool works. The suite holds what we expect from the skills. `./sage check` covers both.

`AE_TEST_HOME` is `~/.agentic-engineering-tests` unless you set it. Back it up: a fresh clone has the evidence, but not the
transcripts behind it. More in [where everything is stored](../../docs/testing-architecture.md#where-is-everything-stored).

## Beyond skill development

The idea is wider than skills: name a promise, create a situation, let an agent work, and judge what it did. The same method could
test a project's agent instructions, or a workflow that several agents share.

That is a possibility, not a feature. Today Sage serves this repository and runs Claude Code only.

- **It isn't an orchestrator.** It tests agents; it doesn't manage their everyday work.
- **It isn't a consumer dependency.** Projects that install the skills neither receive Sage nor need it.

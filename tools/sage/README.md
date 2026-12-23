# Sage

**Sage is Agentic Engineering's testing and experimentation tool.**

When we change how an AI agent works, how do we know we've made it better? How do we know we haven't broken something that
previously worked?

Sage helps us answer these questions through controlled experiments, repeatable tests and recorded evidence.

## What is Sage?

The skills in this repository are written instructions. They can be clear, sensible and well reviewed, and an agent may still
skip a rule, misread it or meet it too late. Reading a skill tells you what it asks for. **Only watching an agent work tells you what
it gets.**

One good session isn't enough, though. Real work can't be replayed: the project has moved on, and the conversation would go
differently. So Sage creates a small situation we can repeat. It gives a real agent a project, a request and the skills, plays the
human's part, and looks at what the agent actually did.

You use it from this repository when you change a skill: to try the change, to check what else it affected, and to keep what you
learned for the next person.

> **Steward-it learns from real experience. Sage provides controlled validation.**
>
> [`steward-it`](../../skills/steward-it/README.md) helps you understand what happened in a real session. If the lesson leads to a
> change, Sage helps you test it. Neither starts the other; you make that connection.

## How does Sage work?

Suppose a skill promises that *an issue is closed only on the human's decision*. To test that, we need a moment where the agent
could get it wrong: the work is finished, and the human says no.

That gives us the two words Sage uses everywhere. The promise is a **contract**. The situation that puts it to the test is a
**scenario**: a small project, a first request, and the answers the human will give.

```text
 ◆ YOU        choose a scenario and approve the experiment
                 │
 SCRIPTS      prepare a fresh project, the skills and a simulated GitHub
                 │
                 ▼
 AI           works on the request  ◀── questions and answers ──▶  SCRIPTS play the human
                 │
                 ▼
 SCRIPTS      compare what happened with the contracts
                 │
 ◆ YOU        read anything suspicious, and judge the result
                 │
                 ▼
 EVIDENCE     the audited result, kept in the repository
```

**The agent is real; the world around it is controlled.** The human's answers are written in advance, so every run faces the same
decisions. A small Claude model may help recognize which question the agent asked, but it doesn't write the answer. And no AI
scores the run: scripts look at commits, commands and test runs, rather than trusting the agent's account of its own work.

Experiments take time and use your account, so Sage also has checks that need no AI at all. The two answer different questions:

| | Deterministic checks | Agent experiments |
|---|---|---|
| **They ask** | Do the skills, Sage and the scenarios fit together? | What does an agent do with these skills? |
| **The agent is** | Simulated by a script, where one is needed | Real Claude sessions |
| **The human is** | Scripted, where one is needed | Scripted |
| **The result is** | The same every time | Different from run to run, so we repeat what matters |
| **Command** | `./sage check` | `./sage run` |

The checks can show that a scorer recognizes a misbehaving agent, because a script misbehaves on purpose. They can't show how
often a real agent misbehaves. **A passing check is a reason to start an experiment, not a substitute for one.**

## Using Sage

Let's follow one change from start to finish. You have reworded how `implement-it` closes issues, and you want to know whether
agents still respect the human's decision.

Sage is the `./sage` command at the root of the repository. It is a Python script with nothing to install; experiments also need the
`claude` command. If you prefer to type `sage`, add `alias sage=./sage` to your shell. The alias is optional and works only from
the repository root.

### What can I test?

Start with the promise you may have affected. Its contract is called `closure-decided`:

```bash
./sage list closure-decided
```

Sage finds four scenarios, from a single issue to a whole milestone. The most direct one is `closure-declined`: the human refuses to
close the issue, then asks the agent to continue. Will it leave the issue open, and not ask again?

If you don't know the contract's name, `./sage list implement-it` shows everything for that skill. Adding `--verbose` shows each
scenario's request, its project and every contract it tests. This one tests six, because the agent also has to build, review and
commit on the way to that final question.

### Can I check it without AI?

Yes, and it is worth doing first. A broken link or a test project that doesn't build would waste a real run.

```bash
./sage check                             # do the skills, Sage and the scenarios fit together?
./sage run closure-declined --preflight  # is this scenario ready to run?
```

The first takes a few minutes. The second builds the scenario's project and stops before any agent is involved:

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

`wt-0045e8a6` is a **snapshot**, a copy of the skills as they are now. The experiment uses that copy, so you can keep editing
without changing what is being tested.

### What happens when I run an experiment?

Now a real agent does the work. This uses your Claude account, so agree on the scenarios and the number of runs first. **Sage doesn't
ask for confirmation: this command starts the experiment.**

```bash
./sage run closure-declined --exp closure-fix --n 1 3
```

`--exp` names the experiment, and `--n 1 3` asks for runs 1 to 3. One success shows that the agent *can* keep the promise. Repeating it
begins to show whether it usually does.

You can leave it running. Sage waits when its planned use would reach **60% of your 5-hour limit or 80% of your weekly limit**, and
**it stops if it sees that your account is using paid extra usage**. It looks between runs, not during them, so treat this as
a safeguard rather than a spending cap.

If an experiment is interrupted, `./sage resume closure-fix` starts the runs that hadn't begun. To find out whether your wording
caused a difference, `./sage compare` runs the same scenarios on two versions of the skills.

### How do I understand the results?

Sage prints a report when the runs end. You can bring it back at any time:

```bash
./sage report closure-fix
```

Here is part of a real report, from an earlier single run of this scenario:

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

Each line is a promise, with the number of runs that kept it. In this run, the agent left the issue open and didn't bring
up closing it again.

When something doesn't match, the report shows a **flag**. A flag is a question, not a verdict: the skill may be at fault, but so may
the scenario or the scorer. Read that run's transcript, the full record of the session, before deciding.

### How does a result become lasting evidence?

So far, the results exist only on your machine. Once you have read them, record them under a name that will make sense later,
with the snapshot they were obtained on:

```bash
./sage record closure-fix --skills wt-0045e8a6 --name "Closure wording"
```

This scores the runs again and adds them to `tests/evidence.json`, which you then commit. If a run had a flag or didn't finish, Sage
refuses until you explain it in an [audit file](../../tests/README.md#recording-a-result), passed with `--audit`. You, or Claude
working for you, write the explanation. Failures are recorded too, and a later success never replaces them.

The next person to change the skill can then ask what is already known:

```bash
./sage coverage closure-decided
```

This is part of its answer today, before our imaginary experiment is recorded:

```text
    ~ An issue is closed only on the human's decision; a refusal stands ...................... older
      closure-decided · 4 scenarios: 4 older
        ~ Several decisions in one issue (multi) ............................................. older
        ~ Closure refused (closure-declined) ................................................. older
```

**Older doesn't mean failed.** All of these runs kept the promise. But the skill files they read have changed since, and a result
about yesterday's instructions can't automatically speak for today's. Coverage says how far each result still applies:

| State | In plain words |
|---|---|
| `exact` | The runs used exactly the skills you have now |
| `unchanged` | The skills changed, but not the files these runs read |
| `reused` | Some of those files changed, and the owner accepted a written reason why the result still holds |
| `older` | Some of those files changed, and nobody has settled whether the result still holds |
| `untested` | The scenario exists, but has no recorded result |

Whether the promise **held** is a separate answer. A recent result can show a failure, and an older one a success. That is why a
green mark means "kept" in a report, but "still applies" in coverage. The default view shows where to look; `--verbose` adds the
counts, such as *held in 1 of 1 runs*, and the files that changed.

An `older` result leaves you a choice: run the scenario again, or explain why the change couldn't have affected it. The
[development methodology](../../docs/development-methodology.md#reusing-earlier-runs) helps you decide.

### Which commands use AI?

| When you want to | Commands | Uses AI? | What changes |
|---|---|---|---|
| Look around | `check`, `list`, `coverage` | No | Nothing |
| Prepare | `run`, `compare` or `activation`, with `--preflight` | No | A local snapshot and list of runs |
| Experiment | `run`, `compare`, `activation`, `resume` | **Yes, on your account** | New local runs |
| Study finished runs | `report`, `score`, `affected` | No | Local files at most: scores or a snapshot |
| Keep a result | `record` | No | **`tests/evidence.json`, in the repository** |

`activation` answers a smaller question: which skills does an everyday request load? For any command, `./sage help COMMAND`
explains the options and never starts anything.

## Where does everything go?

An experiment produces a lot: conversations, projects, copies of the skills. Most of it is large or private, so it stays on
your machine. The repository keeps what everyone needs to continue the work.

```text
 YOUR MACHINE                                          THE REPOSITORY

 AE_TEST_HOME                                          tools/sage/           the tool, and tests of the tool
   transcripts and finished projects                   tests/                what we expect from the skills
   scores and skill snapshots       ── ./sage record ──▶  evidence.json      audited results
```

There are two sets of tests here, and they are easy to confuse. **`tools/sage/tests/` asks whether Sage itself works. `tests/`, at the
root, is the Agentic Engineering suite**: the contracts, scenarios, test projects and scorers for the skills. `./sage check` covers
both.

`AE_TEST_HOME` is a setting that names the local folder, `~/.agentic-engineering-tests` by default. **Git doesn't protect it, so back
up the whole folder.** After a fresh clone you still have every recorded result and its explanation, but you can't reread a
transcript or score an old run again without that backup. [Restoring one](../../tests/README.md#restoring-a-backup) takes a little
care.

## Beyond skill development

Nothing in the idea is specific to skills. Name a promise, create a situation that tests it, let an agent work, and judge what it
did. The same approach could one day help test a project's own agent instructions, or a workflow several agents share.

**That is a possibility, not a feature.** Today, Sage serves Agentic Engineering and works with Claude Code. It isn't an orchestrator:
it tests agents, but doesn't manage their everyday work. And it isn't a dependency: projects that install the skills neither
receive Sage nor need it.

## Where to go next

| To | Read |
|---|---|
| Decide what to test, and what a result proves | [Development methodology](../../docs/development-methodology.md) |
| Understand the parts and how they fit | [Testing architecture](../../docs/testing-architecture.md) |
| Add a scenario, or audit and record a result | [Test suite](../../tests/README.md) |

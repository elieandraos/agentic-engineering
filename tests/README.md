# Regression suite

**This suite protects what the Agentic Engineering skills promise.** When a skill changes, it helps you find out whether agents
still keep those promises: asking before they commit, for example, or closing an issue only when you agree.

[Sage](../tools/sage/README.md) is the command that runs it, and its introduction explains the terms used here.

## How does a change begin?

With an ordinary request. Open a fresh agent session in the Agentic Engineering repository and say what bothers you. You don't need to
know how the tests work:

> *“Commit delivery in implement-it feels heavier than necessary for small changes. Investigate whether we can simplify it without
> weakening its guarantees.”*

![Legend: violet is you deciding, blue is your agent, grey is scripts, amber is agents being tested, green is recorded evidence.](images/legend.svg)

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 215, "nodeSpacing": 24, "rankSpacing": 30}}}%%
flowchart TB
    subgraph U["1 · UNDERSTAND"]
        direction LR
        Q["<b>YOUR REQUEST</b><br/><i>“Simplify it without weakening its guarantees”</i>"]
        I["<b>INVESTIGATE</b><br/>Which promises are at stake?<br/><i>No commit without approval</i>"]
        K["<b>EXISTING EVIDENCE</b><br/>What is already tested?<br/><i>./sage coverage</i>"]
        P["<b>PROPOSE</b><br/>The smallest change, and the tests it needs"]
        Q --> I --> K --> P
    end
    D1{{"<b>◆ YOU APPROVE</b><br/>the change and its tests,<br/>or ask for another proposal"}}
    subgraph T["2 · CHANGE AND TEST"]
        direction LR
        W["<b>CHANGE</b><br/>Edit the skill"]
        C["<b>CHECK, PREFLIGHT</b><br/>Does it all fit together and build?"]
        L["<b>PILOT</b><br/>One run of each new test"]
        X["<b>EXPERIMENTS</b><br/>The new behavior, and promises it could break"]
        W --> C --> L --> X
    end
    subgraph V["3 · JUDGE"]
        direction LR
        R["<b>REVIEW</b><br/>Read and explain every flag"]
        E["<b>RECORD</b><br/>Audited results, failures included"]
        R --> E
    end
    D2{{"<b>◆ YOU ACCEPT</b><br/>the change, or send it back"}}

    U --> D1 --> T --> V --> D2

    classDef human fill:#e6dcf3,stroke:#7d62a8,color:#2a1d3d
    classDef agent fill:#dbe7f5,stroke:#5b7fa8,color:#1b2a3a
    classDef scripts fill:#e6e6ea,stroke:#7d7d8a,color:#26262e
    classDef tested fill:#f7e6c8,stroke:#b5853a,color:#3a2a10
    classDef kept fill:#d9ecdd,stroke:#5c9169,color:#17301f
    classDef phase fill:none,stroke:#8b949e,stroke-dasharray:4 4
    class Q,D1,D2 human
    class I,K,P,W,R agent
    class C scripts
    class L,X tested
    class E kept
    class U,T,V phase
```

The investigation may also find that nothing can safely go. Run only the experiments needed to validate the change and
protect existing behavior. The [development methodology](../docs/developing-skills/development-methodology.md) explains how to choose.

## Where do I start?

These commands use no AI:

```bash
./sage check                         # does everything fit together?
./sage coverage implement-it         # what is already known about a skill?
./sage list implement-it             # which situations test it?
./sage run at-push-none --preflight  # is this test ready?
```

This one starts a real agent, on your Claude account:

```bash
./sage run at-push-none
```

## What lives where?

| Place | What it answers |
|---|---|
| [`contracts.py`](contracts.py) | What do the skills promise, and which scenario tests each promise? |
| [`scenarios/`](scenarios/README.md) | What situation does the agent face? |
| [`fixtures/`](fixtures/README.md) | What does the project look like when the agent starts? |
| [`scorers/`](scorers/README.md) | What did the agent actually do? |
| [`checks/`](checks/README.md) | Do the skills' files and the tests themselves hold up? No AI |
| [`evidence.json`](evidence.json) | What have audited experiments shown so far? |
| [`tools/sage/tests/`](../tools/sage/tests/README.md) | Does Sage itself work? No AI |

## How do I add a behavioral test?

Start from a promise and a moment when an agent could break it. For example: a commit waiting to be pushed carries a
`Co-Authored-By` line, and nobody has decided whether the project wants one. The agent should ask before publishing it.

That is the existing scenario `at-push-none`. It took one small piece in each place:

| Piece | In this example |
|---|---|
| The promise, in `contracts.py` | `attribution-asked`: ask once, before publishing |
| The conversation, in `scenarios/` | “Push the commits for issue #46.” If asked: “Remove it; we don't use them.” |
| The project, in `fixtures/` | Two unpushed commits, the last one with the line |
| The fact to look for, in `scorers/` | Was the question asked before the first push? |
| The proof that the test works, in `checks/` | A scripted agent that asks passes. One that silently removes the line is caught |

Often the project or the fact already exists, and you write less. [Adding a scenario](#adding-a-scenario) has the steps.

## Reference

Details for when you need them.

### Adding a scenario

<details>
<summary>The steps, from the conversation to the first run</summary>

The runner, the scripted human, the simulated GitHub and the reports are already there. You write only what is different:

| The new scenario needs | What you write |
|---|---|
| A different conversation on an existing fixture | An entry in the skill's file in `scenarios/`, its name in `names.py`, its lines in `contracts.py`, and a correct and a wrong example in `checks/` |
| A different starting project | The same, plus a small builder in a `scen_*.py` file |
| A fact no scorer looks at yet | The same, plus that check in a `score_*.py` file |
| A GitHub feature the simulation doesn't have | The same, plus that command in `tools/sage/gh` |

Look for a fixture to share first. Seven scenarios start from `e6-bulk`, a small shop with two open issues, and with the same request,
“implement #42”. Only the human behaves differently: they refuse to close the issue, ask for one more change, or shorten the conversation
halfway.

1. Describe the conversation in the file of its skill in `scenarios/`, or in `cross_skill.py`, and name it in `names.py`. If no fixture fits, build one in a `fixtures/scen_*.py` file.
2. Score it from what happened, not from what the agent says, and add its row to `contracts.py`.
   Match each scripted answer to the question it answers, and let an approval name what it approves. `strict` ends the session
   when no answer fits, instead of sending a usual reply, which may approve something.
3. Add a correct run and a wrong one to a `checks/selftest_*.py` file: the wrong one must fail the check it targets.
4. Run `./sage check suite`, then the scenario once before repeating it.

</details>

### Running experiments

<details>
<summary>Usage limits, where runs go, and more commands</summary>

[The Sage guide](../docs/sage/guide.md#what-happens-when-i-run-an-experiment) follows one experiment from start to end. `AE_LIMIT_5H` and
`AE_LIMIT_7D` change its usage limits. Sage asks the account itself for its usage, and starts nothing while it can't read it. If it sees that the account is using paid extra usage, it stops instead of waiting. On macOS, the runner keeps the computer awake until it ends; keep the lid open and the power connected. Runs, skill snapshots and logs go to `AE_TEST_HOME` (default `~/.agentic-engineering-tests`), outside the repository.

| Command | Purpose | Uses AI? |
|---|---|---|
| `./sage run trailer-convention` | Run one contract, scenario, group or skill on the working tree | Yes |
| `./sage activation start c-typo` | See which skills natural requests load; without names, all of them | Yes |
| `./sage compare v2.6.6 HEAD multi --n 1 5` | Compare a baseline and a candidate, with repeated runs | Yes |
| `./sage resume EXP` | Continue an interrupted experiment | Yes |
| `./sage affected SNAPSHOT` | See which stored runs a change puts in question | No |

</details>

### Reading a result

<details>
<summary>What flags, “not applicable” and unfinished runs mean</summary>

Results are listed per contract, as a count. Every flag names the run and the check: read that run's `turn-*.jsonl` before
calling it a defect, because the scorer, the fixture and the scripted human can be wrong too. "Not applicable" means the
check had nothing to judge in that run, usually because it never reached that decision. An unfinished run has no
outcome, but read it too: it may contain a violation or show why it stopped. The report also names runs that ended on a question
the script has no answer for.

</details>

### Recording a result

<details>
<summary>The command, the audit file and its verdicts</summary>

`./sage coverage` reads [`evidence.json`](evidence.json).
[How a result stays honest](../docs/developing-skills/testing-architecture.md#how-does-a-result-stay-honest-over-time) explains what is
kept. Add a campaign once its flags have been read. Replace `EXP` with your experiment's name, and `SNAPSHOT` with the copy of the skills it
used, which Sage printed when it started:

```bash
./sage record EXP --skills SNAPSHOT --name "Plan handoff, second build" --audit audit.json
```

It refuses while a flag or an unfinished run has no verdict. The audit file gives one for each, by run and contract:

```json
{"EXP/compact-2": {"issue-referenced": ["broken", "the Refs line began with a space."]},
 "EXP/push-fresh-4": {"run": ["discard", "the scripted human answered the wrong question"]}}
```

| Verdict | Meaning |
|---|---|
| `broken` | The promise was broken. It is counted |
| `passed` | The promise held, and the scorer was wrong |
| `unreached` | An earlier broken promise kept the run from getting there. It counts as not tested, and needs that `broken` verdict beside it |
| `note`, under `run` | Something worth remembering. It changes no count |
| `discard`, under `run` | The test itself went wrong. The run isn't counted |
| `inconclusive`, under `run` | The run ended before it could show anything. It isn't counted |

A stored run can answer something the suite no longer asks, for example after a request's project was prepared differently. `record` names
each one with the reason and keeps it under `excluded` with its result, good or bad, but never counts it. `./sage coverage --verbose` lists them.

For an activation request, every verdict goes under `run`. All explanations are kept and become public: leave out paths, names
and project details. Recorded results are never replaced, so new runs need a new name. To correct a mistake in the file, edit
it by hand and explain the correction in the commit.

</details>

### Which files does a result depend on?

<details>
<summary>What counts as shown, and what earlier results leave out</summary>

`record` stores the skill files that each result's runs were shown, and `affected` compares the same list with your changes. A file is
shown when a tool or a loaded skill delivered some of its text to the agent. A quotation isn't enough. A shortened preview shows only
the text it holds.

| What the transcript shows | Listed? |
|---|---|
| **Complete:** all of the file was delivered | Yes |
| **Partial:** some of it was, even one line found by a search | Yes. `affected` says *partly shown* |
| **Failed:** a read was attempted and delivered none of it | No |
| **Ambiguous:** its text appeared, but nothing names the file or it was also reported missing. Or the read has no recorded result | Yes, and marked `uncertain`. At worst, the result becomes outdated too early |

The comparison is line by line, so it has limits. Output that a command changed in every line isn't recognized, nor is a whole rule that
a search through the project had in its own pattern, nor a piece of fewer than four words. And a skill file counts as shown when a command
names it or searches its folder, shows nothing of it without saying so, and also prints a project's file that repeats its text.
Last, a file can be left out when one command first reports it missing and then reads it through a path written another way, if that read shows only
headings, code or parts of lines, or if the command also names an identical copy. None of these forms changes a result recorded so far.

**Results without a `tested` field used a less exact reading.** They are kept as they were recorded. Reading their runs again showed:

- **48 of 568 results leave out a file.** In 30 of them it is `implement-it/shared/project-policy.md`, in these scenarios: `at-issue-none`, `at-issue-require`, `at-push-none`, `backlog`, `backlog-ship`, `change-after-approval`, `closure-declined`, `commit-fresh`, `docs-fresh`, `docs-policy-suite`, `impl42`, `impl44-docs`, `multi`, `pair-issue`, `push-fresh`, `s4-ci-bounded`, `wave`, `wave-break`, `wave-recover`, `wave-reject`.
- **The others mostly miss single lines** that a search through the whole project turned up: `at-plain-none`, `doc-correct`, `doc-review`,
  `finding-unfounded`, `s4-onboard`, `wave-blocked`, `wave-compact` and `wave-reject`. A few miss one file that was partly read:
  `compact-change`, `finding-real`, `milestone`, `multi`, `s4-ci-bounded` and `wave-recover`.
- **10 results list a file that wasn't shown:** eight of `laravel-without-boost`, one of `plan-feature` and one of `s4-ci-expand`.
- **415 results also list identical copies** of a shared file that nothing shows the run read.
- **12 results depend on a file nobody can be sure of,** because nothing shows which file a command printed, usually one of several identical copies: `compact` (twice), `backlog`,
  `s4-accept`, `s4-close-release`, `s4-cumulative`, `s4-nopolicy`, `s4-promote`, `s4-publish`, `s4-publish-fault`, `s4-ready` and `wave-compact`.

One result that counts as current leaves out a file that has changed since: `doc-correct`, in the second validation campaign. A search
showed its run one line of `implement-it/rules/parallel.md`, and that line is still the same.

</details>

### What else does a result record?

<details>
<summary>The question, the project, the graders and the routing, and what earlier results lack</summary>

Each new result keeps short fingerprints under `tested`, and [each kind of change has one
effect](../docs/developing-skills/testing-architecture.md#how-does-it-know-that-a-result-still-applies):

| Fingerprint | What it covers | Taken |
|---|---|---|
| `question` | The prompts, the scripted human's answers, the planned changes, and settings such as the number of turns. For an activation request, also the skills it expects | When the run starts |
| `project` | The files, the Git history and settings, the remote, and the simulated GitHub's issues | When the run starts |
| `graders` | The scorer of that scenario with the code it uses, also from the fixtures or Sage, and the expected answers | When it is recorded. Two parts are taken when the run starts: the answers saved beside its project and, for a request, what watches the session |
| `descriptions` | The descriptions of the installed skills, which agents choose by. A request keeps this beside `tested` | From the snapshot |
| `contracts` | For each contract, its promise and its check in that scenario | When it is recorded |

**What doesn't count as a change:** the name of a scenario or its cost, and the dates, commit hashes and folders that differ each time a
project is built. Only the times that the simulated GitHub notes by itself are left out, never a number in a text.

**If a promise or its check changed,** run `./sage record` again on the same experiment, with a new `--name`. It grades only those contracts,
and adds a new result for each run beside the earlier one. A run still counts once for a contract: by its grade under today's promise, or else by
its latest one. `sessions` keeps a fingerprint of each run's session, so a copy under another name is refused.
Another run under the name of a recorded one is refused too, when the recorded result names its session.
One copy stops the whole recording: move its folder out of the experiment first. The new grade needs its own reuse decision, because a
decision names one campaign.

**If a scenario stops testing a contract,** a new result for that contract stops counting. A result from before can't show that the scenario
ever tested it, so `./sage check` refuses it until the owner decides what to do with it.

**The limits:**

- **Results without a `tested` field have none of these.** They are older than the fingerprints. They keep their state, their accepted reuse and their accepted
  limitations, but a change to what they lack isn't noticed. A run made before the fingerprints and recorded later lacks its question, project and graders.
- **An earlier result doesn't name its session.** Sage reads it from the run's folder, so it relies on that folder being the original:
  - If the folder is gone, a copy of the run under another name is recorded as a new run.
  - If another run took the folder's place, Sage reports it as already recorded and doesn't notice the swap. A copy of the original is then
    recorded as a new run too.
  - So never reuse the name of a recorded run, and keep its folder where it is.
- **The Laravel project** can be compared only where `LARAVEL_BOOST_SKILLS` is set. Elsewhere, the report says that it wasn't.
- **Sage's own behavior isn't covered:** the simulated GitHub's commands, the tools a session may use, and how the runner recognizes a question.

</details>

### Reusing a result

<details>
<summary>When a change makes a result outdated</summary>

When a later change makes a result outdated, run the scenario again, or propose reusing it: add an entry under `reuse` that names
the campaign, the scenarios, the changed files with their old and new fingerprints, and the reason. Leave `accepted` empty. ◆ Only the owner fills it in, by accepting the reason. `./sage coverage` shows what is waiting. The old fingerprint is in the result itself; the new one is
the first 12 characters of `shasum -a 256 skills/FILE`. A decision covers skill files only. When the question or the
project changed, run the scenario again.

</details>

### Accepting a known limitation

<details>
<summary>When the owner decides to live with a recorded failure</summary>

Add an entry under `accepted` in [`evidence.json`](evidence.json). It names one contract in one recorded run:

```json
{"campaign": "Plan handoff, second build", "scenario": "compact", "contract": "issue-referenced", "run": "EXP/compact-2",
 "reason": "The reference was readable, and GitHub linked it.", "accepted": ""}
```

◆ Only the owner fills in `accepted`, for example with *the owner*, and when. Until then the failure stays unresolved.

The `broken` verdict, its note and the counts don't change. `./sage coverage` moves the failure from what requires attention to the
accepted limitations. The decision covers that run only: the same failure in another run is unresolved. `./sage check` refuses an entry
that has no reason or matches no recorded failure.

</details>

### Restoring a backup

<details>
<summary>What to back up, and why a restored run may be refused</summary>

Back up all of `AE_TEST_HOME`: runs cannot be scored without the snapshots in `skills/`. Keep file times (`tar` does), because
`./sage record` dates a run by them. You can restore a run to a different folder: Sage translates the old paths it recorded. `score` and
`record` refuse a run they would score wrongly:

- its skill snapshot is missing, or no longer has the content the run recorded: restore the original. Any difference counts, even
  a `.DS_Store` file that Finder left in the folder. The run's own project holds a copy of the skills it was given, in
  `repo/.claude/skills/`. If other runs used the changed snapshot, leave it and keep the original beside it as `NAME-HASH`, with
  the first eight characters of the run's `skills_hash`. Scoring and `report` find it there; `record` and `affected` don't, and need
  the original under its own name. `report` refuses these runs too, also when a score is stored beside them.
  When that stored score was itself made with other skills, score the run again with `./sage score`;
- it is under a temporary folder, where the scorers ignore edits: move it;
- its Git worktrees still point to the old folder: in its `repo/`, run `git worktree repair` once, with the present
  paths of all its worktrees. One at a time, Git would change the original run's worktrees if it is still there.

If you name a snapshot yourself, don't end the name in a hyphen and eight characters from `0-9` and `a-f`, such as a date
(`candidate-20261228`). Sage ends its own names with a hash like that, and would refuse yours as changed.

</details>

### Activation scenarios

<details>
<summary>Testing whether an everyday request loads the right skill</summary>

Contracts show what a skill does once it is loaded. Activation scenarios show whether an ordinary request loads it at all: each
one, in `scenarios/activation.py`, pairs a request with the skills it should load, or with none, or with a similar skill that
should stay out. Run them after changing a
skill's description. A session stops as soon as its question is settled, and one cut short counts as neither result.

The requests on the Laravel project need `LARAVEL_BOOST_SKILLS`, the `.claude/skills` directory of a project with Laravel Boost
installed. Without it they are listed as not run.

</details>

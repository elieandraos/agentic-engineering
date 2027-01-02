# The Agentic Engineering test suite

**This suite protects what the Agentic Engineering skills promise.** It defines the promises, the situations that test them and the scripts that
judge what an agent did. [Sage](../tools/sage/README.md) runs it.

This guide is for people who add or maintain its tests and its recorded evidence. Elsewhere:

| You want to | Read |
|---|---|
| Decide whether a change needs a test, and what it proves | [Development methodology](../docs/developing-skills/development-methodology.md) |
| Run experiments, and understand reports and coverage | [Sage guide](../docs/sage/guide.md) |
| Know how a run is isolated, judged and traced | [Evaluation architecture](../docs/sage/architecture.md) |

## How is the suite organized?

| Place | What it answers |
|---|---|
| [`contracts.py`](contracts.py) | What do the skills promise, and which scenario tests each promise? |
| [`scenarios/`](scenarios/README.md) | What situation does the agent face? |
| [`fixtures/`](fixtures/README.md) | What does the project look like when the agent starts? |
| [`scorers/`](scorers/README.md) | What did the agent actually do? |
| [`checks/`](checks/README.md) | Do the skills' files and the tests themselves hold up? No AI |
| [`evidence.json`](evidence.json) | What have audited experiments shown so far? |
| [`recovered.json`](recovered.json) | Which fingerprints of older results were worked out later, and not recorded? |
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

Often the project or the fact already exists, and you write less.

### Adding a scenario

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

### Activation scenarios

Contracts show what a skill does once it is loaded. Activation scenarios show whether an ordinary request loads it at all: each
one, in `scenarios/activation.py`, pairs a request with the skills it should load, or with none, or with a similar skill that
should stay out. Run them after changing a
skill's description: `./sage activation start c-typo` runs two of them, and `./sage activation` runs all. A session stops as soon as its
question is settled, and one cut short counts as neither result.

The requests on the Laravel project need [Laravel Boost's skills](../docs/sage/guide.md#what-do-i-need). Without them they are listed as not run.

## How do I know that a grader is right?

Give it an agent that is right and one that is wrong. A **grader**, or scorer, is a script in [`scorers/`](scorers/README.md) that turns a finished run into
facts. In [`checks/`](checks/README.md), scripted agents act out runs without AI: the correct one must pass, and the wrong one must fail the check it targets.

1. Write the wrong agent first, and see that the current grader misses it. Otherwise the example proves nothing.
2. Correct the grader. Keep correct agents that say the same thing in other words, so that it doesn't become too strict.
3. Run `./sage check suite`.
4. Score the stored runs it judges again, with `./sage score RUN_FOLDER`, and read every verdict that changes. No AI is called.

Recorded results aren't rewritten. Coverage shows them as graded by an earlier version.

## How do I change an existing test?

First see who uses it: several scenarios can share a fixture, and several contracts a scenario. Then expect its results to change state. [Each kind of
change has one effect](../docs/sage/architecture.md#how-does-it-know-that-a-result-still-applies).

**If a promise or its check changed,** run `./sage record` again on the same experiment, with a new `--name`. It grades only those contracts,
and adds a new result for each run beside the earlier one. A run still counts once for a contract: by its grade under today's promise, or else by
its latest one. `sessions` keeps a fingerprint of each run's session, so a copy under another name is refused.
Another run under the name of a recorded one is refused too, when the recorded result names its session.
One copy stops the whole recording: move its folder out of the experiment first. The new grade needs its own reuse decision, because a
decision names one campaign.

**If a scenario stops testing a contract,** a new result for that contract stops counting. A result from before can't show that the scenario
ever tested it, so `./sage check` refuses it until the owner decides what to do with it.

## How do I maintain the evidence?

[`evidence.json`](evidence.json) holds what audited experiments showed, failures included. [How a result stays
honest](../docs/sage/architecture.md#how-does-a-result-stay-honest-over-time) explains why it only grows.

### Recording a result

Add a campaign once its flags have been read. Replace `EXP` with your experiment's name, and `SNAPSHOT` with the copy of the skills it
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
| `broken` | The promise was broken, or the request went wrong. It is counted as a failure, also where the script saw nothing wrong |
| `passed` | The promise held, or the request went as expected, whatever the script saw |
| `unreached` | An earlier broken promise kept the run from getting there. It counts as not tested, and needs that `broken` verdict beside it |
| `note`, under `run` | Something worth remembering. It changes no count |
| `discard`, under `run` | The test itself went wrong. The run isn't counted |
| `inconclusive`, under `run` | The run ended before it could show anything. It isn't counted |

A stored run can answer something the suite no longer asks, for example after a request's project was prepared differently. `record` names
each one with the reason and keeps it under `excluded` with its result, good or bad, but never counts it. `./sage coverage --verbose` lists them.

For an activation request, every verdict goes under `run`, and `unreached` doesn't apply. A verdict that a request can't have, such as a
misspelled one, stops the whole recording. All explanations are kept and become public: leave out paths, names
and project details. Recorded results are never replaced, so new runs need a new name. To correct a mistake in the file, edit
it by hand and explain the correction in the commit.

### Reusing a result

When a later change makes a result outdated, run the scenario again, or propose reusing it: add an entry under `reuse` that names
the campaign, the scenarios, the changed files with their old and new fingerprints, and the reason. Leave `accepted` empty. ◆ Only the
owner fills it in, by accepting the reason. `./sage coverage` shows what is waiting. The old fingerprint is in the result itself; the new one
is the first 12 characters of `shasum -a 256 skills/FILE`. A decision covers skill files only. When the question or the
project changed, run the scenario again.

### Accepting a known limitation

Add an entry under `accepted` in [`evidence.json`](evidence.json). It names one contract in one recorded run:

```json
{"campaign": "Plan handoff, second build", "scenario": "compact", "contract": "issue-referenced", "run": "EXP/compact-2",
 "reason": "The reference was readable, and GitHub linked it.", "accepted": ""}
```

◆ Only the owner fills in `accepted`, for example with *the owner*, and when. Until then the failure stays unresolved.

The `broken` verdict, its note and the counts don't change. `./sage coverage` moves the failure from what requires attention to the
accepted limitations. The decision covers that run only: the same failure in another run is unresolved. `./sage check` refuses an entry
that has no reason or matches no recorded failure.

### What do older results lack?

Older results are those without a `tested` field. They are kept as they were recorded, with two kinds of gaps.

<details>
<summary>Files missing from their lists, and what else they don't record</summary>

**The list of files they depend on used a less exact reading.** Reading their runs again showed:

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

**They don't record what else they were obtained with:**

- **They have no fingerprints** of their question, project, graders or routing. They keep their state, their accepted reuse and their accepted
  limitations, but a change to what they lack isn't noticed. A run made before the fingerprints and recorded later lacks its question, project and graders.
- **An earlier result doesn't name its session.** Sage reads it from the run's folder, so it relies on that folder being the original:
  - If the folder is gone, a copy of the run under another name is recorded as a new run.
  - If another run took the folder's place, Sage reports it as already recorded and doesn't notice the swap. A copy of the original is then
    recorded as a new run too.
  - So never reuse the name of a recorded run, and keep its folder where it is.
- **A person's verdict on an activation request may be missing.** Where the script had judged the request as expected, `record` used to
  ignore a `broken` verdict without a word, and counted a success. No recorded result is known to be affected, but how many are is unknown.
  *Historical observation, 31 December 2026:* of the 439 recorded runs, 30 are recorded as `broken`, so their verdict wasn't lost. For the 409 counted
  as a success it can't be shown either way: a dropped verdict left no trace, and the audit files that were found hold no verdict for them.

</details>

### Restoring a backup

Git brings back everything needed to keep developing. The runs themselves stay on the old machine, unless you copy the folder named by
`AE_TEST_HOME` (`~/.agentic-engineering-tests` by default).

| After a fresh clone | Without the old runs | With a backup of `AE_TEST_HOME` |
|---|---|---|
| The skills, scenarios, fixtures, scoring and documents | ✓ | ✓ |
| `./sage check` and `./sage coverage` | ✓ | ✓ |
| New experiments, also on any version in Git, such as `v2.6.6` | ✓ | ✓ |
| What was tested, how it went, and why each problem was judged as it was | ✓ from `evidence.json` | ✓ |
| Reading an old conversation, or scoring an old run again | No | ✓ |
| Running again on a test build that was never committed | No | ✓ |
| `./sage affected`, and recording or continuing old experiments | No | ✓ |

To restore a backup, put the folder back and point `AE_TEST_HOME` at it. The [Sage guide](../docs/sage/guide.md#what-do-i-need) lists the
programs a new computer needs.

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
- it may have read a temporary file of another run, or Git couldn't read its files after a turn: nothing can repair that, so run it again;
- its Git worktrees still point to the old folder: in its `repo/`, run `git worktree repair` once, with the present
  paths of all its worktrees. One at a time, Git would change the original run's worktrees if it is still there.

If you name a snapshot yourself, don't end the name in a hyphen and eight characters from `0-9` and `a-f`, such as a date
(`candidate-20261228`). Sage ends its own names with a hash like that, and would refuse yours as changed.

</details>

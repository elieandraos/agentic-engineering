# Regression suite

Checks that a change to the skills keeps the engineering contracts. Python standard library only; nothing here is
installed into consuming projects. This page is about running and extending the tests. How they work inside:
[testing architecture](../docs/testing-architecture.md). When to use which, and what a result proves:
[development methodology](../docs/development-methodology.md).

```bash
tests/run check                        # deterministic, no model; before every commit
tests/run check --verbose              # the same, listing every case
tests/run coverage                     # what was tested, on which version, and what is missing; no model
tests/run coverage plan-it             # the same for one skill, scenario by scenario
tests/run list ship-it                 # scenarios, their cost and the contracts they prove
tests/run trailer-convention           # run one contract, scenario, group or skill on the working tree
tests/run milestone --preflight        # build and check the fixtures without calling a model
tests/run activation start c-typo      # which skills natural requests load (no names: all of them)
tests/run compare v2.6.6 3.0.0 multi --n 1 5     # baseline and candidate, repeated
tests/run affected SNAPSHOT            # which stored runs a change puts in question
tests/run resume EXP                   # continue an interrupted campaign
```

Agent runs use the `claude` CLI and your account. They stop at usage ceilings (`AE_LIMIT_5H`, default 0.60, and
`AE_LIMIT_7D`, default 0.80), wait for the reset, then continue; they stop entirely if the account starts using paid extra
usage. On macOS the runner holds sleep off while it lives; keep the lid open and the power connected. Runs, skill
snapshots and logs go to `AE_TEST_HOME` (default `~/.agentic-engineering-tests`), outside the repository.

## Reading a result

Results are listed per contract, as a count. Every flag names the run and the check: read that run's `turn-*.jsonl` before
calling it a defect, because the scorer, the fixture and the scripted human can be wrong too. "Not applicable" means the
run never reached that decision. An unfinished run has no
outcome, but read it too: it may contain a violation or show why it stopped.

## Recording a result

`tests/run coverage` reads [`evidence.json`](evidence.json), which holds accepted results and no transcripts. Add a campaign
once its flags have been read:

```bash
tests/run record EXP --skills SNAPSHOT --name "Stage 7, final build" --audit audit.json
```

It refuses while a flag or an unfinished run has no verdict. The audit file gives one for each, by run and contract:

```json
{"compact-2": {"issue-referenced": ["broken", "the Refs line began with a space."]},
 "push-fresh-4": {"run": ["discard", "the scripted human answered the wrong question"]}}
```

`broken` counts the problem, `passed` means the scorer was wrong, and `discard` leaves the run out. Verdicts are by run
name, so record experiments that repeat the same names separately. The explanations become public: leave out paths, names
and project details.

When a later change makes a result `older`, run the scenario again, or add an entry under `reuse` with the reason and who
accepted it.

## Adding a scenario

First see whether an existing fixture and scorer
[already cover it](../docs/testing-architecture.md#what-can-scenarios-reuse-and-does-a-new-one-need-new-scripts).

1. Describe the conversation in `harness/catalog.py`. If no fixture fits, build one in a `harness/scen_*.py` file.
2. Score it from what happened, not from what the agent says, and add its row to `contracts.py`.
3. Add a correct run and a wrong one to a `harness/selftest_*.py` file: the wrong one must fail the check it targets.
4. Run `tests/run check`, then the scenario once before repeating it.

## Activation scenarios

Contracts show what a skill does once it is loaded. Activation scenarios show whether an ordinary request loads it at all: each
one, in `harness/activation.py`, pairs a request with the skills it should load, or with none, or with a similar skill that
should stay out. Run them after changing a
skill's description. A session stops as soon as its question is settled, and one cut short counts as neither result.

The requests on the Laravel project need `LARAVEL_BOOST_SKILLS`, the `.claude/skills` directory of a project with Laravel Boost
installed. Without it they are listed as not run.

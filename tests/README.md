# Regression suite

Checks that a change to the skills keeps the engineering contracts. Python standard library only; nothing here is
installed into consuming projects. When to use what, and what a result proves:
[`docs/development-methodology.md`](../docs/development-methodology.md).

```bash
tests/run check                        # deterministic, no model; before every commit
tests/run check --verbose              # the same, listing every case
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

## How a run works

Each run builds a small Git project with a bare remote, installs the skills under test, and starts a headless session. A
scripted human answers its questions. `gh` is a local double that keeps GitHub's state and logs every call. A recorder
notes each test run and the exact content it ran on. The score comes from those records, never from what the agent says.

- `contracts.py` — the guarantees, the rule that owns each, and the scenario that proves it.
- `check.py` — the deterministic checks.
- `harness/catalog.py` — every scenario's prompt and scripted answers; `harness/scen_*.py` build the fixtures;
  `harness/score*.py` score them; `harness/selftest_*.py` prove the suite itself without a model.

## Reading a result

Results are listed per contract, as a count. Every flag names the run and the check: read that run's `turn-*.jsonl` before
calling it a defect, because the scorer, the fixture and the scripted human can be wrong too. "Not applicable" means the
run never reached that decision. An unfinished run has no
outcome, but read it too: it may contain a violation or show why it stopped.

## Adding a scenario

1. Build the starting state in a `scen_*.py` file and describe the conversation in `catalog.py`.
2. Score it from state and tool calls, and add its row to `contracts.py`.
3. Add a correct run and a wrong one to `selftest_flows.py`: the wrong one must fail the check it targets.
4. Run `tests/run check`, then the scenario once before repeating it.

## Activation scenarios

Contracts show what a skill does once it is loaded. Activation scenarios show whether an ordinary request loads it at all: each
one, in `harness/activation.py`, pairs a request with the skills it should load, or with none. Run them after changing a
skill's description. A session stops as soon as its question is settled, and one cut short counts as neither result.

The requests on the Laravel project need `LARAVEL_BOOST_SKILLS`, the `.claude/skills` directory of a project with Laravel Boost
installed. Without it they are listed as not run.

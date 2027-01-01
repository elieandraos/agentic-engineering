# Sage's self-tests

**Does Sage itself work?** These tests cover the tool: its commands, its simulated GitHub, and how it reads and reports runs. They use no
AI. `./sage check` runs them with the suite's checks, and `./sage check engine` runs them alone.

They say nothing about the skills. The tests for those are in the [test suite](../../../tests/README.md).

## What belongs here?

| File | What it protects |
|---|---|
| `selftest_cli.py` | What the commands print, and that help never starts anything |
| `selftest_gh.py` | The simulated GitHub, and a session from start to end |
| `selftest_concurrency.py` | That agents using the simulated GitHub at the same moment lose nothing |
| `selftest_repositories.py` | That inherited Git variables never lead a command to another repository |
| `selftest_settings.py` | That the computer's Git settings change no test project, with or without kept fingerprints |
| `selftest_usage.py` | That nothing starts unless the account's own usage is known and within the limits |
| `selftest_talk.py` | A session kept in one Claude process, and what came back after a compaction |
| `selftest_probe.py` | Whether loading a skill is recognized |
| `selftest_reads.py` | Whether reading a rule file is recognized |
| `selftest_exposure.py` | Which skill files a run was really shown, and how surely |
| `selftest_coverage.py` | What coverage claims, and that recording never replaces a result |
| `selftest_snapshots.py` | That nothing starts, is scored or is recorded on a snapshot of the skills that changed |
| `selftest_identity.py` | That each kind of change since a result has its own effect, and that a session counts once |
| `selftest_restore.py` | Runs restored from a backup |
| `stub_claude` | The script that plays Claude in sessions, also for the suite's checks |

## When do I change it?

When you change Sage. A new test file must also be listed in `engine()`, in [`check.py`](../check.py), or it never runs. If it
starts a program that not every system has, such as `jq`, add it to `NEEDS` there: without it, the check then says that it couldn't run.

## An example

Someone restores a backup, but the snapshot of the skills is missing. Scoring that run would give a wrong answer without saying so.
`selftest_restore.py` builds such a run and expects Sage to refuse it and leave no score behind.

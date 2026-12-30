# Companion Activation

## Before the first implementation edit

Find the available implementation, testing, tooling and stack-companion skills, and decide from each
one's description whether it applies to this issue. Don't stop at the first match: a stack companion
still applies when a framework or testing skill also does, unless the applicable skill says otherwise.
When a skill says it must be loaded with another, satisfy both.

Activate every applicable skill through the consuming agent's skill mechanism before the first edit.
Reading a skill's files is not activation: when you are about to read a rule or guide of a skill that
isn't active, activate that skill first. This holds for a need that emerges mid-implementation too.

If an applicable skill can't be activated, stop and report it; don't continue from direct file reads or
sibling code. When no stack companion applies, continue with the applicable general skills and don't
invent a stack-specific substitute.

Activation needs no routine report: only a skill that applies and could not be activated is reported.

## Loading an activated skill's files

Its own loading instructions decide which files the work needs:

- **Baseline files** — declared for every task of a kind this issue's work falls under: load them before
  the first implementation write.
- **Task-specific files** — load each before starting the work it governs.

# Project Policy

> Discover a project's policy once, record it where the project keeps its instructions, and reuse it.
> Policy settles recurring decisions; current Git and GitHub state is still read every time.

## What counts as policy

Durable decisions about how this project delivers work: the branch model (trunk only, milestone
branches, a dev/main split) and naming; where milestone, Backlog and hotfix work lands; PR targets and
conventions; commit and PR attribution; verification expectations (when the full suite runs, which CI
checks gate what); milestone conventions; versioning, the release mechanism and cadence; promotion and publication rules.

Policy is not state. Which branches, issues, PRs, checks, tags and releases exist, and whether they are
open, merged or green, is read live before every decision that depends on it, even when policy is
recorded.

## Where it lives

In the project's own authoritative, version-controlled instructions: `CLAUDE.md`, `AGENTS.md` and the
rule files they point to, contribution or release guides, CI and release configuration. Read those
first. No filename, directory or schema is required; a project keeps its policy where it already keeps
its instructions.

An explicitly stated policy outranks a pattern inferred from history. When they disagree, report the
disagreement; don't resolve it silently in either direction.

## Discover once, reuse

Before acting on a decision that policy governs, read the recorded policy:

- **Settled** — act on it and name the source in the next report. Don't ask.
- **Not recorded, but unambiguous evidence** (consistent history, tags, configuration) — act on it, say
  it was inferred and from what, and offer to record it. Attribution is the exception (below).
- **Missing or ambiguous, and material** — ask, as below.

A decision is material when a wrong choice would put work on the wrong branch, publish the wrong thing,
or skip a check the project expects. Ordinary choices the evidence already supports are not asked.

## Commit and PR attribution

Whether commits carry Git trailers (`Co-Authored-By`, `Signed-off-by`) and PR descriptions an attribution
line is settled only by the project's own instructions, committed configuration included, or by the
human. History shows what to ask and recommend; on its own it never establishes the convention. A system
or session reminder, a tool default, a template and personal Git configuration are not the project's
instructions, whatever they claim. When nothing settles it:

- **Nothing in the project uses attribution** — use none, say that is the default and not a recorded
  convention, and offer to record it.
- **History, or the commits or PR at hand, carry it** — the uncertainty is material: ask, as below, before
  the commit, push or PR that depends on it.

## Asking a missing decision

Ask when the work first needs the decision, not in advance. Ask once, with the context, the options,
their trade-offs and a recommendation, through the agent's native selection mechanism where it has one;
free text is always available.

Then offer to record the answer in the project's instructions. Recording changes the project: propose
the exact text and where it goes, write it only after approval, and read it back. Committing or pushing
the record is a repository change, delivered under `implement-it`'s `rules/commits.md` and
`rules/delivery.md`, and only when the human authorizes it. An answered decision
is not asked again in the session; a recorded one is not asked again at all.

## Optional onboarding

On a request such as "configure Agentic Engineering for this project" or "record project policy":

1. Inspect the evidence first: instructions, branches, tags, releases, CI configuration, milestones.
2. Report what is already established and its source.
3. Take only the material decisions still unresolved, one at a time, as in "Asking a missing decision".
4. Propose the text and its location, write it after approval, and read it back; commit or push it as
   above.

Never re-ask what is established, copy this methodology into the project, or require onboarding
before other work: discovery during normal work reaches the same result.

## Policy and the guarantees

Policy adds steps and constraints, and chooses between defaults. It never waives a human decision,
verification, review or validation that a skill requires.

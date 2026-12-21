# review-it

Independently callable implementation review for a worktree, branch, or PR — a clean result,
verified findings, or an inconclusive result with explicit limitations, never a fix applied on the
spot.

## When to use it

- A branch, PR, or set of local changes needs an implementation-assurance review.
- [`implement-it`](../implement-it/) needs the engineering review, clean or resolved, before it asks the
  human for implementation approval — including a full or delta re-review after a later change.
- `implement-it` is performing a human-authorized delivery correction and needs the same review.

No prior `implement-it` session and no `plan-it`-authored issue are required — a standalone branch
or PR opened outside this ecosystem is a valid, ordinary target.

## Boring prompts

```shell
"Review this branch before I open a PR."
"Review PR #42."
"Review my current uncommitted changes."
```

## What normally happens

1. Establish the review target, comparison baseline, intended scope, available evidence, the content
   identity, and a manifest assigning every changed path a review method — asking the human only when
   an unresolved ambiguity would materially change the review.
2. Discover applicable project instructions and, where installed and relevant, a stack companion —
   never required; its absence skips only its own custom rules, not applicable framework checks
   otherwise supported by project instructions, configuration, or established usage.
3. Run the ten-category checklist (requirements compliance, correctness and edge cases, security,
   data integrity, likely regressions, architectural fit, maintainability, project/stack convention
   compliance, test adequacy, accidental scope expansion) on code, test and configuration paths,
   skipping only what genuinely doesn't apply. A change to persisted or shared state, to a public
   contract or what an environment needs, or to test infrastructure also gets the deeper checks in
   `rules/surfaces.md`. Documentation paths get `document-it`'s review method.
4. Verify every candidate finding against concrete evidence — source inspection, or a diagnostic
   command's actual output — before reporting it. A defect the change introduces, exposes, or
   worsens is a finding; an unrelated older defect is a brief observation.
5. Report compactly: the outcome (`Clean`, `Findings remain`, or `Inconclusive`), the reviewed identity,
   mode and context, coverage computed from the manifest, confirmed findings ordered by consequence,
   what was verified versus supplied by others, and the material limitations.

## Ownership

Owns independently callable implementation review, including the documentation paths of a reviewed change. Implementing a
correction stays with [`implement-it`](../implement-it/), through its own entry contract; guide
review stays with [`document-it`](../document-it/); issue-definition and dependency review stay with
[`plan-it`](../plan-it/); investigation discipline and plan-synthesis review stay with
[`lab-it`](../lab-it/); commit planning stays with `implement-it`. A review is an engineering
assessment: it never grants authorization, and every decision it informs stays a human approval.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill review-it
```

See [`SKILL.md`](SKILL.md) for the complete operational contract.

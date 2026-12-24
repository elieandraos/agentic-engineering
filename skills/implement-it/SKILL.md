---
name: implement-it
description: "Implements approved GitHub issues and delivers their work: branch and dependency readiness, code, verification, engineering review, semantic commits, push and issue closure. Use to implement or start an issue, or several in parallel; to commit, push or close an issue's work, including work that already exists in a fresh session (uncommitted changes, or local commits to push) and a bare 'commit and push' when the conversation or the changes belong to an issue; to verify it; to see what's next in a milestone; or to make a human-authorized delivery correction handed back from `ship-it`. Also use to configure Agentic Engineering for this project or record project policy. Not for committing or pushing changes that belong to no issue, deciding what work should exist (`plan-it`), or pull requests, CI investigation, milestone closure and releases (`ship-it`). Framework conventions come from the stack companion it loads."
---

# implement-it

## What this skill is

`implement-it` is the implementation stage of the Agentic Engineering pipeline. It starts from any
approved, implementation-ready GitHub issue — whether `plan-it` drafted it or it already existed
some other way — and carries that single issue's work through verified Git/GitHub implementation,
ending at issue closure and the next-execution recommendation. It also accepts an explicitly
human-authorized delivery correction handed to it directly by `ship-it`, which requires no issue to
exist at all (see "Delivery corrections" below).

## Pipeline position

`lab-it → plan-it → implement-it → ship-it`

This skill intentionally begins only once an issue is approved, or a delivery correction is
explicitly authorized — it never decides what work should exist. It hands off to `ship-it` once a
milestone genuinely has zero open issues remaining, not merely an empty dependency-ready set (open
issues can all be blocked without the milestone being done — `rules/delivery.md`'s "What's next"), or
once it has performed a correction `ship-it` hands back.

## What it owns

- Readiness, before the first edit: the branch the project's policy puts the issue on, its dependencies,
  and pre-existing work in the checkout, which stays untouched.
- Companion activation: determining which available stack, implementation, testing, and tooling skills apply before implementation begins, and activating all applicable companions rather than treating the first matching skill as sufficient.
- Performing the approved implementation itself.
- Applying project conventions and applicable implementation/testing/tooling skills, and loading an
  applicable custom stack companion when one is available.
- Routing the engineering review: every changed path to `review-it` or `document-it`'s review, once
  verification and the full-suite decision are settled, in this session or a fresh context.
- The mandatory **implementation approval**, the human decision that also authorizes commit and push.
- Commit planning, as an internal responsibility: shown to the human only on request or for a material
  unresolved decision.
- Evidence: binding verification, review and authorization to the content identity they apply to, reusing
  what still holds and renewing only what doesn't.
- Verification, including blast-radius checks and the regression-baseline treatment of pre-existing
  lint/format/static debt.
- Semantic commits built from the approved content, with the commit context kept while engineering.
- Authorized push validated against the remote, and issue closure — intentionally before the milestone's
  PR merges.
- Consequences of the delivered work for other open issues, and authorized updates to them.
- Dependency-ready recalculation and the next-execution recommendation.
- The authorized fix itself for an in-flight delivery correction `ship-it` hands back (see
  "Delivery corrections" below), using the same lifecycle.

## What it does not own

- Deciding what work should exist.
- Defining or scoping milestones.
- Application or framework implementation conventions — a stack companion, when one applies, owns
  those; this skill performs the work using them.
- Independent implementation review — `review-it` owns the checklist and the finding; this skill
  invokes it and fixes what it finds.
- Investigating or explaining a delivery/CI failure, and securing the human's authorization for a
  correction (`ship-it`'s job) — this skill performs the correction only once that human
  authorization has actually been given and `ship-it` hands the fix off.
- Pull requests, CI investigation, milestone closure and releases (`ship-it`).
- Deployment automation.

A custom stack companion is optional, used when available and not required for every
implementation. Technology-specific knowledge — commands, branch-naming conventions, framework
idioms — belongs entirely to that companion or to project instructions, never hardcoded here.

## Entry contract

For ordinary implementation work, accept any GitHub issue that meets the structural and content
quality bar `plan-it`'s issue conventions and issue review define, and that carries
the human's approval to implement it — regardless of whether `plan-it` drafted it or it was authored
some other way. What matters for entry is that it meets that bar and is approved, not who wrote it;
do not recreate or replan an issue that already meets it merely because `plan-it` didn't produce it.
For a single named issue, complete only that issue's authorized lifecycle (implementation through
closure and the next-execution recommendation); this does not by itself authorize continuing into another
issue, or into milestone delivery. For a milestone request, manage progress issue by issue, per
"Milestone progression" below.

An authorized delivery correction (see "Delivery corrections" below) is a separate entry route with
a different prerequisite: it requires the human's explicit authorization, not an approved issue, and
stays available whether or not an issue is open, or was ever created for that scope at all.

## Milestone progression

After each issue closes — or when the human asks what's next in a milestone — recompute the
dependency-ready set and recommend the next execution shape (`rules/delivery.md`'s "What's next"). A
recommendation is not authorization: wait for the human's selection before implementing another issue.
Only a milestone with zero open issues leads to recommending `ship-it`'s next capability the project's
policy puts there, normally the milestone's PR readiness.

## Delivery corrections

When `ship-it` finds the root cause of a CI failure, proposes a bounded correction within
already-approved scope, and the human explicitly authorizes it, `ship-it` hands the correction to this
skill. Accept this entry only once that human authorization actually accompanies the handoff —
`ship-it`'s own determination that a fix stays in scope is necessary but never sufficient by itself.
Once accepted, perform the correction through this same lifecycle — targeted and blast-radius
verification, the full-suite decision, the engineering review of the delta, commit construction, and
push to the PR's branch (`rules/delivery.md`) — whether or not the original issue is still open. When
the authorization covers commit and push, it is the implementation approval within its scope, and
material scope expansion, a new decision, risk outside it or an unresolved assurance failure stops for
the human (`rules/approval.md`'s "An authorized bounded delivery correction"). This route needs no open
issue, never reopens a closed one, and is separate from genuinely new scope, which still goes through
`plan-it`'s discovered-work intake. Once the correction is pushed, `ship-it` resumes monitoring CI.

## Composition

- When the human requests pair programming, activate `pair-it` if available. Its collaborative
  checkpoints supplement this lifecycle; they do not replace verification, review or the human decisions below.

- Git and GitHub are intentional core substrate for this methodology, not an abstraction to be
  swapped out.
- This skill composes with whatever implementation, testing, and tooling skills the consuming
  project's stack requires, loaded alongside it.
- Stack-specific knowledge does not belong in this skill.
- This skill routes each change's engineering review to `review-it` and, for documentation, to
  `document-it`'s review — independently callable capabilities, not procedures this skill duplicates. It
  fixes what they find; they never fix anything themselves.

## Activation

Trigger on requests shaped like:

- `implement issue {xxx}`
- `implement issues {xxx} and {yyy} in parallel`
- `commit issue {xxx}` / `push issue {xxx}`
- `close issue {xxx}`
- `what's next in milestone {name}`
- an authorized delivery correction handed back from `ship-it`
- `configure Agentic Engineering for this project` / `record project policy` (`shared/project-policy.md`'s
  "Optional onboarding")

## Lifecycle

```
readiness: branch (policy) + dependencies + pre-existing work (rules/readiness.md)
  → companion activation → implement, keeping the commit context (below); until stop 1 settles the full
    suite, run only the tests of what changed and its consumers, by name, however fast the whole suite is
  → read rules/verification.md and rules/evidence.md in full, before the first test run or the decision
    that none is needed
  → targeted + blast-radius verification
  → stop 1: full-suite decision — only when the issue, project policy, the human or the change's reach
    has not already settled it (rules/verification.md)
  → full suite (if chosen) ‖ engineering review (rules/review.md)
  → stop 2: implementation approval — approve the implementation, commit and push (rules/approval.md)
      a change asked for here, however small → verification → delta review through `review-it`, or
      `document-it` for documentation (rules/review.md) → stop 2 again
  → commits → trailer checks → push → remote validation (rules/commits.md, rules/delivery.md)
  → stop 3: closure decision → close and validate → consequences for other issues → what's next
```

Before each stop, commit, push and closure, recompute the content identity and reuse the evidence that
still applies to it (`rules/evidence.md`). Only the three stops wait for the human: `review-it`'s report
is input to stop 2, not a place to end the turn — consume it and continue in the same turn to the
implementation approval, or to fixing its findings. Read each rule file in full when its point of need
arrives — not an excerpt; a partial read can miss the step that governs the boundary being crossed.
After a compaction, read the current step's rule file again before acting: a summary of a rule is not the
rule. Checking a change yourself is never its review.

### Commit context

While implementing, keep a short running record of the implementation decisions as you make them: for
each, a one-sentence *why*, the paths it changes, the tests that prove it, and what it depends on; one
line when the change is one decision. It lives in the session (and in a worker's handoff), never in a
file, and after a compaction or in a fresh session it is rebuilt from the diff. Commits are built from it
(`rules/commits.md`).

### Starting from any point

Each operation can be called on its own, in a fresh session or after an interruption. It starts from the
current Git and GitHub state and the evidence recorded in the session, establishes what it needs, and
never infers verification, review or approval from the work's existence, a commit message or remote
presence:

| Request | Establishes first | Then |
|---|---|---|
| implement #N | readiness | the whole lifecycle |
| implement #N and #M in parallel, or continue such a wave | readiness; what each worktree already holds | the wave (`rules/parallel.md`) |
| commit / push #N, work complete | readiness of the branch; then the verification and review the content lacks — read `rules/approval.md`'s "When the human already asked to deliver existing work" before the first check | delivers as requested; a change to the content needs the implementation approval (`rules/approval.md`) |
| commit / push, no issue named | whether the work belongs to an issue: the conversation, the branch's policy, the changes against its open issues, `Refs` in unpushed commits | an issue's work: as the matching row, with the issue stated. No issue's work: an ordinary Git operation — do exactly what was asked, without this lifecycle, keeping the trailer check (`rules/commits.md`) |
| push the commits for #N | the unpushed range and its range trailer check (`rules/delivery.md`; a failing commit through `rules/history-repair.md`) | pushes what is already committed, running no tests for it, and validates the remote; reports any verification or review not established |
| close #N | the issue's commits on the remote | closes and validates, running no tests for it — the request is the closure decision — then consequences and what's next |
| what's next | milestone state through REST | report and recommendation only |

## Rules

- `readiness.md` — before the first edit: the branch from the project's policy (act when established, ask
  when not, trunk only where allowed, never switch silently), dependency readiness, recording
  pre-existing work so it stays untouched.
- `evidence.md` — content identity (the working tree's Git tree, excluding pre-existing work, equal to the
  final commit's tree when commits are built from verified content), what each kind of evidence applies
  to, when it holds, when it is stale, approval after a material change, recovery after compaction or in a
  fresh session, and why answered human decisions persist. Consult at the first verification result and
  before every boundary.
- `companion-activation.md` — before the first implementation edit: activate every applicable
  implementation, testing, tooling and stack-companion skill through the skill mechanism, load the files
  they declare for this work, and stop when an applicable skill can't be activated.
- `verification.md` — verification scope: required targeted and blast-radius verification; the full-suite
  decision, settled from the issue, project policy, the human or the change's reach before it is ever
  asked; cache/TIA/replay distinctions; and runtime evidence. Consult once the implementation is complete.
- `review.md` — the engineering review: routing every changed path by surface, invoking `review-it`, the
  review context, consuming the result, and delta re-review after a change; consult once required
  verification is complete.
- `approval.md` — the **implementation approval**: when to ask, the report and the single question that
  authorizes commit and push, a request to deliver existing work, when the commit plan is shown, approval
  validity by identity before commit and push, and the conditions that always warrant a stop; consult
  once the review is consumed.
- `commits.md` — the commit plan built from the commit context (decisions, tests with behavior,
  dependency and activation order), building commits (index-only by default, by path or hunk; unrelated
  work untouched and the final tree equal to the approved identity, always), verifying intermediate commit
  states in a temporary worktree, messages and `Refs #N`, the project's trailer convention and its
  mechanical check after every commit. Consult after the implementation approval, before the first commit.
- `history-repair.md` — only when a commit that already exists must change (a failed trailer check, a
  correction that belongs in a local commit): confirming it is unpublished, amending the last commit's
  message, rebuilding an earlier commit with its tree and author preserved, and what a published commit
  gets instead.
- `delivery.md` — authoritative GitHub reads, push (range trailer check, authorization, plain push,
  validation against the remote), the closure decision and validated closure, consequences for other
  issues and authorized updates, and what's next. Consult once commits exist, and for any close, push or
  what's-next request.
- `parallel.md` — several issues engineered at once on the human's request: eligibility and worktrees, the
  worker contract and handoff, integrating into one candidate, wave-level decisions, per-issue delivery,
  recovery and cleanup. Read before starting or continuing a wave, and by a worker before it starts.

Shared guidance, identical in every skill that carries it:

- `shared/project-policy.md` — what counts as project policy, where it lives, discovering it once and
  reusing it, asking a missing material decision, recording it with approval, and optional onboarding.
- `shared/writing.md` — the editorial philosophy and the purpose of each delivery artifact: commits,
  closing comments, cross-issue technical notes.

> Detailed operational behavior lives in `rules/*.md`.

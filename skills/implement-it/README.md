# implement-it

Take an approved GitHub issue from implementation through verified commits and closure.

## When to use it

- Implementing, committing, verifying, or closing an approved issue.
- Checking what's next in a milestone, including after an issue closes.
- Performing a delivery correction that the human has explicitly authorized and [`ship-it`](../ship-it/) has handed back.

It is the implementation stage of `Lab -> Plan -> Implement -> Review -> Ship` and handles one approved
issue at a time.

When the human has explicitly authorized concurrent execution of more than one dependency-ready issue
in the same milestone, each concurrent worker still owns exactly one issue's lifecycle above — its own
temporary branch, its own verification and `review-it`. The only change from the single-issue case: the
human's regression-verification decision is coordinated once for the whole wave instead of once per
issue, and approved issues converge back onto the shared milestone branch afterward, without ever
skipping push readiness or issue closure. This coordination does not turn `implement-it` into an
orchestrator — every issue's lifecycle and every approval stay exactly as they are for a single issue.

### Single issue vs. authorized parallel wave

```text
Single issue

Implement
  → targeted + blast-radius verification
  → full-suite decision (human, only when not already settled)
  → engineering review (review-it; document-it for documentation)
  → implementation approval (human; covers commit and push)
  → commit planning (internal)
  → commits
  → push
  → close
```

```text
Authorized parallel wave

Worker A ─┐
Worker B ─┼→ implement + focused verification + review-it
Worker C ─┘
               ↓
          candidate-ready
               ↓
      one combined run/skip decision
               ↓
     implementation approval
               ↓
   commit planning (internal)
               ↓
        authorized commits
               ↓
     sequential convergence
               ↓
       normal push + closure
```

Each worker still owns one issue, still runs its own focused verification and `review-it`, and never
asks its own full-suite question. The implementation approval stays explicit and per-worker, and commits
stay per-issue. Only the regression-verification decision and the final convergence
step are shared across the wave — everything else is the same single-issue lifecycle shown on the left,
run once per worker.

## Boring prompts

```shell
"Implement issue #42."
"Commit the approved work for issue #42."
"Close issue #42."
"What's next in this milestone?"
```

When the human requests pair programming, [`pair-it`](../pair-it/) adds collaborative checkpoints
inside implementation without replacing the review and delivery lifecycle.

## What normally happens

1. Establish readiness: the branch the project's policy selects (asking only when the policy doesn't settle it), closed dependencies, and any pre-existing work in the checkout, which is left untouched. Then enumerate applicable skills, activate every applicable skill through the consuming agent's skill mechanism, and report the activation checkpoint before writing code.
2. Implement and verify the issue's scope.
3. Route the engineering review: [`review-it`](../review-it/) for code, tests and configuration, `document-it`'s review for documentation — each path once. Fix findings within scope and re-review only what changed.
4. Ask for the implementation approval, including an `Activated skills:` line. One answer approves the implementation and authorizes commit and push; the commit plan is derived internally and shown only on request or for an unresolved decision.
5. Build coherent commits from the approved content, with tests traveling with the behavior they prove; verify intermediate commit states in a temporary worktree; mechanically verify each actual committed message with a literal command (not a self-reported check) immediately after creating it, re-verify the whole unpushed range before push, push once authorized, and validate the result against the remote.
6. Close the issue on the human's decision, only once its commits are on the remote, and report — or, when authorized, record — what the delivered work changes for other open issues.
7. Recompute the milestone's dependency-ready set and recommend the next execution shape — normally one issue, or a safe concurrent subset for explicit human authorization — or, once zero open issues
   remain, hand off to [`ship-it`](../ship-it/).

Verification always requires targeted proof before the engineering review. The full regression suite is a human
choice at the issue boundary — asked only when the issue, project policy or the human hasn't already settled it. Standalone Backlog/trunk
work is normally a good reason to recommend running it; an active phase milestone can reasonably defer it
when targeted verification is strong and the human deliberately chooses to skip it.

## Ownership

Performs the approved implementation itself. Project context supplies repository and domain conventions;
an applicable stack companion supplies technology-specific implementation knowledge. Deciding what work
should exist belongs to `plan-it`; implementation review belongs to `review-it`; milestone PR readiness,
PR creation, and release belong to `ship-it`.

A specific-issue request ends after that issue's own lifecycle — completing one issue is never by itself
authorization to continue into another issue or into milestone delivery.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill implement-it
```

See [`SKILL.md`](SKILL.md) for the complete operational contract.

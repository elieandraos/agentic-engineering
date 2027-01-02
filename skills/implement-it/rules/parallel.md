# Parallel Waves

## Principle

> Engineer several issues at once; deliver them as if one after another. Workers engineer, each on one
> issue. This session integrates, reviews, asks and delivers. A wave changes who works when, never what an
> issue's verification, review, approval, commits or closure require.

Everything not stated here follows the ordinary rules.

## Starting

- **Authorization.** The human's request to run named issues in parallel, or their choice of a concurrent
  subset you recommended. Never start a wave on your own initiative. A question about whether issues can run
  in parallel is not that request, even when it says how the workers should run: answer with the eligible
  issues and the plan, and ask before creating a worktree or starting a worker.
- **Eligible issues** are dependency-ready, belong on the same branch, and are independent enough to be
  engineered without each other's result. Leave out an issue that isn't and say why; when a single issue
  remains, use the ordinary lifecycle. When issues mostly change the same code, recommend doing them in
  sequence and ask.
- **Readiness once for the wave** (`rules/readiness.md`). Unrelated uncommitted work in the checkout does
  not prevent a wave: record it and leave it alone. When an issue is likely to change a file that holds
  such work, or that work could affect what its verification proves, hold back that issue alone: create no
  worktree or worker for it, name the file and ask how to proceed. Until the answer it counts as blocked
  ("Decisions" below). The other issues of the request go on without waiting for it, each in its worktree
  even when only one is left, unless they need its result.
- **One worktree per issue**, created by this session from the branch's current commit:
  `git worktree add --detach <path> <commit>`. Record that commit as the worker's base. The runtime's own
  worktree isolation can start from another branch, so don't rely on it. Use the location and setup
  project knowledge gives for a fresh checkout; otherwise a Git-ignored directory inside the repository
  (`git check-ignore <path>` confirms it). Under Claude Code, inside `.claude/` use only
  `.claude/worktrees/issue-<N>`: it refuses a worker's file edits elsewhere in that folder. Dependencies
  must resolve inside the worktree: a linked directory can silently load the main checkout's code.
- **One background subagent per issue.** Its brief holds only the issue number, the worktree path, the base
  commit, facts the issue lacks, and the instruction to activate `implement-it` and follow this file's
  "Worker contract". Never restate or change the contract in the brief or a later message. Keep each
  worker's agent ID with its issue, worktree and base: it is how you resume that worker, also after a
  compaction.

Act on each handoff as it arrives; don't poll, and don't wait for the slowest worker to integrate and
review the others.

## Worker contract

You engineer one issue in one worktree, then hand it over. Read `rules/verification.md` and
`rules/evidence.md`, and keep the commit context (`SKILL.md`'s "Commit context"), as the ordinary
lifecycle does.

- **Stay in the worktree.** Start every command with `cd <path> &&` (the directory resets between commands)
  and use absolute paths under it for file edits. Before the first edit, `git rev-parse --show-toplevel HEAD`
  must print your path and base; otherwise stop and report. A test result counts only when it ran there.
- **Do:** activate companions, implement the issue, keep its commit context, run targeted and blast-radius
  verification and the code-quality checks.
- **Never:** commit, stage (`git add -N` included), switch or create a branch, push, or change GitHub; use
  the stash, which every worktree shares; touch the main checkout, another worktree, or shared services and
  data; test a combination with another issue's work, even in a temporary copy; ask the
  full-suite question, request the engineering review or ask for approval. Those belong to the parent.
- **A decision only the human can make:** stop, leave the work in place, and hand it over as the open
  question with the options and your recommendation.

End with the handoff as your final message, and nothing else:

- issue, worktree path, base commit, and **complete** or **blocked**;
- content identity (`rules/evidence.md`) and the paths changed;
- verification: the commands, results, identity and conditions;
- consumers traced, and any side effect integration needs (a migration, a build, a service);
- the commit context; open questions.

A correction arrives as a message: make it in the same worktree, renew the verification it can affect, and
hand over again.

## Integrating a handoff

The candidate is the branch's commit plus the integrated issues, held uncommitted in the main checkout where
the human can inspect it.

1. **Check the handoff.** Recompute the identity in the worktree; it must match, with `HEAD` still at the
   base. A handoff is a report: evidence that doesn't match its identity is renewed, not assumed.
2. **Compute the new candidate tree** without touching any checkout. Worktrees share one object database, so
   the identity is enough. Start from the branch commit's tree and fold in each integrated issue in order:

   ```
   git merge-tree --write-tree --merge-base=<worker base> <candidate tree> <worker identity>
   ```

   Exit 0 prints the new tree. Exit 1 means a conflict, and nothing has changed. Where Git lacks this form,
   build the same tree in a temporary worktree by applying each issue's binary diff with `git apply -3`.
3. **Check for overlap** with pre-existing work: `git diff --name-only <old tree> <new tree>` must list none
   of its paths. If it does, stop and ask.
4. **Update the checkout:** `git diff --binary <old tree> <new tree> | git apply`. The checkout's identity,
   excluding pre-existing work, must then equal the new candidate tree.
5. **Verify the combination:** this issue's tests, and those of the integrated issues and consumers it can
   affect. A clean merge is not proof that the issues work together. The final candidate's combined
   verification covers every integrated issue. Don't repeat what is already proven: when the new tree equals
   the worker's identity (the first issue on an unmoved branch), its evidence holds; and when several handoffs
   are waiting, fold them one by one and verify the result once.
6. **Review the issue** (`rules/review.md`), with `git diff <old tree> <new tree>` as the target and the issue
   as scope. This session did not write the change but has read its handoff: report the context that way,
   never as independent. Use a fresh context when `rules/review.md` calls for one.

**A conflict** whose two sides can clearly both be kept is resolved here, then verified and reviewed as a
change to both issues; the resolved tree is the candidate. When keeping both needs a decision, ask.

**A finding, a failed combination or a requested change** goes to the issue's worker: resume it with the
evidence. When it can't be resumed, start a new worker in the same worktree. It proves its correction in its
own worktree, with a test that reproduces the other issue's behavior when that matters; verifying the
combination again is yours. Then recompute the candidate with the new identity and renew verification and
review for the delta only.

**Side effects.** This session alone runs what the combination needs in the shared environment. Run what
project instructions already authorize; ask before anything that changes local data or is hard to undo.
Before an issue leaves the candidate, undo its effects while its code is still present, then recompute the
candidate without it.

## Decisions

- **Full suite:** one decision for the wave, at the final candidate (`rules/verification.md`). Until it is
  settled, run tests by name only, however fast the whole suite is: in a worktree, on a combination, and when
  recovering.
- **Implementation approval:** asked once, when every issue that isn't blocked is integrated, verified and
  reviewed, or earlier when the human asks. A blocked issue never holds up the others: put its question to
  the human as soon as it arrives, and list it as not included. The report (`rules/approval.md`) gives each
  issue its own outcome, verification, review and the `Reviewed` line of each of its reviews, copied from
  the reviewer's result, and the question names the issues, so each can be approved, changed or rejected on
  its own. A later request gives the whole report again, because the human decides from that message alone:
  beside the line of the new review, repeat the line of every earlier review that still counts
  (`rules/approval.md`), for every issue the question names. "Still holds" doesn't replace it. An unqualified
  approval covers the issues the question names. A change the human asks for instead goes to the issue's
  worker, and `review-it` reviews its delta before you ask again, however small it is and also after a
  compaction; checking it yourself is not that review. End the question with that promise, because after a
  compaction it can be all that is left of this file: "If you ask for a change instead, however small, I'll
  send it to that issue's worker and run `review-it` on it before asking again, with the `Reviewed` lines of
  every issue I ask about."
- **Closure:** asked once the commits are on the remote, naming each issue; each is decided separately.

## Delivering

1. **Selected content.** Recompute the tree from the branch commit and the approved issues only. When it
   differs from a tree already verified, verify that combination in a temporary worktree before committing.
   Approved issues stay approved when that verification passes; a failure goes back to the human.
2. **Commits, issue by issue,** on the branch, in dependency order (`rules/commits.md`). Each issue's last
   commit must have the tree of the branch commit plus the issues delivered so far. `git read-tree <tree>`
   loads it into the index without touching the checkout; when the index holds pre-existing staged work,
   stage the paths instead. Reuse evidence for a boundary whose tree was already verified, such as the first
   issue's when its base is unchanged, and the final one; verify the others as intermediate commits.
3. **Afterwards** `HEAD^{tree}` equals the selected tree, and what remains changed in the checkout is exactly
   the pre-existing work and the issues not delivered.
4. Push once, validate, then ask about closure (`rules/delivery.md`).

## Recovering

In a fresh session, or when the record is lost, `git worktree list` shows the wave's worktrees. For each,
recompute the identity and compare it with its base, the branch and the checkout. Content alone proves no
verification, review or approval: establish what is missing (`rules/evidence.md`) with named tests, never the
whole suite, rebuild the commit context from the diff, and give unfinished work to a new worker in the same
worktree.

## Cleaning up

Remove a worktree (`git worktree remove`) only when its identity's changes are all in the delivered commits,
or the human discards them. A blocked or rejected issue's worktree stays, and the final report names it.
Never remove a worktree this wave didn't create.

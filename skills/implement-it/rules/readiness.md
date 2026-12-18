# Readiness

## Principle

> Start an issue only on the branch the project's policy puts it on, only once its dependencies are
> closed, and only after recording what in the checkout is not this issue's work. Act on what is
> established; ask about what is not; never switch branches or move work silently.

Readiness runs once, before the first edit. It reads the current state rather than assuming it.

## Branch

### Find the policy

Read the project's recorded branch and delivery policy before choosing a branch: project instructions
(`CLAUDE.md`, `AGENTS.md`, rule directories they point to), contribution guides, the applicable stack
companion, and durable project knowledge. Discover the trunk branch from the repository rather than
assuming a name. The project's policy overrides the defaults below wherever they differ.

Defaults, used only where the project records nothing:

- **Backlog or hotfix issue** (no delivery milestone, or a persistent catch-all milestone as `plan-it`'s
  `rules/issue-conventions.md` classifies it): worked on the trunk branch.
- **Delivery milestone issue**: every issue in the milestone shares one milestone branch, cut from the
  trunk.

### Decide

- **Established** — policy or an existing milestone branch names the branch, or the path it gives is
  unambiguous (for example, a stated pattern such as `backlog/<number>-<slug>`). Use it: switch to it
  if it exists, or create it from the up-to-date base the policy names. Say which branch and why in your
  next message; this is acting on a recorded decision, not a question.
- **Not established** — no policy and no branch settle it (a milestone with no branch yet and no naming
  convention), or the policy is ambiguous for this issue. Recommend a branch and its base, and ask
  before creating or switching. Do not edit anything until it is answered. Derive the name from what the
  milestone or issue is; observed name patterns are examples, not a taxonomy.
- **Trunk work** happens only where the policy, or the default when there is no policy, allows it. When
  the checked-out branch is not the one readiness selects, never implement on it.

Switching branches never touches unrelated work: carry it over only when Git does so without conflict,
and stop and ask if a switch would overwrite, conflict with, or require setting aside uncommitted work.

The branch selected here is the push target (`rules/delivery.md`). Push a newly created branch with
upstream tracking; never push to a branch readiness did not select.

### Parallel workers

When the human has explicitly authorized running several dependency-ready issues of one milestone
concurrently, each worker gets a temporary issue branch cut from the confirmed milestone branch, which
stays the convergence target. Converging approved worker commits onto it, one at a time, is normal
progression, not a new permission question; stop only for a real conflict, unexpected drift of the
milestone tip, a stale approval, or an ambiguous target. Convergence never skips any delivery step for
that issue.

## Dependencies

Read the issue's dependencies the way the project's issue convention records them (`plan-it` owns that
convention; never assume a syntax), and read each dependency's state directly by number
(`rules/delivery.md`'s "Reading GitHub state"). An issue is ready when every issue it depends on is
closed.

When a dependency is still open, do not start: report what the issue waits on and stop, recommending
what to do instead (usually the blocking issue). Proceed with a blocked issue only on the human's
explicit instruction to do so.

## Unrelated work in the checkout

Before the first edit, record the starting state: `git status --porcelain` and the current `HEAD`. Every
path already modified, staged or untracked is pre-existing work, not this issue's, unless reliable
provenance shows otherwise (the session's own record, an explicit human statement).

- Leave pre-existing work exactly as found: never commit, stage, stash, reset, discard, reformat or
  "clean up" it.
- Exclude its paths from the issue's content identity (`rules/evidence.md`), its review manifest
  (`rules/review.md`) and its commits (`rules/commits.md`). Mention it once, briefly, in the next report.
- When the issue must change a file that already holds pre-existing changes, or the pre-existing work
  could affect what the issue's verification proves (it is code the tests load), say so and ask how to
  proceed before editing that file or relying on that verification.

Ask only when unresolved provenance would materially affect safe continuation; never invent ownership.

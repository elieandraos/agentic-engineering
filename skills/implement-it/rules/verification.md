# Verification

## Principle

> Verify the property that matters at the boundary being crossed, once per content identity. Match the
> strength of the check to the claim, and do not repeat a check whose evidence still applies.

This rule owns verification scope and the full-suite decision. Evidence identity and reuse live in
`rules/evidence.md`; review gates in `rules/review-gates.md`; commit boundaries in
`rules/commit-boundaries.md`; the specialized isolation, activation-ordering, reconstruction and
worktree-preservation procedures in their own rules.

## Discover the project's verification tools

Do not prescribe a test runner, formatter, linter or static analyzer. Discover from the consuming
project, its stack skills, configuration, scripts, CI and established usage:

- targeted test commands and the full regression command;
- formatter, linter and static-analysis commands and any reliable scoped modes;
- any cache, replay or impact-analysis behavior that can make a green result less than a fresh execution.

The project owns the commands; technology-specific commands belong in project or stack knowledge. When
the project exposes a canonical full-suite command — a script that sets the runner's flags and
environment — use it rather than reconstructing a runner invocation, which can prove a different claim
or cost far more.

## Starting state

Where a result could be masked by local state — generated files, retained build output, dependency
drift, caches or impact-analysis state, environment flags — check that boundary before trusting the
result. This is proportional: do not manufacture a fresh clone, reinstall or cache purge unless the
change is actually exposed to that risk.

Distinguish this task's changes from pre-existing worktree content before modifying or verifying
anything. Use reliable provenance: the session's recorded starting state, reflog evidence for committed
history, or an explicit human statement. Ask when unresolved provenance would materially affect safe
continuation. Never invent ownership or discard unrelated work.

When a dependency change only installs through a local bypass or compatibility override that the
delivery boundary does not normally use, treat that as a reproducibility problem and verify with the
project's actual strict delivery mechanism. A project-wide override that is itself the delivery
mechanism is fine.

## Required verification before Review implementation

Once the approved implementation is complete:

1. **Targeted verification.** Run the project's targeted checks for the changed behavior at the narrowest
   reliable scope that proves it. Required whenever the project has a meaningful targeted mode.
2. **Blast-radius verification.** Identify the consumers of what changed — callers, renderers,
   exporters, reports, persisted formats, configuration readers — and run the tests that cover those
   consumers, by name. A change to shared behavior is not proven by the tests of the module that changed.
   Blast-radius verification is never the full suite: running the whole suite is the full-suite decision
   below, and a discretionary one is asked, however cheap the suite is.
3. **Code-quality checks** at their narrowest reliable scope. Pre-existing unrelated formatter, linter
   or static-analysis violations are tolerated debt; the question is whether this change introduces new
   ones. This never weakens test pass/fail semantics.
4. Inspect the results for failures, warnings or limitations that affect the claim, and record the
   content identity they ran at (`rules/evidence.md`).

A change that no test, build or runtime path can read — documentation only, confirmed from the changed
paths — needs no test run; say so rather than running tests for appearance.

## The full-suite decision

Whether to run the full regression suite for the issue is decided once per issue, before review. First
establish whether it is already decided; ask only when it is genuinely discretionary.

**Already established — act on it, do not ask:**

- the issue's Acceptance Criteria or Tests require a full-suite run, or a passing full suite;
- project policy requires it before commits or delivery (project instructions, a stack companion,
  durable project knowledge) — or explicitly allows skipping it for this kind of work;
- the human already stated a choice for this issue, or a standing instruction that covers it;
- the change cannot affect any test (see above): no full suite applies.

State which source established the decision in the Review implementation report.

**Discretionary — ask once (stop 1).** When none of the above settles it, do not run the full suite;
present the choice briefly after targeted and blast-radius verification and before review:

- **Run full suite now.** Recommended for standalone trunk/Backlog work, broad or risky surfaces, or
  when targeted coverage leaves meaningful uncertainty.
- **Skip full suite for this issue.** Reasonable for a low-risk issue inside an active phase milestone
  with strong targeted and blast-radius evidence.

Present the suite's current cost from an existing measurement, or say it is unknown; do not run the
suite to measure it. Cost informs the recommendation; the human makes the choice.

Once decided, the decision persists for the issue (`rules/evidence.md`'s "Human decisions persist"). A
run uses the project's genuine full-regression mode — uncached and complete when the default mode uses
impact analysis, caching or replay. A skip is reported as a skip; targeted results are never described
as full-regression proof. A full-suite result is evidence of regression coverage, not authorization.

When the full suite is run, it can run concurrently with review: both apply to the same identity.

### Concurrent workers in a parallel wave

A worker in a human-authorized concurrent wave (`rules/sequencing.md`'s "Parallel workers in a
delivery/phase milestone") does not make the full-suite decision. Final regression verification belongs
to the wave's combined candidate state, decided once for the wave after every participating worker has
reached this point — a human-controlled run-or-skip choice, never asked separately of each worker. A
successful combined run and an explicit wave-level skip both satisfy it. This does not change the
decision for a single worker running alone.

## Review implementation evidence

Review implementation requires, all at the presented identity:

- approved scope implemented;
- targeted, blast-radius and code-quality verification complete;
- `review-it` clean, or findings fixed, re-verified and re-reviewed;
- the full-suite decision and its source, with the result if run — or, for a concurrent worker, the
  wave's combined-verification decision in its place.

When user-facing behavior warrants runtime evidence beyond the automated checks, offer a proportionate
runtime check of the affected paths and say which paths remain unobserved. It is optional, complements
automated tests and proves only what it exercised. A runtime check that the approved scope requires is
part of the issue's required verification, not this offer.

## Verification while building commits

Evidence for the approved identity carries into the commits built from it (`rules/evidence.md`):

- **The final commit.** When its tree equals the verified identity, its verification is already
  established. Do not re-run tests for it.
- **Intermediate commits.** When the approved content is split across several commits, verify each
  intermediate state at the narrowest reliable scope that proves its behavior — it is content no earlier
  check ran at. Do not reflexively run the full suite per commit.
- **Content changed after verification.** Renew verification for what the change can affect before
  committing (`rules/evidence.md`'s "Deciding what still holds"). If a full suite was chosen and the
  change can affect it, the earlier result no longer proves the final state; when that matters, ask
  again whether to run it. Never silently convert a skip into a run, or a run into a skip.

## Cache, replay and impact-analysis results are not fresh-execution proof

A green command can be freshly executed, impact-selected, or replayed from cache. At a boundary that
claims a fresh full regression, use the project's uncached/full mode when available and state what
actually ran. A cached or impact-selected tally is not evidence that the complete suite executed.

## Isolation verification: deliberate escalation

Use isolation verification only when the correctness of an intermediate committed state itself needs
proof — history reconstruction, activation-sensitive ordering, or another case where an intermediate
commit cannot safely be inferred from working-tree verification. It is intentionally expensive and is not
triggered merely because an issue has several commits. See `isolation-verification.md` and
`worktree-preservation.md`; `commit-reconstruction.md` can mandate it for its own trigger.

## Runtime activation and commit ordering

Before finalizing commit order, check whether any commit changes configuration, feature flags or other
runtime activation gates that affect what the tests exercise. Only when an effect is found, load
`activation-ordering.md`.

## Do / Don't

**Do**
- Run targeted and blast-radius verification before Review implementation, and record the identity.
- Settle the full-suite decision from the issue, project policy, the human's instructions or the change's
  reach before asking; ask only when it is genuinely discretionary, and name its source.
- Reuse verification whose identity and conditions still match, including for the final commit.
- Discover the project's real tooling, and use its canonical full-suite command.
- Distinguish fresh execution from cache, replay and impact selection.
- Preserve unrelated worktree content using reliable provenance.

**Don't**
- Ask a full-suite question the issue, project policy or the human has already answered.
- Run the full suite on your own when the decision is discretionary, including as "blast radius" or
  because it is cheap.
- Re-run tests at commit or push time on content already verified at that identity.
- Treat targeted tests as full-regression proof, or the tests of a changed module as proof for its consumers.
- Treat a human's skip as an error, or silently override it.
- Run tests for a documentation-only change merely to show activity.
- Manufacture full clones, reinstalls or cache purges without evidence of exposure to that risk.
- Reach for isolation verification merely because an issue has several commits.

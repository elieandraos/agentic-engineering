# Verification

## Principle

> Verify the property that matters at the boundary being crossed, once per content identity. Match the
> strength of the check to the claim, and do not repeat a check whose evidence still applies.

This rule owns verification scope and the full-suite decision. Evidence identity and reuse live in
`rules/evidence.md`; the engineering review in `rules/review.md`; the implementation approval in
`rules/approval.md`; verifying commit states in `rules/commits.md`.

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

Pre-existing work in the checkout is recorded and kept out of the issue before the first edit
(`rules/readiness.md`).

When a dependency change only installs through a local bypass or compatibility override that the
delivery boundary does not normally use, treat that as a reproducibility problem and verify with the
project's actual strict delivery mechanism. A project-wide override that is itself the delivery
mechanism is fine.

## Required verification before the engineering review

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

State which source established the decision in the implementation approval report.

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

A worker in a human-authorized concurrent wave (`rules/readiness.md`'s "Parallel workers") does not
make the full-suite decision. Final regression verification belongs to the wave's combined candidate
state, decided once for the wave after every participating worker has reached this point — a
human-controlled run-or-skip choice, never asked separately of each worker. A successful combined run and
an explicit wave-level skip both satisfy it. This does not change the
decision for a single worker running alone.

## Runtime evidence

When user-facing behavior warrants runtime evidence beyond the automated checks, offer a proportionate
runtime check of the affected paths and say which paths remain unobserved. It is optional, complements
automated tests and proves only what it exercised. A runtime check that the approved scope requires is
part of the issue's required verification, not this offer.

## Verification while building commits

Commits built from verified content reuse its evidence; only intermediate states no check ran at need a
run (`rules/commits.md`'s "Verifying commit states"). If content changed after verification, renew
verification for what the change can affect before committing (`rules/evidence.md`'s "Deciding what still
holds"). If a full suite was chosen and the change can affect it, the earlier result no longer proves the
final state; when that matters, ask again whether to run it. Never silently convert a skip into a run, or a
run into a skip.

## Cache, replay and impact-analysis results are not fresh-execution proof

A green command can be freshly executed, impact-selected, or replayed from cache. At a boundary that
claims a fresh full regression, use the project's uncached/full mode when available and state what
actually ran. A cached or impact-selected tally is not evidence that the complete suite executed.

## Do / Don't

**Do**
- Run targeted and blast-radius verification before the engineering review, and record the identity.
- Settle the full-suite decision from the issue, project policy, the human's instructions or the change's
  reach before asking; ask only when it is genuinely discretionary, and name its source.
- Reuse verification whose identity and conditions still match, including for the final commit.
- Discover the project's real tooling, and use its canonical full-suite command.
- Distinguish fresh execution from cache, replay and impact selection.

**Don't**
- Ask a full-suite question the issue, project policy or the human has already answered.
- Run the full suite on your own when the decision is discretionary, including as "blast radius" or
  because it is cheap.
- Re-run tests at commit or push time on content already verified at that identity.
- Treat targeted tests as full-regression proof, or the tests of a changed module as proof for its consumers.
- Treat a human's skip as an error, or silently override it.
- Run tests for a documentation-only change merely to show activity.
- Manufacture full clones, reinstalls or cache purges without evidence of exposure to that risk.
- Run the full suite per commit merely because an issue has several commits.

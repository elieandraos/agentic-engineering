# Empirical investigation findings

> **Status:** evidence record for the v2.6.6 refinement of `lab-it` and `audit-it`. It records what one
> project's measured investigations taught, and where each lesson lives. It is not a validation record,
> so no contract row was added to [`test-contracts.md`](test-contracts.md).

## Evidence

One consuming project ran a security and optimization milestone: eleven `lab-it` investigations into
database plans, read paths, delivery and background work, followed by implementation and acceptance
benchmarks. A separate benchmark repository held the harness, the datasets and every checkpoint.
Several investigations ended with no change. The owner reviewed every conclusion.

Sources: the consuming project's Security & Optimization milestone (milestone 70, branch
`engineering/foundation`, PR #759, released in v0.28.1), its `docs/engineering/performance.md` and
`docs/engineering/benchmarks/` reports, and the private `useOrbit-bench` repository's
`docs/methodology.md` and checkpoints (Baseline, After integrity, After database optimization, After
application optimization).

## Established guidance

These lessons recurred within the project, and several were caught only at owner review. The
measurement method already existed in `audit-it`'s database checks, but `lab-it`, which ran every
investigation, did not reach it. `lab-it` now carries a conditional passage that applies only when a
conclusion rests on measurements.

| Lesson | Evidence | Now owned by |
|---|---|---|
| Test the suspected cause before comparing alternatives | One investigation confirmed a repeated conversion cost first, then cut the fallback's non-database time by 93%. A memory exhaustion was first blamed on where it surfaced; the cause was per-request growth. A regression explanation carried in from an earlier investigation was wrong: the cause was an added `LIMIT 1` (51 → 15 ms), not the optimizer feature blamed before | `lab-it` |
| Use data the system's own workflows can produce | A baseline passed every relational integrity check yet held impossible states, such as deleted customers with active records. It was found by an error after a cleanup removed a filter that hid them, then re-recorded behind a workflow gate | `lab-it`; `audit-it` database checks |
| Measure the data shape that drives the cost | A provisionally approved design tied its alternative on a high-cardinality dataset (100 vs 98 ms), and the same test found a semantic defect in it. A grouped rewrite regressed at high cardinality (248 → 475 ms). A query plan changed with surrounding tenants' data volume (+27% database time) while the measured tenant's data stayed identical | `lab-it`; `audit-it` already covered distribution |
| Keep conditions comparable | An instrumentation profile matched the plain profile on one heavy page but inflated small pages' database time by up to 21%. A host calibration ran on the schema under test, so it could not compare hosts across the schema change | `lab-it` |
| Discard measurements whose conditions failed | The host slept during timed runs three times, twice in ad-hoc lab loops outside the harness that already guarded against it. A lab loop timed its own queries. A crashed run left partial data. Run-to-run variation was about 7%; the variation between visits within a run was 0–3% | `lab-it` |
| Confirm equivalent results before comparing cost | Exhaustive date sweeps, byte-identical responses and dataset fingerprints accompanied every accepted change | `audit-it` already covered it; now also `lab-it` |
| Keep measurements, estimates and observations distinct | The owner corrected four conclusions: an extrapolation stated as a limit, a lock expiry described as a timeout, an observation stated as a bound, and workstation results read as capacity | `lab-it`; `document-it` already covered documentation |

## Already covered and followed

- **Fewer queries is not the measure.** A single-statement variant was the slowest at the largest
  tier. Boost's `laravel-best-practices` covers it: "Measure two simple queries against one complex
  query".
- **Choosing most of the gain at the least complexity** (82–84% of the gain at about a third of the
  diff), and keeping shared definitions over gains of about 3%. The stack's Engineering judgment
  covers this. The first recommendation favored the larger gain until cardinality evidence corrected
  it, which was an execution issue.
- **Documenting a correct locking mechanism instead of a fragile fix** for a 14 ms wait: the stack's
  proportionate safeguards.
- **No change with revisit conditions** as a conclusion: `lab-it`'s verified answer and `audit-it`'s
  deferral.

## Research candidates

These are not adopted. They need evidence from another project.

- Prefer expressive ORM retrieval, and use an explicit read projection only where measured gains
  justify the maintenance cost. Two instances: a follow-up list (178 → 11 ms) and a date computation.
  The stack's existing Engineering judgment is considered sufficient.
- A predicate that is redundant for correctness can still steer the query planner. Removing one
  multiplied the rows read by six. A storage-level change fixed the root cause better than restoring
  the predicate.
- Compare work that does not depend on the machine, such as plans, page reads and query counts, before
  runtime. After a storage change, rows examined rose 10% while page reads fell 82%.
- Lock inventory: run each real write inside an outer transaction and read the engine's lock tables.
  Used twice, and engine-specific.

## Project-specific

The benchmark harness, its profiles, host guards, workflow gate and checkpoint method stay in the
project's engineering documentation and its benchmark repository. So do its database design decisions,
such as a tenant-clustered primary key and the ORM save-key override that avoided a gap lock under it.

## Confidence

Repeated in one project, not yet Portable. The `lab-it` passage is not yet validated by a blind run.

# Surface-Specific Checks

## When to consult this file

Read this file in full when `rules/checklist.md` finds that the reviewed change has one of these
surfaces, and apply the sections for the surfaces it has. Each section deepens one checklist
category; report its result under that category.

## Persisted and shared state

For Data integrity. For a schema migration or data-shape change: confirm it is reversible, or that
its irreversibility is deliberate and stated; check defaults and backfill against existing rows, not
only new ones. For a concurrent-write or shared-state path: check for race conditions, a missing lock
or transaction boundary, or a non-atomic read-modify-write where correctness requires atomicity.
Confirm the change cannot silently drop, truncate, or overwrite existing data.

## Compatibility and deployment

For Likely regressions. Report the compatibility and deployment consequences the change creates:

- existing clients, persisted data, or public contracts that the change stops accepting or alters;
- the order in which migrations, configuration, and code must reach an environment, and
  environment configuration the change newly requires.

## Test infrastructure

For Test adequacy. When the change modifies test infrastructure — runner configuration, the base test
case or global bootstrap, test scripts, coverage settings, or the CI test job — verify the properties
that specific change could affect, scaled to it:

- **Execution completeness** — the run executes the complete suite, with no filtering, selection,
  or replay, including when an environment variable could switch selection on. A matching test
  count is not sufficient proof: a replayed or impact-selected run can report the full count.
  Confirm from the runner's own output and configuration that every test executed.
- **Isolation** — state the change introduces (a cached snapshot, a static resolver, a shared
  directory) cannot carry from one test into another, in one process or across parallel processes.
- **Coverage enforcement** — a changed coverage minimum is proven to fail below its threshold, not
  only to pass above it.
- **Assertion preservation** — no test was deleted, skipped, or weakened to make the change pass.

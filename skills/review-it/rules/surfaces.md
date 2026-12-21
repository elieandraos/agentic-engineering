# Surface-Specific Checks

## When to consult this file

From `rules/checklist.md`, only when the reviewed change has the surface a section names. Read that
section in full before reporting its category's result. A category with no applicable section is fully
covered by the checklist.

## Persisted and shared state

For a schema migration or data-shape change: confirm it is reversible, or that its irreversibility
is deliberate and stated; check defaults and backfill against existing rows, not only new ones. For
a concurrent-write or shared-state path: check for race conditions, a missing lock or transaction
boundary, or a non-atomic read-modify-write where correctness requires atomicity. Confirm the change
cannot silently drop, truncate, or overwrite existing data.

## Compatibility and deployment

Include compatibility and deployment consequences where the change creates them:

- existing clients, persisted data, or public contracts that the change stops accepting or alters;
- the order in which migrations, configuration, and code must reach an environment, and
  environment configuration the change newly requires.

## Abstractions and layers

Before reporting an abstraction or layer of indirection as unnecessary, run this thought
experiment: if the layer were removed or inlined at its call sites, would that remove complexity,
or would it spread a validation rule, a derivation, or an invariant back across every caller? A
layer whose removal spreads that knowledge is doing real work; that result supports retaining it.

A single current caller or a thin wrapper is a fact, not a defect. Some single-caller layers
deliberately isolate a boundary the project has established — a repository pattern, a framework
seam, or a documented architectural layer. Report a finding only when the layer's continued
existence has a demonstrated cost attributable to the layer itself: duplication it introduces,
navigation or maintenance overhead it imposes, or an adjacent change it makes harder today.

## Test infrastructure

When the change modifies test infrastructure — runner configuration, the base test case or global
bootstrap, test scripts, coverage settings, or the CI test job — verify the properties that
specific change could affect, scaled to it:

- **Execution completeness** — the run executes the complete suite, with no filtering, selection,
  or replay, including when an environment variable could switch selection on. A matching test
  count is not sufficient proof: a replayed or impact-selected run can report the full count.
  Confirm from the runner's own output and configuration that every test executed.
- **Isolation** — state the change introduces (a cached snapshot, a static resolver, a shared
  directory) cannot carry from one test into another, in one process or across parallel processes.
- **Coverage enforcement** — a changed coverage minimum is proven to fail below its threshold, not
  only to pass above it.
- **Assertion preservation** — no test was deleted, skipped, or weakened to make the change pass.

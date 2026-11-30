# Test Ownership

`testing-best-practices` owns the layer-ownership principle: the class a request calls owns its complete
matrix, and the endpoint test keeps only what proves the wiring. This file specializes that principle
into this stack's concrete classes — where each class's test lives and what it owns — and adds the
wiring exception nested, route-bound, and pivot endpoints need.

The locations below follow this stack's test layout, which overrides Boost's mirror-the-class-path
layout: every framework-dependent test lives under `tests/Feature`, grouped by the owning application
area, and HTTP tests stay per endpoint (see `test-layout.md`).

## Ownership

| Class | Test location | Owns |
|---|---|---|
| Action | `tests/Feature/Actions/{Domain}/{Verb}{Model}ActionTest.php` | Complete mutation behavior: defaults, transaction outcome, audit fields, slug/derivation rules, branches, dispatched side effects |
| Policy | `tests/Feature/Policies/{Model}PolicyTest.php` | The complete permission matrix, asserted directly via `$user->can()`/`$user->cannot()` |
| Filter | `tests/Feature/Filters/{Model}FilterTest.php` | The complete filter-method matrix plus boundary cases, exercised directly against a real query — no HTTP |
| Sorter | `tests/Feature/Sorts/{Model}SortTest.php` | The complete sort-column matrix plus tie-breaking behavior, exercised directly — no HTTP |
| Resource | `tests/Feature/Resources/{Model}ResourceTest.php` | Non-trivial project-defined transformations and conditional-field behavior — not every field, only the ones with real logic |
| Model | `tests/Feature/Models/{Model}Test.php` | Project-owned behavior, scopes, and relationship constraints whose failure would materially affect application behavior — not Laravel, Pest, or Inertia internals, and not every cast/relationship/scope merely because it exists |
| Shared validation rules | `tests/Feature/{Area}/`, beside the rules' owning area | Meaningful behavior and boundary conditions of rules reused by several requests or Actions, exercised directly through `Validator::make()` — not every framework rule. HTTP tests keep representative wiring and message coverage; a custom rule class also follows `custom-validation-rules.md`'s malformed-input testing |
| Support class | `tests/Feature/Support/` or `tests/Unit/Support/`, by the `test-layout.md` boundary | Its own behavior, when that behavior is independent of its consumers and their tests don't already prove it adequately |
| HTTP (Controller) | `tests/Feature/Http/{Domain}/{Endpoint}Test.php` | Public endpoint behavior: authentication, authorization wiring, validation, route-model and controller-to-Action wiring, response status, redirects, flash messages, and the Inertia component/prop contract — proven with representative cases, not a lower layer's complete matrix |

## Test shared behavior at its owner

Test behavior inherited from a shared base class at that shared owner once, then keep concrete-class tests
for their own search fields, boundaries, and overrides. For example, test generic empty/unknown-filter
handling in the shared query-filter tests and test each concrete filter's specific behavior in its own
suite. Retain representative integration coverage where a caller's wiring could fail independently.

For a shared engine with type-specific layers, test the shared behavior and execution paths once
through a representative type, and keep that type's name out of the shared tests' names. Each other
type receives coverage at its own seams: validation, persistence, request wiring, presentation, and any
behavior that differs from the shared flow. These seams are a minimum, not a limit. For example, when
card and bank-transfer payments share one checkout engine, test the engine's shared flow once through
card payments in tests named for the flow rather than for cards; bank transfers keep their own
validation, persistence, request-wiring, and presentation tests.

## Exact persisted values

Use `assertDatabaseHas()` rather than existence alone when a test must prove an exact persisted value —
for example after a mutation that derives or transforms a field — or a specific persisted association
needed to prove endpoint wiring (see the wiring exception below).

## No redundancy across layers

This overrides the instruction in Boost's `endpoint-tests.md` to assert both the response and the
persisted state in the endpoint test, for endpoints that delegate their mutation to an Action. The
Action test owns persisted state; the HTTP test keeps the response contract and the minimal identity
needed to prove wiring (below). Reason: one owner per matrix. A repeated persistence assertion doubles
maintenance without detecting a distinct defect, consistent with Boost's own rule to keep each test
that can detect a distinct defect.

If an Action test already proves a value was persisted correctly, the HTTP test for the same endpoint
does not repeat that assertion — it proves the HTTP contract (status, redirect, flash, prop shape)
instead. The same applies to a Filter or Sorter already proven directly against a query: an HTTP test
for that index endpoint does not re-prove the filter matrix, only that the endpoint passes the request
through to it.

A lower-layer test that proves correct behavior given correct arguments does not prove the controller
supplied those arguments. For a nested, route-model-bound, or pivot endpoint, an HTTP test may — and
sometimes must — retain one minimal persisted-state or association assertion proving the endpoint wired
the correct route-bound model, parent/child relationship, authenticated actor, tenant, or pivot pair into
the Action. A global `assertDatabaseCount()` is not sufficient for this: it passes just as well when the
wrong parent, child, actor, tenant, or pivot pair was wired in, as long as the row count matches. Keep only
the identity or association needed to prove wiring — not the Action test's full field, derivation, audit,
branching, or side-effect matrix already covered there. A higher-layer assertion is redundant only when it
proves nothing beyond what the lower layer already proves.

For example, on an endpoint that attaches a member to a team through a pivot table: the Action test owns
the complete attach mutation behavior, including the transaction outcome, any derived pivot fields, and
dispatched side effects. The HTTP test retains the exact pivot pair —
`assertDatabaseHas('team_user', ['team_id' => $team->id, 'user_id' => $user->id])` — to prove the
endpoint wired the correct team and user into the Action, but omits any other mapped field the Action
test already covers.

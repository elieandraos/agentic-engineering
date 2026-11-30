# Test Layout

Where tests live and how the suite is wired: the `tests/Unit`/`tests/Feature` boundary, the
`tests/Pest.php` binding, HTTP test files, test helper placement, and namespace-free test files.
`test-ownership.md` maps each class to its test location.

## Unit vs. Feature — classify by execution boundary

This specializes Boost's "unit test only for logic that does not use the framework" into a layout, and
overrides Boost's mirror-the-class-path file placement: a framework-dependent class's test lives under
`tests/Feature`, even when its class is not an HTTP concern.

- **`tests/Unit`** — genuinely isolated only: no Laravel application boot, no database or factories, no
  service container, no Laravel facades. A plain enum, a plain value object, or any class with no
  framework dependency belongs here.
- **`tests/Feature`** — anything that boots Laravel or uses the database. This includes Action, Policy,
  Filter, Sorter, Resource, and Model tests in this stack, since they typically use factories, the
  database, or Laravel's container — not only HTTP tests. Mirror the owning application area inside
  `Feature` only where useful (`Http`, `Actions`, `Policies`, `Filters`, `Sorts`, `Resources`, `Models`)
  — do not force a category a feature has nothing to put in.

## Binding `tests/Pest.php` to the boundary

A directory name does not establish the boundary; the binding in `tests/Pest.php` does. Bind the
project's Laravel `TestCase` and its database-refresh trait to `Feature` only. Genuinely isolated `Unit`
tests receive no Laravel `TestCase` binding and fall back to Pest's default test case.

```php
pest()->extend(Tests\TestCase::class)
    ->use(RefreshDatabase::class)
    ->in('Feature');
```

The refresh trait shown is illustrative; the project chooses it (see `test-execution.md` before
changing it). Binding the Laravel `TestCase` to `Unit` without a refresh trait does not make those tests
isolated: `Illuminate\Foundation\Testing\TestCase` boots the application in `setUp()` regardless.

Check the actual binding before treating a test under `tests/Unit` as isolated. When a suite still binds
the Laravel `TestCase` to `Unit`, move its framework-dependent tests to `Feature` before narrowing the
binding; narrowing first breaks the tests that still depend on it.

## Preserve endpoint-oriented HTTP test files

This overrides Boost's one-file-per-class layout with `describe()` groups: endpoint files keep each
endpoint's cases easy to find and keep files small.

Keep one Pest file per HTTP endpoint or closely related group (`IndexTest.php`, `ShowTest.php`,
`StoreTest.php`, `UpdateTest.php`, `DestroyTest.php`, and any custom-action endpoint's own file) inside
`tests/Feature/Http/{Domain}/`. Do not force every controller's tests into one oversized
`{Controller}Test.php` file merely for consolidation.

## Test helper placement

Place a helper where its reach is:

- A function in the test file for scenario-specific setup. Pest test-file functions are global, so
  helper names must be unique across the suite or loading fails with "Cannot redeclare".
- A small shared function in `tests/Pest.php` when several files repeat the same step.
- A focused, cohesive utility class in `tests/Support`.
- A `TestCase` method when the helper needs the test instance.

Pest also loads `tests/Helpers.php` and `tests/Helpers/` automatically; they are valid alternatives to
`tests/Pest.php` for shared functions; un-namespaced functions there are global too, so the
suite-unique naming above applies. Prefer these locations over Composer
`autoload-dev` `files` entries, which load on every development autoload, not only in tests.

Keep scenario-specific variation in the test: don't add flags or branches to a shared helper to serve
one scenario. A payload builder's per-test overrides (see `test-design.md`) are not such a branch.

## Global classes in namespace-free test files

Pest test files usually declare no namespace. In such a file, `use LogicException;` for a global class
has no effect and makes PHP emit a warning. The parallel runner turns that warning into an error and
aborts before any test runs. Reference global classes without an import.

## Capability gating

Pest TIA (a core Pest 5 feature) and optional Pest plugins follow Boost's rule to use only the test tools
the project installs. For TIA's tradeoffs and how full-suite and CI runs switch it off, see
`test-execution.md`.

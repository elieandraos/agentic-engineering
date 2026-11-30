# Factories & Seeders

Conventions for generating realistic fake data in model factories, and for structuring dev-only seeders,
so seeded or demo data looks plausible rather than merely structurally valid.

## Derive dependent fields from one source of truth

Do not randomize two fields independently when they have a real-world relationship. Pick the field that
drives the relationship first, then derive the other(s) from it.

✅
```php
'gender' => fake()->randomElement(Gender::cases())->value,
'first_name' => fn (array $attributes) => fake()->firstName($attributes['gender']), // Faker's firstName() accepts 'male'|'female'
```

❌
```php
'first_name' => fake()->firstName(), // gender-agnostic
'gender' => fake()->randomElement(Gender::cases())->value, // picked independently — can mismatch
```

The same principle applies to any dependent pair — for example a region field constraining which
sub-areas are valid: pick the parent value first, then constrain the child's `randomElement()` to the
set that's valid for it, rather than randomizing both from unrelated pools.

The goal is application validity, not only plausibility: default factory output should satisfy the
cross-attribute invariants the application enforces on that record (a valid enum combination, a
type-specific detail record matching its parent's type). Keep invalid combinations for explicit test
states or overrides. This does not make a factory responsible for every Form Request rule or workflow
precondition — request-only input and multi-step business states stay with the tests that need them.

Randomized attributes must also preserve the factory's default state — the one its definition or the
project documents. A date range for an active record must not reach past its expiry, and a value that
drives a status must not cross into another lifecycle state. Bound such values so the default can't
drift, and reach other states through named states; otherwise tests relying on the default fail
intermittently, depending on what Faker draws.

A local variable computed at the top of `definition()` goes stale when a `state()` or `create([...])`
override replaces the driving field. When a dependent value must follow an overridable field, use a
closure attribute — Laravel evaluates it against the final merged attributes:

✅
```php
'region' => fake()->randomElement(Region::cases())->value,
'sub_area' => fn (array $attributes) => fake()->randomElement(
    SubArea::validFor(Region::from($attributes['region'])),
),
```

❌ *(`Area::factory()->create(['region' => Region::North->value])` keeps a sub-area picked for the old region)*
```php
$region = fake()->randomElement(Region::cases());

'region' => $region->value,
'sub_area' => fake()->randomElement(SubArea::validFor($region)),
```

The closure receives the raw merged value, not the model-cast one — whatever the definition or override
supplied. Keep that value in one form (here the backing value, matching the `->value` convention in the
parent-state example below) so the closure can normalize it reliably.

## Keep random unique values out of fixture-owned identities

When a factory draws a unique attribute from a small, finite pool (ISO codes, fixed slugs) and a
deterministic seeder or fixture also owns specific values from that pool, exclude those values from the
factory's default pool. Don't rely on probability or `fake()->unique()` — `unique()` tracks only values
Faker generated, not rows a seeder inserted. Which values are reserved is the consuming project's
knowledge, not this skill's.

## Build emails from the generated name

Prefer an email derived from the same generated name over Faker's random `safeEmail()`/`freeEmail()`,
rotating across a small pool of realistic domains instead of one hardcoded domain:

```php
// declared after first_name/last_name, so it receives their final resolved values
'email' => fn (array $attributes) => Str::slug($attributes['first_name'], '_').'_'
    .Str::slug($attributes['last_name'], '_').'@'
    .fake()->randomElement(['gmail.com', 'outlook.com', 'yahoo.com', 'hotmail.com', 'icloud.com']),
```

## Chain date fields chronologically

When a factory sets multiple date fields, don't randomize each independently within its own range — a
later date should be derived from, or bounded by, an earlier date, so a seeded record can never describe
an impossible timeline.

✅ *(the later date's range is bounded by the earlier date's final value)*
```php
'hired_at' => fake()->dateTimeBetween('-5 years', 'now'),
'probation_ends_at' => fn (array $attributes) => fake()->dateTimeBetween(
    $attributes['hired_at'],
    Carbon::parse($attributes['hired_at'])->addMonths(3),
),
```

❌
```php
'hired_at' => fake()->dateTimeBetween('-5 years', 'now'),
'probation_ends_at' => fake()->dateTimeBetween('-3 months'), // independent range, no relation to hired_at
```

As in "Derive dependent fields" above, the closure reads the final merged `hired_at`, so an override
such as `create(['hired_at' => '2020-01-01'])` still produces a consistent timeline.

## Relationship scoping: custom state vs. built-in `for()`

When a relationship-scoping array literal repeats across tests, extract a named factory state — but only
when the foreign-key value must be *derived* from another model, not copied directly from one already in
scope.

✅ *(derived — the `Department` isn't in scope, only the `Employee`)*
```php
public function reportingTo(Employee $manager): static
{
    return $this->state(fn (array $attributes): array => [
        'department_id' => $manager->department_id,
    ]);
}
```

When the related model is already in scope, use Eloquent's built-in `for()` binding
(`Employee::factory()->for($department)->create()`) instead of a custom state. Reserve a custom state for
a genuinely derived value.

When introducing a new state for a repeated pattern, replace every existing call site across the test
suite, not only new ones going forward.

## Avoid recursive parent states in child factories

When a parent factory state creates a required child/detail record through `afterCreating()`, don't
have the child factory create its parent by calling that same parent state. The parent state will run
again and create another child, causing recursive factory creation and, for a unique 1:1 child
relationship, a constraint collision.

✅ *(use the base parent factory plus explicit state when the child needs a type-specific parent)*
```php
return $this->for(
    Order::factory()->state(['type' => OrderType::Wholesale->value])
)->create();
```

❌
```php
return $this->for(Order::factory()->wholesale())->create();
```

Use the base parent factory plus `state(...)` (or another non-side-effecting parent configuration) when
constructing the parent from a child factory. Reserve the side-effecting parent state for callers that
actually want the complete parent-plus-child graph.

## `make()` still creates nested parents

`make()` does not guarantee nothing is persisted: a nested factory attribute (`'team_id' =>
Team::factory()`) is resolved with `create()`, so the parent is written to the current connection. Use
`withoutParents()`, or `recycle()` with an existing parent, when a new parent must not be created.

## Seeder structure

- One seeder per concern or model — don't inline unrelated model creation into `DatabaseSeeder` itself.
- Environment gating (`app()->environment('local')`) lives once in `DatabaseSeeder`, wrapping the
  dev-only `$this->call(...)` calls — not repeated inside each individual seeder.
- A seeder that depends on another seeder's data looks it up by a known identity or an existing
  relationship (for example `Department::query()->where('slug', 'engineering')->firstOrFail()` or
  `$team->projects()`), not by arbitrary first-row selection or fragile `callWith()` parameters.

## Demo seeders

Demo seeders demonstrate the application; feature tests verify it. Prefer intentional business
scenarios over broad combinatorial generation: set the attributes that define each scenario explicitly,
randomize the descriptive data, and create the records each scenario needs where appropriate. Choose
dates that suit the scenario, using the application clock (`now()`) and the relevant timezone where it
matters.

In a multi-tenant application, target the intended tenant explicitly and restore or clear any tenant
context the seeder establishes (see `global-scope-tenancy.md`).

Keep seeder tests focused on the important scenarios, any applicable environment gating, and, where
practical, that seeded business records satisfy the application's validation. Whether seeding is
fresh-only or repeatable is a project decision.

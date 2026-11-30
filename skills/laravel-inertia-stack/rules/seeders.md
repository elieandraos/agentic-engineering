# Seeders

Structure for dev-only and demo seeders. Realistic attribute generation belongs to the factories the
seeders call (see `factories.md`).

## Structure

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

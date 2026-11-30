---
name: laravel-inertia-stack
description: "Companion conventions for a Laravel + InertiaJS + Vue 3 + Pest stack, loaded alongside Laravel Boost's laravel-best-practices and testing-best-practices skills — never a replacement for them. Activate for Laravel, Inertia, or Pest work on this stack — always alongside the matching Boost skill(s), never alone. See the routing table inside for the specific capabilities covered."
---

# laravel-inertia-stack

Personal companion conventions for Laravel + InertiaJS + Vue 3 + Pest. Laravel Boost's
`laravel-best-practices` and `testing-best-practices` are the first-party baseline for general Laravel
and Pest, and `inertia-vue-development` is the reference for Inertia/Vue client-side patterns. Load this
skill alongside the matching Boost skill(s), never as a substitute for them. If a task needs a Boost
skill this installation doesn't have, say so explicitly and treat this skill as an incomplete companion
for that area rather than improvising the missing baseline.

## Relationship to Boost

Each convention here relates to Boost in one of three ways:

- **Extends** — covers a topic Boost does not address.
- **Specializes** — turns a Boost principle into a concrete shape for this stack.
- **Overrides** — deliberately chooses a different default than Boost. The rule file that owns an
  override says so in one sentence and states this stack's position.

Mechanical framework explanation Boost already covers is not repeated here.

## Precedence and adoption

- An established project convention takes precedence over this skill, including conventions recorded in
  project instruction or rule files.
- This skill's conventions are the defaults where the project has no established position — for
  example, in a fresh application.
- Introduce a conditional pattern (filters/sorters, tenancy rules, testing macros, templates) when a
  feature first needs it. Do not scaffold it in advance.
- Starter-kit and package-contract code keeps the shape its framework or package requires — for
  example, Fortify action contracts, starter-kit shared props, and singleton settings controllers. It
  is neither a precedent this skill must follow nor a violation to correct.

Rules state their strength in their wording: "must" and "never" mark correctness, security, or
data-integrity requirements; plain imperatives are this stack's defaults under the precedence above;
"prefer" marks a preference; a leading "when" marks a conditional pattern; a plain statement of fact
describes framework behavior.

Some conventions depend on newer framework attributes (`Illuminate\Database\Eloquent\Attributes\Scope`,
`Illuminate\Routing\Attributes\Controllers\Authorize`). Confirm the class exists in the installed
`laravel/framework` before relying on it.

Vue 3 is part of the stack boundary. The Vue guidance here is limited to the Laravel/Inertia boundary
(`rules/inertia-forms.md`, `rules/inertia-pages.md`); route other Vue implementation questions to
`inertia-vue-development`.

## Engineering judgment

Prefer familiar, discoverable Laravel architecture over custom machinery. Inspect existing
application conventions, actual consumers and native framework capabilities before introducing
a new pattern. Reuse established mechanisms when they satisfy the requirements; evaluate
consistency across the application, not just within the feature.

Distinguish duplicated business rules from harmless structural repetition. Introduce abstractions
to solve concrete problems, not to anticipate hypothetical consumers or extension points.
Evaluate whether an abstraction reduces the overall effort to understand, maintain and change
the feature, rather than merely reducing repeated code. Avoid forwarding layers that do not
provide meaningful behavior or reuse. Prefer keeping trivial logic close to its natural consumer over
extracting it into a separate method or class without meaningful benefit. Prefer giving a reusable
calculation the context it depends on, such as a date or tenant, as an explicit input over resolving it
from ambient state inside the calculation.

Keep safeguards proportionate to the invariants and risks they protect. Assess the consequences
of failure, realistic execution paths and the complexity of prevention. Prefer database constraints,
transactions and established locking patterns for data integrity. Do not introduce additional
coordination mechanisms solely to eliminate theoretical races when ordinary concurrent behavior
is acceptable. Preserve security, tenant isolation and material business invariants.

When designs preserve the same correctness, security, data integrity and operational guarantees,
prefer the clearest execution flow, most discoverable responsibilities and fewest unnecessary
concepts. Simplicity is not a reason to weaken those guarantees or avoid justified abstractions.
Respect approved architecture and scope; route material changes through the active workflow.

## Routing

Load only the rule, blueprint, or template file(s) the current task needs — do not read every file for
every Laravel task. Resolved decisions live in the file that owns them; this table routes to them rather
than repeating them. See `README.md` for what `rules/`, `blueprints/`, and `templates/` each mean.

| Task | Load |
|---|---|
| Naming a controller, choosing a resource or single-action controller, or redirecting and flashing after a mutation | `rules/controllers.md` |
| Composing a new resource's endpoint set (CRUD, nested, non-CRUD, or API-style) | `blueprints/resource-controller.md` |
| Deciding what a new test covers, or where a class's test lives | `rules/test-ownership.md` |
| Writing assertions or test data, consolidating or removing tests, or testing a failure path | `rules/test-design.md` |
| Creating a test area or helper, classifying Unit vs. Feature, or changing `tests/Pest.php` | `rules/test-layout.md` |
| Speeding up the suite or changing how it runs (test scripts, parallelism, coverage, impact analysis, cached test state, database refresh, the CI test job), or running artisan against the test database | `rules/test-execution.md` |
| Wiring Form Request -> Action -> Controller, composing Actions in one transaction, or raising validation errors from an Action | `rules/actions.md` |
| Typing an Action's payload, selecting model attributes from a mixed payload, or reading `validated()` fields | `rules/validated-data.md` |
| Authorizing a controller method | `rules/authorization.md` |
| Placing model behavior, or defining an Eloquent local scope or computed model attribute | `rules/models.md` |
| Creating or placing a Support class, or application context such as an organization context holder | `rules/support-classes.md` |
| Adding index filtering and/or sorting | `blueprints/filters-and-sorting.md` + `rules/request-normalization.md` (a sort `direction` must be defaulted, not left nullable) + `templates/app/Filters/QueryFilter.php`, `templates/app/Sorts/QuerySorter.php`, `templates/app/Models/Concerns/Filterable.php`, `templates/app/Models/Concerns/Sortable.php` |
| Exposing a backed enum or model records as select or filter options, or restoring a preselection from the query string | `rules/form-options.md` |
| Coercing or defaulting request input | `rules/request-normalization.md` |
| Writing or changing a custom validation rule class or closure | `rules/custom-validation-rules.md` |
| Building a JsonResource or other response projection for Inertia | `rules/resources.md` |
| Building an Inertia form, adapting custom controls to `<Form>` serialization, or setting a reusable control's range/option bounds | `rules/inertia-forms.md` |
| Validating before submit with Precognition | `rules/precognition.md` |
| Enforcing or testing tenant isolation through a global Eloquent scope, including `exists`/`unique` rules on tenant tables | `rules/global-scope-tenancy.md` |
| Rendering a new Inertia page from a Laravel endpoint | `rules/inertia-pages.md` |
| Writing or changing a model factory or factory state | `rules/factories.md` |
| Writing a dev-only or demo seeder | `rules/seeders.md` |
| Adding a mid-chain conditional query clause | `rules/query-conditionals.md` |
| Declaring a new concrete application class, or writing comments or PHPDoc in application code | `rules/php-conventions.md` |
| Writing a schema migration column | `rules/migrations.md` |
| Asserting an Inertia prop, Resource, or flash data in a Pest HTTP test | `rules/inertia-testing.md` (+ `templates/app/Providers/TestingServiceProvider.php` when installing or adapting the macros) |

## Boundary

This skill is not a generic Laravel manual, a complete Vue guide, or documentation for any single
consuming project. Its blueprints are conditional shapes, not an architecture every project or feature
must adopt.

Code examples throughout this skill use neutral, invented domain concepts. They are not drawn from, and do not document, any specific consuming project.

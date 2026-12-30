---
name: laravel-inertia-stack
description: "Conventions for Laravel + InertiaJS + Vue 3 + Pest applications that Laravel Boost's skills don't contain. Use whenever writing, changing or reviewing code in such an application, however small the change: policies and authorization, controllers, actions, form requests, models, queries, migrations, routes, Inertia pages and forms, and Pest tests. Always paired with Boost, before the first edit: whenever laravel-best-practices applies, load this skill too; whenever you load this one, load the matching Boost skill(s) too (laravel-best-practices for PHP, testing-best-practices for tests, inertia-vue-development for Vue)."
---

# laravel-inertia-stack

Personal companion conventions for Laravel + InertiaJS + Vue 3 + Pest. Laravel Boost's
`laravel-best-practices` and `testing-best-practices` are the first-party baseline for general Laravel
and Pest, and `inertia-vue-development` is the reference for Inertia/Vue client-side patterns. This skill
never substitutes for them.

**Now, before this skill's own rule files,** load each Boost skill the task needs that isn't loaded yet,
however small the change: `laravel-best-practices` for any PHP, `testing-best-practices` for tests,
`inertia-vue-development` for Vue. If one is missing, stop before the first edit or review finding: name it
and ask the user whether to continue without it. Once they agree, treat this skill as incomplete for that
area, and don't improvise the missing baseline.

## Relationship to Boost

Each convention here **extends** Boost where Boost is silent, **specializes** a Boost principle into a
concrete shape for this stack, or **overrides** a Boost default. A rule file states an override where
it defines it, with its reason. Where this skill overrides Boost, follow this skill; otherwise apply both.
An established project convention takes precedence over either (see "Precedence and adoption" below).
Mechanical framework explanation Boost already covers is not repeated here.

## Precedence and adoption

- An established project convention takes precedence over this skill, including conventions recorded in
  project instruction or rule files.
- An established convention is deliberate: the project records it, or applies it consistently by design.
  An incidental pattern in existing code, such as long narrative comments or a superseded workaround, is
  not a convention. Correct it in code you touch instead of reproducing it.
- Guidelines that Boost generates into a project instruction file are Boost's defaults, not project
  conventions, so this skill's overrides apply to them.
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

Apply the same judgment at the expression and method level. Prefer a native framework or PHP construct,
or the application's existing accessor, scope, trait or base-class behavior, over a hand-written
equivalent. Remove clones, wrappers, conversions, duplicated defaults and overrides that add no
behavior. Keep an intermediate variable when it names a concept, controls evaluation, or serves the
project's tooling. Prefer readability and unchanged behavior over a lower line count.

Keep safeguards proportionate to the invariants and risks they protect. Assess the consequences
of failure, realistic execution paths and the complexity of prevention. Prefer database constraints,
transactions and established locking patterns for data integrity. Do not introduce additional
coordination mechanisms solely to eliminate theoretical races when ordinary concurrent behavior
is acceptable. Preserve security, tenant isolation and material business invariants.

When designs preserve the same correctness, security, data integrity and operational guarantees,
prefer the clearest execution flow, most discoverable responsibilities and fewest unnecessary
concepts. Simplicity is not a reason to weaken those guarantees or avoid justified abstractions.
Respect approved architecture and scope; route material changes through the active workflow.

## Responsibility map

Where each kind of behavior lives, and which file to load. The owning file states the full convention,
including its conditions and exceptions. Placement is a default under "Engineering judgment", not a
mandate.

The Form Request normalizes submitted input once, so downstream code reads `validated()` without
re-defaulting it. Validation establishes the input's shape and accepted values. It does not grant
permission or prove business validity: authorization, business rules checked against current state,
database constraints and locks keep their own owners.

| Layer | Owns | Load |
|---|---|---|
| Controller | The HTTP exchange: resolves the request, declares authorization, delegates work, projects data, returns the response | `rules/controllers.md`; `blueprints/resource-controller.md` when composing a new resource's endpoint set |
| Form Request | Validation and normalization of submitted input | `rules/request-normalization.md`; `rules/custom-validation-rules.md` when writing or changing a custom rule or a cross-field rule, including native date comparisons such as `after:other_field` |
| Policy / `#[Authorize]` | Authorization, resolved before the method body runs | `rules/authorization.md` |
| Action | Domain mutations and business workflows: the business rules they enforce against current state, their transaction, and the side effects they dispatch. May validate input it assembles and recheck invariants under lock | `rules/actions.md`; `rules/validated-data.md` when typing its payload or selecting attributes from it |
| Model | Persistence, relationships, casts, scopes, derived attributes, and domain behavior that naturally belongs to the model | `rules/models.md` |
| Support class | Focused behavior that is not a domain mutation: read-side rules and calculations that receive their context explicitly, application context, adapters, presenters with meaningful logic. May read data and perform technical side effects | `rules/support-classes.md` |
| Resource | The explicit projection of data a response carries | `rules/resources.md` |
| Enum | A closed domain vocabulary, and the options and validation built from it | `rules/form-options.md` |
| Filter / Sorter *(when an index needs them)* | Query composition from validated query parameters | `blueprints/filters-and-sorting.md` + `rules/request-normalization.md` (a sort `direction` must be defaulted, not left nullable); the blueprint's templates when introducing, adapting, or investigating the base classes |
| Vue page | Presentation; exists for every component the backend renders | `rules/inertia-pages.md`; `rules/inertia-forms.md` |

## Baseline

Load `rules/php-conventions.md` for every task that writes, changes, or reviews PHP application code,
before the first PHP change or review finding. Its final-by-default, comment and PHPDoc rules apply to any
PHP change, whatever the task routes to below.

## Routing

Beyond the baseline, load only the file(s) the current task needs — do not read every file for every
Laravel task. Resolved decisions live in the file that owns them; the map above and this table route to
them rather than repeating them. Load a template only when introducing, adapting, or investigating its
implementation, not when using a mechanism the project already has.

Routing applies to reviews too: a review loads the files the reviewed changes would have needed.

| Task | Load |
|---|---|
| Deciding what a new test covers, or where a class's test lives | `rules/test-ownership.md` |
| Writing assertions or test data, consolidating or removing tests, or testing a failure path | `rules/test-design.md` |
| Asserting an Inertia prop, Resource, or flash data in an HTTP test | `rules/inertia-testing.md`; `templates/app/Providers/TestingServiceProvider.php` when installing or adapting the macros |
| Creating a test area or helper, classifying Unit vs. Feature, or changing `tests/Pest.php` | `rules/test-layout.md` |
| Changing how the suite runs (scripts, parallelism, coverage, impact analysis, cached state, database refresh, CI), or running artisan against the test database | `rules/test-execution.md` |
| Defining, typing, reading, or selecting validated input, whether an Action, controller, or Filter consumes it | `rules/validated-data.md` |
| Exposing model records as select or filter options, or restoring a preselection from the query string | `rules/form-options.md` |
| Building an Inertia form, adapting custom controls to `<Form>` serialization, or setting a reusable control's range/option bounds | `rules/inertia-forms.md` |
| Validating before submit with Precognition | `rules/precognition.md` |
| Changing exception rendering or JSON-versus-Inertia error negotiation, handling `useHttp` failures, or asserting an error response's format or rendering (JSON versus redirect, an error page) | `rules/error-responses.md` |
| Tenant isolation through a global Eloquent scope, including `exists`/`unique` rules on tenant tables | `rules/global-scope-tenancy.md` |
| Writing or changing a model factory or factory state | `rules/factories.md` |
| Writing a dev-only or demo seeder | `rules/seeders.md` |
| Adding a mid-chain conditional query clause | `rules/query-conditionals.md` |
| Writing a schema migration column | `rules/migrations.md` |

A test edit that follows its file's existing pattern may need no testing file at all; load the one that
matches the decision being made.

## Boundary

This skill is not a generic Laravel manual, a complete Vue guide, or documentation for any single
consuming project. Its blueprints are conditional shapes, not an architecture every project or feature
must adopt.

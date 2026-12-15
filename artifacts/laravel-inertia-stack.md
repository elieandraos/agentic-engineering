# laravel-inertia-stack — Architecture Dossier

Status: Current
Scope: `laravel-inertia-stack` as it stands in this repository
Purpose: The current architecture of the skill — its position, how its knowledge is structured and
owned, the rationale behind its stack positions, how an agent consumes it, and evidence-calibrated
confidence. [`SKILL.md`](../skills/laravel-inertia-stack/SKILL.md) is the operational entrypoint and
[`README.md`](../skills/laravel-inertia-stack/README.md) the human orientation; this document does
neither job again. Case-by-case history stays in version control.

## 1. Position

`laravel-inertia-stack` is an opinionated engineering companion for **Laravel + InertiaJS + Vue 3 +
Pest**. It carries engineering judgment as well as conventions: prefer familiar Laravel mechanisms over
custom machinery, introduce abstractions for concrete problems, keep context explicit, keep safeguards
proportionate to real risks, and choose the clearest design among those with equal guarantees.

Three parties own three areas:

| Owner | Owns |
|---|---|
| **Laravel Boost** (`laravel-best-practices`, `testing-best-practices`, `inertia-vue-development`) | The first-party Laravel, Pest, and Inertia/Vue baseline. An external dependency whose mechanics are not re-taught here. |
| **`laravel-inertia-stack`** | Engineering judgment for this stack, its architectural positions and conventions, verified framework behavior Boost does not teach, blueprints, and templates. |
| **Consuming project** | Its domain, product rules, established conventions, and project-specific adaptations: tenancy mechanism, flash presentation, deployment. |

The companion **extends** Boost where Boost is silent, **specializes** a Boost principle into a concrete
shape, or **overrides** a Boost default. Where it overrides, its position applies; otherwise both apply.
A rule file names Boost only where that reference does operational work: labelling an override with its
reason, setting a precondition (such as Boost's suite performance settings before `test-execution.md`),
or separating two answers an agent would otherwise see as competing.

Precedence follows ownership. An established project convention wins. A convention is deliberate:
recorded by the project or applied consistently by design. An incidental pattern in existing code is
corrected when touched, not reproduced. The companion's conventions are
the defaults where the project has no position, as in a fresh application. Conditional patterns and
templates are introduced when a feature first needs them. Starter-kit and package-contract code keeps
the shape its package requires. Rule wording signals strength: "must"/"never" for correctness, security,
and data integrity; plain imperatives for stack defaults; "prefer" for preferences; a leading "when" for
conditional patterns; plain statements for framework behavior.

Vue 3 is inside the stack boundary only at the Laravel/Inertia seam (`<Form>` serialization, control
bounds, page existence). Other Vue questions route to `inertia-vue-development`.

## 2. Architectural positions and rationale

**The backbone.** Each layer has one discoverable owner. The Form Request validates and normalizes
submitted input once, so downstream code reads `validated()` without re-defaulting it. Validation
establishes shape, not permission or business validity: authorization, business rules checked against
current state, database constraints, and locks keep their own owners.

| Position | Kind | Rationale | Owner |
|---|---|---|---|
| Actions for every mutation | Override (Boost: extract when useful) | One discoverable owner per mutation, reusable from HTTP, console, queue, and listener entry points | `rules/actions.md` |
| A Form Request for every validated input | Override (Boost: inline validation allowed) | Every endpoint's rules and normalization have one home | `rules/request-normalization.md` |
| `#[Authorize]` on controller methods | Override (Boost: inline and Form Request `authorize()`) | Authorization is visible beside the route action and runs before the method body | `rules/authorization.md` |
| Plural controller names | Override (Boost: singular) | Names follow the route resource segment | `rules/controllers.md` |
| Framework-dependent tests under `tests/Feature`; one HTTP test file per endpoint | Overrides (Boost: mirror the class path; one file per class) | The boundary is what a test boots; endpoint files stay small and findable | `rules/test-layout.md` |
| The HTTP test keeps wiring identity, not the Action's persisted-state matrix | Override (Boost `endpoint-tests.md`: assert response and persisted state) | One owner per matrix; a repeated assertion detects no distinct defect | `rules/test-ownership.md` |
| Explicit response projection | Specialization | Every Inertia prop is serialized, so what a page receives is decided at the boundary | `rules/resources.md` |
| Explicit context over ambient state | Engineering judgment, applied | Actions take resolved arguments; Support calculations take their context; tenant work outside HTTP carries the tenant | `SKILL.md`, then `actions.md`, `models.md`, `support-classes.md`, `global-scope-tenancy.md` |
| Tooling annotations follow the project's tooling | Boundary | IDE narrowing, inspection suppressions, and inspection-driven `@throws` serve the project's chosen tooling; the companion stays editor-neutral and tooling accommodates the design | `rules/php-conventions.md` |
| Conditional patterns | Boundary | Filters/sorters, tenancy, non-CRUD shapes, and testing macros are generalizable shapes; whether to adopt them is a project decision | blueprints, `global-scope-tenancy.md`, `inertia-testing.md` |

## 3. Knowledge structure

Resources are typed by how they change agent decisions:

- **Rules** guide decisions — one independently applicable concern each.
- **Blueprints** guide composition — how several components meet in one worked shape.
- **Templates** accelerate implementation — complete, installable files, reconciled with what a project
  already has before use.

`SKILL.md` carries the engineering judgment, a responsibility map (which layer owns which behavior, and
which file to load), and task routing for concerns that are not a single layer.

| Concern | Owner |
|---|---|
| Boost relationship, precedence and adoption, rule strength, engineering judgment, responsibility map, routing | `SKILL.md` |
| Controller responsibility, naming, resource vs. single-action choice, redirects and flash | `rules/controllers.md` |
| Composition of a complete endpoint set, non-CRUD shapes, tenant-boundary questions, optional patterns | `blueprints/resource-controller.md` |
| `#[Authorize]` mechanics, bound-model vs. child-resource authorization | `rules/authorization.md` |
| Form Request override, where coercion and defaulting happen, normalization of malformed input | `rules/request-normalization.md` |
| Custom and cross-field rules on unvalidated input, including native date-comparison caveats | `rules/custom-validation-rules.md` |
| What `validated()` contains, payload shapes, attribute selection, reading fields | `rules/validated-data.md` |
| An Action's shape: naming, no HTTP state, transaction ownership and locking, side effects after commit, errors raised from assembled input | `rules/actions.md` |
| Model responsibilities, computed attributes, scope style | `rules/models.md` |
| `app/Support` responsibilities and application context | `rules/support-classes.md` |
| Exposure invariant, response projection, safe relation exposure | `rules/resources.md` |
| Enum options, model option projections, query-string preselection | `rules/form-options.md` |
| Filter/sorter wiring | `blueprints/filters-and-sorting.md` |
| `<Form>`, serializable controls, client-side bounds | `rules/inertia-forms.md` |
| Precognition lifecycle and tests | `rules/precognition.md` |
| JSON-versus-Inertia error negotiation and rendering, `useHttp` failure callbacks, origin-aware CSRF, recovery redirects, error-response assertions | `rules/error-responses.md` |
| Backend-to-Inertia page existence | `rules/inertia-pages.md` |
| Global-scope tenancy leak paths and tenant context | `rules/global-scope-tenancy.md` |
| Factory realism and traps / seeder structure and demo scenarios | `rules/factories.md` / `rules/seeders.md` |
| Which layer owns a test, wiring exception, no redundancy | `rules/test-ownership.md` |
| What a test must prove: assertions, data, failure paths, rendered output | `rules/test-design.md` |
| Inertia prop, Resource-macro, and flash assertions | `rules/inertia-testing.md` |
| Suite layout, `Pest.php` binding, helpers | `rules/test-layout.md` |
| How the suite runs, cached state, refresh strategy, test-database targeting | `rules/test-execution.md` |
| Finality, comments and PHPDoc / column nullability / mid-chain conditionals | `rules/php-conventions.md` / `rules/migrations.md` / `rules/query-conditionals.md` |

One owner per concern keeps files from drifting while each assumes the other owns a decision. The map
in `SKILL.md` states only ownership boundaries and routes; it never restates a file's mechanics, and no
file restates the map.

## 4. Templates

Five complete, syntactically valid PHP files, mirroring their project-relative paths:

- `templates/app/Filters/QueryFilter.php` and `templates/app/Models/Concerns/Filterable.php` — the
  abstract filter base (camel-cased key dispatch, skipping unknown keys and empty values) and its scope
  trait.
- `templates/app/Sorts/QuerySorter.php` and `templates/app/Models/Concerns/Sortable.php` — the abstract
  sorter base (an abstract `default()`, ties broken on the qualified primary key) and its scope trait.
- `templates/app/Providers/TestingServiceProvider.php` — five Inertia testing macros, registered only
  while tests run.

Each states its prerequisites (the `#[Scope]` attribute in the installed framework; paired base class and
trait; `inertiajs/inertia-laravel` with `Inertia::flash()`, Pest, and registration in
`bootstrap/providers.php`) and its reconciliation instruction: inspect for an existing equivalent, and
reconcile rather than overwrite. A template loads only when its implementation is introduced, adapted,
or investigated — not when a project uses a mechanism it already has.

## 5. Consumption model

Every activation loads `SKILL.md`. A task then loads only the routed file(s) for the decision at hand,
always alongside the matching Boost skill(s).

**Baseline (Measured, before the v2.6.0 restructure).** In one consuming project's session transcripts from 3–30 November 2026,
54 sessions activated the companion or read its files; 32 of them loaded only `SKILL.md`. The most-read
routed file was test ownership (11 sessions); the Action rule was read in 4 and the controller blueprint
in 1. In an established project, sibling code and project rules correctly take precedence, so the
always-loaded entrypoint carries most of the companion's influence. This motivated placing the
responsibility map in `SKILL.md`.

**Routing estimates (Reconstructed from file sizes; effect Inferred).** Splitting files by decision
lowers the routed context for common tasks
— for example, a new Action test loads test ownership and test design (about 13 KB) instead of the
former testing blueprint and ownership rule (about 21 KB). These figures come from file sizes, not
runtime measurement. `SKILL.md` grew by about 1.8 KB for the map.

## 6. Confidence

Evidence is described with the authoring methodology's tiers (content cross-checked, mechanic executed
and inspected, behavior rendered, live invocation) and generalization with the optimization
methodology's ladder (Observed, Inferred, Repeated, Validated, Portable).

| Area | Evidence | Generalization |
|---|---|---|
| Core composition: Actions, Form Requests, authorization, resources, filters/sorters, test ownership | Real implementation and verification work in one consuming project; a second, model-less project started from a fresh application shows the Action, Form Request, and finality conventions establishing its architecture (code inspected) | Repeated in one project; first cross-project observation for three conventions; not yet Portable |
| Flash macro, qualified sorter tie-breaker | Mechanic executed: scripted harness against installed packages; column ambiguity reproduced on MySQL | Observed for the templates themselves, not from a consuming suite |
| Framework-behavior rules (authorization array form, `->notNull()`, typed accessors, custom-rule input, tenancy leak paths, Precognition, cached test state) | Content cross-checked against framework source and one project's regressions | Repeated in one project; recheck against installed versions where the rule says so |
| `test-execution.md` | One project's suite measurements; Pest 5 and Collision 8 source reading | Repeated in one project; not yet Portable; version-specific examples are rechecked against installed versions |
| Engineering judgment; trivial logic near its consumer; explicit calculation inputs | Design iteration, manual architecture review, and implemented refactors in one project | Repeated in one project; independent skill-driven behavior unvalidated |
| Proportionate safeguards; explicit tenant boundaries outside HTTP; model vs. Support placement | Design review in one project; the simplified designs are not yet implementation-verified | Inferred |
| Refinements to Action and validation behavior, test design and ownership, factories and seeders, resources, Support responsibilities, and comments | Implementation, regression tests, and independently reviewed changes in one project | Observed in one project |
| `error-responses.md` | Content cross-checked against framework and `@inertiajs/vue3` source at one project's installed versions (Laravel 13, Inertia v3.11), plus that project's browser checks; defaults from one independently reviewed exception-handling milestone | Framework facts Observed and version-specific; defaults Observed in one project |
| Implementation craftsmanship: deliberate vs. incidental conventions, comment brevity, PHPDoc information value, tooling annotations, expression-level judgment, controller method structure | An application-wide review in one project (an inventory of 458 findings), its implementation, regression tests, and independent review | Observed in one project |
| v2.6.0 knowledge structure and routing | Content cross-checked; every v2.5.3 section mapped to a new owner | Inferred until stewarded sessions measure the same loading counts as the baseline |

Engineering judgment and the portable parts of the testing guidance (consolidating tests by behavior,
measuring before restructuring a suite, verifying what a run executed) are written as methodology but
stay resident in this companion because their evidence comes from one stack. They move only if another
stack companion supplies evidence that they hold there too.

Plural controller naming matches one project's resource and nested controllers and is declared because
examples alone did not carry it. Code examples use neutral, invented domain concepts and document no
consuming project.

## 7. Maintaining this dossier

Update this dossier when ownership, structure, a stack position, or a confidence classification
changes. A wording refinement inside an existing owner does not require it. Resolved findings are not
carried forward once corrected in the file they belonged to.

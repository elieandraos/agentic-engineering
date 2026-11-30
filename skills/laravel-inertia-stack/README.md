# laravel-inertia-stack

An opinionated engineering companion for Laravel, InertiaJS, Vue 3 and Pest. It guides how code is
written and how architectural choices are made, so agents reach consistent engineering judgment, not
only consistent code.

## Engineering position

- **Framework-native first.** Familiar Laravel mechanisms over custom machinery.
- **Abstractions earn their place.** Introduce one for a concrete problem, not a hypothetical consumer.
- **One owner per responsibility.** Every mutation, validation, authorization and response projection
  has one discoverable home.
- **Explicit context.** Pass the date, tenant or user a calculation depends on.
- **Proportionate safeguards.** Protect real invariants with constraints, transactions and locks, not
  machinery against theoretical risks.
- **Tests prove behavior at its owner.** Each layer's tests prove what no other layer proves.

## What it adds to Laravel Boost

Boost provides Laravel's first-party best practices. This companion always loads alongside it.

| Relationship | Meaning | Examples |
|---|---|---|
| Extends | Covers what Boost does not | Action payload shapes, child-resource authorization, Inertia form serialization, tenancy leak paths, realistic factories |
| Specializes | Makes a Boost principle concrete | Test ownership for Actions, Filters and Resources; option-list projections |
| Overrides | Chooses a different default, with a stated reason | Actions for every mutation, Form Requests for every validated input, `#[Authorize]`, plural controllers, the Pest test layout |

## Scope

| Area | Owner |
|---|---|
| Backend architecture, Pest testing, the Laravel–Inertia boundary | This companion |
| General Laravel and Pest practice | Boost `laravel-best-practices`, `testing-best-practices` |
| Vue components and client-side Inertia | `inertia-vue-development` |
| Domain rules, tenancy mechanism, UI conventions | The consuming project |

## Fresh and established applications

| | Established application | Fresh application |
|---|---|---|
| Conventions | Project conventions win; the companion fills gaps | Companion defaults shape the architecture |
| Conditional patterns | Adopted when a feature needs them and nothing equivalent exists | Introduced when a feature first needs them |
| Templates | Reconciled with existing equivalents | Introduced when a feature first needs them, then adapted |

Starter-kit and package-contract code keeps the shape its package requires.

## Conditional patterns

Filtering and sorting, multi-tenant scoping, non-CRUD controllers and Inertia testing macros apply only
when a feature needs them. They are never scaffolded in advance.

## How it loads

Every activation loads `SKILL.md`: the engineering judgment, a responsibility map and a routing table.
A task then loads only the files it needs.

**Rules guide decisions. Blueprints guide composition. Templates accelerate implementation.**

The engineering philosophy guides all three.

| Kind | Contains |
|---|---|
| Rules | One independently applicable concern each |
| Blueprints | How several components compose into one shape |
| Templates | Installable starting points, reconciled before use |

`lab-it`, `implement-it`, `review-it` and `pair-it` load it when work touches this stack.

## Example prompts

```shell
"Add an is_active field with its migration, factory state, and tests."
"Build a filterable resource index."
"Implement the approved issue using this project's Laravel conventions."
```

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill laravel-inertia-stack
```

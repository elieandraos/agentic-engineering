# Laravel & Inertia Engineering

> An opinionated engineering companion for Laravel, InertiaJS, Vue 3 and Pest — designed for consistent engineering judgment, not merely consistent code.

## Engineering philosophy

- **Framework-native first.** Prefer familiar, discoverable Laravel architecture over custom machinery.
- **Abstractions earn their place.** Introduce them to solve concrete problems, not to anticipate hypothetical needs.
- **Clear responsibilities.** Give application behavior a discoverable home and keep execution flows easy to understand.
- **Explicit context.** Make dependencies visible rather than relying on implicit application state.
- **Proportionate safeguards.** Protect correctness, security and data integrity without introducing unnecessary complexity.
- **Meaningful tests.** Test behavior at its natural owner and retain integration coverage where it proves something distinct.

## Engineering conventions

| Area | Focus |
|---|---|
| Application architecture | Controllers, Form Requests, Actions, Models, Support classes and Resources |
| Data integrity | Validation, transactions, concurrency and tenant isolation |
| Data access | Eloquent, query composition, filtering and sorting |
| Laravel–Inertia boundary | Forms, response projections, options and Precognition |
| Testing | Test design, ownership, organization and execution |
| Development data | Factories, seeders and intentional demo scenarios |

These conventions express a coherent engineering position while leaving domain behavior, product decisions and project-specific architecture to the consuming application.

## Built alongside Laravel Boost

Laravel Boost provides first-party framework guidance. This companion adds an opinionated engineering layer.

| Relationship | Purpose | Example |
|---|---|---|
| **Extends** | Covers knowledge Boost does not provide | Validated payload contracts and tenant-isolation edge cases |
| **Specializes** | Turns general guidance into concrete engineering conventions | Test ownership and explicit response projections |
| **Overrides** | Deliberately chooses a different engineering default | Action-based mutations, controller naming and test organization |

The companion works alongside the applicable Boost skills, never as a replacement for them.

Established project conventions take precedence: the ones a project records or applies by design, not incidental patterns in existing code. Deliberate overrides of Boost are identified and justified in the guidance that owns them.

## Skill architecture

**Rules guide decisions. Blueprints guide composition. Templates accelerate implementation.**

The engineering philosophy guides all three.

| Component | Responsibility |
|---|---|
| `SKILL.md` | Engineering judgment, architectural responsibilities and knowledge routing |
| `rules/` | Independently applicable engineering guidance |
| `blueprints/` | How multiple application components compose into a coherent implementation |
| `templates/` | Reusable source code for established implementation patterns |

The entrypoint provides the foundational engineering context. Supporting files are loaded selectively according to the task, rather than consuming the entire knowledge base on every invocation.

## Adoption

The companion adapts to the application rather than imposing an architecture on it.

| | Fresh application | Established application |
|---|---|---|
| Conventions | Provides coherent engineering defaults | Respects existing project conventions |
| Architecture | Introduced as features require it | Builds upon established responsibilities |
| Conditional patterns | Adopted when a concrete need appears | Reuses existing mechanisms where appropriate |
| Templates | Introduced when needed and adapted | Reconciled with existing implementations |

Filtering infrastructure, tenancy patterns and reusable testing mechanisms are not scaffolded in anticipation of future requirements.

Starter-kit and package-contract code retains the structure its framework or package requires.

## Scope

| Knowledge | Owner |
|---|---|
| Opinionated Laravel engineering | This companion |
| General Laravel and Pest guidance | Laravel Boost |
| Vue and client-side Inertia development | Applicable first-party skills |
| Domain behavior and project conventions | Consuming application |
| Investigation, planning, implementation and review | Applicable Agentic Engineering skills |

The companion supplies engineering knowledge. It does not own the delivery lifecycle or prescribe product decisions.

## Usage

State the engineering goal. The companion supplies the relevant conventions and implementation guidance.

```text
"Add a filterable resource index."

"Implement the approved issue."

"Review the transaction boundaries of this workflow."

"Consolidate these tests without weakening coverage."

"Investigate how this application handles tenant isolation."
```

Use it independently or alongside the other Agentic Engineering skills whenever Laravel, Inertia or Pest knowledge is required.

## Getting started

```shell
npx skills add elieandraos/agentic-engineering --skill laravel-inertia-stack
```

Install the applicable Laravel Boost skills in the consuming project.

[Agentic Engineering](../../README.md)

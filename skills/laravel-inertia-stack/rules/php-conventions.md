# PHP Conventions

## Final-by-default application classes

Declare a concrete application class `final` by default when it is not designed for inheritance. Leave a
class extensible only when it represents an intentional extension seam, or a verified framework,
proxying, or tooling requirement prevents `final`.

**Applies to:** Controllers, Actions, Resources, Filters, Sorters, Policies, Form Requests, Models, and
other concrete application classes.

**Does not apply to:**

- **Abstract classes** — designed for extension by definition. `QueryFilter` and `QuerySorter` (see
  `blueprints/filters-and-sorting.md`) stay non-`final`.
- **Interfaces, traits, and enums** — finality doesn't apply to these constructs.

**This is a default, not an absolute:**

- A class with a real extension seam stays open — this rule does not forbid deliberate inheritance.
- A verified framework or tooling requirement overrides it.

Model `final class` in every concrete-class code example in this skill's other files, unless the example
specifically illustrates an extension seam.

```php
// ✅ concrete, no extension seam
final class CreateOrderAction { ... }

// ✅ abstract, designed for extension — not final
abstract class QueryFilter { ... }
```

## Comments and PHPDoc

Boost's `laravel-best-practices` owns the baseline that comments explain why. This stack applies it to
every comment and PHPDoc block in application code:

- Do not document self-explanatory code or standard framework behavior. A summary that restates a
  class, method, enum, or case name is noise.
- Write a comment when it explains non-obvious intent, a business rule, a contract or precondition, a
  constraint, or a design decision. Use concise, simple English.
- A class or trait docblock earns its place when it explains the domain responsibility the class owns,
  which business rules live there rather than elsewhere, or how it composes with its collaborators —
  not a summary of its name, and not required on every class or trait.
- A type annotation (`@param` and `@return` shapes, `@var`, `class-string<...>`, `@throws`) is type
  information, not a descriptive comment. Removing a redundant summary keeps its annotations.
- Follow the project's established typing conventions for which annotations to write and how to format
  them.

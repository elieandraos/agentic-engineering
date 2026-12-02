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
every comment and PHPDoc block in application code, in two steps: first decide whether a comment should
exist, then decide how to write it.

### 1. Should it exist?

Decide this for every comment written or touched, including comments in changed code and comments
revisited during a cleanup pass. If a reader would lose no non-obvious intent, business rule, contract,
constraint, or decision without the comment, delete it. Rewording a comment that should not exist does
not fix it.

- Do not document self-explanatory code or standard framework behavior. A summary that restates the
  name or value of a class, method, property, constant, enum, or case is noise.
- Write a comment when it explains non-obvious intent, a business rule, a contract or precondition, a
  constraint, or a design decision.
- A class or trait docblock earns its place when it explains the domain responsibility the class owns,
  which business rules live there rather than elsewhere, or how it composes with its collaborators —
  not a summary of its name, and not required on every class or trait.
- Document essential local contracts and non-obvious constraints close to the code. When maintained
  engineering documentation covers the broader architectural reasoning, avoid duplicating it in code
  comments. A local contract is what the code at that point relies on or requires, such as the
  caller's transaction or lock, or the order locks are taken in.

A project's preference for one comment form, such as docblocks over inline comments, decides how a
comment is written, never whether it exists.

### 2. How to write it

- Use simple English.
- Express distinct ideas in short, independent sentences. Optimize for readability and scanability
  rather than reducing line count.
- Keep a PHPDoc type when it carries information the native declaration cannot — an array shape, an
  element or generic type, `class-string<...>` — or when it improves IDE or static-analysis support,
  such as a `@var` the IDE needs to infer a type. Omit an annotation that does neither, such as a
  `@param` or `@return` that repeats the native type. A bare `array<string, mixed>` falls in between:
  keep it where the project's static analysis requires iterable value types, and omit it otherwise.
  Removing a redundant summary keeps the useful annotations.
- Describe meaningful exceptions with a concise condition in domain terms. Summarize failure conditions
  without narrating execution paths.
- Follow the project's established typing conventions for which annotations to write and how to format
  them.

```php
// ❌ One sentence chains several ideas
/**
 * Ships an order once it is paid, locking its row before rechecking the status so concurrent shipments
 * run one at a time; the caller reserves stock first, so no product is locked here.
 */

// ✅ One idea per sentence
/**
 * Only a paid order can ship.
 *
 * Locks the order row before rechecking its status, so concurrent shipments run one at a time.
 * Requires the caller to have reserved stock.
 * Locks no product rows.
 */
```

```php
// ❌ Repeats the native declarations
/**
 * @param  User  $user
 * @return Order
 */
public function handle(User $user, array $attributes): Order

// ✅ Adds the contract the signature cannot express
/**
 * @param  array{customer_id: int, notes?: string|null}  $attributes
 */
public function handle(User $user, array $attributes): Order
```

```php
// ❌ Restates the constant's name and value
/**
 * The maximum number of line items on an order: 50.
 */
public const int MAX_LINE_ITEMS = 50;

// ✅ The name already says it
public const int MAX_LINE_ITEMS = 50;
```

```php
// ❌ Shortened, but still restates the method and its parameters
/**
 * Reschedule the reservation to the given time and party size.
 *
 * @param  array{starts_at: string, party_size: int}  $attributes
 */
public function handle(Reservation $reservation, array $attributes): Reservation

// ✅ The summary goes; the array shape stays
/**
 * @param  array{starts_at: string, party_size: int}  $attributes
 */
public function handle(Reservation $reservation, array $attributes): Reservation
```

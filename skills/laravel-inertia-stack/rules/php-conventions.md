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

## Comments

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
- Document essential local contracts and non-obvious constraints close to the code. A local contract is
  what the code at that point relies on or requires, such as the caller's transaction or lock, or the
  order locks are taken in.
- A comment is a local note, not a design document. Keep broader architectural reasoning, alternatives
  considered and investigation results in maintained documentation or version control history, not in
  code comments.
- When you inline or remove a helper, keep any contract or business rule its comment carried. Move it
  next to the new consumer, in its shortest form.

A project's preference for one comment form, such as docblocks over inline comments, decides how a
comment is written, never whether it exists.

### 2. How to write it

- Use simple English.
- Prefer one short sentence. Add another only for a distinct idea the reader needs, and write each idea
  as its own sentence.
- Optimize for readability and scanability rather than reducing line count.

```php
// ❌ A miniature design document
/**
 * Ships an order once it is paid. Shipping on authorization was considered, but refunds made it
 * unreliable, so capture is the trigger. The order row is locked before the status is rechecked, so
 * concurrent shipments run one at a time, which fixed the duplicate shipments seen in production.
 */

// ✅ The local contract the code relies on
/**
 * Locks the order row before rechecking its status, so concurrent shipments run one at a time.
 */
```

## PHPDoc annotations

Follow the project's established typing conventions for which annotations to write and how to format
them. Where the project has no position, apply the defaults below.

### Types

Keep a type annotation for its information value: what a reader or caller cannot readily discover from
the code. Type completeness alone is not a reason to annotate. This overrides Boost's general guideline
to use array shape definitions in PHPDoc: a shape is kept for its information value, not by default.

- Keep input array shapes, element and generic types, and `class-string<...>`.
- Keep the return shape of a value the method assembles indirectly, for example inside a transaction
  closure or across several helpers.
- Prefer omitting a return shape when the method body shows the structure directly and tools infer it
  reliably, such as a single literal array. Keep it when it gives callers a contract they rely on, or
  when the project's tooling needs it.
- Omit a `@param` or `@return` that repeats the native type. A bare `array<string, mixed>` falls in
  between: keep it where the project's static analysis requires iterable value types, and omit it
  otherwise.
- Removing a redundant summary keeps the useful annotations.

```php
// ✅ The body shows the structure, so no return shape
public function options(): array
{
    return [
        'statuses' => OrderStatus::all(),
        'priorities' => Priority::all(),
    ];
}

// ✅ The value is assembled indirectly, so the shape is the caller's contract
/**
 * @return array{order: Order, invoice: Invoice}
 */
public function handle(Cart $cart): array
{
    return DB::transaction(fn (): array => $this->placeOrder($cart));
}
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

### Tooling annotations

Some annotations exist for a tool rather than a reader: a `@var` that narrows a type for an IDE, an
inspection suppression, or a `@throws` an inspection requires. They follow the project's chosen tooling
and its recorded conventions. This stack does not require them, and they are not semantic documentation.

Tooling accommodates the application design. Do not change runtime types, add abstractions or
restructure clean code only to satisfy an inspection. When an inspection must be satisfied, prefer a
justified annotation or a narrowly scoped suppression.

### Exceptions

- Describe a specific exception with a concise condition in domain terms when the condition is not
  obvious. Summarize failure conditions without narrating execution paths.
- A broad `@throws Throwable` documents propagation for tools and needs no description. Base it on
  actual propagation, a framework contract or the project's tooling. Do not add or remove it
  mechanically.
- Import exception classes and reference them by their short name in PHPDoc.

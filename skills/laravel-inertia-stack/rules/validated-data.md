# Validated Data

What `validated()` actually contains once a Form Request passes, how an Action's payload shape is
derived from it, and how code reads or selects from it. `request-normalization.md` owns where coercion
and defaulting happen; this file owns what reaches the consumer afterwards.

## Payload shape

Add a `@param array{...}` PHPDoc shape on the method that receives the validated array — normally an
Action's `handle()` (see `actions.md`). Derive it from two independent things: which keys the Form
Request's `rules()` guarantees will be present, and what runtime type each key's value actually has by
the time `validated()` returns it — not from a fixed rule-to-type table, because a validation rule
constrains a value; in general it does not cast it.

### Key presence

- A `required` or `present` rule guarantees the key exists in `validated()` whenever validation
  succeeds — the request never reaches `handle()` otherwise.
- A field with no presence-requiring rule is normally optional (`?`) in the shape: it may be absent
  entirely.
- `sometimes`, a conditionally applied rule (`Rule::when()`, `required_if`, and similar), and an
  exclusion rule (`exclude_unless`, `exclude_if`, and similar) can also make presence conditional even
  when the field's rule set elsewhere looks like `required` — base the shape on what actually controls
  presence for that specific field, not merely on whether the word `required` appears in its rule list.

### Nullability

`nullable` controls only whether a *present* value may be `null` — it says nothing about whether the key
exists at all. A required, nullable field is always present but may be `null` (`key: string|null`); a
present, non-nullable field is guaranteed not to be `null` when it appears. Presence and nullability
combine independently: `key: string`, `key: string|null`, `key?: string`, and `key?: string|null` are
four distinct, individually valid shapes depending on the field's actual rules.

### Type

A validation rule constrains the value; most rules do not cast it. `integer` validates that the input is
integer-like — it does not itself guarantee the value is a PHP `int` by the time `validated()` returns
it. The same applies to `boolean` (does not itself guarantee PHP `bool`), `numeric`/`decimal` (does not
itself guarantee `int|float`), and an enum rule such as `new Enum(OrderStatus::class)` (validates that
the value matches one of the enum's backing values — it does not transform the value into an
`OrderStatus` instance).

Type each key from the actual value the consumer receives, not from the validation rule that merely
checked it:

- If the Form Request's `prepareForValidation()`, or any other explicit transformation, casts or
  replaces the value, type it as that transformation's real output (see `request-normalization.md` for
  where that coercion belongs).
- If nothing normalizes the field, represent its real accepted runtime type instead of a narrower type
  the validation rule doesn't guarantee — for most HTTP input this is `string`, even behind an `integer`,
  `boolean`, or `numeric` rule.
- Use a narrow scalar or enum type (`int`, `bool`, `OrderStatus`) in the shape only when a normalization
  step genuinely produces it. Don't infer that type from the rule name alone.

## Selecting model attributes from a composite payload

This specializes Boost's `validation.md` instruction to select only the fields intended for the
operation. When validated input mixes a model's attributes with nested or related input, select the
attributes each persistence call takes: an explicit key list, or `Arr::only($attributes,
$order->getFillable())` for a model with a fillable list. An unguarded model's `getFillable()` is empty,
so use an explicit list there. Don't rely on Eloquent silently discarding extra keys: strict mode
(`preventSilentlyDiscardingAttributes()`) throws, and an unguarded model sends them to the query.
Straightforward CRUD payloads don't need this.

## Reading validated data: use `validated($key, $default)`, don't destructure

`FormRequest::validated()` accepts a key and default (`data_get($this->validator->validated(), $key,
$default)`), so there's no need to assign the whole array to a variable just to re-add `?? null` per
field.

```php
// ❌ Destructure into a local array, then re-default each read
$filters = $request->validated();
$search = $filters['search'] ?? null;
```

```php
// ✅ Read each field where it's used
$search = $request->validated('search');
```

Still call `$request->validated()` (no key) when a whole array is needed as-is, e.g. passing it straight
into an Action or a Filter (see `blueprints/filters-and-sorting.md`) — the point is to stop hand-rolling
per-field defaults the accessor already does.

# Request Normalization

## Purpose

Where to put input coercion and defaulting for request params — `prepareForValidation()` on the
`FormRequest`, not `??` fallbacks or casts scattered across the controller — and how normalization and
custom rules treat input whose shape or value is wrong.

## Why the FormRequest, not the controller

Actions and Filters (see `blueprints/filters-and-sorting.md`) trust `$request->validated()` as already
correct. If the controller has to fall back with `??` or cast with `$request->boolean(...)` after calling
`validated()`, the FormRequest didn't finish its job — an ambiguous shape leaked past the boundary it's
supposed to own.

```php
// ❌ Normalization leaking into the controller
$data = $request->validated();
$flag = $request->boolean('some_flag');
$order = $data['order'] ?? 'asc';
```

```php
// ✅ FormRequest normalizes once; controller trusts validated() as-is
protected function prepareForValidation(): void
{
    $flag = $this->input('some_flag') ?? false;

    $this->merge([
        'some_flag' => in_array($flag, [true, false, 0, 1, '0', '1'], true) ? (bool) $flag : $flag,
        'order' => $this->input('order') ?? 'asc',
    ]);
}
```

Once a field is defaulted this way, drop `nullable` from its rule — it can no longer actually be null.

## Rewrite only what the rule already accepts

Normalization must never turn invalid input into a valid value. Rewrite only values the field's rule
accepts, and leave everything else as submitted so the rule rejects it with its own message. The one
deliberate exception is a default for absence, which also satisfies `required`, so default only a field
whose absence genuinely means that value. The list above is exactly what the `boolean` rule accepts.
The typed accessors cast instead: `$this->boolean()` turns `'banana'` into `false` and `'yes'` into
`true`, which the rule rejects, and `$this->integer()` turns `['5']` into `1`, which can pass `exists`
as a different record. Their `strict` flag doesn't fix this: `boolean()` still casts `'yes'`, and both
return the default for anything else, including an absent key, so a missing ID becomes `0` and passes
`required`. For an integer, use the same check the `integer` rule runs, and only on a key that was
submitted, since merging `null` into an absent optional field makes `integer` reject it:

```php
if ($this->has('customer_id')) {
    $customerId = filter_var($this->input('customer_id'), FILTER_VALIDATE_INT);

    $this->merge([
        'customer_id' => $customerId === false ? $this->input('customer_id') : $customerId,
    ]);
}
```

Match the rule's mode: `boolean:strict` and `integer:strict` accept no strings, so casting a string for
them would accept what they reject.

## Custom rules receive unvalidated values

Without `bail`, validation still runs an attribute's remaining rules after a format rule fails. A custom
rule or closure must therefore run safely on any submitted shape or value, without relying on rule order
or `bail`. Return early from a value it can't read, such as an array, a non-numeric string, or an
unparsable date, and leave that error to the format rule, or fail with its own message when no format
rule covers the field. A rule that throws instead turns invalid input into a server error. Use `bail`
when it gives the error set you want, not as the guard: it stops only the current attribute's remaining
rules and does not guarantee that a referenced attribute passed its own validation.

Judge "can't read" with the same strictness as the field's format rule. `date_format:Y-m-d` rejects
relative dates, overflowed dates such as `2024-02-30`, and non-canonical forms such as `2024-2-5`, all
of which `strtotime()` and `Carbon::parse()` accept. A looser check runs the business condition on
input the format rule already rejected and adds a second, misleading error. Mirror the rule's own check
— `createFromFormat('!Y-m-d', …)` and a round-trip comparison — and catch the `ValueError` that
`createFromFormat()` throws for a NUL byte, as Laravel's rule does.

A cross-field rule must apply the same check to every value it reads from another field, which may be
malformed whatever that field's rules say. Native rules are not immune: when the field has
`date_format`, Laravel's date comparison rules (such as `after:other_field`) throw `ValueError` if the
referenced date contains a NUL byte, even with `bail` on both fields. Recheck that behavior against the
installed framework rather than treating it as fixed.

For each field a custom rule reads, test each malformed shape and value that reaches it, and assert the
expected message.

## Two independent `??` fallbacks for the same value is a smell

If a default is computed once for driving a query and again, slightly differently, for what gets echoed
back to the frontend, those two formulas can silently drift out of sync on a future edit. Compute the
default once in `prepareForValidation()` so every consumer reads the same `validated()` value.

## Check the frontend contract before merging a default

Merging a default into `prepareForValidation()` changes what "absent" looks like by the time it reaches
`validated()` — e.g. a boolean field becomes `false` instead of `null` when the request omits it. That's
only safe if every frontend consumer of that prop treats `false` and `null` as equivalent; a strict
`=== null` check downstream would break. Verify before applying this pattern to a field whose "unset"
state currently matters.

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
into a Filter (see `blueprints/filters-and-sorting.md`) — the point is to stop hand-rolling per-field
defaults the accessor already does.

## Restoring optional query state into a form: check shape, ignore what doesn't fit

A GET page that preselects form values from the query string treats them as untrusted. This is the one
case where this file does not route input through a Form Request: an invalid preselection is simply
ignored, not turned into a validation redirect on page load. The submitted form is still validated by
its Form Request.

Any scalar key can arrive as an array (`?status[]=open`, `?customer_id[]=5`), so check its runtime
shape before a typed accessor or cast coerces it. The accessors fail differently on the same input.
`$request->enum()` hands the array straight to `tryFrom()`, which throws a `TypeError`:

```php
// ❌ ?status[]=open throws before the page renders
'status' => $request->enum('status', OrderStatus::class)?->value,

// ✅ check the runtime shape first, then the meaning
$status = $request->query('status');

'status' => is_string($status) ? OrderStatus::tryFrom($status)?->value : null,
```

`$request->integer()` casts instead (`(int) ['5']` is `1`), so an array-shaped ID silently preselects a
different record rather than none:

```php
// ❌ ?customer_id[]=5 preselects customer 1
'customer_id' => Customer::query()->find($request->integer('customer_id'))?->id,

// ✅ only a single integer value is considered
$customerId = filter_var($request->query('customer_id'), FILTER_VALIDATE_INT);

'customer_id' => $customerId === false ? null : Customer::query()->find($customerId)?->id,
```

Preselect a related record only when it is one of the options the form renders: resolve the ID through
the same query that builds those options, so it inherits that query's scoping, and ignore it otherwise.

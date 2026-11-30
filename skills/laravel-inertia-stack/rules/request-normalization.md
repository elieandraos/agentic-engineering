# Request Normalization

## Purpose

Where to put input coercion and defaulting for request params — `prepareForValidation()` on the
`FormRequest`, not `??` fallbacks or casts scattered across the controller — and how normalization
treats input whose shape or value is wrong. `validated-data.md` owns what `validated()` then contains;
`custom-validation-rules.md` owns custom rule classes and closures.

## A Form Request for every validated input

Use a Form Request whenever input requires validation or normalization, including a small rule set.
This overrides Boost's allowance for inline validation: every endpoint's rules and normalization have
one home. The Form Request holds no business logic. Optional query-string state restored into a form
on a GET page is the one exception: it is shape-checked and ignored when invalid, not validated (see
`form-options.md`).

## Why the FormRequest, not the controller

Actions and Filters (see `blueprints/filters-and-sorting.md`) trust `$request->validated()` as already
normalized. If the controller has to fall back with `??` or cast with `$request->boolean(...)` after calling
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

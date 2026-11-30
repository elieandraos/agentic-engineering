# Form Options

Select and filter options a page offers: where the options come from, what each option carries, how an
optional preselection is restored from the query string, and how the server validates against the same
source.

## Backed enum options

A backed enum used as select or filter options exposes a static `all()` method, instead of controllers
or tests mapping `::cases()` inline at each call site.

```php
// ✅ the enum owns the mapping
enum Priority: string
{
    case Low = 'low';
    case High = 'high';

    /**
     * @return array<int, array{label: string, value: string}>
     */
    public static function all(): array
    {
        return array_map(fn (self $case) => [
            'label' => $case->label(),
            'value' => $case->value,
        ], self::cases());
    }

    public function label(): string
    {
        return match ($this) {
            self::Low => 'Low',
            self::High => 'High',
        };
    }
}

// Controller
'priorities' => Priority::all(),

// ❌ do not inline the mapping at call sites
'priorities' => collect(Priority::cases())->map(fn ($case) => ['label' => $case->label(), 'value' => $case->value]),
```

- `all()` returns a plain `array`, not a `Collection` — the enum itself has no dependency on
  `Illuminate\Support\Collection`. A caller wraps it in `collect()` only if it needs collection methods.
- Replace every `::cases()`-mapping call site for that enum (index, create, edit pages, and tests) when
  introducing `all()` — don't leave some call sites inlined and others using it.
- Use the name `all()` consistently across every enum that adopts this pattern, rather than mixing
  `all()`, `options()`, and `toArray()` for what is otherwise the same shape.
- When one enum decides which closed catalog applies (a type with its own sub-options), return that
  catalog's enum class (`class-string<...>`), not an array of cases. Callers then use the class
  natively: `::all()` for options, `Rule::enum()` for validation, and `::tryFrom()` for labels. Do not
  add generic `BackedEnum` mapping or lookup helpers for this.
- Validate the field against the same enum whose `all()` feeds the options (`Rule::enum(Priority::class)`),
  so the server cannot accept a value the UI never offers. A closed choice list that exists only in a
  Vue page is a signal to introduce the enum — but only when the domain genuinely fixes the set; an open
  or user-managed list is not an enum.

## Model records as options: an explicit option projection

A select or filter option list is a different consumer from the page a model's detail `JsonResource`
was shaped for, even when both render the same model. Every Inertia prop is serialized into the page
response whether or not the page renders it, so reusing the detail resource for options ships its whole
field set — contact details, addresses, audit fields — once per option.

Give the option list an explicit projection of the fields its control reads, typically the submitted key
and the label:

```php
// ❌ every option carries the full detail resource
'customers' => CustomerResource::collection(Customer::query()->orderBy('name')->get()),

// ✅ an explicit option projection
'customers' => Customer::query()->orderBy('name')->get()
    ->map(fn (Customer $customer): array => ['id' => $customer->id, 'name' => $customer->name]),
```

A small dedicated option resource is an equally valid projection; follow whichever form the project
already uses. Either is an explicit projection — what matters is that the option
shape is chosen for its consumer rather than inherited from the detail page. A resource that is already
exactly the option shape can be reused as-is.

## Restoring a preselection from the query string: check shape, ignore what doesn't fit

A GET page that preselects form values from the query string treats them as untrusted. This is the one
case where input is not routed through a Form Request (see `request-normalization.md`): an invalid
preselection is simply ignored, not turned into a validation redirect on page load. The submitted form
is still validated by its Form Request.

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

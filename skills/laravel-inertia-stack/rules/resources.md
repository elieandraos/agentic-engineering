# Model Resources

## Purpose

Two related but distinct concerns govern model data sent to an Inertia page:

- **Invariant — no unauthorized exposure.** Every Inertia prop is serialized into the page response,
  whether or not the page renders it. A prop must never carry data the current user is not allowed to
  see.
- **Convention — an explicit response projection.** This stack meets that invariant by projecting model
  data explicitly rather than serializing a model or query result as-is. A **JsonResource** is the
  default projection: it states which fields the page receives and their shape.

A serialized model is not unsafe by itself — it honors `$hidden`, `$visible`, and `$appends`, and includes
only loaded relations. But its output follows the model's current state rather than the page's needs, so
a new column or a newly loaded relation reaches the page without anyone deciding it should. The
projection makes that decision explicit at the boundary.

Shared props that a starter kit already defines (such as the authenticated user) keep the kit's shape
unless a task changes them; the exposure invariant still applies to them.

## Responsibility split

| Concern | Where |
|---|---|
| Field selection and shape | `JsonResource` |
| Eloquent query | `Controller` |
| Data presentation | Vue page component |

## Naming and location

- Place resources in `app/Http/Resources/` — for example `app/Http/Resources/OrderResource.php`.
- Name each resource `{Model}Resource` — for example `OrderResource`.

## Resource structure

```php
/** @mixin Order */
final class OrderResource extends JsonResource
{
    public function toArray(Request $request): array
    {
        return [
            'id' => $this->id,
            'reference' => $this->reference,
            'total' => $this->total,
        ];
    }
}
```

## Key rules

- Declare the resource `final` (see `php-conventions.md`).
- Add `/** @mixin ModelClass */` PHPDoc on the class — enables model-property autocomplete and removes
  the need for a `@return` annotation on `toArray()`.
- Do not add a `@return` docblock to `toArray()` — the native return type declaration is sufficient.
- Only expose the fields the view actually needs, not the full model.

## Controller — wrap before passing to Inertia

```php
// index — paginated collection
public function index(): Response
{
    return Inertia::render('Orders/Index', [
        'orders' => OrderResource::collection(Order::query()->paginate()),
    ]);
}

// show — single resource
public function show(Order $order): Response
{
    return Inertia::render('Orders/Show', [
        'order' => OrderResource::make($order),
    ]);
}
```

Do not pass the model or query result itself:

```php
// ❌ the page receives whatever the model serializes — its fields follow the model, not the page
return Inertia::render('Orders/Index', [
    'orders' => Order::query()->paginate(),
]);
```

## Option lists are their own projection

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

## Exposing a relation — `whenLoaded()`, never a bare accessor, never model `$with`

**Problem:** a resource field that reads a relation directly (`$this->customer?->name`) looks fine
wherever the controller happens to eager-load it, but the resource itself has no memory of which caller
that was. Any other controller action, action class, or test that builds the same resource from a model
that didn't eager-load the relation triggers a silent N+1 — lazy-loaded once per row when the resource is
used on a collection — unless the project has enabled strict lazy-loading prevention. General
lazy-loading-prevention guidance (`Model::preventLazyLoading()`) belongs to `laravel-best-practices`'s
`db-performance.md`; this file does not assume either way whether a given project has enabled it.

**Fix — wrap relation access in `whenLoaded()`:**

```php
// ✅ never lazy-loads; the key is simply omitted from the JSON when not eager-loaded
'customer_name' => $this->whenLoaded('customer', fn () => $this->customer?->name),

// ❌ silently lazy-loads (N+1) in every controller action that didn't eager-load it
'customer_name' => $this->customer?->name,
```

**Do not reach for `protected $with = [...]` on the model to fix this instead.** It eager-loads the
relation on every fetch of that model anywhere in the app — every other controller action, every action
class's internal `->fresh()`, every factory call in every test — not just the one page that actually
needs it. Keep eager-loading explicit and endpoint-scoped (`->load()`/`->with()` in the specific
controller method that needs the field), and let `whenLoaded()` make the resource safe regardless of
which caller reaches it.

Loading is a side effect on the model. When a model method, support class, or accessor the resource
calls reads `$order->customer` only to answer a question, it loads the relation, and a later
`whenLoaded('customer')` field appears on pages that never asked for it — the serialized contract now
depends on that method's implementation. Unless loading is intended, such a method reuses a loaded
relation and otherwise queries without loading it:

```php
return $order->relationLoaded('customer')
    ? $order->customer !== null
    : $order->customer()->exists();
```

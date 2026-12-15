# Controllers

Conventions that apply to any controller in this stack. `blueprints/resource-controller.md` shows how a
controller composes with the Form Request, Policy, Action, and Resource into a complete endpoint set.

## Responsibility

A controller coordinates HTTP/Inertia behavior only: resolve the Form Request, authorize (declaratively,
before the method body runs — see `authorization.md`), delegate the mutation to an Action, build the
Resource for a read path, and return the appropriate response. No business logic in the method body.

Keep a conventional CRUD endpoint's orchestration local to its method. Introduce a private method when
it provides meaningful reuse, isolates a distinct responsibility, or materially improves readability,
not only to shorten a public method.

## Naming

This stack names controllers by their route resource, using the plural resource segment. This overrides
Boost's singular-controller naming default:

| Controller | Name | Example |
|---|---|---|
| Resource controller | `{Resources}Controller` | `OrdersController` for `orders` |
| Nested resource controller | `{Parent}{Resources}Controller` — singular parent, plural child | `OrderNotesController` for `orders/{order}/notes` |
| Single-action controller for a resource's operation | `{Resources}{Operation}Controller`, or `{Parent}{Resources}{Operation}Controller` when nested | `OrdersArchiveController`, `OrdersPdfExportController` |
| Singleton resource controller | `{Resource}Controller` — singular, because there is one | `ProfileController` for `settings/profile` |

## Resource controller or single-action controller

A business operation on an existing resource — archive, export, resend — gets a single-action
controller. When the operation genuinely represents an independent resource with its own lifecycle (it
is created and removed, listed, or carries its own state), model it as that resource's controller
instead, as Boost's routing guidance describes.

Do not introduce a generic shared `CrudController` base merely to force structural symmetry, and do not
add a `create`/`edit`/`show` method a feature has no route for. See "Non-CRUD and single-action
controllers are first-class" in `blueprints/resource-controller.md` for the shapes these take.

## Redirects and flash data

After a successful mutation, redirect with `to_route()` rather than rendering a page from the mutating
request. Give user feedback through Inertia flash data, using the key and value shape the project's
frontend already reads:

```php
Inertia::flash('message', __('Order created.'));

return to_route('orders.show', $order);
```

The `message` key above is illustrative. The flash key, its shape, and how the UI presents it (a toast,
a banner, inline text) are project decisions. When the project has no feedback convention yet, do not
invent a frontend contract inside a backend change — flash only what an existing consumer reads, or
agree the contract as part of the feature. The HTTP test owns asserting the flash data (see
`test-ownership.md`).

# Resource Controller Blueprint

How this stack's classes compose into a complete endpoint set. Conventions that apply to any single
controller — its responsibility, naming, redirects and flash data, and the choice between a resource and
a single-action controller — live in `rules/controllers.md`.

## Core composition

**Controller → Form Request → Policy/`#[Authorize]` → Action → Resource → Inertia/HTTP response.**

This is the reference composition for a full CRUD endpoint — not a mandatory sequence every endpoint must
implement. Include each component only when the endpoint actually needs what it does; see "Non-CRUD and
single-action controllers" below for real, non-exceptional endpoints that omit some of them. Do not
manufacture a component merely to make an endpoint structurally symmetrical with this reference shape.

- **Controller** — coordinates HTTP/Inertia behavior only (see `rules/controllers.md`).
- **Form Request** — every validated input, and its normalization (see
  `rules/request-normalization.md`).
- **Policy / `#[Authorize]`** — the authorization boundary where authorization is required, resolved
  before the method body runs (see `rules/authorization.md`).
- **Action** — mutations and business workflows, with their transaction and deferred side effects (see
  `rules/actions.md`).
- **Resource** — the explicit projection of model data the response carries (see `rules/resources.md`).
  An endpoint that sends no model data needs none.
- **Response** — Inertia is used for Inertia page responses; a valid endpoint may instead return a
  Resource directly, a binary response, a no-content response, or another appropriate HTTP response — see
  "Non-CRUD and single-action controllers" below for real examples of each.

### Worked example — full CRUD

```php
// StoreOrderRequest
final class StoreOrderRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'customer_id' => ['required', 'integer', 'exists:customers,id'],
            'notes' => ['nullable', 'string', 'max:1000'],
        ];
    }

    protected function prepareForValidation(): void
    {
        $customerId = filter_var($this->input('customer_id'), FILTER_VALIDATE_INT);

        $this->merge([
            'customer_id' => $customerId === false ? $this->input('customer_id') : $customerId,
        ]);
    }
}
```

```php
// OrdersController
final class OrdersController extends Controller
{
    #[Authorize('viewAny', Order::class)]
    public function index(): Response
    {
        $orders = Order::query()->latest()->latest('id')->paginate();

        return Inertia::render('Orders/Index', [
            'orders' => OrderResource::collection($orders),
        ]);
    }

    #[Authorize('create', Order::class)]
    public function store(StoreOrderRequest $request, CreateOrderAction $action): RedirectResponse
    {
        $order = $action->handle($request->user(), $request->validated());

        Inertia::flash('message', __('Order created.'));

        return to_route('orders.show', $order);
    }

    #[Authorize('view', 'order')]
    public function show(Order $order): Response
    {
        return Inertia::render('Orders/Show', [
            'order' => OrderResource::make($order),
        ]);
    }

    #[Authorize('update', 'order')]
    public function update(UpdateOrderRequest $request, Order $order, UpdateOrderAction $action): RedirectResponse
    {
        $order = $action->handle($request->user(), $order, $request->validated());

        Inertia::flash('message', __('Order updated.'));

        return to_route('orders.show', $order);
    }

    #[Authorize('delete', 'order')]
    public function destroy(Order $order, DeleteOrderAction $action): RedirectResponse
    {
        $action->handle($order);

        Inertia::flash('message', __('Order deleted.'));

        return to_route('orders.index');
    }
}
```

This example omits `create`/`edit`: a feature that renders dedicated create/edit Inertia pages implements
them the same way as `index`/`show`; a feature that doesn't (an API-style or modal-driven UI) simply has
no route for them. See "Non-CRUD and single-action controllers" below — omitting a resourceful method is
normal, not a gap to fill.

## Tenant boundaries — only when the project is multi-tenant

Tenancy is conditional, not a requirement of every project or every controller. This blueprint does not
prescribe one portable tenancy mechanism — a scoped route binding, a global Eloquent scope, and a
Policy-layer check against a request-scoped context are all valid designs, and none of them is *the*
answer to prescribe here. When a project genuinely is multi-tenant, identify, for the resource at hand,
where each of these is actually enforced:

- **Read scoping** — does the `index`/`show` query itself filter by tenant, or is that left to a global
  scope?
- **Authorization** — does the Policy check tenant membership?
- **Creation-time assignment** — does the Action stamp the tenant, and from what source?
- **Route-model isolation** — can a route parameter resolve to another tenant's record at all, and if
  so, what rejects it?

A project may answer these differently than another project on the same stack. Identify the actual
mechanism in the code under review rather than assuming any one of them.

When read scoping is a context-dependent global scope, see `rules/global-scope-tenancy.md` for the paths
it does not reach.

## Non-CRUD and single-action controllers are first-class

Four real, non-exceptional shapes. `rules/controllers.md` owns when an operation gets a single-action
controller rather than its own resource controller.

**A single-action `__invoke` controller** for an operation that isn't one of the seven resourceful
actions:

```php
final class OrdersArchiveController extends Controller
{
    #[Authorize('archive', 'order')]
    public function __invoke(Request $request, Order $order, ArchiveOrderAction $action): RedirectResponse
    {
        $action->handle($request->user(), $order);

        Inertia::flash('message', __('Order archived.'));

        return to_route('orders.index');
    }
}
```

**A single-action controller with no Inertia involvement at all** — for example a binary export
(`Illuminate\Http\Response` here, not Inertia's `Response`):

```php
final class OrdersPdfExportController extends Controller
{
    #[Authorize('view', 'order')]
    public function __invoke(Order $order, ExportOrderToPdfAction $action): \Illuminate\Http\Response
    {
        return $action->handle($order);
    }
}
```

**A single-action controller returning a Resource directly**, for an XHR/partial-update flow rather than
a page navigation:

```php
final class OrderNotesUpdateController extends Controller
{
    #[Authorize('update', 'note')]
    public function __invoke(UpdateOrderNoteRequest $request, OrderNote $note, UpdateOrderNoteAction $action): OrderNoteResource
    {
        $note = $action->handle($note, $request->validated());

        return OrderNoteResource::make($note);
    }
}
```

**A controller implementing fewer than the seven resourceful methods, with none of them mapped to
Inertia** — a pure API-style sub-resource controller embedded in an otherwise Inertia application:

```php
final class LabelsController extends Controller
{
    #[Authorize('viewAny', Label::class)]
    public function index(IndexLabelRequest $request): AnonymousResourceCollection
    {
        return LabelResource::collection(Label::query()->orderBy('name')->get());
    }

    #[Authorize('create', Label::class)]
    public function store(StoreLabelRequest $request, CreateLabelAction $action): LabelResource
    {
        return LabelResource::make($action->handle($request->user(), $request->validated('name')));
    }

    #[Authorize('delete', 'label')]
    public function destroy(Label $label, DeleteLabelAction $action): \Illuminate\Http\Response
    {
        $action->handle($label);

        return response()->noContent();
    }
}
```

## Explicitly out of the core

Not part of this blueprint's mandatory contract — optional patterns, loaded only when a feature genuinely
needs them:

- **Exports** (PDF/Excel) — a real, separate pattern (see the single-action export example above), not a
  CRUD requirement.
- **Filters and sorters** — see `blueprints/filters-and-sorting.md`; the base classes ship as reusable
  implementation templates (`templates/app/Filters/`, `templates/app/Sorts/`), not as part of this
  blueprint's core.
- **Admin-oriented list tooling** — bulk operations, admin tables, and similar administration-specific
  capabilities.

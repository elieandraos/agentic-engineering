# Actions

## Purpose

Business logic and mutations live in an **Action**, not the controller or the Form Request. This
overrides the extract-when-useful default in Boost's `architecture.md`: in this stack every mutation has
one discoverable owner,
reusable from HTTP, console, queue, and listener entry points. See `blueprints/resource-controller.md`
for how an Action fits between the Form Request and the Resource in the full controller composition —
this file owns only the Action's own shape.

## Naming and location

- Place actions in `app/Actions/{Domain}/` — for example `app/Actions/Orders/`.
- Name each action `{Verb}{Subject}Action`. The subject is usually a model — `CreateOrderAction`,
  `UpdateOrderAction`, `ArchiveOrderAction` — but a domain without models names what it acts on.
- Name the entry method `handle()`.
- A class that implements a package contract keeps the contract's class and method names — for example,
  Fortify's `ResetsUserPasswords::reset()`. These naming defaults apply to the project's own actions.

## Action structure

```php
final class CreateOrderAction
{
    /**
     * @param  array{customer_id: int, notes?: string|null}  $attributes
     */
    public function handle(User $user, array $attributes): Order
    {
        return Order::query()->create([
            ...$attributes,
            'created_by' => $user->id,
        ]);
    }
}
```

Wrap the work in `DB::transaction()` when the unit of work must be atomic — several writes that must
succeed or fail together, or a locked read (`lockForUpdate()`) followed by the write it protects. A
single write with no dependent writes does not need one. Side effects follow "Keep external
side-effect execution out of the transaction" below either way, because a caller may already have
opened a transaction.

The orchestrating Action — the one representing the complete atomic business operation — owns that
transaction. Actions it composes participate in it rather than opening redundant nested boundaries.
Nest a transaction only for a meaningful rollback boundary the caller recovers from, or for work with
independent execution requirements; a nested `DB::transaction()` does not retry on deadlock, whatever
attempts count it passes. When a composed Action relies on its caller's transaction, state that
precondition in its docblock.

Where code acquires a row lock with `lockForUpdate()`, prefer a distinct name for the freshly locked
instance, such as `$lockedOrder`, so later reads and writes cannot silently use the stale route-bound
one. A method that receives the model
without owning the locking operation uses the ordinary domain name (`Order $order`); when its
correctness depends on the caller holding the lock, state that precondition in its docblock.

`customer_id` is typed `int` here only because the corresponding Form Request's `prepareForValidation()`
normalizes it explicitly (see `request-normalization.md`) — the `integer` validation rule alone would
not justify that type (see `validated-data.md`).

## No HTTP concerns inside an Action

An Action must never resolve its own state by calling `request()`, `Auth::user()`, or any other
HTTP-layer global inside `handle()`. The controller resolves the current user, a route-bound model, or
any other value it has access to, and passes it into the Action as a plain, already-resolved argument
(a `User`, a `Model`, a scalar, a validated array — never a live request or auth facade call). An action
built this way can also run unchanged from a console command, job, or listener, none of which have an
HTTP request to resolve state from. An explicit application context holder, such as an organization
context, is not HTTP state; an Action may depend on it (see "Support classes" in
`eloquent-attributes.md`).

## Data payload convention

- Name the validated-array parameter `$attributes` — not `$data`, `$input`, or `$payload`.
- Add a `@param array{...}` PHPDoc shape on `handle()`, derived as `validated-data.md` describes: from
  which keys the Form Request guarantees and the runtime type each value actually has, not from rule
  names.
- When validated input mixes a model's attributes with nested or related input, select the attributes
  each persistence call takes (see `validated-data.md`).

## Validation errors raised by an Action

When an Action validates input it assembled — submitted fields merged with values it copies or derives —
a failure on a field the form doesn't submit lands under a key the form doesn't display, and the user
may receive no visible validation feedback. Keep errors on submitted fields under their own keys, and
report errors on the other fields under a key the form does display; when both fail, keep both. When
the same list of submitted fields serves both input assembly and error mapping, name it once so the two
can't drift.

One way to implement this, with a class constant naming the submitted fields:

```php
private const array SUBMITTED_FIELDS = ['delivery_date', 'notes'];

$validator = Validator::make($input, $this->rules($input));

if ($validator->fails()) {
    $errors = $validator->errors()->messages();
    $otherErrors = Arr::except($errors, self::SUBMITTED_FIELDS);

    throw ValidationException::withMessages([
        ...Arr::only($errors, self::SUBMITTED_FIELDS),
        // for example, the first copied-field error under a key the form displays
        ...($otherErrors === [] ? [] : ['form' => Arr::first($otherErrors)[0]]),
    ]);
}
```

The Action test asserts the exact error keys and messages, not only that validation failed; one HTTP
test proves the copied-field error reaches the key the page displays.

## Keep external side-effect execution out of the transaction; defer it with `afterCommit()`

`DB::transaction()` may contain whatever reads, locks, and writes the atomic unit of work actually
needs — a transaction is not limited to a single write. What must not happen inside it is the actual
*execution* of an external side effect: sending mail synchronously, calling another service, or a queued
job actually running. Invoking `dispatch()` chained with `->afterCommit()` from inside the transaction is
safe, and often the natural place for it:

```php
$order = DB::transaction(function () use ($attributes): Order {
    $order = Order::query()->create(Arr::except($attributes, 'line_items'));
    $order->lineItems()->createMany($attributes['line_items']);

    SendOrderConfirmation::dispatch($order)->afterCommit();

    return $order;
});
```

`afterCommit()` only registers the dispatch. The queue push, and the job's later execution by a worker,
happen once the outermost active transaction commits; if it rolls back, the dispatch is discarded and
the job is never enqueued. Without it, a worker can pick the job up before the commit and run against
data it cannot see yet, and a rollback leaves an already-queued job to run against data that no longer
exists.

Chain `afterCommit()` whenever the dispatching code could still be running inside a transaction —
including one opened by a caller the Action doesn't control — since `handle()` generally has no reliable
way to know that from the inside. It adds nothing only when every enclosing transaction has already
committed. A `database` queue on the same connection as the application transaction happens to hide
both risks, because the uncommitted job row is invisible to workers and rolls back with the rest; a
different connection, Redis, SQS, and similar drivers do not. Use `afterCommit()` either way rather than
relying on queue-driver or connection-specific behavior.

## Testing

See `test-ownership.md` for what an Action test asserts and where it lives.

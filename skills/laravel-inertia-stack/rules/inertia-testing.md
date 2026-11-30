# Inertia Testing

Asserting Inertia props, Resources, and flash data in HTTP tests. An Action, Policy, Filter, Sorter, or
Model test does not need this file.

## Warning: don't let a resource-built comparison stand in for the value a test is specifically responsible for proving

This specializes Boost's rule to assert a known value rather than one computed by the implementation.
The reusable `assertHasResource`/`assertHasPaginatedResource` macros (below) compare the actual Inertia
prop against a value built by instantiating the same production Resource the endpoint itself uses. That
comparison is appropriate when what an HTTP test needs to prove is integration — the correct Resource
class wraps the correct model instance for this route — because the Resource's own field-level
correctness is the Resource test's job (see `test-ownership.md`). It stops being appropriate
when the HTTP test is specifically responsible for proving a field's value or a transformation the
Resource performs: building the expected side of that assertion from the same Resource makes the
comparison self-referential — if the Resource's shape regresses in a way that stays internally
self-consistent, the test cannot catch it. In that case, assert the literal expected value instead of
deriving it from the Resource under test.

## Reusable Inertia testing macros

`hasResource`, `hasPaginatedResource`, `assertHasResource`, `assertHasPaginatedResource`, and
`assertHasInertiaFlash` are custom Pest/Inertia-testing macros this stack ships as a reusable
implementation template — see
[`templates/app/Providers/TestingServiceProvider.php`](../templates/app/Providers/TestingServiceProvider.php)
for the implementation, required packages, and registration/guard instructions. Install and register that
provider before writing a test that calls any of these macros; do not write a test that assumes they
exist without checking first. `assertHasInertiaFlash($key, $value)` asserts one key of Inertia's flash
data, so it works with whatever flash key and shape the project uses.

```php
test('an authenticated user can view an order', function () {
    $user = User::factory()->create();
    $order = Order::factory()->create();

    $this->actingAs($user)
        ->get(route('orders.show', $order))
        ->assertOk()
        ->assertHasResource('order', OrderResource::make($order));
});
```

This proves integration — the `show` route wraps the requested `$order` in `OrderResource` — which is
exactly the case the warning above allows. It would stop being appropriate if the test's actual
responsibility were proving a specific field transformation `OrderResource` performs; that case calls for
a literal expected value instead.

Keep these Resource comparison macros for HTTP integration checks. Add focused known-value assertions for
meaningful calculations, formatting, and conditional fields when they lack independent verification.
Do not require a separate assertion for every straightforward passthrough field or broadly replace the
macros with manual shape checks.

# Test Design

What a test must prove, and how its assertions and data prove it. `test-ownership.md` decides which layer
owns a behavior; `inertia-testing.md` covers Inertia prop, Resource, and flash assertions.

## Group assertions by scenario

Within one layer, keep related assertions from the same scenario together. A successful Action test may
verify submitted fields, defaults, tenant association, and audit fields in one pass; do not create a
separate test for each field solely to make each test assert one value. Keep materially different
contexts and failure paths separate. HTTP and Action tests still have distinct owners and remain separate.

## Consolidate by behavior, not by test count

Use a dataset when it makes the same behavior easy to verify across several cases. Do not optimize for
fewer files or tests: keep separate tests or files when that makes behavior easier to find, and avoid a
dataset whose unused parameters or placeholder callbacks make the tests harder to understand.

Before removing or consolidating a test, identify where each meaningful assertion remains protected.
Shared line coverage is not enough to call tests redundant: two tests can execute the same code while
checking different outcomes.

When testing a relationship or association, arrange the expected identity independently. If a test
explicitly supplies a creator, parent, or other related model, assert that exact model is returned or
persisted. Reading the expected ID back from the record under test can make the assertion circular and
miss a failure to preserve the supplied value.

## Reach the failure path a test names

A failure test proves a handler only if that handler produced the outcome. When an earlier guard — a
validation rule, a policy, a precondition check — refuses the same input with a similar error, a test
written for a later handler (a caught constraint violation, a recheck under lock, a fallback branch)
can pass without reaching it. Arrange input the earlier guard accepts, trigger the later failure at the
point the handler wraps, and assert what only that handler produces: its exact error keys and messages,
its rollback, or the state it leaves. Asserting only the exception class can't tell the paths apart.

```php
test('a sku taken after validation is refused with the sku error', function () {
    Product::creating(fn () => throw new UniqueConstraintViolationException(
        'mysql', 'insert into `products`', [], new PDOException('Duplicate entry'),
    ));

    try {
        app(CreateProductAction::class)->handle($user, productPayload());
        $this->fail('Expected a validation error.');
    } catch (ValidationException $exception) {
        expect($exception->errors())->toBe(['sku' => ['The sku has already been taken.']]);
    }
});
```

An injected exception proves how the application handles that exception, not that the database enforces
the constraint or that concurrent requests behave as intended. Where practical, confirm the test fails
when the intended handler is removed or broken. When several handlers can produce the same message, give
each its own test arranged with the state that picks it.

## Minimal test data — the attribute-level delta

This adds an attribute-level rule to the record-level minimalism of Boost's `test-data.md` ("create only
the records required to arrange the behavior or support an assertion"):

> Each test sets only the attributes required to establish its preconditions and prove the behavior under
> test. Set additional attributes only when they are material to the case — for example ordering,
> filtering, tenant isolation, a collision, an absence, or complete field mapping. "Minimal" does not mean
> incomplete coverage: a test specifically proving field mapping may intentionally provide the complete
> relevant payload.

## Scenario preconditions are explicit

Set every attribute that decides the behavior under test; leave factory randomness to incidental
data. A factory default is a valid precondition only while nothing the test does invalidates it.
Time is the common case. Boost's `isolation.md` freezes or moves time for date-dependent tests, but
Faker resolves relative bounds such as `'-1 year'` against the real clock, not the time `travelTo()`
or `freezeTime()` sets. A factory default such as "active today" can therefore describe another
state on the travelled-to date, and the test fails only on some days. A test that controls time
sets the dates its scenario depends on relative to that time.

## An unchanged record proves nothing by itself

An assertion that the operation left a record alone, such as another tenant's row, a deleted record
or an excluded state, proves the guard only when that record otherwise qualifies for the change.
Arrange it so that, without the guard, the operation would change it; otherwise the test passes
whether or not the guard works. For the same reason, an update test submits a value that differs
from the record's current one.

## Shared request/action payload builders

In this stack an Action receives the same validated array its Form Request produces (see
`actions.md`), so HTTP and Action tests for one domain often repeat the same large valid input.
When that repetition is real, a plain test helper may return a valid baseline array with per-test
overrides. It builds input arrays, not models — persisted state stays with model factories — and the
attribute-level rule above still applies: every value a test asserts on is passed as an explicit
override, never read back from the builder's default.

## Assertions over rendered output

Compare a value in the representation the boundary under test produces: the raw value for a return
value or a column, the escaped value for HTML (`e($value)`, or Laravel's escaping `assertSee()`), the
decoded value for JSON, and the extracted text for a PDF or other document. A raw value compared against
escaped output passes until Faker generates an apostrophe or an ampersand.

Absence assertions have a further trap: `->not->toContain(...)` over rendered output, such as a mail
body or a page, fails by chance when unrelated content can contain the value — for example a random UUID
in an action URL. In order of preference:

1. Control the fixture, so unrelated content cannot contain the value: generate known identifiers with
   `Str::createUuidsUsingSequence()`, one value per created model (it also sets `HasUuids` keys), or
   choose a hidden value that cannot occur in them.
2. Otherwise, exclude only the known irrelevant content (that identifier, that URL) before the
   assertion. Never strip broad parts of the output.

Either way, keep detection for every display format the value can appear in — for an amount, the raw
value, decimals, and thousands separators — not only the literal stored in the fixture.

`->not->toContain($a, $b)` passes as soon as one needle is missing, so it doesn't prove that none
appears. Give each needle its own `->not->toContain()`.

## Tests that change configuration, environment variables, or routes

When the suite's base test case uses cached configuration and routes, read `test-execution.md`'s
"Cached configuration and routes in tests" before writing a test that changes configuration, sets
environment variables, or registers routes.

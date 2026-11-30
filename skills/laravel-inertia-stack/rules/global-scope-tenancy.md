# Global-Scope Tenancy

Applies only when a project enforces tenant read scoping with a global Eloquent scope that reads a
runtime tenant context (see "Tenant boundaries" in `blueprints/resource-controller.md`). The scope
protects queries that start from the scoped model; the paths below start elsewhere or run without a
context, and fail silently or only at runtime.

## Through relations skip the intermediate model's scopes

`HasManyThrough` and `HasOneThrough` join the intermediate table and apply only its soft-delete
constraint, never its other global scopes. The far model's scopes still apply. Constrain the
intermediate table in the relation definition:

```php
public function customers(): HasManyThrough
{
    return $this->hasManyThrough(Customer::class, Order::class, 'agent_id', 'id', 'id', 'customer_id')
        ->whereColumn('orders.team_id', 'customers.team_id');
}
```

## Hand-built relation subqueries skip definition constraints

`has()`, `whereHas()`, and `withCount()`/`withAggregate()` merge the relation's definition `where`
constraints into their subquery; calling `getRelationExistenceQuery()` directly does not. Prefer those
builder methods. When a subquery must be built by hand (for example an `orderBy` over a count), mirror
them: resolve the relation under `Relation::noConstraints()` and chain
`->mergeConstraintsFrom($relation->getQuery())`, so it filters exactly what `withCount()` counts. Only
`where` constraints merge, not joins. This applies to any constrained relation, not only tenancy.

## Route binding of models outside the scope

A model the tenant scope doesn't cover still resolves another tenant's record through implicit binding,
so the request reaches the policy and can confirm the record exists. Choose a binding mechanism that
rejects it with a 404 before the controller runs: scoped child bindings under a tenant-scoped parent,
an overridden `resolveRouteBindingQuery()`, an explicit `Route::bind()`, or bringing the model under the
scope. Whichever is chosen, a binding that depends on the tenant context must sit behind whatever
establishes that context; otherwise it fails with a server error or resolves unscoped.

## Explicit tenant boundaries outside HTTP

For an Action that operates on a supplied tenant from a command, scheduled task, or job,
prefer explicit tenant scoping over changing ambient tenant context when the entire
operation can run independently of that context. Remove only the tenant global scope
that must be bypassed, preserve unrelated global scopes, and constrain every affected
query to the supplied tenant, including subsequent lookups, locks and mutations.

```php
Order::query()
    ->withoutGlobalScope(CurrentTeamScope::class)
    ->whereBelongsTo($team);
```

This example assumes an existing `team()` belongs-to relation and a project-defined
`CurrentTeamScope`. If downstream operations depend on ambient tenant context, establish
and restore that context instead. Do not bypass tenant authorization or rely on a
primary-key lookup alone after removing the tenant scope. Verify the explicit path
without an ambient context and with records belonging to another tenant.

## Queued work runs without the request's tenant context

A worker has no request. Carry the tenant identity explicitly, and establish the tenant context
when the operation depends on it. Passing models into the job or notification is not enough:

- Models restore without global scopes, but relations loaded at dispatch are reloaded through ordinary
  scoped queries while the job is unserialized, before `handle()` or job middleware runs. Dispatch
  without them (`#[WithoutRelations]`, or `$model->withoutRelations()`).
- Carry the tenant identifier explicitly, as a constructor argument or in Laravel `Context` (serialized
  into the job payload and hydrated before the job is unserialized), and establish the tenant context
  before any scoped query: a lazy-loaded relation, a count, a lookup.
- A long-running worker reuses one process across jobs and tenants. Clear or restore the tenant context
  when each job ends, including on failure (for example in job middleware with `try`/`finally`). A
  `scoped()` container binding is reset between jobs by `queue:work`; a static property, plain
  singleton, or runtime config value is not.

A synchronous queue, or a test that keeps the request's context, hides these failures. Exercise queued
work with no tenant context established.

## Validation `exists` and `unique` skip the scope

Both rules query the table through the query builder, so the tenant scope never applies, even when the
rule names the model (`Rule::exists(Customer::class)` resolves only its connection and table). Another
tenant's ID passes `exists`, and `unique` rejects a value another tenant already uses. Constrain each rule to the
tenant the scope reads, taking `$teamId` from the same tenant context:

```php
'customer_id' => ['required', 'integer', Rule::exists(Customer::class, 'id')->where('team_id', $teamId)],
'email' => ['required', 'email', Rule::unique(Customer::class)->where('team_id', $teamId)],
```

For `exists`, submit another tenant's record ID and assert the field's validation error. For `unique`,
assert that a value used only by another tenant passes and a value used in the current tenant fails.
That case also needs the database unique index to include the tenant column.

## Testing

Cross-tenant isolation covers queries, not only endpoints. Index, search, and export queries, counts,
sorts, filters, and through relations each need a case that seeds another tenant's records and asserts
they are excluded. Point the foreign record at the current tenant's **own** related record: a foreign
record whose far model is also foreign is dropped by the far model's scope and hides the bug. For a sort,
assert the order, not only the count.

An HTTP test does not depend on tenant context established manually in the test for its request to
work; the request lifecycle establishes it. Arrange steps may still establish context for tenant-scoped
setup, such as creating records through scoped models or calling an Action directly. A test that
verifies context establishment itself — the middleware or binding that sets it — starts with no context
established, so context left over from arrange cannot mask a missing or broken one.

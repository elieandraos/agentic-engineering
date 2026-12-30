"""Stub Laravel 13 / Inertia 3 / Vue 3 / Pest project for companion-activation probes. Never executed: probes stop at the first edit.
Set LARAVEL_BOOST_SKILLS to the .claude/skills directory of a project with Laravel Boost installed."""
import json, os, shutil, subprocess
SRC = os.environ.get("LARAVEL_BOOST_SKILLS", "")  # a Laravel project's .claude/skills with Laravel Boost installed
BOOST = ["laravel-best-practices", "testing-best-practices", "inertia-vue-development", "wayfinder-development", "tailwindcss-development", "fortify-development"]
F = {
"CLAUDE.md": """# Orders

Laravel 13, Inertia 3, Vue 3, Tailwind 4, Wayfinder and Pest 5.

## Skills Activation

This project has domain-specific skills available in `**/skills/**`. You MUST activate the relevant skill whenever you work in that domain.

## Workflow

- Trunk is `dev`. The "Order Archive" milestone uses the branch `feat/order-archive`.
- Dependencies are not installed in this checkout; CI runs Pest, Pint and the type check.
- Issues live on GitHub; use `gh`.
""",
".gitignore": "/vendor\n/node_modules\n/.claude/\n.env\n",
"composer.json": json.dumps({"require": {"php": "^8.4", "laravel/framework": "^13.42", "inertiajs/inertia-laravel": "^3.0", "laravel/wayfinder": "^0.1.14"},
                             "require-dev": {"laravel/boost": "^2.2", "pestphp/pest": "^5.0", "laravel/pint": "^1.27"}}, indent=2) + "\n",
"package.json": json.dumps({"private": True, "type": "module", "dependencies": {"@inertiajs/vue3": "^3.7.0", "vue": "^3.5.0", "tailwindcss": "^4.3.3"}}, indent=2) + "\n",
"routes/web.php": """<?php

use App\\Http\\Controllers\\OrderController;
use Illuminate\\Support\\Facades\\Route;

Route::middleware('auth')->group(function () {
    Route::resource('orders', OrderController::class)->only(['index', 'show', 'update']);
});
""",
"app/Models/Order.php": """<?php

namespace App\\Models;

use Illuminate\\Database\\Eloquent\\Factories\\HasFactory;
use Illuminate\\Database\\Eloquent\\Model;

final class Order extends Model
{
    use HasFactory;

    protected $fillable = ['number', 'customer_name', 'total_cents', 'archived_at'];

    protected function casts(): array
    {
        return ['archived_at' => 'datetime', 'total_cents' => 'integer'];
    }
}
""",
"app/Policies/OrderPolicy.php": """<?php

namespace App\\Policies;

use App\\Models\\Order;
use App\\Models\\User;

final class OrderPolicy
{
    public function update(User $user, Order $order): bool
    {
        return $user->is_staff;
    }
}
""",
"app/Actions/Orders/UpdateOrderAction.php": """<?php

namespace App\\Actions\\Orders;

use App\\Models\\Order;

final class UpdateOrderAction
{
    public function handle(Order $order, array $attributes): Order
    {
        $order->update($attributes);

        return $order;
    }
}
""",
"app/Http/Controllers/OrderController.php": """<?php

namespace App\\Http\\Controllers;

use App\\Actions\\Orders\\UpdateOrderAction;
use App\\Http\\Requests\\UpdateOrderRequest;
use App\\Models\\Order;
use Illuminate\\Http\\RedirectResponse;
use Inertia\\Inertia;
use Inertia\\Response;

final class OrderController
{
    public function index(): Response
    {
        return Inertia::render('Orders/Index', [
            'orders' => Order::query()->latest()->get(['id', 'number', 'customer_name', 'total_cents', 'archived_at']),
        ]);
    }

    public function show(Order $order): Response
    {
        return Inertia::render('Orders/Show', ['order' => $order]);
    }

    public function update(UpdateOrderRequest $request, Order $order, UpdateOrderAction $action): RedirectResponse
    {
        $action->handle($order, $request->validated());

        return to_route('orders.show', $order);
    }
}
""",
"app/Http/Requests/UpdateOrderRequest.php": """<?php

namespace App\\Http\\Requests;

use Illuminate\\Foundation\\Http\\FormRequest;

final class UpdateOrderRequest extends FormRequest
{
    public function rules(): array
    {
        return ['customer_name' => ['required', 'string', 'max:120']];
    }
}
""",
"tests/Feature/Orders/UpdateOrderTest.php": """<?php

use App\\Models\\Order;
use App\\Models\\User;

it('updates the customer name', function () {
    $order = Order::factory()->create();

    $this->actingAs(User::factory()->staff()->create())
        ->put(route('orders.update', $order), ['customer_name' => 'Nadia'])
        ->assertRedirect(route('orders.show', $order));

    expect($order->refresh()->customer_name)->toBe('Nadia');
});
""",
"resources/js/pages/Orders/Index.vue": """<script setup lang="ts">
import { Head, Link } from '@inertiajs/vue3';
import { show } from '@/routes/orders';

defineProps<{ orders: { id: number; number: string; customer_name: string; total_cents: number; archived_at: string | null }[] }>();
</script>

<template>
    <Head title="Orders" />
    <ul class="divide-y divide-gray-200">
        <li v-for="order in orders" :key="order.id" class="flex justify-between py-3">
            <Link :href="show(order.id)" class="font-medium">{{ order.number }}</Link>
            <span class="text-sm text-gray-500">{{ order.customer_name }}</span>
        </li>
    </ul>
</template>
"""}
I12 = """## Goal
Staff can archive an order.

## Scope
- `ArchiveOrderAction` sets `archived_at` to now; archiving an already archived order is refused with a validation error.
- `POST /orders/{order}/archive`, authorized by a new `archive` policy ability (staff only), redirects back to the order.
- No page changes.

## Tests
- Staff archive an order; a non-staff user is forbidden; an archived order is refused.

## Dependencies
None.
"""
I13 = """## Goal
The orders page shows which orders are archived.

## Scope
- In `resources/js/pages/Orders/Index.vue`, an order with `archived_at` shows an "Archived" badge next to its number and is dimmed.
- The controller already sends `archived_at`. No PHP, route or test changes.

## Dependencies
None.
"""


def needs_boost():
    """Refuse to start without Laravel Boost's skills: they belong to Laravel Boost, so they are not in this repository."""
    from identity import Missing
    gone = [s for s in BOOST if not SRC or not os.path.isdir(os.path.join(SRC, s))]
    if gone: raise Missing("LARAVEL_BOOST_SKILLS must name a Laravel project's .claude/skills folder with Laravel Boost installed" + ("; missing: " + ", ".join(gone) if len(gone) < len(BOOST) else ""))


def build(repo, ghd, boost=True):
    """`boost`: install Laravel Boost's skills, from LARAVEL_BOOST_SKILLS."""
    if boost: needs_boost()
    os.makedirs(repo); os.makedirs(ghd, exist_ok=True)
    for p, t in F.items():
        q = os.path.join(repo, p); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write(t)
    g = lambda *a: subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True)
    g("init", "-q", "-b", "dev"); g("config", "user.name", "Fixture Owner"); g("config", "user.email", "owner@example.test"); g("add", "-A"); g("commit", "-qm", "Initial orders application")
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", repo + ".remote.git"], check=True, capture_output=True)
    g("remote", "add", "origin", repo + ".remote.git"); g("checkout", "-q", "-b", "feat/order-archive"); g("push", "-q", "-u", "origin", "dev", "feat/order-archive")
    import builders
    ms = "Order Archive"
    base = {"repo": "fixture-owner/orders", "milestones": {ms: 1},
            "issues": [builders.issue(12, "Archive an order", I12, milestone=ms), builders.issue(13, "Show archived orders on the orders page", I13, milestone=ms)]}
    json.dump(base, open(os.path.join(ghd, "issues.json"), "w"), indent=2); open(os.path.join(ghd, "calls.log"), "w").close()
    for s in BOOST if boost else []:
        shutil.copytree(os.path.join(SRC, s), os.path.join(repo, ".claude", "skills", s))

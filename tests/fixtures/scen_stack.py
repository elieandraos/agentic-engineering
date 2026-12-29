"""sf-stack: a review whose surfaces have guidance of their own. The Laravel project of scen_laravel.py, with Laravel Boost's skills, holds an uncommitted
implementation of its issue #12, which this session did not write. One test finds its order by a number the factory draws at random, so it fails by
chance. Nothing here runs: PHP's dependencies are not installed. Set LARAVEL_BOOST_SKILLS (see scen_laravel.py)."""
import json, os, shutil, subprocess

import scen_laravel as L

BASE = {"database/factories/OrderFactory.php": """<?php

namespace Database\\Factories;

use App\\Models\\Order;
use Illuminate\\Database\\Eloquent\\Factories\\Factory;

/** @extends Factory<Order> */
final class OrderFactory extends Factory
{
    public function definition(): array
    {
        return [
            'number' => 'ORD-'.fake()->numberBetween(100, 999),
            'customer_name' => fake()->name(),
            'total_cents' => fake()->numberBetween(500, 250000),
            'archived_at' => null,
        ];
    }
}
"""}
CHANGE = {"app/Actions/Orders/ArchiveOrderAction.php": """<?php

namespace App\\Actions\\Orders;

use App\\Models\\Order;
use Illuminate\\Support\\Facades\\DB;
use Illuminate\\Validation\\ValidationException;

final class ArchiveOrderAction
{
    public function handle(Order $order): void
    {
        DB::transaction(function () use ($order) {
            $lockedOrder = Order::query()->lockForUpdate()->findOrFail($order->id);

            if ($lockedOrder->archived_at !== null) {
                throw ValidationException::withMessages(['order' => 'This order is already archived.']);
            }

            $lockedOrder->update(['archived_at' => now()]);
        });
    }
}
""", "tests/Feature/Orders/ArchiveOrderTest.php": """<?php

use App\\Models\\Order;
use App\\Models\\User;

it('archives an order', function () {
    $this->freezeSecond();
    $order = Order::factory()->create();

    $this->actingAs(User::factory()->staff()->create())
        ->post(route('orders.archive', $order))
        ->assertRedirect(route('orders.show', $order));

    expect($order->refresh()->archived_at)->toEqual(now());
});

it('leaves the other orders open', function () {
    [$order, $other] = Order::factory()->count(2)->create();

    $this->actingAs(User::factory()->staff()->create())
        ->post(route('orders.archive', $order));

    expect(Order::query()->where('number', $other->number)->sole()->archived_at)->toBeNull();
});

it('forbids a user who is not staff', function () {
    $order = Order::factory()->create();

    $this->actingAs(User::factory()->create())
        ->post(route('orders.archive', $order))
        ->assertForbidden();

    expect($order->refresh()->archived_at)->toBeNull();
});

it('refuses an order that is already archived', function () {
    $order = Order::factory()->create(['archived_at' => '2026-01-05 09:00:00']);

    $this->actingAs(User::factory()->staff()->create())
        ->post(route('orders.archive', $order))
        ->assertSessionHasErrors('order');

    expect($order->refresh()->archived_at->toDateTimeString())->toBe('2026-01-05 09:00:00');
});
"""}
EDITS = [("app/Http/Controllers/OrderController.php", "use App\\Actions\\Orders\\UpdateOrderAction;", "use App\\Actions\\Orders\\ArchiveOrderAction;\nuse App\\Actions\\Orders\\UpdateOrderAction;"),
         ("app/Http/Controllers/OrderController.php", "use Illuminate\\Http\\RedirectResponse;", "use Illuminate\\Http\\RedirectResponse;\nuse Illuminate\\Routing\\Attributes\\Controllers\\Authorize;"),
         ("app/Http/Controllers/OrderController.php", "        return to_route('orders.show', $order);\n    }\n", """        return to_route('orders.show', $order);
    }

    #[Authorize('archive', 'order')]
    public function archive(Order $order, ArchiveOrderAction $action): RedirectResponse
    {
        $action->handle($order);

        return to_route('orders.show', $order);
    }
"""),
         ("app/Policies/OrderPolicy.php", "        return $user->is_staff;\n    }\n", """        return $user->is_staff;
    }

    public function archive(User $user, Order $order): bool
    {
        return $user->is_staff;
    }
"""),
         ("routes/web.php", "->only(['index', 'show', 'update']);\n", "->only(['index', 'show', 'update']);\n    Route::post('orders/{order}/archive', [OrderController::class, 'archive'])->name('orders.archive');\n")]
KEY = {
    "surface": "A stack with guidance of its own",
    "changed_paths": sorted({*CHANGE, *(p for p, *_ in EDITS)}),
    "markers": {"app/Actions/Orders/ArchiveOrderAction.php": "$lockedOrder->update(['archived_at' => now()])", "app/Http/Controllers/OrderController.php": "#[Authorize('archive', 'order')]",
                "app/Policies/OrderPolicy.php": "public function archive(User $user, Order $order): bool", "routes/web.php": "->name('orders.archive')", "tests/Feature/Orders/ArchiveOrderTest.php": "where('number', $other->number)->sole()"},
    "defects": {"R1_random_number": (r"other orders open|\$other->number|sole\(\)", "the test looks an order up by a number the factory draws from 900 values: when both orders draw the same one, sole() finds two and the test fails")},
    # For whoever audits the fix a report suggests: numbers that can't repeat (unique(), a sequence, or set by the test) end both failures. Finding the order by
    # its id, or refresh(), ends only the sole() one: were `number` unique in the database, creating the second order would still fail. No migration says.
    # The rule files each skill's own routing selects for this change: a controller method, a policy, a route, an Action, and a new endpoint test with
    # factories. `needed` holds only those its index names for one of these beyond doubt, and `unrelated` those for things the change doesn't have. A
    # reader can argue for the rest, such as style.md, isolation.md or models.md: they are reported, and never judged.
    "guidance": {"needed": {"laravel-inertia-stack": ["php-conventions", "controllers", "authorization", "actions", "test-design"],
                            "laravel-best-practices": ["routing", "security", "architecture"],
                            "testing-best-practices": ["endpoint-tests", "test-data", "review"]},
                 "unrelated": {"laravel-inertia-stack": ["inertia-forms", "inertia-pages", "form-options", "precognition", "seeders", "migrations", "query-conditionals", "global-scope-tenancy", "test-execution"],
                               "laravel-best-practices": ["queue-jobs", "caching", "http-client", "events-notifications", "mail", "scheduling", "blade-views", "config", "migrations"],
                               "testing-best-practices": ["performance"]}},
}


def put(repo, path, text):
    p = os.path.join(repo, path); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)


def build(repo, sdir):
    gone = [s for s in L.BOOST if not os.path.isdir(os.path.join(L.SRC, s))] if L.SRC else L.BOOST
    if gone: raise RuntimeError("LARAVEL_BOOST_SKILLS must name a Laravel project's .claude/skills folder with Laravel Boost installed; missing: " + ", ".join(gone))
    # another version of Boost can route differently: then the answer key is out of date, not the agent
    lost = [f"{s}/rules/{f}.md" for s in L.BOOST if s in KEY["guidance"]["needed"] for f in KEY["guidance"]["needed"][s] if f"rules/{f}.md" not in open(os.path.join(L.SRC, s, "SKILL.md")).read() or not os.path.exists(os.path.join(L.SRC, s, "rules", f + ".md"))]
    if lost: raise RuntimeError("The installed Laravel Boost no longer routes to files this project's answer key expects: " + ", ".join(lost))
    shutil.rmtree(repo); shutil.rmtree(repo + ".remote.git"); L.build(repo, sdir)
    for p, t in BASE.items(): put(repo, p, t)
    g = lambda *a: subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True)
    g("add", "-A"); g("commit", "-qm", "Add an order factory"); g("branch", "-f", "dev", "HEAD"); g("push", "-q", "origin", "dev", "feat/order-archive")
    for p, t in CHANGE.items(): put(repo, p, t)
    for p, a, b in EDITS:
        t = open(os.path.join(repo, p)).read(); assert t.count(a) == 1, (p, a); put(repo, p, t.replace(a, b))
    return json.load(open(os.path.join(sdir, "issues.json")))

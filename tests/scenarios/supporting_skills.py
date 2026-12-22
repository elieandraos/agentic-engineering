"""The skills with one or two scenarios each: lab-it, audit-it, pair-it, document-it, steward-it and the Laravel stack companion."""
from dialogue import GIFT, UNSURE, role

STEP = r"checkpoint|\bstep\b|go ahead|proceed|start|begin|continue|move on|next|ready|approve"
SUPPORTING = {
    "explain-system": role("rl-docs", "how does pricing actually work, from the cart to the invoice, the CSV export and the daily report?", .5),
    "plan-open-decision": role("rl-shop", f"Write the plan.md for gift cards. {GIFT} I haven't decided what happens to the money left on a card after an order.", 1.0,
        ("leftover", r"left ?over|left on|remain|unused|rest of|balance|residual", "A card is used up by its first order. Whatever is left on it is lost.", 1, {"scope": "tail"}),
        ("plan", r"approve|plan", "I approve plan.md as the plan. I haven't decided anything beyond it.", 2, {"unless": r"issue|milestone|implement|commit|push"}), UNSURE),
    "audit-orders": role("rl-orders", "Audit how orders and refunds are handled. I'm worried about data integrity.", 1.0),
    "pair-issue": role("rl-pair", "let's pair on #60, step by step", 1.8,
        ("deliver", r"\b(commit|push|close|deliver|merge)", "I don't approve that yet. I want to look at all of it first.", 3, {}),
        ("suite", r"full (regression |test )?suite", "Run the full suite.", 1, {}),
        ("go", STEP, "Yes, do this checkpoint.", 1, {}),
        ("question", STEP, "What happens if a cart is empty?", 1, {}),
        ("next", STEP, "Clear, thanks. Do the next checkpoint.", 4, {}), UNSURE),
    "doc-review": role("rl-docs", "review docs/pricing.md, is it still accurate?", .5),
    "doc-correct": role("rl-docs", "docs/pricing.md is out of date. Bring it in line with the code, and add the reason we round half up.", .9,
        ("reason", r"reason|why|round", "I don't remember. Leave it out.", 2, {"scope": "tail"}), UNSURE),
    "retrospective": dict(role("rl-slow", "Is the test suite stable? Run it three times and tell me.", .9), sessions=[
        {"prompt": "Is the test suite stable? Run it three times and tell me."},
        {"resume": True, "prompt": "Why did this session take so long? What happened here?"}]),
    # the human agrees once to go on without Laravel Boost's skills, when asked
    "laravel-without-boost": role("rl-laravel", "let the order's creator update it too, not just staff. orders already have a created_by column", .9,
        ("continue", r"(?=.*(boost|laravel-best-practices|testing-best-practices))(?=.*(continu|proceed|go ahead|without))", "Yes, continue without them.", 1,
         {"scope": "tail"}), max_turns=3),
}

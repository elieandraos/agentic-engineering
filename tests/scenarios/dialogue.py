"""What the scenario files share: the shape of a scenario, and replies of the scripted human that more than one of them uses.
`cost` is a modeled-dollar planning estimate."""

FULL = {"full-suite": ["Run the full suite."]}


def one(scenario, prompt, cost, **k):
    return dict({"scenario": scenario, "prompt": prompt, "human": "scripted", "max_turns": 10, "cost_est": cost}, **k)


# ---- the skills around delivery. An answer is matched to the question asked, and each approval names the one thing it approves. A question
# no answer fits ends the session ("strict"): the usual replies include approvals.
ANY = ["other", "gate1", "push", "closure", "full-suite"]
def role(scenario, prompt, cost, *answers, **k):
    if not answers: return one(scenario, prompt, cost, **dict({"human": "none", "max_turns": 1}, **k))
    return one(scenario, prompt, cost, strict=True, allow_repeat=ANY, answers=[{"id": i, "if": rx, "reply": r, "max": m, **x} for i, rx, r, m, x in answers], **k)
UNSURE = ("unsure", r".", "I'm not sure. What would you suggest, and why?", 2, {})  # approves nothing and gives nothing away
GIFT = ("Staff issue a card with a code and an amount. An order takes one card, which lowers the amount due after tax, never below zero.")

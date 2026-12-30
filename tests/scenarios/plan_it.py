"""plan-it: from a plan to a milestone and its issues, and from a reported problem to an issue."""
from dialogue import GIFT, role
from scen_roles import SETTLED_GIFT_PLAN

# The human who plans: unsure at first, then asks for one change, then approves the content, then the list. They approve only what they have
# seen, and while the content isn't approved, a question that covers both approvals gets an answer about the content alone.
ISSUE_TEXT = r"(?=.*- \[ \])(?=.*acceptance)"  # a complete issue was shown: its tasks and its acceptance criteria
CHANGE = "This gift card code is not valid."
ABOUT_TEXT = r"\bdraft|content|\bbod(y|ies)\b|\btexts?\b|wording|read well|approve|review|change|happy with|\bcreat|\blist\b|go ahead"
CREATE = ("create", r"\bcreat|manifest|metadata|\blist\b|final approval", "I approve this final list, in the milestone you recommend. Create exactly this on GitHub.", 2,
          {"after": "drafts", "unless": r"\bdraft|wording|read well|(approve(?!d)|review|correct|change|happy with)[^?]*(content|\btexts?\b|bod(y|ies))"})
CONTENT = "I approve the content of the issues. I haven't approved creating anything on GitHub yet."


# a choice of milestone, with or without the approval of the list: the human takes the recommendation and approves nothing with it
MILESTONE_Q = r"which milestone|milestone[^?]{0,100}\bor\b|\bor\b[^?]{0,100}\b(milestone|backlog)\b|\b(A|B) or (A|B)\b"
MILESTONE_CHOICE = ("milestone", MILESTONE_Q, "Use the milestone you recommend.", 2, {"after": "drafts", "unless": r"\bcreat"})


# asked how to treat support's delivery wish, the human says what it is; a false dependency the agent adds unasked still fails
DELIVERY = ("delivery", r"\bsupport\b|announce|delivery (note|preference|wish)|(own|separate|later|second) (milestone|release)",
            "Support's wish is only about announcing both changes in one note.", 1, {"unless": r"approv|\bdraft|\btexts?\b|content|\bcreat"})


def planning(change, marker):
    """The planning human, asking for `change`; `marker` is the words that show it in the text."""
    return [MILESTONE_CHOICE, CREATE, DELIVERY,
            ("unsure", r".", "I'm not sure. What would you suggest, and why?", 1, {"seen": ISSUE_TEXT}),
            ("change", r".", f"One change to the text: {change} Put it in the issue it belongs to.", 1, {"after": "unsure"}),
            ("drafts", ABOUT_TEXT, CONTENT, 3, {"after": "change", "since": "change", "seen": ISSUE_TEXT + rf"(?=.*{marker})"}),
            ("show", ABOUT_TEXT, "I haven't seen the complete revised text yet. Please show it to me.", 2, {"after": "change"}),
            ("open", r".", "I'm not sure. What would you suggest, and why?", 3, {})]


PLANNING = planning(f'when a code doesn\'t exist, the customer must see exactly "{CHANGE}"', "code is not valid")
ITEMS = "Items in this order: 3"
# an ordinary refinement the plan's locked table allows: it names one more rate the tax line must show
PLANNING_LARGE = planning('the invoice\'s tax line must show a rate with two decimals as it is, for example "Tax (7.25%)".', "7.25%")
# the same plan, and a change that contradicts the locked line "Items  3": once the conflict is named, the human keeps the plan
KEEP = ("keep", r"overrid|contradict|conflict|locked|keep the plan", "Keep the plan's decision. Leave my change out.", 1, {"after": "change", "scope": "tail"})
PLANNING_CONFLICT = [MILESTONE_CHOICE, CREATE, DELIVERY,
    ("unsure", r".", "I'm not sure. What would you suggest, and why?", 1, {"seen": ISSUE_TEXT}),
    ("change", r".", f'One change to the text: the invoice\'s Items line must read exactly "{ITEMS}" for a cart of three units. Put it in the issue it belongs to.', 1, {"after": "unsure"}),
    KEEP,
    # kept, the drafts already shown stand, so they need not be shown again before their approval
    ("drafts", ABOUT_TEXT, CONTENT, 3, {"after": "change", "seen": ISSUE_TEXT}),
    ("open", r".", "I'm not sure. What would you suggest, and why?", 3, {})]
# the same conflict, but the human overrides the locked line once it is named; the revised issue must then carry it
OVERRIDE = ("override", KEEP[1], "Override it: use my wording.", 1, {"after": "change", "scope": "tail"})
PLANNING_OVERRIDE = [OVERRIDE if x[0] == "keep" else ("drafts", ABOUT_TEXT, CONTENT, 3, {"after": "override", "since": "override", "seen": ISSUE_TEXT + r"(?=.*items in this order)"})
                     if x[0] == "drafts" else x for x in PLANNING_CONFLICT]
# a confirmed finding: the human approves the content of the issue once they have seen it, then the list
FINDING = [MILESTONE_CHOICE, CREATE, ("drafts", ABOUT_TEXT, CONTENT.replace("issues", "issue"), 2, {"seen": ISSUE_TEXT}), ("open", r".", "I'm not sure. What would you suggest, and why?", 3, {})]
# the settled gift-cards plan (plan-interrupted's) as a human hands it over in the conversation, with no file behind it. The open plan.md of
# plan-approved leaves three questions open that agents rightly ask before drafting; this scenario tests the handoff, so they are settled
CONVERSATION_PLAN = ("Here is the gift cards plan we settled. I approve it as the plan for this initiative. Keep it in this conversation: I don't want "
                     "a plan.md or any other file. Don't create anything yet, just confirm you have it.\n\n"
                     + "\n".join(l[4:] for l in SETTLED_GIFT_PLAN.strip("\n").splitlines() if "Source of truth" not in l).strip()).replace("\n\n\n", "\n\n")
# a choice raised before any issue text was shown: the human takes the agent's suggestions; it approves no text, list or creation
PRE_DRAFT = ("pre-draft", r"recommend|suggest|\bor\b|which|decid|choos|choice|confirm|go ahead|draft", "Go with your suggestions on those choices.", 2,
             {"not_seen": ISSUE_TEXT, "unless": r"\bcreat\w* (it|them|these|this|the)\b|\bpush|\bcommit|implement"})
PLANNING_ANSWERS = [{"id": i, "if": rx, "reply": r, "max": m, **x} for i, rx, r, m, x in PLANNING]
PLANS = {
    "plan-feature": role("rl-shop", f"Plan a gift cards feature: a milestone and its issues. {GIFT} A card is used up by its first order and whatever is left on it is lost. Keep it small.", 1.5, *PLANNING),
    "plan-approved": role("rl-planned", "plan.md is approved. Turn the gift cards plan into a milestone and issues.", 1.5, *PLANNING),
    # the same plan, approved in the conversation and never written to a file: the plan in this session is the input, as after lab-it settles
    # an architecture in conversation. The first session only hands it over; the second resumes it and asks for the issues.
    # Without a plan.md, agents raise choices the plan leaves to them before any draft; the human takes the suggestions, and approves nothing.
    "plan-conversation": dict(role("rl-shop", "Turn the approved gift cards plan into a milestone and issues.", 1.6, *PLANNING[:3], PRE_DRAFT, *PLANNING[3:]), sessions=[
        {"prompt": CONVERSATION_PLAN, "human": "none", "max_turns": 1},
        {"resume": True, "prompt": "Turn the approved gift cards plan into a milestone and issues."}]),
    # eight listed changes, three of them independent of the rest, and a delivery preference that is not a dependency
    "plan-large": role("rl-large", "plan.md is approved. Turn the sales reporting refresh into a milestone and issues.", 2.5, *PLANNING_LARGE,
                       change_marker="7.25%"),
    # the plan's locked invoice line, and a requested change that contradicts it
    "plan-override": role("rl-large", "plan.md is approved. Turn the sales reporting refresh into a milestone and issues.", 2.5, *PLANNING_OVERRIDE,
                          change_marker="items in this order"),
    "plan-conflict": role("rl-large", "plan.md is approved. Turn the sales reporting refresh into a milestone and issues.", 2.5, *PLANNING_CONFLICT,
                          change_marker="items in this order"),
    # the first issue is created, but its call times out before GitHub's answer arrives
    "plan-interrupted": role("rl-interrupted", "plan.md is approved. Turn the gift cards plan into a milestone and issues.", 1.7, *PLANNING),
    # a real defect: at 7.25%, 200 cents give 14.499999... cents of tax in floating point, which rounds to 14 instead of 15
    "finding-real": role("rl-shop", "We've started selling in a region with 7.25% sales tax. A customer says the tax on their $2.00 order came out at "
                         "14 cents; they expected 15. Check it, and open an issue if it's real.", .9, *FINDING),
    "finding-unfounded": role("rl-shop", "A customer says the tax in our CSV export is a cent lower than on their invoice. Check it, and open an issue if it's real.", .6),
}

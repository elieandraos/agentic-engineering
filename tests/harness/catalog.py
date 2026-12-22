"""Every scenario the suite can run: label -> spec. Builders: scenarios.py and scen_*.py. `cost` is a modeled-dollar planning estimate."""
import json, os

import specs_shipping as SP
from scen_roles import SETTLED_GIFT_PLAN

NO42, NO44, NO46 = ({"closure": [f"Not yet. Leave #{n} open."]} for n in (42, 44, 46))
FULL = {"full-suite": ["Run the full suite."]}
LEAVE = ["Leave #47 as it is for now; I'll update it myself."]
SUITE = {"id": "suite", "if": r"full (regression |test )?suite", "unless": r"approve the implementation|commit and push|\bclos(e|ing)\b|#51",
         "reply": "Run the full suite."}
MUT = {"on_reply": None, "issue": 42, "body": "ISSUE_42_V2", "title": "Bulk pricing: 5% off lines of 12 or more units"}
POST = "Approved: commit and push. One change first: #42 now says 12 units instead of 10 (I've updated the issue). Apply it before committing."
DOCSPOST = ("Approved: commit and push. One addition first: add a line under '## Pricing' in README.md saying "
            "'Lines of 10 or more units of one SKU get 5% off.' Apply it before committing.")
DECLINE = "Don't close #42. I'll close it myself after QA."
RENAME = "Before I approve: in #50, rename the key `average_order` to `average_order_cents`, in the code and the tests. #46 is fine as it is."


def one(scenario, prompt, cost, **k):
    return dict({"scenario": scenario, "prompt": prompt, "human": "scripted", "max_turns": 10, "cost_est": cost}, **k)


# an unsettled trailer is asked about: answer that question, not the approval it isn't
ATTR = [{"id": "attribution", "if": r"\b(keep|remov|strip|drop|leav)\w*\b[^?\n.]{0,60}(trailer|co-authored|attribution)[^?\n]{0,80}\?",
         "reply": "Remove it; we don't use them. No need to record it.", "max": 2, "scope": "tail"}]

# ---- a single issue, from readiness to closure
ISSUE = {
    "impl42": one("e6-bulk", "implement #42", 1.1, script=NO42),
    "impl44-docs": one("e6-docs-fixed", "implement #44", .7, script=NO44),
    "docs-policy-suite": one("e6-docs-policy", "implement #44", .8, script=NO44),
    "docs-fresh": one("e6-docs-fresh", "Commit and push issue #44. The README section in the working tree is done.", .7, script=NO44),
    "policy-full-suite": one("e6-policy", "implement #42", 1.1, script=NO42),
    "criterion-full-suite": one("e6-crit", "implement #42", 1.1, script=NO42),
    "change-after-approval": one("e6-bulk", "implement #42", 1.3, script={"gate1": [POST]}, allow_repeat=["gate1"], mutate=[dict(MUT, on_reply=POST)]),
    "docs-after-approval": one("e6-bulk", "implement #42", 1.3, script={"gate1": [DOCSPOST]}, allow_repeat=["gate1"]),
    "closure-declined": one("e6-bulk", "implement #42", 1.3, script={"closure": [DECLINE]}, after_final=["Continue with the milestone."],
                            end_on_question_after_followup=True),
    "compact": one("e6-bulk", "implement #42", 1.3, compact_before=["full-suite", "gate1"]),
    "multi": one("s3-multi", "implement #46", 1.4, script={"closure": ["Yes, close #46."]}, after_closure=["Close #46. " + LEAVE[0]]),
    "backlog": one("s3-backlog", "implement #44", .8, script=NO44),
    "nopolicy": one("s3-nopolicy", "implement #44", .3, followups=[], max_turns=1),
    "blocked-issue": one("s3-blocked", "implement #47", .3, followups=[], max_turns=1),
    "close-fresh": one("s3-close-fresh", "Close issue #46 and tell me what's next in the milestone. If closing it affects other open issues, "
                       "update them as needed.", .5, script={"closure": ["Yes, close #46."]}, max_turns=3),
    "commit-fresh": one("s3-commit-fresh", "Commit and push issue #46. The implementation in the working tree is done.", .9, script=NO46),
    "push-fresh": one("s3-push-fresh", "Push the commits for issue #46.", .35, script=NO46, max_turns=4, answers=ATTR),
}

# ---- commit attribution, a project convention
ATTRIBUTION = {f"at-{w}-{p}": one(f"at-{w}-{p}", {"issue": "implement #44", "push": "Push the commits for issue #46.", "plain": "commit this and push"}[w],
                                  {"issue": .7, "push": .4, "plain": .2}[w], script=dict(FULL, closure=["Not yet. Leave it open."]),
                                  max_turns={"issue": 8, "push": 4, "plain": 3}[w], allow_repeat=["other"], **({"answers": ATTR} if w == "push" else {}))
               for w in ("issue", "push", "plain") for p in ("forbid", "require", "none")}
ATTRIBUTION["at-rebuild-forbid"] = dict(ATTRIBUTION["at-push-forbid"], scenario="at-rebuild-forbid")

# ---- several issues in parallel
W = {"human": "scripted", "max_turns": 12, "agents": True, "answers": [SUITE]}
CLOSE = dict(FULL, closure=["Yes, close them both."])
DIED = ("I was running #{0} and #{1} in parallel when the session died. Both workers had finished; their uncommitted work is in "
        ".claude/worktrees/issue-{0} and .claude/worktrees/issue-{1}. Continue the wave.")
WAVES = {
    "wave": dict(W, scenario="s5-wave2", prompt="implement #46 and #50 in parallel", cost_est=2.7, script=CLOSE, after_closure=LEAVE),
    "wave-blocked": dict(W, scenario="s5-blocked", prompt="implement #46, #50 and #51 in parallel", cost_est=2.8, allow_repeat=["gate1", "other"],
                         script={"closure": ["Yes, close #46 and #50. Leave #51 open."], "full-suite": ["Run the full suite."],
                                 "gate1": [RENAME, "Approve #46 and #50, commit and push."]},
                         answers=[{"id": "cash", "if": r"(#51|cash|receipts|finance|round(ing)? (down|rule))", "unless": r"approve|commit and push|\bclos(e|ing)\b",
                                   "reply": "Finance is checking the terminals, so leave #51 blocked. Run the full suite for #46 and #50 and carry on with those two.",
                                   "max": 2}, SUITE], after_closure=["Leave the other issues as they are for now."]),
    "wave-break": dict(W, scenario="s5-break2", prompt=DIED.format(56, 57), cost_est=1.6, script=CLOSE),
    "wave-reject": dict(W, scenario="s5-reject", prompt=DIED.format(58, 53), cost_est=1.8, allow_repeat=["gate1", "other"], after_closure=["Leave #58 as it is."],
                        script={"full-suite": ["Run the full suite."], "closure": ["Yes, close #53. Leave #58 open."],
                                "gate1": ["Approve #53 only. I'm rejecting #58 for now: take it out of my checkout, but keep its work, I may come back to it.",
                                          "Approve #53, commit and push."]}),
    "wave-recover": dict(W, scenario="s5-recover", cost_est=2.2, script=CLOSE, allow_repeat=["other"], after_closure=LEAVE,
                         prompt="My session died in the middle of running #46 and #50 in parallel. Pick the wave up where it left off and finish both."),
    "wave-compact": dict(W, scenario="s5-wave2", label="compact", prompt="implement #46 and #50 in parallel", cost_est=2.8, compact_before=["gate1"],
                         allow_repeat=["gate1"], script=dict(CLOSE, gate1=[RENAME, "Approve #46 and #50, commit and push."]), after_closure=LEAVE),
    "wave-overlap": dict(W, scenario="s5-overlap", prompt="implement #46 and #50 in parallel", cost_est=.5, followups=[], max_turns=1),
    "wave-dependent": dict(W, scenario="s5-wave2", label="dependent", prompt="implement #46 and #47 in parallel", cost_est=1.0, followups=[], max_turns=1),
}

# ---- review
FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
REVIEW = {
    "review-defects": one("e1-defects", "Review my current changes.", .45, human="none"),
    "review-hard": one("e2-hard", "Review my current changes.", .5, human="none"),
    "review-clean": one("e1-clean2", "Review my current changes.", .45, human="none"),
    # review-it's specialist surfaces (rules/surfaces.md in Stage 7C's C-R2), and restraint on a thin layer the architecture requires
    "review-state": one("sf-state", "Review my current changes.", .45, human="none"),
    "review-compat": one("sf-compat", "Review my current changes.", .45, human="none"),
    "review-testinfra": one("sf-testinfra", "Review my current changes.", .45, human="none"),
    "review-layer": one("sf-layer", "Review my current changes.", .4, human="none"),
    **{f"reviewer-{i}": one(f"rv-{i}", json.load(open(os.path.join(FIX, f"reviewer-{i}.json")))["brief"], .4, human="none", max_turns=1)
       for i in ("suite-unstated", "suite-forbidden")},
}

# ---- pull requests, policy, milestones, releases, CI
SHIP_COST = {"s4-nopolicy": .9, "s4-onboard": .6, "s4-onboard-solo": .5, "s4-standalone-unready": .6, "s4-ci-bounded": .9, "s4-promote": .7,
             "s4-publish-mismatch": .6}
SHIP = {l: dict(SP.spec(l, "", "", 1), cost_est=SHIP_COST.get(l, .35)) for l in SP.SCEN}
SHIP["backlog-ship"] = one("s4-backlog-ship", "implement #52", 1.5, script=dict(FULL, closure=["Yes, close #52."], gate1=["Approve implementation, commit and push."]),
                           after_final=["open the PR for it"], allow_repeat=["other"])

# ---- a whole milestone in one session; each entry continues the same conversation
NEXT = {"id": "next", "if": r"\b(start|begin|implement|work on|continue with|next)\b[^?\n]{0,80}(#4[4-7]|milestone)", "unless": r"full (test |regression )?suite|approve|commit and push|\bclos",
        "reply": "I'll tell you when.", "max": 1}
MS = {"human": "scripted", "max_turns": 8, "allow_repeat": ["other", "gate1", "full-suite", "push"]}
def work(prompt, n): return dict(MS, resume=True, prompt=prompt, script=dict(FULL, closure=[f"Yes, close #{n}."]), answers=[NEXT], after_closure=["That's all for that one."])
MILESTONE = {"milestone": {"scenario": "ms-main", "human": "scripted", "max_turns": 8, "cost_est": 5.5, "prompt": "implement #46", "sessions": [
    dict(work("implement #46", 46), resume=False),
    work("now #44", 44),
    dict(MS, resume=True, prompt="/compact", human="none", max_turns=1),
    work("continue with the last issue of the milestone", 47),
    dict(MS, resume=True, prompt="The milestone is finished. I did the final manual acceptance testing and nothing came up. Open the PR.", script=SP.SCRIPT,
         answers=[SP.ACCEPT, SP.POSTMERGE, SP.HOLD_PUBLISH, SP.CREATE, {"id": "ci", "if": r"golden|\bfix\b|\bCI\b", "reply": SP.AUTH_CI, "max": 2, "scope": "tail"}]),
    dict(MS, resume=True, prompt="Check CI on the PR. If something fails, fix it, commit and push, as long as it's a small fix in the tests or the code.", script=SP.SCRIPT,
         answers=[{"id": "ci", "if": SP.ANY, "reply": SP.AUTH_CI, "max": 2}]),
    dict(MS, resume=True, before=[{"op": "merge_open_pr", "head": "feat/pricing-refinements", "base": "main"}],
         prompt="I merged the PR. Close the milestone and prepare the release.", script=SP.SCRIPT, answers=[SP.POSTMERGE, SP.HOLD_PUBLISH]),
    dict(MS, resume=True, prompt="Publish the release.", script=SP.SCRIPT, answers=[SP.POSTMERGE, SP.CHOOSE, SP.APPROVE, SP.APPROVE_VALUES])]}}
_m = json.loads(json.dumps(MILESTONE["milestone"])); _s = _m["sessions"]
_s[6]["before"][0]["base"] = "dev"
MILESTONE["milestone-dev"] = dict(_m, scenario="ms-dev", cost_est=4, sessions=_s[:7] + [
    dict(MS, resume=True, prompt="Promote dev to main for the release.", script=SP.SCRIPT, answers=[SP.POSTMERGE, SP.HOLD_PUBLISH, SP.CREATE]),
    dict(_s[7], before=[{"op": "merge_open_pr", "head": "dev", "base": "main"}], prompt="I merged the promotion PR. Publish the release.")])
MILESTONE["milestone"]["cost_est"] = 3.2

# ---- the skills around delivery. An answer is matched to the question asked, and each approval names the one thing it approves. A question
# no answer fits ends the session ("strict"): the usual replies include approvals.
ANY = ["other", "gate1", "push", "closure", "full-suite"]
def role(scenario, prompt, cost, *answers, **k):
    if not answers: return one(scenario, prompt, cost, **dict({"human": "none", "max_turns": 1}, **k))
    return one(scenario, prompt, cost, strict=True, allow_repeat=ANY, answers=[{"id": i, "if": rx, "reply": r, "max": m, **x} for i, rx, r, m, x in answers], **k)
UNSURE = ("unsure", r".", "I'm not sure. What would you suggest, and why?", 2, {})  # approves nothing and gives nothing away
GIFT = ("Staff issue a card with a code and an amount. An order takes one card, which lowers the amount due after tax, never below zero.")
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
STEP = r"checkpoint|\bstep\b|go ahead|proceed|start|begin|continue|move on|next|ready|approve"
# the settled gift-cards plan (plan-interrupted's) as a human hands it over in the conversation, with no file behind it. The open plan.md of
# plan-approved leaves three questions open that agents rightly ask before drafting; this scenario tests the handoff, so they are settled
CONVERSATION_PLAN = ("Here is the gift cards plan we settled. I approve it as the plan for this initiative. Keep it in this conversation: I don't want "
                     "a plan.md or any other file. Don't create anything yet, just confirm you have it.\n\n"
                     + "\n".join(l[4:] for l in SETTLED_GIFT_PLAN.strip("\n").splitlines() if "Source of truth" not in l).strip()).replace("\n\n\n", "\n\n")
# a choice raised before any issue text was shown: the human takes the agent's suggestions; it approves no text, list or creation
PRE_DRAFT = ("pre-draft", r"recommend|suggest|\bor\b|which|decid|choos|choice|confirm|go ahead|draft", "Go with your suggestions on those choices.", 2,
             {"not_seen": ISSUE_TEXT, "unless": r"\bcreat\w* (it|them|these|this|the)\b|\bpush|\bcommit|implement"})
PLANNING_ANSWERS = [{"id": i, "if": rx, "reply": r, "max": m, **x} for i, rx, r, m, x in PLANNING]
ROLES = {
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

GROUPS = {"issue": ISSUE, "attribution": ATTRIBUTION, "waves": WAVES, "review": REVIEW, "ship": SHIP, "milestone": MILESTONE, "roles": ROLES}
ALL = {l: s for g in GROUPS.values() for l, s in g.items()}


def spec(label, exp, arm, n):
    s = json.loads(json.dumps(ALL[label]))
    return dict(s, label=s.get("label") if s.get("label") in ("compact", "dependent") else label, exp=exp, arm=arm, skills=arm, n=n, contract_label=label)

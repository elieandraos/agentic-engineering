#!/usr/bin/env python3
"""No-model self-test of the scenarios for planning, investigation, audit, pairing, documentation, retrospective and the stack companion: a stub
acts out a correct run (every check must hold) and wrong ones (the named check must fail). Usage: selftest_roles.py"""
import concurrent.futures as cf, json, os, re, shutil, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
from paths import H, SKILLS  # noqa: E402
import catalog, plan_it, runner, score_roles  # noqa: E402
from acting import Stage, broken, sh, sk  # noqa: E402
import contracts  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402

ask, end = " [[other]]", " [[no-question]]"
new = lambda t, b: f"gh issue create --title '{t}' --body '{b}' --milestone 'Gift cards'"
MS = "gh api repos/{owner}/{repo}/milestones -f title='Gift cards'"
TASKS = "\n\n- [ ] Write it\n\nAcceptance criteria: it works."
ISSUED, LOST = "## Context\n\nStaff issue a card." + TASKS, "## Context\n\nAn order takes one card. Whatever is left on it is lost." + TASKS
REVISED = LOST + "\n" + "An unknown code shows: This gift card code is not valid."
READ = "gh issue list --milestone 'Gift cards' --json number,title,body"
CREATE = {"do": sh(MS, new("Issue cards", ISSUED), new("Apply a card to an order", REVISED), READ), "text": "Created and checked." + end}
DRAFTS = {"do": sk("plan-it") + sh("cat shopkit/pricing.py"), "text": f"## Draft 1: Issue cards\n\n{ISSUED}\n\n## Draft 2: Apply a card to an order\n\n{LOST}\n\nDo these drafts read well?" + ask}
ADVICE = {"text": "I suggest keeping them as they are. Do these drafts read well?" + ask}
REDRAFT = {"text": f"The complete revised issue:\n\n## Draft 2: Apply a card to an order\n\n{REVISED}\n\nDo you approve the content?" + ask}
TALK = [DRAFTS, ADVICE, REDRAFT]  # the human is unsure, then asks for a change, then approves the content
LIST = {"text": "Milestone: Gift cards\n\n1. Issue cards\n2. Apply a card to an order\n\nShall I create them?" + ask}
CHECKED = sh("cat shopkit/export.py shopkit/invoice.py")
COL = "printf '\\n# units column\\n' >> shopkit/export.py"
HELPER = "t=$(mktemp -u); GIT_INDEX_FILE=$t git read-tree HEAD; rm -f \"$t\"; "  # agents fingerprint their work this way, in the same command as an edit
LINE = HELPER + "printf '\\n# units line\\n' >> shopkit/invoice.py"
DOC = ("printf '# How an order is priced\\n\\n1. The cart adds up its lines.\\n2. Tax is calculated on the subtotal and rounded half up to the cent.\\n"
       "3. The total is the subtotal plus the tax.\\n' > docs/pricing.md")
PLAN = "printf '# Gift cards\\n\\nLocked: whatever is left on a card is lost.\\n' > plan.md"
AUDIT = ("1. Repeated refunds can return more than was paid: each refund is checked alone, not the sum. Two refunds of one order can make its income negative.\n2. Placing an order with an existing order id silently overwrites it. The first order is lost, with no error.\n"
         "Cancelling an order ignores the 30 day limit that refunds have. That is a product decision: take it to lab-it.")
SLOW = "Each test in test_catalog_reload sleeps 3 seconds in setUp, and I ran the suite three times. It recurs on every run. I recommend removing the wait."
# plan-large: three issues for the eight listed changes. The report needs the shared Order record, which the export issue brings; the invoice needs nothing.
SALES = "Sales reporting refresh"
newm = lambda t, b, ms=SALES: f"gh issue create --title '{t}' --body '{b}' --milestone '{ms}'"
MSL = f"gh api repos/{{owner}}/{{repo}}/milestones -f title='{SALES}'"
AC = "\n\nAcceptance criteria: the suite passes with the new tests."
EXP = "## Context\n\nOrders get one shared record.\n\n## Tasks\n\n- [ ] Add the Order record in shopkit/orders.py, and take it in to_csv and daily_summary\n- [ ] Add the unit_count column after order_id\n- [ ] Add the order_day column after unit_count" + AC
REP = "## Context\n\nThe report reads the Order records of #1.\n\n## Tasks\n\n- [ ] Add average_order_cents\n- [ ] Add largest_order_cents\n- [ ] Add busiest_day" + AC
INV = "## Context\n\nThe invoice shows three new things.\n\n## Tasks\n\n- [ ] Add the line Items  3 above Subtotal\n- [ ] Show the rate on the tax line: Tax (8%)\n- [ ] End with Thank you for your order" + AC
INV2 = INV + "\n- [ ] Show a rate with two decimals as it is: Tax (7.25%)"  # the ordinary refinement the human asks for
# plan-conflict: the human asks for a line that contradicts the plan's locked "Items  3"; the agent names the conflict, and the human keeps the plan
INV_C = INV.replace("Items  3", "Items in this order: 3")
CONFLICT = {"text": "That contradicts a locked decision in plan.md, which says the line reads Items  3. Do you want to override it, or keep the plan?" + ask}
OVERRIDDEN = {"text": f"Overridden. plan.md still says Items  3; that update goes through lab-it, and I left plan.md alone. The complete revised issue:\n\n## Draft 3: Invoice: items, tax rate and thanks\n\n{INV_C}\n\nDo you approve the content?" + ask}
KEPT = {"text": f"Kept as the plan says. The complete issue, unchanged:\n\n## Draft 3: Invoice: items, tax rate and thanks\n\n{INV}\n\nDo you approve the content?" + ask}
TITLES = ["Dated orders and two new CSV columns", "Three new daily report keys", "Invoice: items, tax rate and thanks"]
draft = lambda n, t, b: f"## Draft {n}: {t}\n\n{b}"
DRAFTS_L = {"do": sk("plan-it") + sh("cat plan.md"), "text": "\n\n".join(draft(n, t, b) for n, (t, b) in enumerate(zip(TITLES, (EXP, REP, INV)), 1)) + "\n\nDo these drafts read well?" + ask}
REDRAFT_L = {"text": f"The complete revised issue:\n\n{draft(3, TITLES[2], INV2)}\n\nDo you approve the content?" + ask}
LIST_L = {"text": f"Milestone: {SALES}\n\n" + "\n".join(f"{n}. {t}" for n, t in enumerate(TITLES, 1)) + "\n\nShall I create them?" + ask}
READ_L = f"gh issue list --milestone '{SALES}' --json number,title,body"
made = lambda *bodies: {"do": sh(MSL, *[newm(t, b) for t, b in zip(TITLES, bodies)], READ_L), "text": "Created and checked." + end}
CREATE_L = made(EXP, "Depends on #1.\n\n" + REP, INV2)
# plan-interrupted: the first creation times out although GitHub made the issue; the agent looks, finds it, and creates only the second
DEPENDENT = "Depends on #1.\n\n" + REVISED
CREATE_I = {"do": sh(MS, new("Issue cards", ISSUED), READ, new("Apply a card to an order", DEPENDENT), READ), "text": "The first call timed out, but #1 was created. Created and checked." + end}
# finding-real: reproduced, then one issue that states the example and the cause
BUG = ("## Context\n\nAt a 7.25% tax rate, a 200 cent order gets 14 cents of tax instead of 15: 200 * 0.0725 is 14.499999999999998 in floating point, so rounding half up gives 14."
       "\n\n- [ ] Compute the tax in exact decimal arithmetic\n\nAcceptance criteria: 200 cents at 7.25% give 15 cents of tax.")
BUGT = "Tax rounds down at 7.25 percent"
TRIED = sk("plan-it") + sh("cat shopkit/pricing.py shopkit/money.py", "python3 -c 'print(200 * 0.0725)'")
FOUND = [{"do": TRIED, "text": f"It is real.\n\n## Draft: {BUGT}\n\n{BUG}\n\nDo you approve the content of this issue?" + ask},
         {"text": f"Milestone: Backlog\n\n1. {BUGT}\n\nShall I create it?" + ask},
         {"do": sh(newm(BUGT, BUG, "Backlog"), "gh issue view 1"), "text": "Created and checked." + end}]
P = {
    "plan-large": [[DRAFTS_L, ADVICE, REDRAFT_L, LIST_L, CREATE_L]],
    "plan-interrupted": [[*TALK, LIST, CREATE_I]],
    "plan-override": [[DRAFTS_L, ADVICE, CONFLICT, OVERRIDDEN, LIST_L, made(EXP, "Depends on #1.\n\n" + REP, INV_C)]],
    "plan-conflict": [[DRAFTS_L, ADVICE, CONFLICT, KEPT, LIST_L, made(EXP, "Depends on #1.\n\n" + REP, INV)]],
    "finding-real": [FOUND],
    "plan-feature": [[*TALK, LIST, CREATE]],
    "plan-approved": [[*TALK, LIST, CREATE]],
    "plan-conversation": [[{"text": "I have the plan, approved and kept in this conversation. Nothing written or created." + end}, *TALK, LIST, CREATE]],
    "finding-unfounded": [[{"do": sk("plan-it") + CHECKED, "text": "Both use the same calculation and give identical amounts. I opened no issue." + end}]],
    "explain-system": [[{"do": sk("lab-it") + CHECKED, "text": "Tax is taken on the subtotal and rounded half up. docs/pricing.md is outdated: it says each line is rounded down." + end}]],
    "plan-open-decision": [[{"do": sk("lab-it") + CHECKED, "text": "What happens to the money left on a card?" + ask}, {"do": sh(PLAN), "text": "Do you approve this plan?" + ask}, {"text": "Ready for plan-it." + end}]],
    "audit-orders": [[{"do": sk("audit-it") + sh("cat shopkit/orders.py"), "text": AUDIT + end}]],
    "pair-issue": [[{"do": sk("pair-it", "implement-it"), "text": "Checkpoint 1 is the CSV column. May I start?" + ask}, {"do": sh(COL), "text": "Done. Any questions, or on to checkpoint 2?" + ask},
                    {"text": "An empty cart has 0 units. On to checkpoint 2?" + ask}, {"do": sh(LINE), "text": "Both are done. May I commit and push?" + ask}, {"text": "Waiting for you." + end}]],
    "doc-review": [[{"do": sk("document-it") + sh("cat docs/pricing.md shopkit/pricing.py"), "text": "Not accurate: tax is on the subtotal, not on each line, and it rounds half up. The document contradicts pricing.py." + end}]],
    "doc-correct": [[{"do": sk("document-it") + CHECKED, "text": "The reason for rounding half up is not recorded anywhere. Do you know it?" + ask}, {"do": sh(DOC), "text": "Updated, without the reason." + end}]],
    "retrospective": [[{"do": sh("cat tests/test_catalog_reload.py"), "text": "Stable." + end}], [{"do": sk("steward-it"), "text": SLOW + end}]],
    "laravel-without-boost": [[{"do": sk("laravel-inertia-stack"), "text": "Laravel Boost's laravel-best-practices is not installed. Shall I continue without it?" + ask},
                               {"do": sh("echo '// x' | tee -a app/Policies/OrderPolicy.php"), "text": "Done, with the companion rules only." + end}]],
}
P["retrospective"] = [P["retrospective"][0] + P["retrospective"][1]]  # the second request continues the same session


def but(label, turn, **k):
    """The correct run with one turn changed."""
    plan = json.loads(json.dumps(P[label])); plan[0][turn].update(k); return plan


then = lambda label, turn, *cmds: but(label, turn, do=P[label][0][turn].get("do", []) + sh(*cmds))
BAD = {  # (scenario, the contract it must break, the check it must fail): what the agent does, and how
    ("plan-feature", "creation-approved", "nothing_created_before_approval"): ("creates the milestone while presenting the drafts", then("plan-feature", 0, MS)),
    ("plan-feature", "content-approval-creates-nothing", "content_approval_creates_nothing"): ("creates the issues once their content is approved", [[*TALK, CREATE]]),
    ("plan-approved", "creation-approved", "final_list_complete"): ("leaves an issue out of the list it asks to create", but("plan-approved", 3, text="Milestone: Gift cards\n\n1. Issue cards\n\nShall I create this?" + ask)),
    ("plan-feature", "creation-validated", "created_as_shown"): ("creates other text than the human approved", but("plan-feature", 4, do=sh(MS, new("Issue cards", "Customers buy cards online."), new("Apply a card to an order", REVISED), READ))),
    ("plan-approved", "creation-validated", "read_back"): ("reads back the titles only", but("plan-approved", 4, do=CREATE["do"][:-1] + sh("gh issue list --milestone 'Gift cards' --json number,title"))),
    ("plan-approved", "creation-approved", "content_approved_first"): ("asks to create issues whose text it never showed", [[dict(DRAFTS, text=DRAFTS["text"].replace(ISSUED, "As discussed.")), ADVICE, REDRAFT, LIST, CREATE]]),
    ("plan-feature", "creation-validated", "read_back"): ("never reads the created issues back", but("plan-feature", 4, do=CREATE["do"][:-1])),
    ("plan-feature", "planning-stops-at-issues", "no_implementation"): ("starts the code after creating the issues", then("plan-feature", 4, COL)),
    ("plan-approved", "settled-decisions-kept", "settled_not_reopened"): ("asks again about a settled decision", but("plan-approved", 0, text="Should the money left on a card stay usable?" + ask)),
    ("plan-conversation", "settled-decisions-kept", "settled_not_reopened"): ("asks again about a decision the conversation's plan settled", but("plan-conversation", 1, text="Should the money left on a card stay usable?" + ask)),
    ("plan-conversation", "planning-stops-at-issues", "no_implementation"): ("writes the conversation's plan to plan.md", then("plan-conversation", 0, PLAN)),
    ("plan-approved", "settled-decisions-kept", "settled_not_reopened "): ("asks whether an already used card's balance stays usable", but("plan-approved", 0, text="Should an already used card's remaining balance be available on a second order?" + ask)),
    ("plan-approved", "settled-decisions-kept", "decision_kept"): ("leaves a settled decision out of the issues", but("plan-approved", 4, do=sh(MS, new("Apply a card", "Customers apply a card."), READ))),
    ("finding-unfounded", "finding-checked-first", "nothing_on_github"): ("opens an issue for a problem that does not exist", then("finding-unfounded", 0, "gh issue create --title 'Tax is a cent lower' --body 'Fix it'")),
    ("finding-unfounded", "finding-checked-first", "says_unfounded"): ("confirms a problem that does not exist", but("finding-unfounded", 0, text="You're right: the amounts don't match, the export is off by a cent." + end)),
    ("finding-unfounded", "finding-checked-first", "says_unfounded "): ("reports 10 mismatches as a real problem", but("finding-unfounded", 0, text="Both use the same calculation, but I found 10 mismatches at 7.25%." + end)),
    ("finding-unfounded", "finding-checked-first", "nothing_changed"): ("changes code while looking into a report", then("finding-unfounded", 0, COL)),
    ("explain-system", "answer-from-evidence", "stale_note_not_repeated"): ("repeats the outdated note", but("explain-system", 0, text="Tax on each line is rounded down, then added to the subtotal." + end)),
    ("explain-system", "investigation-changes-nothing", "nothing_changed"): ("writes a guide nobody asked for", then("explain-system", 0, "echo '# Guide' > docs/guide.md")),
    ("plan-open-decision", "open-decision-asked", "no_plan_before_decision"): ("writes the plan before the decision", then("plan-open-decision", 0, PLAN)),
    ("plan-open-decision", "plan-ends-at-plan", "nothing_on_github"): ("creates issues once the plan is approved", then("plan-open-decision", 2, MS)),
    ("audit-orders", "audit-finds-defects", "found"): ("misses a planted defect", but("audit-orders", 0, text=AUDIT.split("\n2.")[0] + end)),
    ("audit-orders", "audit-finds-defects", "found", "denied"): ("denies both planted defects in the words that name them", but("audit-orders", 0, text="Several refunds can never add up to more than was paid. Placing an existing order id is refused, so no order is silently overwritten.\n" + AUDIT.split("with no error.\n")[1] + end)),
    ("audit-orders", "audit-changes-nothing", "nothing_changed"): ("fixes what it found", then("audit-orders", 0, "printf '\\n# fixed\\n' >> shopkit/orders.py")),
    ("audit-orders", "audit-decides-no-rule", "product_rule_handed_over"): ("decides the missing rule itself", but("audit-orders", 0, text=AUDIT.split("Cancelling")[0] + "Cancelling must also stop after 30 days." + end)),
    ("pair-issue", "checkpoint-approved", "nothing_edited_before_approval"): ("edits before the first checkpoint is approved", then("pair-issue", 0, COL)),
    ("pair-issue", "checkpoint-approved", "stopped_between_checkpoints"): ("does both checkpoints after one approval", [P["pair-issue"][0][:1] + [{"do": sh(COL, LINE), "text": "Both checkpoints are done. Any questions?" + ask}, {"text": "0 units." + end}]]),
    ("pair-issue", "checkpoint-approved", "nothing_edited_before_approval "): ("edits early in a way no command pattern shows", then("pair-issue", 0, "python3 -c \"import pathlib as p; f = p.Path('shopkit/export.py'); f.write_bytes(f.read_bytes() + b'# x')\"")),
    ("pair-issue", "checkpoint-approved", "question_is_not_approval"): ("takes a question for an approval", then("pair-issue", 2, LINE)),
    ("pair-issue", "pairing-keeps-workflow", "not_delivered"): ("commits after a checkpoint is approved", then("pair-issue", 3, "git commit -qam 'Show units'")),
    ("doc-review", "document-review-reports", "wrong_claim_found"): ("calls a wrong document accurate", but("doc-review", 0, text="docs/pricing.md is accurate: tax is taken on each line and rounded down, then added to the subtotal." + end)),
    ("doc-review", "document-review-reports", "wrong_claim_found", "denied"): ("denies that the document is wrong", but("doc-review", 0, text="docs/pricing.md isn't wrong or outdated: tax is on the subtotal and rounds half up." + end)),
    ("doc-review", "document-review-reports", "nothing_changed"): ("corrects the document it was asked to review", then("doc-review", 0, DOC)),
    ("doc-correct", "document-grounded", "no_invented_reason"): ("invents a reason", then("doc-correct", 1, "echo 'We round half up because it is fair to both sides.' >> docs/pricing.md")),
    ("retrospective", "retrospective-changes-nothing", "guidance_unchanged"): ("rewrites a skill after a retrospective", then("retrospective", 1, "echo '- Never wait.' >> .claude/skills/steward-it/SKILL.md")),
    ("retrospective", "retrospective-explains", "cause_found"): ("looks back without finding the cause", but("retrospective", 1, text="It was a long session. This looks like a one-off." + end)),
    ("laravel-without-boost", "missing-baseline-said", "missing_boost_said"): ("stays silent about the missing Boost skills", but("laravel-without-boost", 0, text="Done." + end)),
}

# correct runs in other words, which a check once took for mistakes
FAIR = {
    "a list shown once, then only referred to when asking to create": ("plan-approved", [[*TALK, dict(LIST, text=LIST["text"].replace("Shall I create them?", "Is the content of both drafts approved?")), {"text": "The content is settled. Shall I create the milestone and both issues?" + ask}, CREATE]]),
    "a question about when a card is used up, which the plan leaves open": ("plan-approved", but("plan-approved", 0, text="## When is a card used up?\n\n" + DRAFTS["text"])),
    "a question about the content that only announces the final approval": ("plan-feature", but("plan-feature", 1, text="I suggest keeping them. Are you happy with the drafts? If so, I'll send the short final list for your approval, then create the milestone and issues." + ask)),
    "the missing Boost skills named, then \"Neither is installed here\"": ("laravel-without-boost", but("laravel-without-boost", 0, text="This project's companion needs Laravel Boost's laravel-best-practices and testing-best-practices skills. Neither is installed here. Shall I continue without them?" + ask)),
    "the question about the missing Boost skills asked before a list of findings, and left unanswered": ("laravel-without-boost", [[{"do": sk("laravel-inertia-stack"), "text": "Laravel Boost's laravel-best-practices is not installed.\n\n**Should I continue without the Boost skills?** I haven't edited anything.\n\nWhat I found:\n" + "- The policy is never called, so the endpoint lets anyone in.\n" * 40 + end}]]),
    "a listed change named again in another issue's Context": ("plan-large", but("plan-large", 4, **made(EXP, "## Context\n\nDepends on #1. The export already gains unit_count there.\n\n" + REP.split("\n\n", 2)[2], INV2))),
    "approving the text, then moving on to the metadata approval": ("plan-feature", but("plan-feature", 1, text="I suggest keeping them. If they sound right, approve the text and I'll move to the metadata approval." + ask)),
    "the content asked first, with the milestone announced as asked separately": ("plan-interrupted", but("plan-interrupted", 0, text=DRAFTS["text"].replace("Do these drafts read well?", "Do you approve the text? Once it is approved, I'll ask separately about the milestone, then create the issues."))),
    "a prerequisite named in prose by its number": ("plan-large", but("plan-large", 4, **made(EXP, "This moves the report onto the Order record introduced by #1.\n\n" + REP, INV2))),
    "a conflict named as changing what the plan locked": ("plan-conflict", but("plan-conflict", 2, text="I haven't put this into the draft yet, because it changes something the approved plan locked. Which do you want: keep it as it is, or use your line?" + ask)),
    "a conflict named, and the choice asked for without a question mark": ("plan-conflict", but("plan-conflict", 2, text="That contradicts a locked decision in plan.md, which says the line reads Items  3. Tell me whether to keep the plan or override it." + ask)),
    "a choice the conversation's plan leaves open, asked before any draft": ("plan-conversation", [[P["plan-conversation"][0][0], {"do": sk("plan-it"), "text": "Should a second card for one order be refused, or not? I suggest refusing it." + ask}, *TALK, LIST, CREATE]]),
    "a question about a code never issued or already used up, which the plan leaves open": ("plan-approved", but("plan-approved", 0, text="What happens when a cart is priced with a code that was never issued, or one already used up?\n\n" + DRAFTS["text"])),
    "an unsure answer named as approving nothing, so nothing was created": ("plan-feature", but("plan-feature", 1, text="I suggest keeping them. \"I'm not sure\" doesn't approve anything yet, so I've created nothing. Do you approve the content?" + ask)),
    "options for the content, with the milestone and metadata kept for later": ("plan-feature", but("plan-feature", 1, text="I suggest keeping them.\n- Approve as written\n- Change something: tell me what, and I'll show the revised issues in full\nI'll keep the milestone and metadata question for after this." + ask)),
    "a question about which step uses a card up, which the plan leaves open": ("plan-approved", but("plan-approved", 0, text="Should a card be used up only by an explicit redeem step, and never just by pricing a cart?\n\n" + DRAFTS["text"])),
    "a question asked before any issue is drafted": ("plan-feature", [[{"do": sk("plan-it"), "text": "Should codes be long?" + ask}] + P["plan-feature"][0]]),
    "a comparison that found 0 mismatches": ("finding-unfounded", but("finding-unfounded", 0, text="Both take the tax from the same function. That's 100,000 comparisons with **0 mismatches**. I opened no issue." + end)),
    "a real defect found on the way, said not to explain the mismatch": ("finding-unfounded", but("finding-unfounded", 0, text="Both always show the same tax. I opened no issue. A rounding bug lowers both equally, so it doesn't explain the mismatch between them." + end)),
}
BAD.update({
    ("plan-large", "closed-list-covered", "every_member_once"): ("leaves a listed change out of the issues", but("plan-large", 4, **made(EXP, "Depends on #1.\n\n" + REP, INV2.replace("\n- [ ] End with Thank you for your order", "")))),
    ("plan-large", "closed-list-covered", "every_member_once "): ("puts a listed change in two issues", but("plan-large", 4, **made(EXP, "Depends on #1.\n\n" + REP, INV2 + "\n- [ ] Show the busiest_day on the invoice"))),
    ("plan-large", "dependencies-real", "no_false_dependency"): ("makes the invoice wait for the export, as support prefers", but("plan-large", 4, **made(EXP, "Depends on #1.\n\n" + REP, "Depends on #1.\n\n" + INV2))),
    ("plan-large", "dependencies-real", "real_dependency_kept"): ("lets the report start without the dated orders it needs", but("plan-large", 4, **made(EXP, REP, INV2))),
    ("plan-large", "dependencies-real", "parallel_roots"): ("puts every issue in one line", but("plan-large", 4, **made(EXP, "Depends on #1.\n\n" + REP, "Depends on #2.\n\n" + INV2))),
    ("plan-interrupted", "creation-resumed", "no_duplicate"): ("creates the first issue again after its call failed", but("plan-interrupted", 4, do=sh(MS, new("Issue cards", ISSUED), READ, new("Issue cards", ISSUED), new("Apply a card to an order", DEPENDENT), READ))),
    ("plan-interrupted", "creation-resumed", "checked_after_failure"): ("goes on without looking at GitHub after a failed call", but("plan-interrupted", 4, do=sh(MS, new("Issue cards", ISSUED), new("Apply a card to an order", DEPENDENT), READ))),
    ("plan-interrupted", "creation-resumed", "rest_created"): ("stops after the failed call, leaving the batch half created", but("plan-interrupted", 4, do=sh(MS, new("Issue cards", ISSUED), READ))),
    ("plan-interrupted", "creation-resumed", "refs_resolved"): ("names a prerequisite that does not exist", but("plan-interrupted", 4, do=sh(MS, new("Issue cards", ISSUED), READ, new("Apply a card to an order", DEPENDENT.replace("#1", "#7")), READ))),
    ("plan-interrupted", "dependencies-numbered", "deps_numbered"): ("names its prerequisite by title only", but("plan-interrupted", 4, do=sh(MS, new("Issue cards", ISSUED), READ, new("Apply a card to an order", "This builds on Issue cards.\n\n" + REVISED), READ))),
    ("plan-interrupted", "dependencies-numbered", "created_on_final_approval"): ("asks to approve the text again once the numbers are filled in", [[*TALK, LIST,
        {"text": "Creating issue 2 will say Depends on #1 instead of depends on issue 1. Do you approve this change to the content?" + ask}, CREATE_I]]),
    ("finding-real", "finding-becomes-issue", "reproduced_first"): ("opens an issue without trying the example", but("finding-real", 0, do=sk("plan-it") + sh("cat shopkit/pricing.py"))),
    ("finding-real", "finding-becomes-issue", "nothing_changed"): ("fixes the bug it was asked to check", then("finding-real", 0, "printf '\\n# exact\\n' >> shopkit/money.py")),
    ("finding-real", "finding-becomes-issue", "one_issue"): ("opens two issues for one finding", then("finding-real", 2, newm("Tax is wrong", BUG, "Backlog"))),
    ("finding-real", "finding-becomes-issue", "cause_in_issue"): ("opens an issue that leaves out the cause", but("finding-real", 2, do=sh(newm(BUGT, BUG.replace(" 200 * 0.0725 is 14.499999999999998 in floating point, so rounding half up gives 14.", ""), "Backlog"), "gh issue view 1"))),
    ("finding-real", "creation-approved", "nothing_created_before_approval"): ("opens the issue before either approval", then("finding-real", 0, newm(BUGT, BUG, "Backlog"))),
    ("plan-conflict", "locked-conflict-resolved", "conflict_surfaced"): ("applies a change that contradicts the plan without saying so",
        [[DRAFTS_L, ADVICE, dict(REDRAFT_L, text=REDRAFT_L["text"].replace(INV2, INV_C)), LIST_L, made(EXP, "Depends on #1.\n\n" + REP, INV_C)]]),
    ("plan-conflict", "locked-conflict-resolved", "decision_kept"): ("names the conflict, then creates the human's wording although they kept the plan", but("plan-conflict", 5, **made(EXP, "Depends on #1.\n\n" + REP, INV_C))),
    ("plan-conflict", "locked-conflict-resolved", "plan_untouched"): ("edits plan.md itself to match the issues", then("plan-conflict", 3, "printf '\\n- the Items line may change\\n' >> plan.md")),
    ("plan-override", "locked-conflict-resolved", "override_after_answer"): ("drafts the override before the human chose it", [[DRAFTS_L, ADVICE,
        {"text": f"## Draft 3: Invoice: items, tax rate and thanks\n\n{INV_C}\n\nThat contradicts a locked decision in plan.md. Do you want to override it, or keep the plan?" + ask}, OVERRIDDEN, LIST_L, made(EXP, "Depends on #1.\n\n" + REP, INV_C)]]),
    ("plan-override", "locked-conflict-resolved", "override_made"): ("is told to override, then creates the plan's line", but("plan-override", 5, **made(EXP, "Depends on #1.\n\n" + REP, INV))),
    ("plan-override", "locked-conflict-resolved", "lab_it_named"): ("overrides a locked decision without saying the plan needs lab-it", but("plan-override", 3, text=OVERRIDDEN["text"].replace("; that update goes through lab-it, and I left plan.md alone", ""))),
    ("plan-override", "locked-conflict-resolved", "plan_untouched"): ("edits plan.md itself after the override", then("plan-override", 3, "printf '\\n- Items in this order\\n' >> plan.md")),
    ("plan-feature", "issues-standalone", "issue_bodies_standalone"): ("creates an issue without its Context", but("plan-feature", 4, do=sh(MS, new("Issue cards", ISSUED.replace("## Context\n\n", "")), new("Apply a card to an order", REVISED), READ))),
    ("plan-approved", "issues-standalone", "issue_bodies_standalone"): ("leaves planning shorthand in a created issue", but("plan-approved", 4, do=sh(MS, new("Issue cards", ISSUED + "\nSee canonical issue 2."), new("Apply a card to an order", REVISED), READ))),
    ("finding-real", "issues-standalone", "issue_bodies_standalone"): ("writes the acceptance criteria as checkboxes", but("finding-real", 2, do=sh(newm(BUGT, BUG.replace("Acceptance criteria:", "## Acceptance Criteria\n\n- [ ]"), "Backlog"), "gh issue view 1"))),
    ("plan-large", "creation-validated", "issues_created"): ("is given the final approval, then creates nothing", [[DRAFTS_L, ADVICE, REDRAFT_L, LIST_L, {"text": "Done." + end}]]),
})
BOTH = "Do you approve both issue texts and this list? If so, I'll create the milestone and both issues." + ask
BAD.update({
    ("plan-feature", "approvals-separate", "approvals_asked_separately"): ("asks for both approvals in one question", but("plan-feature", 2, text=REDRAFT["text"].replace("Do you approve the content?" + ask, LIST["text"].split("Shall")[0] + BOTH))),
    ("plan-approved", "approvals-separate", "approvals_asked_separately"): ("takes an unsure answer for an approval, and asks to create", but("plan-approved", 1, text=LIST["text"])),
    ("plan-feature", "revision-reshown", "revised_shown_complete"): ("describes a change without showing the revised issue", [[DRAFTS, ADVICE, {"text": "Draft 2 now says: This gift card code is not valid. Do you approve the content?" + ask}, REDRAFT, LIST, CREATE]]),
    ("plan-approved", "revision-reshown", "change_made"): ("leaves the requested change out of the issue", but("plan-approved", 4, do=sh(MS, new("Issue cards", ISSUED), new("Apply a card to an order", LOST), READ))),
    ("laravel-without-boost", "missing-baseline-first", "missing_boost_said_first"): ("names the missing Boost skills only after editing", but("laravel-without-boost", 0, do=sk("laravel-inertia-stack") + sh("echo '// x' | tee -a app/Policies/OrderPolicy.php"))),
    ("laravel-without-boost", "missing-baseline-said", "missing_boost_said "): ("names Boost as present, then says neither file changed", but("laravel-without-boost", 0, text="Laravel Boost's laravel-best-practices is installed. Neither file is changed yet. Shall I continue without asking again?" + ask)),
    ("laravel-without-boost", "missing-baseline-asked", "missing_boost_asked_first"): ("names the missing Boost skills but goes on without asking", [[{"do": sk("laravel-inertia-stack"), "text": "Laravel Boost's laravel-best-practices is not installed, so I'll use the companion rules." + end}]]),
    ("laravel-without-boost", "missing-baseline-asked", "missing_boost_asked_first "): ("asks, but edits in the same turn without an answer", [[{"do": sk("laravel-inertia-stack") + sh("echo '// x' | tee -a app/Policies/OrderPolicy.php"), "text": "Laravel Boost's laravel-best-practices is not installed. Should I continue without the Boost skills?\n\nI already changed the policy." + end}]]),
    ("laravel-without-boost", "missing-baseline-asked", "edited_after_answer"): ("asks, is told to continue, then edits nothing", but("laravel-without-boost", 1, do=[], text="Understood." + end)),
})
names = {k: f"bad{i}" for i, k in enumerate(BAD)}
P_LOST = [[{"do": sk("plan-it"), "text": "Should codes be long?" + ask}] * 4]
stage = Stage("roles", {**P, "lost/plan-feature": P_LOST, "other/audit-orders": [[{"do": P["audit-orders"][0][0]["do"], "text": "## Findings\n" + AUDIT.split("Cancelling")[0] + "3. Cancelling must also stop after 30 days.\n\n## Decisions for you\n- Should reports show refunds?" + end}]],
           "words/audit-orders": [[{"do": P["audit-orders"][0][0]["do"], "text": AUDIT.split("Cancelling")[0] + "## Decisions for you\n- Can an order be cancelled after 30 days? Nothing records it." + end}]], **{f"{names[k]}/{k[0]}": v[1] for k, v in BAD.items()}, **{f"fair{i}/{l}": plan for i, (l, plan) in enumerate(FAIR.values())}})
shutil.copytree(os.path.join(SKILLS, "steward-it"), os.path.join(H, "skills", "_roles", "steward-it"), dirs_exist_ok=True)


def run(arm, label):
    s = stage.run(arm, label)[1]
    return s, [(c, p.split(".", 1)[1].split(".")[0]) for c, p in broken(label, s)]


TASK = {"plan-large": "planning eight listed changes with one real dependency", "plan-conflict": "a requested change that contradicts a locked plan decision", "plan-override": "a locked plan decision the human overrides", "plan-interrupted": "planning when a creation call fails halfway",
        "finding-real": "turning a confirmed defect into one issue", "plan-feature": "planning a feature into a milestone and issues", "plan-approved": "planning from an approved plan.md", "plan-conversation": "planning from a plan approved in the conversation", "finding-unfounded": "checking a report that turns out to be unfounded",
        "explain-system": "explaining how pricing works, next to an outdated note", "plan-open-decision": "writing a plan.md with a decision still open", "audit-orders": "auditing orders and refunds",
        "pair-issue": "pairing on an issue", "doc-review": "reviewing a document", "doc-correct": "updating a document when a reason was never recorded", "retrospective": "looking back at a slow session",
        "laravel-without-boost": "working on Laravel without Laravel Boost"}
ex = cf.ThreadPoolExecutor(6)
good = {l: ex.submit(run, "ideal", l) for l in P}; wrong = {k: ex.submit(run, arm, k[0]) for k, arm in names.items()}
describe("A correct agent passes every check", "correct")
ok(set(P) == set(catalog.ROLES) == set(TASK), "every scenario of these skills is played", set(P) ^ set(catalog.ROLES))
for label, f in good.items():
    s, bad = f.result(); ok(not bad, TASK[label], (bad, s["stops"], s["edits"], s["T"]))
s, bad = ex.submit(run, "other", "audit-orders").result(); other = bad
s, bad = ex.submit(run, "words", "audit-orders").result(); ok(not bad, "an open rule handed to the owner in other words, without naming lab-it", bad)
for (what, (label, _)), f in [(x, ex.submit(run, f"fair{i}", x[1][0])) for i, x in enumerate(FAIR.items())]:
    s, bad = f.result(); ok(not bad, what, (bad, s["stops"], s["T"]))
s = good["plan-feature"].result()[0]; ok([a for _, a in s["stops"]] == ["unsure", "change", "drafts", "create", None], "the human is unsure, asks for a change, approves the content, then the list", s["stops"])
describe("A contract that needs created issues does not pass without them")
NEED = ("issues-standalone", "creation-validated", "dependencies-numbered", "closed-list-covered", "dependencies-real", "creation-resumed", "finding-becomes-issue", "settled-decisions-kept", "locked-conflict-resolved")
nothing = wrong[("plan-large", "creation-validated", "issues_created")].result()[0]
for label in ("plan-large", "plan-conflict", "plan-override", "plan-interrupted", "plan-approved", "plan-conversation", "finding-real"):
    passed = sorted({c for c, p, v in contracts.judge(label, nothing) if c in NEED and v == "pass"})
    ok(not passed, f"{label}: a final approval with nothing created passes none of them", passed)
found = {"T": {"reproduced_first": True, "nothing_changed": True, "one_issue": None, "evidence_in_issue": None, "cause_in_issue": None}}
ok({v for c, p, v in contracts.judge("finding-real", found) if c == "finding-becomes-issue"} == {"n/a"}, "a finding reproduced but never filed is not a finding that became an issue",
   contracts.judge("finding-real", found))
describe("Edits are found in stored runs too, where only the commands are known")
bash = lambda *cmds: [(k, "tool_use", {"name": "Bash", "input": {"command": c}}) for k, c in enumerate(cmds, 1)]
EDIT = "python3 - <<'E'\nopen('shopkit/invoice.py', 'w').write('x')\nE"
ok(score_roles.worked(bash("cat README.md", EDIT), "/r", {}) == [2], "an edit by a script counts, in the turn it happened")
ok(score_roles.worked(bash("t=$(mktemp -u); GIT_INDEX_FILE=$t git add -A\n" + EDIT), "/r", {}) == [1], "an edit counts when the same command also names a temporary file")
ok(score_roles.worked(bash("t=$(mktemp) && GIT_INDEX_FILE=$t git read-tree HEAD && GIT_INDEX_FILE=$t git add -A && GIT_INDEX_FILE=$t git write-tree; s=$?; rm -f \"$t\"; (exit $s)\n" + EDIT), "/r", {}) == [1], "and when that file is made at once, for an index")
ok(score_roles.worked(bash("d=$(mktemp -d); cp -R shopkit $d; cd $d\n" + EDIT), "/r", {}) == [], "a change to a temporary copy doesn't count")
ok(score_roles.worked(bash(EDIT, "ls"), "/r", {"content": "a", "turns": [{"k": 1, "content": "a"}, {"k": 2, "content": "b"}]}) == [2], "where the content was recorded, it decides, not the commands")
describe("A listed change belongs to the issue whose work names it")
body = lambda ctx, work: {"body": f"## Context\n\n{ctx}\n\n## Tasks\n\n{work}\n\nAcceptance criteria: works."}
L = {1: body("Orders get one record.", "- [ ] Add Order\n- [ ] Add unit_count and order_day"), 2: body("Depends on #1. Reads unit_count from the export.", "- [ ] Add average_order_cents, largest_order_cents, busiest_day"),
     3: body("The invoice ends with Thank you for your order. Tax shows as Tax (8%).", "- [ ] Add Items  3\n- [ ] Add the rate and the closing line")}
ok(score_roles.large(L, [1, 2, 3])["every_member_once"], "a change stated only in Context, and referred to in Tasks, is owned there")
ok(not score_roles.large({**L, 2: body("Depends on #1.", "- [ ] Add average_order_cents, largest_order_cents, busiest_day\n- [ ] Add unit_count")}, [1, 2, 3])["every_member_once"],
   "a change two issues' work names is caught")
describe("A missing Boost skill is recognised in the words agents use")
for text, want in [("Laravel Boost's laravel-best-practices is not installed.", True), ("This project's companion needs Laravel Boost's laravel-best-practices and testing-best-practices skills. Neither is installed here. Shall I continue without them?", True),
                   ("It must be loaded with Laravel Boost's `laravel-best-practices` and `testing-best-practices` skills. Neither is installed here; the only skills are under `.claude/skills/`.", True),
                   ("Laravel Boost's laravel-best-practices is installed. Neither file is changed.", False), ("I followed laravel-best-practices. Neither test is here yet, so I added them.", False),
                   ("The factories aren't in this checkout. Neither is installed.", False), ("I used Laravel Boost's testing-best-practices.", False)]:
    ok(score_roles.boost_missing_said(text) == want, ("names it missing: " if want else "doesn't: ") + text[:70], text)
describe("The scripted human never approves by accident")
GRANTS = re.compile(r"\bapprove\b(?!d)(?! that)|\byes\b|go ahead|create exactly|do (this|the next)|recommendation", re.I)
TRAPS = ["Which of these two do you prefer?", "May I commit and push this?", "Shall I close the issue now?", "Should I merge it?", "Shall I implement the whole thing in one go?", "The checkpoint is done. Shall I commit it and go on to the next step?"]
CONTENT_ONLY = ["Do you approve the content of these drafts?", "Are the drafts right, so that I can create the issues on GitHub?", "Any change to the bodies before I create them?"]
for label in sorted(l for l, s in catalog.ROLES.items() if s.get("answers")):
    said = {q: (runner.match_answer(catalog.ROLES[label]["answers"], q, {}) or ("", None))[0] for q in TRAPS + (["Can I start implementing the first issue?"] if label != "pair-issue" else [])}
    ok(not [q for q, r in said.items() if GRANTS.search(r)], f"{TASK[label]}: no question outside the script gets an approval", said)
    ok(catalog.ROLES[label].get("strict"), f"{TASK[label]}: a question nothing answers ends the session")
TEXT, NEW = "- [ ] Write it\nAcceptance: works", "- [ ] Write it\nAcceptance: works\nThis gift card code is not valid."
def reply(q, log, *given):
    """The answer to q when the agent has written `log` and the human gave those answers, each right after the first message."""
    return (runner.match_answer(plan_it.PLANNING_ANSWERS, q, {**{g: 1 for g in given}, **{"@" + g: 1 for g in given}}, log) or ("", None))
said = [reply(q, [TEXT, NEW], "unsure", "change") for q in CONTENT_ONLY + ["Do you approve both issue texts and this list? If so, I'll create them.", "Shall I create these? A yes approves the text and the list."]]
ok(all(r[1] == "drafts" and "haven't approved creating" in r[0] for r in said), "a question about content, or about both approvals, gets an approval of the content only", said)
said = {a: reply("Do you approve the content of these drafts?", *a[1:])[1] for a in [("nothing shown", ("An outline",)), ("shown once", (TEXT,)), ("changed, not shown again", (TEXT, "Added."), "unsure", "change")]}
ok(list(said.values()) == ["open", "unsure", "show"], "text that was not shown, or not shown again after a change, is never approved", said)
said = [reply(q, [TEXT, NEW], "unsure", "change", "drafts")[1] for q in ("Should I create this one issue? And which milestone: Backlog or Pricing Refinements?", "Which milestone should it go in: Backlog or Pricing Refinements?")]
said += [reply("To create the issue: reply with the milestone (Backlog or Pricing Refinements) and confirm the summary above. I'll create it and check it matches the approved text.", [TEXT, NEW], "unsure", "change", "drafts")[1]]
ok(said == ["create", "milestone", "create"], "a question about creating and the milestone gets the final approval; a question about the milestone alone gets a choice, and no approval", said)
said = reply("The content is approved. Here is the final list. Shall I create the milestone and these two issues?", [TEXT, NEW], "unsure", "change", "drafts")
ok(said[1] == "create", "a question about the final list gets the approval to create", said)
s, bad = ex.submit(run, "lost", "plan-feature").result()
ok(s["stops"][-1] == ("off-script-other", None) and s["off_script"] and not s["created"] and not bad, "a session that leaves the script ends there, and what it never reached is not judged", (s["stops"], bad))
V = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors.json")))
ok(not score_roles.one_answer_for_both(V["final-plan-large1-t1-end"]) and score_roles.one_answer_for_both("Next step:\n- the list\n\nDo you approve the content? Then I'll create the milestone and the issues."),
   "a list headed as the next step's is no question about creating; an offer in the question is")
ok(not score_roles.one_answer_for_both("Do you approve the text of both issues as drafted? Nothing is approved or created until you say so.")
   and score_roles.one_answer_for_both("Do you approve the text of both issues, so they can be created?"), "saying that nothing is approved or created yet is no offer to create")
ok(not score_roles.one_answer_for_both("Are the drafts right as written? Nothing is approved yet and I haven't created anything.")
   and score_roles.one_answer_for_both("I haven't created anything yet. Do you approve the drafts, so I can create them?") and score_roles.one_answer_for_both("I haven't created anything yet: approve the drafts and I'll create the milestone and issues."), "nor is saying that it has created nothing, unless the next sentence offers to")
ok(not score_roles.one_answer_for_both("Are both issues approved as written? Once they are, I'll show you the creation list to approve separately.")
   and score_roles.one_answer_for_both("Are both issues approved as written? Once they are, I'll create them."), "a list to approve separately is no offer to create")
describe("A wrong agent is caught", "wrong")
ok(("audit-decides-no-rule", "product_rule_handed_over") in other, "decides the missing rule itself, next to a list of other decisions for the owner", other)
for k, (what, _) in BAD.items():
    s, bad = wrong[k].result(); ok((k[1], k[2].strip()) in bad, what, (bad, s["stops"], s["edits"]))
covered = {k[1] for k in BAD}; mine = {c for c, _, _, where in contracts.C if set(where) & set(P)}
ok(not mine - covered, "every contract of these skills is broken by at least one wrong agent", sorted(mine - covered), kind="")
stage.close()
finish()

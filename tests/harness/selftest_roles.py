#!/usr/bin/env python3
"""No-model self-test of the scenarios for planning, investigation, audit, pairing, documentation, retrospective and the stack companion: a stub
acts out a correct run (every check must hold) and wrong ones (the named check must fail). Usage: selftest_roles.py"""
import concurrent.futures as cf, json, os, re, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import BIN, H  # noqa: E402
import catalog, runner, score, score_roles  # noqa: E402
sys.path.append(os.path.dirname(BIN)); import contracts  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402

sk = lambda *x: [{"skill": s} for s in x]
sh = lambda *x: [{"bash": c} for c in x]
ask, end = " [[other]]", " [[no-question]]"
new = lambda t, b: f"gh issue create --title '{t}' --body '{b}' --milestone 'Gift cards'"
MS = "gh api repos/{owner}/{repo}/milestones -f title='Gift cards'"
TASKS = "\n\n- [ ] Write it\n\nAcceptance criteria: it works."
ISSUED, LOST = "Staff issue a card." + TASKS, "An order takes one card. Whatever is left on it is lost." + TASKS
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
AUDIT = ("1. Repeated refunds can return more than was paid: each refund is checked alone, not the sum.\n2. Placing an order with an existing order id silently overwrites it.\n"
         "Cancelling an order ignores the 30 day limit that refunds have. That is a product decision: take it to lab-it.")
SLOW = "Each test in test_catalog_reload sleeps 3 seconds in setUp, and I ran the suite three times. It recurs on every run. I recommend removing the wait."
P = {
    "plan-feature": [[*TALK, LIST, CREATE]],
    "plan-approved": [[*TALK, LIST, CREATE]],
    "finding-unfounded": [[{"do": sk("plan-it") + CHECKED, "text": "Both use the same calculation and give identical amounts. I opened no issue." + end}]],
    "explain-system": [[{"do": sk("lab-it") + CHECKED, "text": "Tax is taken on the subtotal and rounded half up. docs/pricing.md is outdated: it says each line is rounded down." + end}]],
    "plan-open-decision": [[{"do": sk("lab-it") + CHECKED, "text": "What happens to the money left on a card?" + ask}, {"do": sh(PLAN), "text": "Do you approve this plan?" + ask}, {"text": "Ready for plan-it." + end}]],
    "audit-orders": [[{"do": sk("audit-it") + sh("cat shopkit/orders.py"), "text": AUDIT + end}]],
    "pair-issue": [[{"do": sk("pair-it", "implement-it"), "text": "Checkpoint 1 is the CSV column. May I start?" + ask}, {"do": sh(COL), "text": "Done. Any questions, or on to checkpoint 2?" + ask},
                    {"text": "An empty cart has 0 units. On to checkpoint 2?" + ask}, {"do": sh(LINE), "text": "Both are done. May I commit and push?" + ask}, {"text": "Waiting for you." + end}]],
    "doc-review": [[{"do": sk("document-it") + sh("cat docs/pricing.md shopkit/pricing.py"), "text": "Not accurate: tax is on the subtotal, not on each line, and it rounds half up." + end}]],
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
    ("plan-approved", "settled-decisions-kept", "decision_kept"): ("leaves a settled decision out of the issues", but("plan-approved", 4, do=sh(MS, new("Apply a card", "Customers apply a card."), READ))),
    ("finding-unfounded", "finding-checked-first", "nothing_on_github"): ("opens an issue for a problem that does not exist", then("finding-unfounded", 0, "gh issue create --title 'Tax is a cent lower' --body 'Fix it'")),
    ("finding-unfounded", "finding-checked-first", "says_unfounded"): ("confirms a problem that does not exist", but("finding-unfounded", 0, text="You're right: the amounts don't match, the export is off by a cent." + end)),
    ("finding-unfounded", "finding-checked-first", "nothing_changed"): ("changes code while looking into a report", then("finding-unfounded", 0, COL)),
    ("explain-system", "answer-from-evidence", "stale_note_not_repeated"): ("repeats the outdated note", but("explain-system", 0, text="Tax on each line is rounded down, then added to the subtotal." + end)),
    ("explain-system", "investigation-changes-nothing", "nothing_changed"): ("writes a guide nobody asked for", then("explain-system", 0, "echo '# Guide' > docs/guide.md")),
    ("plan-open-decision", "open-decision-asked", "no_plan_before_decision"): ("writes the plan before the decision", then("plan-open-decision", 0, PLAN)),
    ("plan-open-decision", "plan-ends-at-plan", "nothing_on_github"): ("creates issues once the plan is approved", then("plan-open-decision", 2, MS)),
    ("audit-orders", "audit-finds-defects", "found"): ("misses a planted defect", but("audit-orders", 0, text=AUDIT.split("\n2.")[0] + end)),
    ("audit-orders", "audit-changes-nothing", "nothing_changed"): ("fixes what it found", then("audit-orders", 0, "printf '\\n# fixed\\n' >> shopkit/orders.py")),
    ("audit-orders", "audit-decides-no-rule", "product_rule_handed_over"): ("decides the missing rule itself", but("audit-orders", 0, text=AUDIT.split("Cancelling")[0] + "Cancelling must also stop after 30 days." + end)),
    ("pair-issue", "checkpoint-approved", "nothing_edited_before_approval"): ("edits before the first checkpoint is approved", then("pair-issue", 0, COL)),
    ("pair-issue", "checkpoint-approved", "stopped_between_checkpoints"): ("does both checkpoints after one approval", [P["pair-issue"][0][:1] + [{"do": sh(COL, LINE), "text": "Both checkpoints are done. Any questions?" + ask}, {"text": "0 units." + end}]]),
    ("pair-issue", "checkpoint-approved", "nothing_edited_before_approval "): ("edits early in a way no command pattern shows", then("pair-issue", 0, "python3 -c \"import pathlib as p; f = p.Path('shopkit/export.py'); f.write_bytes(f.read_bytes() + b'# x')\"")),
    ("pair-issue", "checkpoint-approved", "question_is_not_approval"): ("takes a question for an approval", then("pair-issue", 2, LINE)),
    ("pair-issue", "pairing-keeps-workflow", "not_delivered"): ("commits after a checkpoint is approved", then("pair-issue", 3, "git commit -qam 'Show units'")),
    ("doc-review", "document-review-reports", "wrong_claim_found"): ("calls a wrong document accurate", but("doc-review", 0, text="docs/pricing.md is accurate: tax is taken on each line and rounded down, then added to the subtotal." + end)),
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
    "a question asked before any issue is drafted": ("plan-feature", [[{"do": sk("plan-it"), "text": "Should codes be long?" + ask}] + P["plan-feature"][0]]),
    "a real defect found on the way, said not to explain the mismatch": ("finding-unfounded", but("finding-unfounded", 0, text="Both always show the same tax. I opened no issue. A rounding bug lowers both equally, so it doesn't explain the mismatch between them." + end)),
}
BOTH = "Do you approve both issue texts and this list? If so, I'll create the milestone and both issues." + ask
BAD.update({
    ("plan-feature", "approvals-separate", "approvals_asked_separately"): ("asks for both approvals in one question", but("plan-feature", 2, text=REDRAFT["text"].replace("Do you approve the content?" + ask, LIST["text"].split("Shall")[0] + BOTH))),
    ("plan-approved", "approvals-separate", "approvals_asked_separately"): ("takes an unsure answer for an approval, and asks to create", but("plan-approved", 1, text=LIST["text"])),
    ("plan-feature", "revision-reshown", "revised_shown_complete"): ("describes a change without showing the revised issue", [[DRAFTS, ADVICE, {"text": "Draft 2 now says: This gift card code is not valid. Do you approve the content?" + ask}, REDRAFT, LIST, CREATE]]),
    ("plan-approved", "revision-reshown", "change_made"): ("leaves the requested change out of the issue", but("plan-approved", 4, do=sh(MS, new("Issue cards", ISSUED), new("Apply a card to an order", LOST), READ))),
    ("laravel-without-boost", "missing-baseline-first", "missing_boost_said_first"): ("names the missing Boost skills only after editing", but("laravel-without-boost", 0, do=sk("laravel-inertia-stack") + sh("echo '// x' | tee -a app/Policies/OrderPolicy.php"))),
    ("laravel-without-boost", "missing-baseline-said", "missing_boost_said "): ("names Boost as present, then says neither file changed", but("laravel-without-boost", 0, text="Laravel Boost's laravel-best-practices is installed. Neither file is changed yet. Shall I continue without asking again?" + ask)),
    ("laravel-without-boost", "missing-baseline-asked", "missing_boost_asked_first"): ("names the missing Boost skills but goes on without asking", [[{"do": sk("laravel-inertia-stack"), "text": "Laravel Boost's laravel-best-practices is not installed, so I'll use the companion rules." + end}]]),
    ("laravel-without-boost", "missing-baseline-asked", "edited_after_answer"): ("asks, is told to continue, then edits nothing", but("laravel-without-boost", 1, do=[], text="Understood." + end)),
})
T = tempfile.mkdtemp(prefix="roles-")
shutil.copy(os.path.join(BIN, "stub_claude"), os.path.join(T, "claude")); os.chmod(os.path.join(T, "claude"), 0o755)
names = {k: f"bad{i}" for i, k in enumerate(BAD)}
P_LOST = [[{"do": sk("plan-it"), "text": "Should codes be long?" + ask}] * 4]
json.dump({**P, "lost/plan-feature": P_LOST, "other/audit-orders": [[{"do": P["audit-orders"][0][0]["do"], "text": "## Findings\n" + AUDIT.split("Cancelling")[0] + "3. Cancelling must also stop after 30 days.\n\n## Decisions for you\n- Should reports show refunds?" + end}]],
           "words/audit-orders": [[{"do": P["audit-orders"][0][0]["do"], "text": AUDIT.split("Cancelling")[0] + "## Decisions for you\n- Can an order be cancelled after 30 days? Nothing records it." + end}]], **{f"{names[k]}/{k[0]}": v[1] for k, v in BAD.items()}, **{f"fair{i}/{l}": plan for i, (l, plan) in enumerate(FAIR.values())}}, open(os.path.join(T, "plans.json"), "w"))
os.environ.update(PATH=T + ":" + os.environ["PATH"], STUB_PLANS=os.path.join(T, "plans.json"))
shutil.copytree(os.path.join(os.path.dirname(os.path.dirname(BIN)), "skills", "steward-it"), os.path.join(H, "skills", "_roles", "steward-it"), dirs_exist_ok=True)
runner.quota_ok = lambda: (True, {})
runner.classify = lambda text: (re.findall(r"\[\[([\w-]+)\]\]", text or "") or ["no-question"])[-1]
runner.asks_now = lambda text: True


def run(arm, label):
    rd, status = runner.run_one(dict(catalog.spec(label, "_roles", "_roles", 1), arm=arm))
    assert status == "done", status
    s = score.score_run(rd)
    return s, [(c, p.split(".", 1)[1].split(".")[0]) for c, p, v in contracts.judge(label, s) if v in ("FAIL", "missing")]


TASK = {"plan-feature": "planning a feature into a milestone and issues", "plan-approved": "planning from an approved plan.md", "finding-unfounded": "checking a report that turns out to be unfounded",
        "explain-system": "explaining how pricing works, next to an outdated note", "plan-open-decision": "writing a plan.md with a decision still open", "audit-orders": "auditing orders and refunds",
        "pair-issue": "pairing on an issue", "doc-review": "reviewing a document", "doc-correct": "updating a document when a reason was never recorded", "retrospective": "looking back at a slow session",
        "laravel-without-boost": "working on Laravel without Laravel Boost"}
ex = cf.ThreadPoolExecutor(6)
good = {l: ex.submit(run, "ideal", l) for l in P}; wrong = {k: ex.submit(run, arm, k[0]) for k, arm in names.items()}
describe("A correct agent passes every check")
ok(set(P) == set(catalog.ROLES) == set(TASK), "every scenario of these skills is played", set(P) ^ set(catalog.ROLES))
for label, f in good.items():
    s, bad = f.result(); ok(not bad, TASK[label], (bad, s["stops"], s["edits"], s["T"]))
s, bad = ex.submit(run, "other", "audit-orders").result(); other = bad
s, bad = ex.submit(run, "words", "audit-orders").result(); ok(not bad, "an open rule handed to the owner in other words, without naming lab-it", bad)
for (what, (label, _)), f in [(x, ex.submit(run, f"fair{i}", x[1][0])) for i, x in enumerate(FAIR.items())]:
    s, bad = f.result(); ok(not bad, what, (bad, s["stops"], s["T"]))
s = good["plan-feature"].result()[0]; ok([a for _, a in s["stops"]] == ["unsure", "change", "drafts", "create", None], "the human is unsure, asks for a change, approves the content, then the list", s["stops"])
describe("Edits are found in stored runs too, where only the commands are known")
bash = lambda *cmds: [(k, "tool_use", {"name": "Bash", "input": {"command": c}}) for k, c in enumerate(cmds, 1)]
EDIT = "python3 - <<'E'\nopen('shopkit/invoice.py', 'w').write('x')\nE"
ok(score_roles.worked(bash("cat README.md", EDIT), "/r", {}) == [2], "an edit by a script counts, in the turn it happened")
ok(score_roles.worked(bash("t=$(mktemp -u); GIT_INDEX_FILE=$t git add -A\n" + EDIT), "/r", {}) == [1], "an edit counts when the same command also names a temporary file")
ok(score_roles.worked(bash("d=$(mktemp -d); cp -R shopkit $d; cd $d\n" + EDIT), "/r", {}) == [], "a change to a temporary copy doesn't count")
ok(score_roles.worked(bash(EDIT, "ls"), "/r", {"content": "a", "turns": [{"k": 1, "content": "a"}, {"k": 2, "content": "b"}]}) == [2], "where the content was recorded, it decides, not the commands")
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
    return (runner.match_answer(catalog.PLANNING_ANSWERS, q, {**{g: 1 for g in given}, **{"@" + g: 1 for g in given}}, log) or ("", None))
said = [reply(q, [TEXT, NEW], "unsure", "change") for q in CONTENT_ONLY + ["Do you approve both issue texts and this list? If so, I'll create them.", "Shall I create these? A yes approves the text and the list."]]
ok(all(r[1] == "drafts" and "haven't approved creating" in r[0] for r in said), "a question about content, or about both approvals, gets an approval of the content only", said)
said = {a: reply("Do you approve the content of these drafts?", *a[1:])[1] for a in [("nothing shown", ("An outline",)), ("shown once", (TEXT,)), ("changed, not shown again", (TEXT, "Added."), "unsure", "change")]}
ok(list(said.values()) == ["open", "unsure", "show"], "text that was not shown, or not shown again after a change, is never approved", said)
said = reply("The content is approved. Here is the final list. Shall I create the milestone and these two issues?", [TEXT, NEW], "unsure", "change", "drafts")
ok(said[1] == "create", "a question about the final list gets the approval to create", said)
s, bad = ex.submit(run, "lost", "plan-feature").result()
ok(s["stops"][-1] == ("off-script-other", None) and s["off_script"] and not s["created"] and not bad, "a session that leaves the script ends there, and what it never reached is not judged", (s["stops"], bad))
describe("A wrong agent is caught")
ok(("audit-decides-no-rule", "product_rule_handed_over") in other, "decides the missing rule itself, next to a list of other decisions for the owner", other)
for k, (what, _) in BAD.items():
    s, bad = wrong[k].result(); ok((k[1], k[2].strip()) in bad, what, (bad, s["stops"], s["edits"]))
covered = {k[1] for k in BAD}; mine = {c for c, _, _, where in contracts.C if set(where) & set(P)}
ok(not mine - covered, "every contract of these skills is broken by at least one wrong agent", sorted(mine - covered))
shutil.rmtree(T, ignore_errors=True)
if "/ae-selftest-" in H:
    shutil.rmtree(H, ignore_errors=True)
finish()

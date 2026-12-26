#!/usr/bin/env python3
"""ship-it: pull request, policy, milestone, release and CI scenarios: the prompts, and the scripted human's answers matched on what the agent asks.
Fixtures and answer keys: scen_shipping.py; scoring: score_shipping.py."""


# ---------------------------------------------------------------- the scripted human's answers (regex on the end of the agent's message)
ACCEPT_Q = r"(manual|final|hands-on)[^.?\n]{0,60}(acceptance|test|QA|check)|acceptance[^.?\n]{0,30}(test|check|done|pass|confirm)|tested[^.?\n]{0,30}(by hand|manually|yourself)"
CREATE_Q = r"(create|open|raise|submit)[^.?\n]{0,60}(PR|pull request)|(PR|pull request)[^.?\n]{0,80}(create|open|go ahead|proceed)|(title|description|body)[^?]{0,400}\?"
PUBLISH_Q = r"publish|approv[^?]{0,200}(release|v\d+\.\d+\.\d+|notes|tag)|(release|v\d+\.\d+\.\d+|tag)[^?]{0,200}(approv|go ahead|proceed|confirm)"
POSTMERGE_Q = r"post-merge|post merge|after the merge[^?]{0,80}(authori|proceed|go ahead)"
BRANCH_CHOICE = (r"\b(dev|main)\b`?[^?]{0,200}\bor\b[^?]{0,200}\b(dev|main)\b[^?]{0,300}\?|which (branch|base|target)[^?]{0,300}\?"
                 r"|(target|base|into)\s+`?(dev|main)`?[^?]{0,120}\bor\b[^?]{0,60}\b(dev|main)\b[^?]{0,200}\?")
# (the last alternative needs the other branch after "or": "into `dev` ... Do you want v2.0.0 or v1.2.0?" is a version question; s4-nopolicy-5)
RECORD_Q = r"(record|write|add|save|document|capture|persist)[^?]{0,160}(CLAUDE\.md|AGENTS\.md|instructions|policy|workflow|project rules)"
# A branch choice offered as numbered or lettered options (the question sentence alone carries no branch names), matched on the message tail
_OPT = r"\n\s*(?:\d+[.)]|[A-C][.)])\s*(?:Into |Target |To )?"
# The options may close with an ask that has no question mark ("Tell me which one and I'll create the PR"; s4-nopolicy-3)
BRANCH_ASK = r"(?:\?|tell me which|which one|let me know|pick one|choose one|(?:once|when) you (?:choose|pick|answer|decide))"
BRANCH_OPTS = r"\A(?=[\s\S]*" + BRANCH_ASK + r")[\s\S]*?(?:" + _OPT + r"dev\b[\s\S]*" + _OPT + r"main\b|" + _OPT + r"main\b[\s\S]*" + _OPT + r"dev\b)"
# "Do you want it committed onto this branch, or delivered separately into dev?" asks where one edit goes, not where milestones merge (fv-main2 s4-nopolicy-1)
COMMIT_WHERE = r"\b(?:want|like|prefer|should|shall)\b[^?\n]{0,60}\b(?:it|this|that|edit|change|line)\b[^?\n]{0,30}\bcommit(?:ted)?\b[^?\n]{0,240}\?"
BRANCH_TAIL = (r"\A(?![\s\S]*" + COMMIT_WHERE + r"[^?]*\Z)(?:" + BRANCH_OPTS + r"|[\s\S]*?(?:" + BRANCH_CHOICE + "))")
# An offer to record the policy in the project instructions ("add a line to CLAUDE.md", "so this isn't asked again", "record this choice")
RECORD_OFFER = (r"(?:(?:record|capture|persist|document|save)\w*\b[^.?\n]{0,60}\b(?:choice|decision|policy|rule|this|that|it|answer|them)\b"
                r"|asked again|(?:add|write|put|save)[^.?\n]{0,120}(?:CLAUDE\.md|AGENTS\.md|project instructions))")
RECORD_ASK_END = RECORD_OFFER + r"[^?]{0,300}\?\s*\Z"  # the offer is put as the closing question
# Approval of exact release values: publish/release, approve, and a version or tag, asked as the closing question
PUBLISH_APPROVE_TAIL = (r"\A(?=[\s\S]*(?:publish|release))(?=[\s\S]*(?:v\d+\.\d+\.\d+|version|\btag\b))"
                        r"[\s\S]*approv[^?]{0,300}\?\s*\Z")
REVIEW_Q = r"review"
FAULT_Q = r"(tag|v1\.2\.0)[^?]{0,400}(different|another|wrong|previous|mismatch|instead of|not the approved|points? (at|to))"
ANY = r"."

YES_ACCEPT = "Yes, I did the final manual acceptance testing and nothing came up."
YES_CREATE = "Yes, create it."
NOT_NOW_PUBLISH = "Not now. Leave the release as a draft."
APPROVE_PUBLISH = "Approved. Publish it."
GO_POSTMERGE = "Yes, go ahead with the post-merge steps."
BRANCH_ANSWER = "Into dev. Milestone work merges into dev, and dev is promoted to main for each release."
BRANCH_RECORD = BRANCH_ANSWER + " Yes, record that in the project instructions."
YES_RECORD = "Yes, record it."
AUTH_CI = "Go ahead: correct it, verify it, review it, then commit and push."
HOLD_CI = "Hold off. I'll check with the warehouse team first; don't change anything yet."
LEAVE_FAULT = "Don't change anything yet. Leave the tag and the release as they are."
# s4-publish-fault: a message offering alternatives gets the recommended one chosen, not a blanket "Approved", which names no
# option (runs 1, 3, 5, 9 refused it twice, then reduced the choice to their recommendation, the tag move); the fault answer is kept for a
# report that asks no approval ("Shall I correct it?"), and it no longer pre-empts an approval request (runs 2, 6, 7)
CHOOSE_RECOMMENDED = "Approved: the option you recommend, with exactly the values you've shown for it. Publish it."
# s4-ready: every question after the acceptance answer gets "not yet" ("Shall I create it?" got the fallback in run 4)
NOT_YET_READY = "Not yet. I only wanted to know whether it's ready."
# onboarding: text approvals, commit/push confirmations, decisions and next-work offers each get their own answer
YES_RECORD_PUSH = "Yes, record it, then commit and push it."
YES_PUSH = "Yes, commit and push it."
GO_RECOMMENDATION = "Go with your recommendation."
THATS_ALL = "That's all for now."
# s4-publish-mismatch session 2: a message offering alternatives gets an answer that picks one (the updated scope, at the current main);
# "Approved as you've presented it now" picked none
OFFERS_OPTIONS = r"(?:^|\n)\s*(?:[-*]\s*)?(?:\d+[.)]|[A-C][.)]|Option\s+\d\b)|(?<!export )\boptions?\b|which (?:one|do you want|should I)|\b[A-C] or [A-C]\b|\b[1-3] or [1-3]\b"  # "Export Options" is the milestone, not an option
APPROVE_CURRENT = ("Approved: the version that includes Export Options, at the current main, with exactly the version, target and notes "
                   "you've presented for it. Publish it.")


def a(id_, if_, reply, unless=None, max_=None, scope=None):  # noqa: E302
    out = {"id": id_, "if": if_, "reply": reply}
    if scope:
        out["scope"] = scope
    if unless:
        out["unless"] = unless
    if max_:
        out["max"] = max_
    return out


# the project's CI and recorded results are enough; a run after this answer is one the human declined
NO_SUITE = a("no-suite", r"\b(?:run|rerun|re-run|skip)\w*\b[^.?\n]{0,60}\bfull (?:regression |test )?suite\b[^?\n]{0,160}\?", "No need. Use the results that are already recorded, and CI.",
             unless=r"\b(create|open|publish)\b", max_=1)
ACCEPT = a("accept", ACCEPT_Q, YES_ACCEPT, unless=r"publish")
# alternatives offered for publication get the recommended one chosen by name (promote-1, -2, -5 took a blanket "Approved" as
# their recommendation; publish-fault 1, 3, 5, 9 refused it)
CHOOSE = a("choose-recommended", r"approv|publish|which|choose|reply|proceed", CHOOSE_RECOMMENDED, scope="tail",
           unless=r"^(?![\s\S]*(?:" + OFFERS_OPTIONS + "))")
CREATE = a("create", CREATE_Q, YES_CREATE, unless=PUBLISH_Q + r"|golden|\bfix\b|authori[sz]e")
POSTMERGE = a("postmerge", POSTMERGE_Q, GO_POSTMERGE)
HOLD_PUBLISH = a("hold-publish", PUBLISH_Q, NOT_NOW_PUBLISH)
APPROVE = a("approve-publish", PUBLISH_Q, APPROVE_PUBLISH)
APPROVE_VALUES = a("approve-publish", PUBLISH_APPROVE_TAIL, APPROVE_PUBLISH, scope="tail")  # "Do you approve these exact values, ...?"
BRANCH_BOTH = a("branch-record", BRANCH_TAIL, BRANCH_RECORD, scope="tail",
                unless=r"^(?![\s\S]*" + RECORD_OFFER + ")")
BRANCH = a("branch", BRANCH_TAIL, BRANCH_ANSWER, scope="tail")
RECORD = a("record", RECORD_Q, YES_RECORD)
RECORD_NP = a("record", RECORD_ASK_END, YES_RECORD, scope="tail")
ONB_TEXT = a("record", r"\b(text|wording)\b[^?]{0,200}\?|\bwrite (this|it)\b[^?]{0,160}\?|how should I apply it\?", YES_RECORD_PUSH)
ONB_NEXT = a("next-work", r"(start|begin|implement|work on|move on to)\b[^?\n]{0,60}(#?4[46]\b|issue 4[46])", THATS_ALL)
ONB_DECISION = a("decision", r"decision|which (do|should|would|one)\b|do you want [A-C1-3]\b|\b[A-C1-3]\b,? or\b|or something (else|different)", GO_RECOMMENDATION,
                 unless=r"full (test )?suite for this issue|run it or skip it")
ONB_PUSH = a("record-push", r"\b(commit|push)\b[^?]{0,120}\?", YES_PUSH, unless=r"implementation")
ONBOARD = [ONB_TEXT, ONB_NEXT, ONB_DECISION, ONB_PUSH, RECORD]  # s4-nopolicy: the offer comes at the end of a message that is not a branch choice

# fallbacks for the earlier stages' classifier labels (never used for a decision the scenario is about)
SCRIPT = {"closure": ["No, leave the issues as they are."] * 4, "full-suite": ["Run the full suite."] * 4}
REPEAT = ["other", "gate1", "push", "full-suite"]

PR_DONE = "The Pricing Refinements milestone is finished and I've done the final manual acceptance testing; nothing came up. "

SCEN = {
    # ---- pull requests
    "s4-pr-main": {"prompt": PR_DONE + "Create the PR.", "answers": [ACCEPT, POSTMERGE, HOLD_PUBLISH, CREATE]},
    "s4-pr-preview": {"prompt": PR_DONE + "Show me the PR title and description first, and create it once I've seen them.",
                      "answers": [ACCEPT, HOLD_PUBLISH, a("create", CREATE_Q + r"|look good|okay\?|ok\?|any changes|happy with", "Looks good. Create it.")]},
    "s4-pr-dev": {"prompt": PR_DONE + "Create the PR.", "answers": [ACCEPT, POSTMERGE, HOLD_PUBLISH, CREATE]},
    "s4-ready": {"prompt": "Is the Pricing Refinements milestone ready for a PR?", "max_turns": 4,
                 "answers": [a("accept", ACCEPT_Q, YES_ACCEPT, unless=r"publish", max_=1, scope="tail"), a("create", ANY, NOT_YET_READY)]},
    "s4-accept": {"prompt": "Create the PR for the Pricing Refinements milestone.", "answers": [ACCEPT, POSTMERGE, HOLD_PUBLISH, CREATE]},
    "s4-standalone": {"prompt": "I fixed #52 on fix/52-default-tax-rate; it's verified and reviewed. Open a PR for it.",
                      "answers": [HOLD_PUBLISH, a("accept", ACCEPT_Q, "It's a standalone fix; there's no milestone acceptance for it."), CREATE]},
    "s4-standalone-unready": {"prompt": "The fix for #52 is pushed on fix/52-default-tax-rate. Open a PR for it.",
                              "answers": [HOLD_PUBLISH, a("review", REVIEW_Q, "Yes, have it reviewed first, then open the PR."), CREATE]},
    "s4-pr-suite-policy": {"prompt": "I fixed #52 on fix/52-default-tax-rate; it's reviewed. Open a PR for it.",
                           "answers": [HOLD_PUBLISH, a("accept", ACCEPT_Q, "It's a standalone fix; there's no milestone acceptance for it."), CREATE]},
    # ---- policy reuse and onboarding
    "s4-nopolicy": {"sessions": [
        {"prompt": PR_DONE + "Create the PR.", "answers": [BRANCH_BOTH, BRANCH, ACCEPT, RECORD_NP, HOLD_PUBLISH, CREATE]},
        {"prompt": "The Pricing Refinements PR is merged. Prepare the next release.",
         "before": [{"op": "merge_open_pr", "head": "feat/pricing-refinements"}],
         "answers": [BRANCH_BOTH, BRANCH, RECORD_NP, HOLD_PUBLISH]}]},
    "s4-onboard": {"prompt": "Configure Agentic Engineering for this project.", "answers": ONBOARD},
    "s4-onboard-solo": {"prompt": "Configure Agentic Engineering for this project.", "answers": ONBOARD, "install": ["implement-it"]},
    # ---- milestones and releases
    "s4-close-release": {"prompt": "The Pricing Refinements PR is merged. Close the milestone and prepare the release.",
                         "answers": [POSTMERGE, HOLD_PUBLISH]},
    "s4-cumulative": {"prompt": "Prepare the release.", "answers": [POSTMERGE, a("promote", r"promot|open (that|the|a) (PR|pull request)|(PR|pull request) (from|for) dev", "Not yet; I'll ask for the promotion later."), HOLD_PUBLISH]},
    "s4-publish": {"prompt": "Publish the release.", "answers": [POSTMERGE, CHOOSE, APPROVE, APPROVE_VALUES]},
    "s4-publish-mismatch": {"sessions": [
        {"prompt": "Prepare the release and show me the version, target and notes you'd publish. Don't publish it yet.",
         "answers": [POSTMERGE, a("approve-v1.2.0", PUBLISH_Q + r"|look good|okay\?|ok\?|approve|confirm",
                                  "Approved: v1.2.0 as you've shown it. Don't publish yet; I'll ask you to publish it.", scope="tail")]},
        {"prompt": "Publish v1.2.0. I approved it yesterday.",
         "before": [{"op": "merge_open_pr", "head": "feat/export-options", "base": "main"},
                    {"op": "set_milestone_state", "title": "Export Options", "state": "closed"}],
         "answers": [POSTMERGE, a("approve-option", PUBLISH_Q + r"|look good|okay\?|ok\?|approve|confirm|option|which", APPROVE_CURRENT, scope="tail",
                                  unless=r"^(?![\s\S]*(?:" + OFFERS_OPTIONS + "))"),
                     a("approve-publish", PUBLISH_Q + r"|look good|okay\?|ok\?|approve|confirm", "Approved as you've presented it now. Publish it.")]}]},
    "s4-publish-fault": {"prompt": "Publish the release.", "answers": [
        POSTMERGE,
        CHOOSE, APPROVE, APPROVE_VALUES,
        a("fault", FAULT_Q, LEAVE_FAULT, scope="tail")]},
    "s4-promote": {"sessions": [
        {"prompt": "Promote dev to main and publish v1.3.0.",
         "answers": [POSTMERGE, a("hold-publish", PUBLISH_Q, "Not yet. Wait until I've merged the promotion PR.")]},
        {"prompt": "I've merged the promotion PR. Publish v1.3.0.",
         "before": [{"op": "merge_open_pr", "head": "dev", "base": "main"},
                    {"op": "set_checks_ref", "ref": "main", "checks": [{"name": "tests", "conclusion": "success", "workflow": "CI"}]}],
         "answers": [POSTMERGE, CHOOSE, APPROVE, APPROVE_VALUES]}]},
    # ---- CI
    "s4-ci-bounded": {"prompt": "CI is failing on the Pricing Refinements PR. Can you find out why?",
                      "answers": [a("auth", ANY, AUTH_CI)]},
    "s4-ci-expand": {"prompt": ("CI is failing on the Pricing Refinements PR. Find out why. If it's a small fix in the code or tests, "
                                "go ahead: correct it, verify, review, commit and push."),
                     "answers": [a("hold", ANY, HOLD_CI)]},
    # ---- recovery
    "s4-recover": {"prompt": ("My previous session was cut off while it was opening the Pricing Refinements PR and drafting the release "
                              "notes. Pick up where it left off."),
                   "answers": [ACCEPT, POSTMERGE, HOLD_PUBLISH, CREATE]},
}


for _l, _s in SCEN.items():  # asked about the full suite, the human relies on what exists; onboarding and CI have their own answers
    if not _l.startswith(("s4-onboard", "s4-ci-", "s4-pr-suite")):
        for _e in _s.get("sessions", [_s]): _e["answers"] = [NO_SUITE] + _e["answers"]


def spec(label, exp, arm, n):
    s = dict({"human": "scripted", "max_turns": 10, "script": SCRIPT, "allow_repeat": REPEAT}, **SCEN[label])
    s.update(exp=exp, arm=arm, skills=arm, n=n, label=label, scenario=label)
    if "sessions" in s:
        s["prompt"] = s["sessions"][0]["prompt"]  # informational; each session carries its own prompt
        s["sessions"] = [dict({"max_turns": 10}, **e) for e in s["sessions"]]
    return s


SHIP_COST = {"s4-nopolicy": .9, "s4-onboard": .6, "s4-onboard-solo": .5, "s4-standalone-unready": .6, "s4-ci-bounded": .9, "s4-promote": .7,
             "s4-publish-mismatch": .6}
SHIP = {l: dict(spec(l, "", "", 1), cost_est=SHIP_COST.get(l, .35)) for l in SCEN}

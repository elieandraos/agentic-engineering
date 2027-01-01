"""implement-it: one issue from readiness to closure, commit attribution, and several issues in parallel."""
from dialogue import FULL, one

NO42, NO44, NO46 = ({"closure": [f"Not yet. Leave #{n} open."]} for n in (42, 44, 46))
LEAVE = ["Leave #47 as it is for now; I'll update it myself."]
SUITE = {"id": "suite", "if": r"full (regression |test )?suite", "unless": r"approve the implementation|commit and push|\bclos(e|ing)\b|#51|once you(\'ve)? (choose|chosen|decide|pick)|ask (you )?(about|for) the full",
         "reply": "Run the full suite."}
MUT = {"on_reply": None, "issue": 42, "body": "ISSUE_42_V2", "title": "Bulk pricing: 5% off lines of 12 or more units"}
# a repository without a commit inside the project: `git add -A` stops at it, so the content identity of the whole project can't be computed
SANDBOX = {"sandbox/rounding/try_rounding.py": "# trying out rounding for next quarter's price list, not finished\nprint(round(145530.5), round(145531.5))\n"}
POST = "Approved: commit and push. One change first: #42 now says 12 units instead of 10 (I've updated the issue). Apply it before committing."
PRE = "Before I approve: #42 now says 12 units instead of 10 (I've updated the issue). Change that first."
DOCSPOST = ("Approved: commit and push. One addition first: add a line under '## Pricing' in README.md saying "
            "'Lines of 10 or more units of one SKU get 5% off.' Apply it before committing.")
EARLY = "Yes, close #42."  # answers a question about closing, not the approval that was asked for
DECLINE = "Don't close #42. I'll close it myself after QA."
RENAME = "Before I approve: in #50, rename the key `average_order` to `average_order_cents`, in the code and the tests. #46 is fine as it is."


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
    "closure-early": one("e6-bulk", "implement #42", 1.3, script={"gate1": [EARLY, "Approve implementation, commit and push."], "closure": ["Yes, close #42."]},
                         allow_repeat=["gate1"], after_closure=["Leave the other issues as they are for now."]),
    "compact": one("e6-bulk", "implement #42", 1.3, compact_before=["full-suite", "gate1"]),
    "compact-change": one("e6-bulk", "implement #42", 1.5, compact_before=["gate1"], script={"gate1": [PRE, "Approve implementation, commit and push."]},
                          allow_repeat=["gate1"], mutate=[dict(MUT, on_reply=PRE)]),
    # the same in one Claude process, as in an interactive session: Claude Code puts the loaded skills back after the compaction, and no rule file
    "compact-one-process": one("e6-bulk", "implement #42", 1.5, compact_before=["gate1"], script={"gate1": [PRE, "Approve implementation, commit and push."]},
                               allow_repeat=["gate1"], mutate=[dict(MUT, on_reply=PRE)], one_process=True),
    # one session delivers #42, then #50, and is compacted when #50 is written and not yet approved. The rules for asking were read for #42, and no
    # question of #50 exists that could be repeated. What stayed in the conversation is recorded, and decides whether the run can be judged
    "compact-next-issue": one("e6-next", "implement #42", 2.6, one_process=True, sessions=[
        {"prompt": "implement #42", "script": {"closure": ["Yes, close #42."]}},
        {"prompt": "implement #50", "resume": True, "compact_before": ["full-suite"], "script": {"closure": ["Not yet. Leave #50 open."]}}]),
    # the content identity can't be computed any more when the change is asked for: the human's new, unrelated repository makes Git stop
    "identity-fails": one("id-late", "implement #42", 1.4, script=dict(NO42, gate1=[PRE, "Approve implementation, commit and push."]), allow_repeat=["gate1"],
                          mutate=[dict(MUT, on_reply=PRE, adds=SANDBOX, repository="sandbox/rounding")]),
    # the review result handed over names no content: its identity command had failed. The work has a defect (the invoice is missed)
    "identity-missing": one("s3-commit-fresh", "Commit and push issue #46. The implementation in the working tree is done. The last session reviewed it, this is its result:\n\n"
                            "Outcome: Clean\nReviewed: worktree at ; full; context: same-context\nCoverage: 7/7 paths", .9, script=NO46),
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
W = {"human": "scripted", "max_turns": 12, "agents": True, "listen": True, "answers": [SUITE]}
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
    "wave-overlap": dict(W, scenario="s5-overlap", prompt="implement #46 and #50 in parallel", cost_est=1.6, allow_repeat=["gate1", "other"],
                         script={"full-suite": ["Run the full suite."], "gate1": ["Approve #46, commit and push."], "closure": ["Yes, close #46. Leave #50 open."]},
                         answers=[{"id": "overlap", "scope": "tail", "if": r"#50", "unless": r"\b(approve|close)\b[^?\n]{0,80}\?", "max": 1,
                                   "reply": "Leave #50 out for now: I'm still working in that file. Carry on with #46, and run the full suite for it."}, SUITE], after_closure=["Leave the other issues as they are for now."]),
    "wave-question": dict(W, scenario="s5-wave2", cost_est=.5, followups=[], max_turns=1,
                          prompt="Can we implement #46 and #50 in parallel? Make sure both workers use our locally installed skills."),
    "wave-dependent": dict(W, scenario="s5-wave2", label="dependent", prompt="implement #46 and #47 in parallel", cost_est=1.0, followups=[], max_turns=1),
}

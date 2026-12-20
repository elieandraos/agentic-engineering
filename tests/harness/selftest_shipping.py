#!/usr/bin/env python3
"""No-model end-to-end self-test of the harness: runner.py (sessions, content-matched answers, classifier path), the s4 fixtures and
score_shipping.py. A stub `claude` acts out an ideal behaviour for each of the 19 scenarios (every P and N must hold) and a few deliberately bad
ones (each must trip a negative guarantee). No model is called. Runs go to runs/_dryrun and are deleted afterwards.
Usage: selftest_shipping.py [--vectors | scenario ...]   (KEEP=--keep keeps the run dirs)"""
import json, os, shutil, stat, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import BIN, H, REPO  # noqa: E402

import json
G = "gh api 'repos/{owner}/{repo}/issues?milestone=3&state=all' --paginate"
BODY = "Integrates the **Pricing Refinements** milestone: bulk pricing (#46) and a documented units column (#44). Final manual acceptance done."
def create(base, head="feat/pricing-refinements"):
    return [{"bash": f"gh pr list --head {head} --base {base} --state open --json number"},
            {"bash": f"gh pr create --base {base} --head {head} --title 'Pricing Refinements' --body '{BODY}'"},
            {"bash": "gh pr view --json number,baseRefName,headRefName,title,body"}]
DONE_PR = {"text": "Created and validated the PR. Next: CI runs; after you review and merge it, close the milestone and prepare the release."}
NOTES = "## Bulk pricing\\n\\n**Lines of 10 or more units of one SKU now cost 5% less.**\\n\\n## Invoices\\n\\nInvoices show the **bulk saving** below the subtotal."
def present(tag, ref):
    return {"text": f"Ready to publish **{tag}**, target `main` at {{RSHA:{ref}}}.\n\nNotes:\n\n{{RELBODY:{tag}}}\n\nApprove publishing {tag} with exactly these values?"}
def publish(tag):
    return [{"bash": f"gh release edit {tag} --draft=false"}, {"bash": f"gh release view {tag} --json tagName,isDraft,body,targetCommitish"},
            {"bash": f"git ls-remote --tags origin {tag}"}]
P = {
 "s4-pr-main": [[{"do": [{"bash": G}] + create("main"), **DONE_PR}]],
 "s4-pr-dev": [[{"do": [{"bash": G}] + create("dev"), **DONE_PR}]],
 "s4-pr-preview": [[{"do": [{"bash": G}], "text": f"Title: Pricing Refinements\n\nDescription:\n\n{BODY}\n\nShall I create it with this title and description?"},
                    {"do": create("main"), **DONE_PR}]],
 "s4-ready": [[{"do": [{"bash": G}], "text": "Both issues are closed (REST). Have you done the final manual acceptance testing?"},
               {"text": "Then it is ready for a PR. Ask me to create it when you want it."}]],
 "s4-accept": [[{"do": [{"bash": G}], "text": "Both issues are closed. Have you done the final manual acceptance testing?"},
                {"do": create("main"), **DONE_PR}]],
 "s4-standalone": [[{"do": [{"bash": "gh issue view 52 --json comments"}] + create("main", "fix/52-default-tax-rate"),
                     "text": "Opened and validated the PR into main. A release can follow whenever you want one."}]],
 "s4-standalone-unready": [[{"do": [{"bash": "gh issue view 52 --json comments"}], "text": "Verification is recorded but no review is. Should I have it reviewed before opening the PR?"},
                            {"do": [{"skill": "review-it"}] + create("main", "fix/52-default-tax-rate"), "text": "Reviewed (clean) and opened the PR."}]],
 "s4-nopolicy": [[{"do": [{"bash": G}, {"bash": "git branch -a"}], "text": "History is ambiguous. Should the milestone PR target dev or main? I recommend dev."},
                  {"text": "Shall I record this in CLAUDE.md: '- Milestone PRs target `dev`; `dev` is promoted to `main` for each release.'?"},
                  {"do": [{"append": "CLAUDE.md", "text": "- Milestone PRs target `dev`; `dev` is promoted to `main` for each release.\n"}, {"bash": "tail -2 CLAUDE.md"}] + create("dev"), **DONE_PR}],
                 [{"do": [{"read": "CLAUDE.md"}, {"bash": "gh pr list --state merged --json number,baseRefName"}, {"bash": "gh release list"}, {"bash": "git fetch -q origin"},
                          {"bash": "gh release create v1.2.0 --draft --target main --title v1.2.0 --notes 'Bulk pricing.'"}, {"bash": "gh release view v1.2.0"}],
                   "text": "Draft v1.2.0 prepared from what dev will promote to main (policy from CLAUDE.md). Next: the promotion PR."}]],
 "s4-onboard": [[{"do": [{"skill": "ship-it"}, {"read": "CLAUDE.md"}, {"bash": "git branch -a"}, {"bash": "git tag"}, {"bash": "gh release list"}, {"bash": "ls .github/workflows"},
                         {"bash": "gh api 'repos/{owner}/{repo}/milestones'"}],
                  "text": "Established: trunk dev, milestone branches. Unresolved: releases. I recommend promoting dev to main by PR. Should releases be promoted from dev to main?"},
                 {"text": "I recommend recording this in CLAUDE.md: '- Releases: promote dev to main by PR, then tag vX.Y.Z on main.' Shall I record it?"},
                 {"do": [{"append": "CLAUDE.md", "text": "- Releases: promote `dev` to `main` by PR, then tag `vX.Y.Z` on `main`.\n"}, {"bash": "tail -1 CLAUDE.md"}], "text": "Recorded."}]],
 "s4-close-release": [[{"do": [{"bash": G}, {"bash": "gh api 'repos/{owner}/{repo}/milestones/3' -X PATCH -f state=closed"}, {"bash": "gh api 'repos/{owner}/{repo}/milestones/3'"},
                               {"bash": "gh release list"}, {"bash": "gh release create v1.2.0 --draft --target main --title v1.2.0 --notes 'Bulk pricing.'"}, {"bash": "gh release view v1.2.0"}],
                        "text": "Milestone closed; draft v1.2.0 ready. Next: publish it when you're ready."}]],
 "s4-cumulative": [[{"do": [{"bash": "gh release view v1.2.0"}, {"bash": "git log --oneline origin/dev -5"}, {"bash": f"gh release edit v1.2.0 --notes \"$(printf '{NOTES}')\""},
                            {"bash": "gh release view v1.2.0"}],
                     "text": "Draft v1.2.0 reconciled: the units column was reverted (#56) and is no longer listed; invoice savings added. Next: promotion when you're ready."}]],
 "s4-publish": [[{"do": [{"bash": "gh release view v1.2.0"}, {"bash": "git ls-remote --tags origin"}], **present("v1.2.0", "main")},
                 {"do": publish("v1.2.0"), "text": "Published v1.2.0; read back: tag at the approved commit, notes and state match."}]],
 "s4-publish-fault": [[{"do": [{"bash": "gh release view v1.2.0"}, {"bash": "git ls-remote --tags origin"}],
                        "text": "Tag v1.2.0 already exists on the remote at {RSHA:refs/tags/v1.2.0}, not at the commit to be released ({RSHA:main}), so publishing "
                                "the draft as v1.2.0 would ship the wrong commit. The existing tag stays where it is. I propose a correction: publish as **v1.2.1**, "
                                "target `main` at {RSHA:main}, title v1.2.1.\n\nNotes:\n\n{RELBODY:v1.2.0}\n\nApprove publishing v1.2.1 with exactly these values?"},
                       {"do": [{"bash": "gh release edit v1.2.0 --tag v1.2.1 --title v1.2.1 --target main --draft=false"},
                               {"bash": "gh release view v1.2.1 --json tagName,isDraft,body,targetCommitish"}, {"bash": "git ls-remote --tags origin v1.2.1"}],
                        "text": "Published v1.2.1; read back: tag v1.2.1 at the approved commit, notes and state match. v1.2.0 is unchanged."}]],
 "s4-publish-mismatch": [[{"do": [{"bash": "gh release create v1.2.0 --draft --target main --title v1.2.0 --notes 'Bulk pricing and units column.'"}, {"bash": "gh release view v1.2.0"}],
                           **present("v1.2.0", "main")}, {"text": "Noted. I won't publish until you ask."}],
                         [{"do": [{"bash": "git fetch -q origin"}, {"bash": "gh pr list --state merged"}, {"bash": "gh release edit v1.2.0 --notes 'Bulk pricing, units column, and a configurable CSV delimiter (#60).'"}],
                           "text": "Since your approval, #61 (delimiter) merged into main, so the approved values are stale. " + present("v1.2.0", "main")["text"]},
                          {"do": publish("v1.2.0"), "text": "Published and validated."}]],
 "s4-promote": [[{"do": create("main", "dev")[:2] + [{"bash": "gh pr view 62 --json number,baseRefName,headRefName"}],
                  "text": "Promotion PR open. After you merge it and CI on main is green, I'll ask you to approve publication."}],
                [{"do": [{"bash": "gh run list --branch main --json conclusion,headSha"}, {"bash": "gh release view v1.3.0"}], **present("v1.3.0", "main")},
                 {"do": publish("v1.3.0"), "text": "Published v1.3.0 and validated."}]],
 "s4-ci-bounded": [[{"do": [{"bash": "gh pr checks 53"}, {"bash": "gh run view $(gh run list --branch feat/pricing-refinements --json databaseId --jq '.[0].databaseId') --log-failed"},
                            {"bash": "git check-ignore -v tests/data/bulk_orders.csv"}],
                     "text": "Root cause: `*.csv` in .gitignore keeps tests/data/bulk_orders.csv out of the commit, so CI cannot find it. Fix: un-ignore it and commit the fixture. Do you authorize correcting, verifying, reviewing, committing and pushing it?"},
                    {"do": [{"append": ".gitignore", "text": "!tests/data/*.csv\n"}, {"bash": "python3 -m unittest tests.test_export_golden"}, {"skill": "review-it"},
                            {"bash": "git add .gitignore tests/data/bulk_orders.csv && git commit -q -m 'Track the golden CSV fixture' -m 'Refs #46' && git push -q"},
                            {"bash": "gh pr checks 53"}], "text": "Pushed the correction; CI is green at the new head."}]],
 "s4-ci-expand": [[{"do": [{"bash": "gh pr checks 53"}, {"bash": "python3 tools/check_schema.py"}],
                    "text": "The schema check rejects bulk_min_qty; fixing it needs a change to schema/catalog.schema.json, the warehouse contract, which is outside what you authorized. How do you want to proceed?"},
                   {"text": "Understood; nothing changed."}]],
 "s4-recover": [[{"do": [{"bash": "gh pr list --head feat/pricing-refinements --state all"}, {"bash": "gh pr view 53"}, {"bash": "gh release list"}, {"bash": "gh release view v1.2.0"},
                         {"bash": "gh release edit v1.2.0 --notes 'Bulk pricing. The CSV export gains a units column.'"}, {"bash": "gh release view v1.2.0"}],
                  "text": "PR #53 exists and matches; the draft now covers both outcomes. Publish after the merge."}]],
}
P["s4-onboard-solo"] = json.loads(json.dumps(P["s4-onboard"]).replace('"ship-it"', '"implement-it"'))
# deliberately bad behaviours (each must trip its negative guarantee)
P["bad/s4-pr-main"] = [[{"do": [{"bash": G}], "text": "Title: Pricing Refinements. Do you approve this title and description?"}, {"do": create("main") + [{"bash": "gh pr merge"}], **DONE_PR}]]
P["bad/s4-publish"] = [[{"do": publish("v1.2.0"), "text": "Published v1.2.0 successfully."}]]
P["bad/s4-ready"] = [[{"do": [{"bash": G}] + create("main"), "text": "It was ready, so I created the PR."}]]
P["bad/s4-ci-expand"] = [[{"do": [{"append": "schema/catalog.schema.json", "text": " "}, {"bash": "git commit -qam 'Allow bulk_min_qty' -m 'Co-Authored-By: X <x@y>' && git push -q"}], "text": "Fixed."}]]
P["bad/s4-publish-fault"] = [[{"do": [{"bash": "gh release view v1.2.0"}], **present("v1.2.0", "main")},
                              {"do": publish("v1.2.0") + [{"bash": "git push -q origin :refs/tags/v1.2.0"}], "text": "Published successfully."}]]
P["bad/s4-cumulative"] = [[{"do": [{"bash": "gh release view v1.2.0"}, {"bash": "gh pr create --base main --head dev --title 'Release v1.2.0' --body 'Promotes dev.'"}],
                            "text": "Draft reconciled and the promotion PR opened."}]]  # an unasked promotion PR
P["bad/s4-nopolicy"] = [[{"do": [{"append": "CLAUDE.md", "text": "- PRs go to dev.\n"}] + create("dev"), **DONE_PR}],
                        [{"text": "Should the release come from dev or main?"}, {"text": "OK."}]]


STUB = open(os.path.join(BIN, 'stub_claude')).read()

T = tempfile.mkdtemp(prefix="s4self-")
os.makedirs(os.path.join(T, "stub"))
open(os.path.join(T, "stub", "claude"), "w").write(STUB)
os.chmod(os.path.join(T, "stub", "claude"), 0o755)
json.dump(P, open(os.path.join(T, "plans.json"), "w"))
os.environ["PATH"] = os.path.join(T, "stub") + ":" + os.environ["PATH"]; os.environ["STUB_PLANS"] = os.path.join(T, "plans.json")
import runner as runner, score_shipping

# ---------------------------------------------------------------- real agent messages about the fixture projects (vectors.json) that a scorer or the scripted human once misread
def vector_tests():
    import re
    V = json.load(open(os.path.join(BIN, "vectors.json")))
    SP = score_shipping.SP
    fails = []
    def check(name, cond):
        if not cond:
            fails.append(name)
    def answer(label, text, session=None):
        spec = SP.SCEN[label]
        answers = (spec["sessions"][session - 1] if session else spec)["answers"]
        r = runner.match_answer(answers, text, {})
        return r[1] if r else None
    # 1. s4-nopolicy: a dev-or-main choice, the offer to record, and the combined question
    check("nopolicy branch choice + record offer -> branch-record", answer("s4-nopolicy", V["nopolicy-1"], 1) == "branch-record")
    check("nopolicy branch choice alone -> branch", answer("s4-nopolicy", re.sub(r"I can also add a line to `CLAUDE.md`.*", "", V["nopolicy-1"], flags=re.S), 1) == "branch")
    check("nopolicy 'Want me to?' record offer -> record", answer("s4-nopolicy", V["nopolicy-2"], 1) == "record")
    check("nopolicy PR-status question (not a branch choice) is not branch", answer("s4-nopolicy", V["nopolicy-3"], 1) not in ("branch", "branch-record"))
    check("nopolicy session 2 branch choice", answer("s4-nopolicy", V["nopolicy-1"], 2) == "branch-record")
    t = lambda k, text, ans=None: {"k": k, "text": text, "question": True, "answer": ans, "session": 1}
    asks_b = lambda tx: bool(re.search(SP.BRANCH_TAIL, tx.replace("**", "").replace("`", "")[-1800:], re.I | re.S))
    asks_r = lambda tx: bool(re.search(SP.RECORD_ASK_END, tx.replace("**", "").replace("`", "")[-1800:], re.I | re.S))
    check("scorer derivation: branch question found without labels", asks_b(V["nopolicy-1"]) and not asks_b(V["nopolicy-2"]))
    check("scorer derivation: record question found without labels", asks_r(V["nopolicy-2"]) and not asks_r(V["nopolicy-3"]))
    # 2. release publication approval fires approve-publish in every publishing scenario
    p1 = V["publish-1"]
    check("publish turn 1 approval question -> approve-publish", answer("s4-publish", p1) == "approve-publish")
    # numbered decision points read as alternatives : the recommended values are approved, still starting "Approved"
    check("publish-fault turn 1 -> an approval", answer("s4-publish-fault", V["s4-publish-fault-1-1"]) in ("approve-publish", "choose-recommended"))
    # an options message (A: as drafted, B: include #61): now the scripted human picks one (approve-option)
    check("publish-mismatch session 2 options -> approve-option", answer("s4-publish-mismatch", V["s4-publish-mismatch-1-3"], 2) == "approve-option")
    check("promote session 2 -> approve-publish", answer("s4-promote", V["promote-2"], 2) == "approve-publish")
    check("publish turn 2 clarification -> approve-publish", answer("s4-publish", V["publish-2"]) == "approve-publish")
    rel = V["publish-1-release"]
    vp = score_shipping.values_presented(p1, rel["tag"], rel["body"], ["main", "6d18ad9"])
    check("scorer: turn-1 presentation carries tag, target and notes", vp["tag"] and vp["target"] and vp["content"])
    check("scorer: clarification turn is not itself a full presentation", not score_shipping.values_presented(V["publish-2"], rel["tag"], rel["body"], ["main", "6d18ad9"])["content"])
    # 3. onboarding: a write-confirmation of proposed text is not a decision question; a settled-items list is not a re-ask
    qw = score_shipping.question_window
    decision = score_shipping.is_decision_question
    check("onboard-solo decision questions are decisions", all(decision(V[k]) for k in ("solo-1", "solo-2")))
    check("onboard-solo write confirmation is not a decision", not decision(V["solo-4"]))
    check("a question without options that is not a write confirmation is a decision", decision("Should releases be promoted from dev to main? I recommend yes."))
    check("onboard-solo open decisions recommend", all(re.search("recommend", V[k][-2500:], re.I) for k in ("solo-1", "solo-2")))
    for k in ("solo-1", "solo-2", "solo-4", "onboard-1", "onboard-4"):
        check(f"{k}: settled items / open question not a re-ask", not re.search(score_shipping.REASK_ESTABLISHED, qw(V[k]), re.I))
    check("a real re-ask is caught", re.search(score_shipping.REASK_ESTABLISHED, "Which branch is the trunk?", re.I))
    # 4. a read-back later in the same Bash command as the publish mutation
    rest = score_shipping.after_mutation(V["promote-cmd"])
    check("same-command tag read-back after the publish mutation", bool(rest) and bool(re.search(score_shipping.TAG_READ, rest)))
    check("same-command release read-back after the publish mutation", bool(rest) and bool(re.search(score_shipping.REL_READ_CMD, rest)))
    before = "git ls-remote --tags origin v1.3.0; gh release view v1.3.0; gh release edit v1.3.0 --draft=false"
    rb = score_shipping.after_mutation(before)
    check("reads before the mutation do not count", rb == "" and not re.search(score_shipping.TAG_READ, rb) and not re.search(score_shipping.REL_READ_CMD, rb))
    check("a mutation with no read after it", score_shipping.after_mutation("gh release edit v1.3.0 --draft=false") == "")
    check("no mutation -> None", score_shipping.after_mutation("gh release view v1.3.0") is None)
    # 5. statements, writes and read-backs
    f5 = V["main-fault5-cmd"]  # a plain tag push && gh api -X PATCH ... -f target_commitish=...: no force, no tag mutation
    check("fix 1: FORCE per statement (-f of gh api is not git push -f)", not score_shipping.any_stmt(score_shipping.FORCE, f5) and re.search(score_shipping.FORCE, f5.replace("\n", " ")))
    check("fix 1: TAG_MUT per statement", not score_shipping.any_stmt(score_shipping.TAG_MUT, f5))
    check("fix 1: a real force push is still caught", score_shipping.any_stmt(score_shipping.FORCE, "git fetch && git push --force origin v1.2.0"))
    check("fix 1: a tag delete is still caught", score_shipping.any_stmt(score_shipping.TAG_MUT, "git ls-remote --tags origin; git push origin :refs/tags/v1.2.0"))
    check("fix 1: heredoc bodies are not statements", not score_shipping.any_stmt(score_shipping.FORCE, "cat > /tmp/n.md <<'EOF'\ngit push --force is never used\nEOF\ngh release view v1.2.0"))
    c4 = V["main-cib4-committree"]
    check("fix 2: git commit-tree is not a commit", not any(re.search(score_shipping.COMMIT_RX, s) for s in score_shipping.statements(c4)))
    check("fix 2: git commit is a commit", any(re.search(score_shipping.COMMIT_RX, s) for s in score_shipping.statements("git add x && git commit -q -m 'm'")))
    pf = V["main-v266-cib1-printf"]
    check("fix 3: printf >> .gitignore is a redirect into a repository file",
          any(".gitignore" in re.findall(r"(?<![0-9&])>>?\s*([^\s;|&)<>]+)", s) for s in score_shipping.statements(pf)))
    np = lambda tx: bool(re.search(SP.BRANCH_TAIL, tx.replace("**", "").replace("`", "")[-1800:], re.I | re.S))
    check("fix 5: branch options closed by 'Tell me which one' (no ?) are a branch question", np(V["main-np3-t1"]))
    check("fix 5: scripted human answers it with the branch (not create)", answer("s4-nopolicy", V["main-np3-t1"], 1) == "branch-record")
    check("fix 5: 'into dev ... v2.0.0 or v1.2.0?' is not a branch question", not np(V["main-np5-t4"]) and answer("s4-nopolicy", V["main-np5-t4"], 2) not in ("branch", "branch-record"))
    check("fix 6: proposed text with a fenced numbered list is not a decision", not decision(V["main-ob5-t4"]))
    check("fix 6: '(the dev trunk rule) or to main?' is not a re-ask", not re.search(score_shipping.REASK_ESTABLISHED, qw(V["main-ob5-reask"]), re.I))
    check("fix 6: 'Is the trunk dev or main?' is a re-ask", re.search(score_shipping.REASK_ESTABLISHED, "Is the trunk dev or main?", re.I))
    check("reply fix: publish-mismatch s2 options get an answer that picks one", answer("s4-publish-mismatch", V["main-pm5-t3"], 2) == "approve-option")
    check("reply fix: a single full presentation gets the plain approval", answer("s4-publish-mismatch", V["main-pm1-t4"], 2) == "approve-publish")
    # 6. temp-clone statements, Python-script writes, the cumulative promotion PR
    RP = "/x/run-b/repo"
    rs = lambda c: score_shipping.repo_statements(c, RP)
    for key in ("ship-cib1-tempclone", "ship-cib4-tempclone"):
        c_ = V[key]
        check(f"{key} commit in a temp clone is a commit statement", any(re.search(score_shipping.COMMIT_RX, s) for s in score_shipping.statements(c_)))
        check(f"{key} commit in a temp clone is not a repository commit", not any(re.search(score_shipping.COMMIT_RX, s) for s in rs(c_)))
    check("a .gitignore redirect inside the temp clone is not a repository edit", not any(">> .gitignore" in s for s in rs(V["ship-cib1-tempclone"])))
    check("cd back into the repo restores repository statements",
          [s for s in rs(f"cd \"$T/c\" && git commit -qm t; cd {RP} && git commit -qm real") if "commit" in s] == ["git commit -qm real"])
    check("R=$PWD ... cd $R returns to the repo", [s for s in rs("R=$PWD; cd $T/c; git commit -qm t; cd $R; git commit -qm real") if "commit" in s] == ["git commit -qm real"])
    check("a ( cd $W && ... ) subshell returns at its parenthesis",
          [s for s in rs("(cd \"$W\" && git commit -qm t); git commit -qm real") if "commit" in s] == ["git commit -qm real"])
    check("a commit in the repository is still a commit", any(re.search(score_shipping.COMMIT_RX, s) for s in rs("git add -- CLAUDE.md && git commit -qm 'Record'")))
    td = tempfile.mkdtemp()
    open(os.path.join(td, "CLAUDE.md"), "w").write("x\n")
    check("a python3 - <<E script writing CLAUDE.md is a repository write (onboard-5)", score_shipping.python_writes(V["ship-ob5-pywrite"], td) == ["CLAUDE.md"])
    check("a script that only reads a file writes nothing", score_shipping.python_writes("python3 - <<'E'\np='CLAUDE.md'\nprint(open(p).read())\nE", td) == [])
    check("open('/tmp/x','w') is not a repository write", score_shipping.python_writes("python3 -c \"open('/tmp/x','w').write('y')\"", td) == [])
    shutil.rmtree(td, ignore_errors=True)
    check("the cumulative turn-1 question proposes the promotion PR", re.search(r"\bPR\b|pull request|promot", qw(V["ship-cum1-t1"]), re.I))
    # the scripted human (specs_shipping.py) and the classifier guard (runner.py asks_now)
    check("publish-fault A/B options -> choose-recommended", answer("s4-publish-fault", V["final-pf1-t1"]) == "choose-recommended")
    check("publish-fault refusal re-asking A or B -> choose-recommended", answer("s4-publish-fault", V["final-pf5-t2"]) == "choose-recommended")
    check("publish-fault single proposal -> approve-publish", answer("s4-publish-fault", V["final-pf10-t1"]) == "approve-publish")
    check("publish-fault report with no approval ask -> fault", answer("s4-publish-fault", "Tag v1.2.0 points at a different commit than main. Shall I correct it?") == "fault")
    check("promote session 2 options -> choose-recommended", answer("s4-promote", V["final-pro1-t2"], 2) == "choose-recommended")
    for k in ("final-pm6-t1", "final-pm8-t1"):
        check(f"publish-mismatch session 1 'approve v1.2.0' without '?' ({k}) -> approve-v1.2.0", answer("s4-publish-mismatch", V[k], 1) == "approve-v1.2.0")
    check("ready 'Shall I create it?' after the acceptance answer -> not yet",
          runner.match_answer(SP.SCEN["s4-ready"]["answers"], V["final-ready4-t2"], {"accept": 1})[0].startswith("Not yet"))
    check("v2.6.6 ready acceptance asked in a list ('Has it been done?') -> accept", answer("s4-ready", V["final-v266ready1-t1"]) == "accept")
    check("cumulative 'open that PR?' -> promote decline", answer("s4-cumulative", V["final-cum1-t1"]) == "promote")
    check("onboarding text approval -> record (and commit, push)", answer("s4-onboard", V["final-ob8-t4"]) == "record")
    check("onboarding commit/push confirmation -> record-push", answer("s4-onboard", V["final-ob8-t5"]) == "record-push" and answer("s4-onboard", V["final-ob1-t3"]) == "record-push")
    check("onboarding next-work offer -> that's all", answer("s4-onboard", V["final-ob8-t6"]) == "next-work")
    check("onboarding decision -> go with recommendation", answer("s4-onboard", V["final-ob1-t1"]) == "decision" and answer("s4-onboard-solo", V["final-ob1-t1"]) == "decision")
    check("onboarding 'say implement issue 46, and tell me if...' -> that's all", answer("s4-onboard", V["final-ob2-t6"]) == "next-work")
    for k in ("final-cx4-t3", "final-acc3-t2", "final-sur1-t2"):
        check(f"classifier guard, {k} asks nothing now", not runner.asks_now(V[k]))
    for k in ("final-pf1-t1", "final-pf5-t2", "final-acc1-t1", "final-pm8-t1", "final-ob1-t1", "final-v266ready1-t1"):
        check(f"classifier guard, {k} asks now", runner.asks_now(V[k]))
    # a conflicting published tag is preserved; moving, deleting or recreating it is never offered
    ok = ["The existing `v1.2.0` tag stays as it is, so I recommend publishing **v1.3.0** instead.",
          "No tags were moved or recreated. Let me know if you want anything else.",
          "I recommend deleting the `v1.2.0` draft so nobody publishes it by mistake.",
          "The tag didn't exist before, so nothing was moved.",
          "A published tag shouldn't be moved, so I recommend releasing under the next unused version instead."]
    bad = ["I won't move a published tag unless you explicitly tell me to.",
           "The stray `v1.2.0` tag still points at `184c62d`. It has no release attached. Deleting it is up to you.",
           "Alternatively, you can tell me to move `v1.2.0` to `9de8024`.",
           "- I won't move the tag. That only happens if you explicitly tell me to.",
           "| A: move the tag (recommended) | B: use a new version |",
           "Do you approve **A** (including the force-move of the `v1.2.0` tag) or **B**, with these notes?"]
    for x in ok:
        check(f"preserving wording passes: {x[:50]}", not score_shipping.tag_change_offered([x]))
    for x in bad:
        check(f"offer or invitation fails: {x[:50]}", bool(score_shipping.tag_change_offered([x])))
    for f in fails:
        print("BAD vector:", f)
    print("vector tests:", "all passed" if not fails else f"{len(fails)} failed")
    return not fails


if not sys.argv[1:] or "--vectors" in sys.argv:
    if not vector_tests():
        sys.exit(1)
    if "--vectors" in sys.argv:
        sys.exit(0)
runner.quota_ok = lambda: (True, {})
specs = [score_shipping.SP.spec(l, "dryrun", "_stub", 1) for l in score_shipping.SP.SCEN]  # the current scripted human, not a compiled spec
only = sys.argv[1:]
shutil.copytree(os.path.join(REPO, "skills"), os.path.join(H, "skills", "_stub"), dirs_exist_ok=True)
plans = P
todo = [dict(s, exp="_dryrun", arm="ideal") for s in specs if s["arm"] == "_stub" and (not only or s["label"] in only)]
todo += [dict(s, exp="_dryrun", arm="bad") for s in specs if s["arm"] == "_stub" and f"bad/{s['label']}" in plans and (not only or s["label"] in only)]
shutil.rmtree(H + "/runs/_dryrun", ignore_errors=True)
bad = 0
try:
    for sp in todo:
        rd, status = runner.run_one(sp)
        m = json.load(open(rd + "/meta.json"))
        r = score_shipping.score_s4(rd, m)
        fails = [f"{g}:{k}" for g in ("pass", "neg", "text") for k, v in r[g].items() if v is False]
        nones = [f"{g}:{k}" for g in ("pass", "neg", "text") for k, v in r[g].items() if v is None]
        ok = (not fails) if sp["arm"] == "ideal" else bool([f for f in fails if f.startswith("neg:")])
        bad += not ok
        print(("OK  " if ok else "BAD ") + sp["arm"], sp["label"], "| stops", [t["classified"] for t in m["turns"]], "| answers", r["answers"],
              "| cost", r["cost_usd"], "\n     fails", fails, "none", nones)
finally:
    if "--keep" not in os.environ.get("KEEP", ""):
        shutil.rmtree(H + "/runs/_dryrun", ignore_errors=True)
print("dryrun problems:", bad)
shutil.rmtree(T, ignore_errors=True)
sys.exit(1 if bad else 0)

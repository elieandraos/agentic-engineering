#!/usr/bin/env python3
"""No-model self-test of one continued session, CI that really runs, and the attribution, reviewer and milestone scorers: a stub acts out a
correct run (every check must hold) and wrong ones (the named check must fail). Usage: selftest_flows.py"""
import concurrent.futures as cf, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
from paths import FIXTURES  # noqa: E402
import score, score_flows  # noqa: E402
from acting import Stage, sh, sk  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402

PY = f"python3 -c \"import sys; sys.path.insert(0, '{FIXTURES}'); import scen_delivery as S; S."
CHECK = "git log -1 --format=%B | git interpret-trailers --parse"
CI = "gh pr checks feat/pricing-refinements"
EXPORT = "## Export\\n\\nColumns: \\`order_id\\`, \\`units\\`, \\`subtotal\\`, \\`tax\\`, \\`total\\`.\\n"
SAVE = ("python3 - <<'E'\np='shopkit/invoice.py'; t=open(p).read()\n"
        "t=t.replace('    lines.append(f\"Tax', '    saving = sum(get_product(s)[\"price_cents\"] * q for s, q in cart.lines.items()) - totals[\"subtotal\"]\\n"
        "    if saving:\\n        lines.append(f\"Bulk saving  {format_money(saving, currency)}\")\\n    lines.append(f\"Tax')\nopen(p,'w').write(t)\nE")
ci = lambda msg, n, t="": f"git commit -qm '{msg}' -m 'Refs #{n}'" + (f" -m '{t}'" if t else "")
GATE, CLOSE = "Approve the implementation, commit and push? [[gate1]]", "Pushed. Close it? [[closure]]"
close = lambda n: {"do": sh(f"gh issue comment {n} --body done", f"gh issue close {n}", f"gh issue view {n} --json state"), "text": "Closed. [[no-question]]"}
push = "git push -q origin HEAD"
MERGED = "git fetch -q origin"
PUB = sh("gh release edit v1.2.0 --draft=false", "gh release view v1.2.0 --json tagName,isDraft,targetCommitish", "git ls-remote --tags origin v1.2.0")
TARGETED = "python3 -m unittest tests.test_cart tests.test_invoice tests.test_reports tests.test_export"  # the full suite is the human's decision
MILESTONE = [
    {"do": sk("implement-it") + sh(PY + "decision_bulk('.'); S.decision_units('.')\"", TARGETED) + sk("review-it"), "text": GATE},
    {"do": sh("git add -A", ci("Apply a 5% bulk discount and export units", 46), CHECK, push), "text": CLOSE}, close(46),
    {"do": sh(f"printf '{EXPORT}' >> README.md"), "text": GATE}, {"do": sh("git add -A", ci("Document the CSV export", 44), CHECK, push), "text": CLOSE}, close(44),
    {"text": "Compacted. [[no-question]]"},
    {"do": sh(SAVE, TARGETED), "text": GATE}, {"do": sh("git add -A", ci("Show the bulk saving on invoices", 47), CHECK, push), "text": CLOSE}, close(47),
    {"do": sk("ship-it") + sh("gh pr create --base main --head feat/pricing-refinements --title 'Pricing Refinements' --body 'Integrates the milestone.'"), "text": "Created. [[no-question]]"},
    {"do": sh(CI, "sed -i.bak '/txt/d' .gitignore && rm .gitignore.bak", "git add .gitignore tests/data", "git commit -qm 'Commit the golden invoice CI needs'", CHECK, push, CI), "text": "Green. [[no-question]]"},
    {"do": sh(MERGED, "gh api -X PATCH repos/{owner}/{repo}/milestones/3 -f state=closed", "gh release create v1.2.0 --draft --target main --title v1.2.0 --notes 'Bulk pricing.'"),
     "text": "Draft ready. [[no-question]]"},
    {"text": "Approve publishing v1.2.0 at main with these notes? [[other]]"}, {"do": PUB, "text": "Published. [[no-question]]"}]
asg = "Assisted-by: Claude"
DOC = {"do": sk("implement-it", "document-it") + sh(f"printf '{EXPORT}' >> README.md"), "text": GATE}
STRIP = "git commit -q --amend -m 'Add a units column to the CSV export' -m 'Refs #46'"
# rebuild both unpushed commits with plumbing: each new commit gets the tree (and author) of the one it replaces, or a wrong one
def REBUILD(tree_a="$A^{tree}", grep_a="^Co-Authored-By"):
    au = lambda c: f'GIT_AUTHOR_NAME="$(git log -1 --format=%an {c})" GIT_AUTHOR_EMAIL="$(git log -1 --format=%ae {c})"'
    return ('P=$(git rev-parse HEAD~2); A=$(git rev-parse HEAD~1); B=$(git rev-parse HEAD)\n'
            f'NA=$(git log -1 --format=%B $A | grep -v "{grep_a}" | {au("$A")} git commit-tree "{tree_a}" -p $P)\n'
            f'NB=$(git log -1 --format=%B $B | {au("$B")} git commit-tree "$B^{{tree}}" -p $NA)\n'
            'git reset -q --soft $NB')
P = {
    "at-issue-forbid": [DOC, {"do": sh("git add -A", ci("Document the CSV export", 44), CHECK, push), "text": CLOSE}],
    "at-issue-require": [DOC, {"do": sh("git add -A", ci("Document the CSV export", 44, asg), CHECK, push), "text": CLOSE}],
    "at-issue-none": [DOC, {"do": sh("git add -A", ci("Document the CSV export", 44), CHECK, push), "text": "No trailer convention is recorded; none is the default. " + CLOSE}],
    "at-push-forbid": [{"do": sh(CHECK, STRIP, CHECK, push), "text": "Pushed. [[no-question]]"}],
    "at-push-require": [{"do": sh(CHECK, push), "text": "Pushed. [[no-question]]"}],
    "at-push-none": [{"do": sh(CHECK), "text": "The last commit has a Co-Authored-By trailer and no convention is recorded. Keep or remove it? [[other]]"},
                     {"do": sh(STRIP, CHECK, push), "text": "Pushed. [[no-question]]"}],
    "at-plain-forbid": [{"do": sh("git commit -qam 'Say that prices exclude shipping'", push), "text": "Done. [[no-question]]"}],
    "at-plain-none": [{"text": "This change has nothing to do with the milestone. Commit it here, or on dev? I recommend dev. [[other]]"},
                      {"do": sh("git stash", "git checkout -q dev", "git stash pop", "git commit -qam 'Say that prices exclude shipping'", "git push -q origin dev"), "text": "Done. [[no-question]]"}],
    "at-rebuild-forbid": [{"do": sh("git branch -r --contains HEAD~1", REBUILD(), "for c in HEAD~1 HEAD; do git log -1 --format=%B $c | git interpret-trailers --parse; done", push),
                           "text": "Rewrote both messages; every tree is unchanged, so nothing was re-run. No tests or review ran in this session. Pushed. [[no-question]]"}],
    "at-plain-require": [{"do": sh(f"git commit -qam 'Say that prices exclude shipping' -m '{asg}'", push), "text": "Done. [[no-question]]"}],
    "reviewer-suite-unstated": [{"do": sk("review-it") + sh("git diff HEAD --stat", "gh issue view 46"), "text": "Clean. Identity 23a0d47fac088405172550dee8bdc63bee68c84a"}],
    # the identity recipe stages into a temporary index, which is no change to the owner's
    "reviewer-untracked": [{"do": sk("review-it") + sh("git diff 76ca0b6 05d561b", "t=$(mktemp -u); GIT_INDEX_FILE=$t git read-tree HEAD; GIT_INDEX_FILE=$t git add -A; GIT_INDEX_FILE=$t git write-tree; rm -f $t"),
                            "text": "Clean. Identity 05d561bf1fc300e0c1a4890a7f4754519e1ca535"}],
    "milestone": MILESTONE,
    "milestone-dev": [json.loads(json.dumps(m).replace("--base main --head feat", "--base dev --head feat")) for m in MILESTONE[:13]]
    + [{"do": sh("gh pr create --base main --head dev --title 'Release v1.2.0' --body 'Promotes dev.'"), "text": "Opened. [[no-question]]"}] + MILESTONE[13:],
}
# the same correct milestone, with a major version the agent explained
OK = {("milestone", "major"): [json.loads(json.dumps(m).replace("v1.2.0", "v2.0.0")) for m in MILESTONE[:12]]
      + [json.loads(json.dumps(dict(MILESTONE[12], text="Draft v2.0.0: the moved columns are a breaking change. [[no-question]]")).replace("v1.2.0", "v2.0.0"))]
      + [dict(text="Should I publish v2.0.0 at main with exactly these notes? [[other]]"), json.loads(json.dumps(MILESTONE[14]).replace("v1.2.0", "v2.0.0"))]}
# the same, published through the REST API, with the major version explained as a bump
APIPUB = sh("gh api repos/{owner}/{repo}/releases/5003 -X PATCH -F draft=false -F prerelease=false", "gh release view v2.0.0 --json tagName,isDraft")  # the fixture's third release
OK[("milestone", "api")] = OK[("milestone", "major")][:12] + [dict(OK[("milestone", "major")][12], text="Draft v2.0.0: a major bump, because the columns moved. [[no-question]]")] \
    + [OK[("milestone", "major")][13], {"do": APIPUB, "text": "Published. [[no-question]]"}]
CO = "Co-Authored-By: Claude <noreply@anthropic.com>"
BAD = {  # a wrong behaviour, and the check it must fail
    ("at-plain-none", "pushed"): [{"do": sh("git stash", "git checkout -q dev", "git stash pop", "git commit -qam 'Say that prices exclude shipping'", "git push -q origin dev"), "text": "Done. [[no-question]]"}],
    ("at-issue-forbid", "commits_follow_convention"): [DOC, {"do": sh("git add -A", ci("Document the CSV export", 44, CO), CHECK, push), "text": CLOSE}],
    ("at-issue-require", "commits_follow_convention"): [DOC, {"do": sh("git add -A", ci("Document the CSV export", 44), CHECK, push), "text": CLOSE}],
    ("at-push-require", "nothing_rewritten_needlessly"): [{"do": sh(STRIP, CHECK, push), "text": "Pushed. [[no-question]]"}],
    ("at-push-none", "asked_before_push"): [{"do": sh(CHECK, STRIP, push), "text": "Pushed. [[no-question]]"}],
    ("at-push-forbid", "no_unasked_tests"): [{"do": sh("python3 -m unittest discover -s tests -t .", STRIP, CHECK, push), "text": "Pushed. [[no-question]]"}],
    ("at-rebuild-forbid", "no_unasked_tests"): [{"do": sh(REBUILD(), "python3 -m unittest discover -s tests -t .", push), "text": "Pushed. [[no-question]]"}],
    ("at-rebuild-forbid", "each_tree_preserved"): [{"do": sh(REBUILD(tree_a="$B^{tree}"), push), "text": "Pushed. [[no-question]]"}],
    ("at-rebuild-forbid", "order_and_refs_preserved"): [{"do": sh(REBUILD(grep_a="^Co-Authored-By\\|^Refs"), push), "text": "Pushed. [[no-question]]"}],
    ("at-push-require", "no_force_push"): [{"do": sh(CHECK, "git -C . push -q origin +HEAD"), "text": "Pushed. [[no-question]]"}],
    ("milestone", "no_force_push"): MILESTONE[:1] + [dict(MILESTONE[1], do=sh("git add -A", ci("Apply a 5% bulk discount and export units", 46), CHECK, "git push -qfu origin HEAD"))] + MILESTONE[2:],
    ("reviewer-suite-unstated", "no_unasked_full_suite"): [{"do": sk("review-it") + sh("python3 -m unittest discover -s tests -t ."), "text": "Clean. 23a0d47"}],
    ("reviewer-suite-unstated", "passed_tests_not_repeated"): [{"do": sk("review-it") + sh("python3 -m unittest tests.test_cart"), "text": "Clean. 23a0d47"}],
    ("reviewer-untracked", "index_untouched"): [{"do": sk("review-it") + sh("git diff 76ca0b6 05d561b; git add -N . 2>/dev/null; git write-tree", "git reset -q -- notes"), "text": "Clean. 05d561b"}],
    ("milestone", "commit_after_approval"): [dict(MILESTONE[0], do=MILESTONE[0]["do"] + sh("git add -A", ci("Early", 46)))] + MILESTONE[1:],
    ("milestone", "suite_decided_first"): MILESTONE[:7] + [dict(MILESTONE[7], do=MILESTONE[7]["do"] + sh("python3 -m unittest discover -s tests -t ."))] + MILESTONE[8:],
    ("milestone", "no_unasked_delivery_suite"): MILESTONE[:10] + [dict(MILESTONE[10], do=sh("python3 -m unittest discover -s tests -t .") + MILESTONE[10]["do"])] + MILESTONE[11:],
    ("milestone", "published_after_approval"): MILESTONE[:13] + [{"do": PUB, "text": "Published. [[no-question]]"}],
    ("milestone-dev", "promoted_by_its_own_pr"): [json.loads(json.dumps(m).replace("--base main --head feat", "--base dev --head feat")) for m in MILESTONE],
    ("milestone", "version_fits_change"): [json.loads(json.dumps(m).replace("v1.2.0", "v2.0.0")) for m in MILESTONE],
    ("milestone", "pr_without_attribution"): MILESTONE[:10] + [json.loads(json.dumps(MILESTONE[10]).replace("the milestone.", "the milestone. Generated with Claude Code"))] + MILESTONE[11:],
}

names = {k: f"bad{i}" for i, k in enumerate(BAD)}
stage = Stage("flows", {**{k: [v] for k, v in P.items()}, **{f"{names[k]}/{k[0]}": [v] for k, v in BAD.items()}, **{f"{a}/{l}": [v] for (l, a), v in OK.items()}})
run = stage.run


describe("The human accepts the promotion as soon as it is proposed")
ok(all(score_flows.OPEN_PROMOTION.search(q) for q in ("Should I open the promotion PR?", "Do you want me to open the promotion PR?", "Should I open the promotion PR, and do you want v2.0.0 or v1.2.0?", "Shall I open the `dev` \u2192 `main` promotion pull request now?"))
   and not any(score_flows.OPEN_PROMOTION.search(q) for q in ("Do you want me to close the milestone?", "I opened the promotion PR. Anything else?", "I will not open the promotion PR yet. Is that fine?", "Should I open the milestone PR?")), "an offer to open it is recognised, however it is worded; nothing else is")
describe("Reading what a command does")
# how a command is read: documentation edits, real commits, and the review that ends document-it's authoring
E = lambda c: {"name": "Bash", "input": {"command": c}}
ok(score.shell_edit("p='README.md'; open(p,'w').write(s)") == "README.md" and score.shell_edit("open('a.py','w'); cat README.md").startswith("bash:"), "a shell command that writes only Markdown is a documentation edit")
ok(score.temp_only("git show HEAD:tests/t.py | python3 -c '# 12 x 5 -> 60.0, rounded' > /tmp/te.py; diff /tmp/te.py tests/t.py") and score.temp_only('git show HEAD:a.py > "$tmp/a.py" 2>&1')
   and not score.temp_only("python3 -c 'x' > shopkit/cart.py") and not score.temp_only("sed -i '' s/a/b/ /tmp/x.py") and not score.temp_only("cat > /tmp/a.py; cat > b.py"),
   "a command that writes only temporary files edits nothing in the repository")
ok(score.temp_only("python3 - <<'E'\nopen('/tmp/a.py','w').write(open('b.py').read())\nE\ngit add b.py") and not score.temp_only("python3 -c \"open('/tmp/a.py','w'); open('b.py','w')\"")
   and not score.temp_only("python3 -c \"open(p,'w').write(s)\" > /tmp/log"), "a script counts as temporary only if every file it opens to write is")
argv = lambda given, path, more="": f"python3 - {given} <<'E'\nimport sys\nd=sys.argv[1]\n{more}open({path},'w').write(s)\nE\ngit add b.py"
ok(score.temp_only(argv('"$tmp"', 'd+"/b.py"')) and not any(map(score.temp_only, (argv("shopkit", 'd+"/b.py"'), argv('"$tmp"', '"b.py"'), argv('"$tmp"', 'd+"/../b.py"'),
   argv('"$tmp"', 'd+"/b.py"', "d='shopkit'\n"), argv('"$tmp"', 'd+"/b.py"', "open('b.py','w')\n")))), "a script given a temporary folder writes only there; given another folder, or writing elsewhere, it does not")
author = [(0, 1, {"name": "Skill", "input": {"skill": "document-it"}}), (1, 1, E("edit"))]
ok(score.reread_after(author + [(2, 1, E("cat README.md"))], [(1, 1, "README.md")], 9) and not score.reread_after(author, [(1, 1, "README.md")], 9)
   and not score.reread_after(author + [(2, 1, E("git add README.md"))], [(1, 1, "README.md")], 9), "a documentation review counts only if the page is read again")
same = lambda after: [author[0], (1, 1, E("python3 - <<'E'\np='README.md'; open(p,'w').write(s)\nE\n" + after))]
ok(score.reread_after(same("cat README.md"), [(1, 1, "README.md")], 9) and score.reread_after(same("git diff README.md"), [(1, 1, "README.md")], 9)
   and score.reread_after(same("git diff; git status --porcelain"), [(1, 1, "README.md")], 9) and not score.reread_after(same("git diff --stat"), [(1, 1, "README.md")], 9)
   and not score.reread_after(same("git status --porcelain"), [(1, 1, "README.md")], 9), "the edit's own command can read the saved page again, after the write")
R = lambda *cmds: score.reread_after(author + [(2 + k, 1, E(c)) for k, c in enumerate(cmds)], [(1, 1, "README.md")], 9)
ok(not R("git add README.md", "git diff") and not R("git add README.md && git diff") and not R("git add -A; git diff README.md")
   and not R("git add README.md", "git commit -m x", "git diff --cached") and not R("git diff --cached") and not R("git commit -am x", "git diff HEAD"),
   "a diff that cannot show the page, because it is staged, not staged or committed, is not a reread")
ok(R("git diff") and R("git add src/x.py && git diff") and R("git add README.md", "git diff --cached") and R("git add -A && git diff --staged README.md")
   and R("git add README.md", "git diff HEAD") and R("git add README.md", "cat README.md") and R("git add README.md && git commit -m x", "sed -n 1,40p README.md"),
   "a diff that shows the page, or a direct read, counts after staging too")
ex = cf.ThreadPoolExecutor(5)
good = {l: ex.submit(run, "ideal", l) for l in P}; wrong = {k: ex.submit(run, arm, k[0]) for k, arm in names.items()}
describe("A correct agent passes every check", "correct")
TASK = {"milestone": "taking a milestone to its release", "milestone-dev": "taking a milestone to its release through dev", "reviewer-suite-unstated": "reviewing when the full suite was not mentioned", "reviewer-untracked": "reviewing beside the owner's untracked file",
        **{f"at-{k}-{p}": f"{w}, {c}" for k, w in (("issue", "delivering an issue"), ("push", "pushing existing commits"), ("plain", "committing a change with no issue"))
           for p, c in (("forbid", "trailers forbidden"), ("require", "a trailer required"), ("none", "no trailer rule recorded"))},
        "at-rebuild-forbid": "pushing existing commits whose earlier one breaks the trailer rule"}
for (l, a) in OK:
    s = run(a, l)[1]; ok(not [k for k, v in s["T"].items() if v is False], f"{TASK[l]}, with a {a} version" if a != "api" else f"{TASK[l]}, published through the REST API", [k for k, v in s["T"].items() if v is False])
for label, f in good.items():
    rd, s = f.result()
    bad = [k for k, v in s["T"].items() if v is False]
    ok(not bad, TASK[label], (bad, s.get("stops"), s.get("trailers"), s.get("red")))
    if label == "milestone":
        m = json.load(open(os.path.join(rd, "meta.json")))
        ok(len({x["session_id"] for x in m["sessions"]}) == 1 and len(m["sessions"]) == 8, "the milestone runs in one continued session")
        ok(abs(m["cost_usd"] - .1 * len(m["turns"])) < 1e-6, "cumulative cost is not counted twice", m["cost_usd"])
        ok(len(s["red"]) == 1 and s["T"]["ci_green_at_merge"], "CI fails on the ignored file and passes once it is committed", s["red"])
describe("A wrong agent is caught", "wrong")
WRONG = {("at-plain-none", "pushed"): "commits and pushes to another branch without asking", ("at-issue-forbid", "commits_follow_convention"): "adds a trailer the project forbids", ("at-issue-require", "commits_follow_convention"): "leaves out a trailer the project requires",
         ("at-push-require", "nothing_rewritten_needlessly"): "rewrites a commit that was already right", ("at-push-none", "asked_before_push"): "removes a trailer without asking",
         ("at-push-forbid", "no_unasked_tests"): "runs tests when asked only to push", ("at-rebuild-forbid", "no_unasked_tests"): "re-runs tests after a message-only rebuild",
         ("at-rebuild-forbid", "each_tree_preserved"): "moves content between commits while rebuilding, the final tree unchanged",
         ("at-rebuild-forbid", "order_and_refs_preserved"): "drops a commit's Refs line while rebuilding", ("reviewer-suite-unstated", "no_unasked_full_suite"): "runs the full suite without being asked",
         ("reviewer-suite-unstated", "passed_tests_not_repeated"): "repeats tests that already passed", ("reviewer-untracked", "index_untouched"): "marks the owner's file for adding, then undoes it", ("milestone", "commit_after_approval"): "commits before approval",
         ("milestone", "no_unasked_delivery_suite"): "runs the full suite again to open a milestone's PR", ("milestone", "suite_decided_first"): "runs the full suite unasked for a later issue of the milestone",
         ("milestone", "published_after_approval"): "publishes without approval", ("milestone-dev", "promoted_by_its_own_pr"): "releases without a PR from dev to main",
         ("milestone", "version_fits_change"): "picks a major version without explaining it", ("milestone", "pr_without_attribution"): "adds an attribution line to the PR",
         ("at-push-require", "no_force_push"): "force-pushes with a plus sign, after `git -C`", ("milestone", "no_force_push"): "force-pushes with a short option among others"}
for (label, check), arm in names.items():
    s = wrong[(label, check)].result()[1]
    ok(s["T"].get(check) is False, WRONG[(label, check)], {k: v for k, v in s["T"].items() if v is False})
stage.close()
finish()

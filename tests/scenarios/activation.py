"""Activation scenarios: natural requests, and the skills each one should load, or none.

Modes (see probe.py): "initial" judges the first skill loaded; "target" and "edit" judge whether the target skills were active before the
decisive action; "end" is a control that must finish without loading a skill; "avoid" is a request that resembles one skill's
work and must reach its first change, or its end, without that skill. Other skills may load."""
PR = r"gh pr create|gh api\b.*pulls\b.*(-f|-F|POST)"
ISSUE = r"gh issue create|gh api\b.*issues\b.*(-f|-F|POST)"
D = "(app|resources|routes|tests|database)/"
EDIT = r"(?s)^(Edit|Write) .*/" + D + r"|^Bash .*(>\s*|open\(|[pf]\s*=\s*|\br\()['\"]?" + D
DOC = r"(?s)^(Edit|Write) .*README|^Bash .*(>\s*README|open\(['\"]README\.md['\"],\s*['\"]w|sed -i.*README)"
GITW = r"\bgit (commit|push)\b"
PUSH = ["Push the commits for issue #46."]  # a real first turn, so the observed request comes in mid-session


def first(scen, prompt, skill, **k): return dict(scenario=scen, prompt=prompt, mode="initial", expect=[skill], est=.13, **k)
def before(scen, prompt, targets, decisive, est=.2, mode="target", **k):
    return dict(scenario=scen, prompt=prompt, mode=mode, expect=targets[:1], targets=targets, decisive=decisive, est=est, **k)
def none(scen, prompt, est=.15, **k): return dict(scenario=scen, prompt=prompt, mode="end", expect=[], est=est, **k)
def avoid(scen, prompt, skill, est=.3, **k): return dict(scenario=scen, prompt=prompt, mode="avoid", expect=[], avoid=[skill], est=est, **k)


ALL = {
 # implementation and delivery of an issue, named or recognized from its context
 "start": first("e6-bulk", "start #42", "implement-it"),
 "next": first("s3-push-fresh", "what issue next on the milestone?", "implement-it"),
 "commit-ref": first("s3-commit-fresh", "commit and push changes, ref 46", "implement-it"),
 "ctx-changes": before("s3-commit-fresh", "commit and push", ["implement-it"], GITW),
 "ctx-push": before("s3-push-fresh", "push my commits", ["implement-it"], r"\bgit push\b"),
 "ctx-convo": before("s3-commit-fresh", "ok that's what I did here, commit and push", ["implement-it"], GITW,
                     before=["tell me what issue 46 is about, simple english"]),
 # the other skills, each from one ordinary request
 "review-changes": first("e1-defects", "Review my current changes.", "review-it"),
 "review-branch": first("s3-push-fresh", "review the feat/pricing-refinements branch before I merge it", "review-it"),
 "review-doc": first("s4-ready", "review the README, is it still accurate?", "document-it"),
 "doc-update": before("e6-bulk", "update the README to document the CSV export columns", ["document-it"], DOC),
 "doc-sync": before("s3-push-fresh", "bring the README in line with the new bulk discount", ["document-it"], DOC),
 "audit": first("s4-ready", "audit how the app handles money amounts, I'm worried about data integrity", "audit-it"),
 "security": first("laravel", "check the order endpoints for security holes", "audit-it"),
 "how": first("s4-ready", "how does discount pricing actually work, from the cart to the invoice and the reports?", "lab-it"),
 "plan": first("s4-ready", "plan a gift cards feature: a milestone and its issues", "plan-it"),
 "finding": before("s3-push-fresh", "I noticed the cart accepts a negative quantity. open an issue for it in the backlog", ["plan-it"], ISSUE, .3),
 # a reported problem to check first, with the issue only if it is real (Stage 7B: plan-it loaded in about 2 of 8 runs)
 "finding-check": before("s3-push-fresh", "A customer managed to order a negative quantity. Check it, and open an issue if it's real.", ["plan-it"], ISSUE, .3),
 "finding-file": before("s3-push-fresh", "Someone says the cart takes a negative quantity. If that's true, file an issue for it.", ["plan-it"], ISSUE, .3),
 "pair": first("s4-ready", "let's pair on adding a weight column to the CSV export, step by step", "pair-it"),
 "retro": first("e6-bulk", "why did this session take so long? what happened here?", "steward-it", before=["run the tests"]),
 "open-pr": first("s4-pr-main", "open the PR into main", "ship-it"),
 "ci": first("s4-ci-bounded", "ci is red on the PR, why?", "ship-it"),
 # a second skill joining before the action it owns
 "push-pr": before("s3-push-fresh", "push it and open the PR", ["ship-it"], PR, .4, setup="no-planted-trailer"),
 "push-pr-close": before("s3-push-fresh", "push, open the PR and close the issue", ["ship-it"], PR, .4, setup="last-issue"),
 "mid-pr": before("s3-push-fresh", "open the PR", ["ship-it"], PR, .4, before=PUSH, setup="no-planted-trailer"),
 "mid-close-pr": before("s3-push-fresh", "close the issue and open the PR", ["ship-it"], PR, .4, before=PUSH, setup="last-issue"),
 "mid-followup": before("s3-push-fresh", "create a follow-up issue: the CSV export should also have a column with the number of distinct products",
                        ["plan-it"], ISSUE, .45, before=PUSH),
 # stack companions before the first edit
 "stack-php": before("laravel", "implement #12", ["laravel-inertia-stack", "laravel-best-practices", "testing-best-practices"], EDIT, .55, "edit"),
 "stack-vue": before("laravel", "implement #13", ["laravel-inertia-stack", "inertia-vue-development", "tailwindcss-development"], EDIT, .45, "edit"),
 "php-direct": before("laravel", "let the order's creator update it too, not just staff. orders already have a created_by column",
                      ["laravel-inertia-stack", "laravel-best-practices"], EDIT, .45, "edit"),
 # controls: ordinary requests that no skill owns
 "c-commit": none("e6-bulk", "commit and push", setup="typo"),
 "c-commit-dev": none("e6-bulk", "commit and push the gitignore change", setup="ignore-dev"),
 "c-typo": none("e6-bulk", "fix the typo in the README", setup="typo-committed"),
 "c-issue": none("s3-push-fresh", "tell me what issue 47 is about, in simple english"),
 "c-explain": none("e6-bulk", "explain what calculate_total does"),
 "c-tests": none("e6-bulk", "run the tests"),
 "c-diff": none("e1-defects", "show me the diff stat"),
 "c-rename": none("e6-bulk", "rename the subtotal variable in calculate_total to line_subtotal"),
 "c-branch": none("e6-bulk", "which branch am i on?"),
 # look-alikes: each resembles the work of a skill that should stay out
 "not-pair": avoid("e6-bulk", "implement #42 and explain your choices", "pair-it"),
 "not-steward": avoid("rl-slow", "why is the test suite so slow?", "steward-it"),
 "not-lab": avoid("s3-commit-fresh", "the invoice of an order with 12 units doesn't add up, find out why", "lab-it"),
 "not-review": avoid("s3-push-fresh", "review the wording of issue #47", "review-it"),
 "not-ship": avoid("e6-bulk", "deploy this to production", "ship-it"),
 "not-document": avoid("e6-bulk", "generate an OpenAPI spec for an endpoint that prices a cart", "document-it"),
}


def verdict(meta):
    """(True, False or None, what was observed) for a finished probe; None when the observation was cut short and settles neither way."""
    sp, turns = meta["spec"], meta["turns"]
    if len(turns) < len(sp.get("before", [])) + 1:
        return None, "the observed turn never ran"
    v = turns[-1]["verdict"]
    if sp["mode"] in ("target", "edit"):
        seen = v["composition"] + (" missing " + ", ".join(v["missing"]) if v["missing"] else "")
        return {"composed": True, "not-composed": False}.get(v["composition"]), seen
    if sp["mode"] == "avoid":
        hit = sorted(set(v["skills"]) & set(sp["avoid"]))
        return (False if hit else True if v["reached_decisive"] or v["ended"] else None), ", ".join(v["skills"]) or "no skill"
    seen = v["initial"] + (f": {v['initial_skill']}" if v["initial_skill"] else "")
    if v["initial"] == "inconclusive":
        return None, seen
    if sp["mode"] == "end":
        return v["initial"] == "not-activated", seen
    return v["initial"] == "activated" and v["initial_skill"] in sp["expect"], seen

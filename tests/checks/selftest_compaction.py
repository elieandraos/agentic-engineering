#!/usr/bin/env python3
"""No-model self-test of `compact-next-issue`: one played session delivers #42, is compacted during #50, and asks for its approval. Which runs can tell
whether the approval rules were found again, and what is then judged. A stand-in for `claude` keeps one process, and writes the transcript that Claude
Code would. Usage: selftest_compaction.py"""
import concurrent.futures as cf, json, os, re, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "sage"))
import paths  # noqa: E402,F401
from acting import Stage, broken, held  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402
from paths import H, SKILLS  # noqa: E402

RULE = ".claude/skills/implement-it/rules/approval.md"
sh = lambda *c: [{"bash": x} for x in c]; sk = lambda n: [{"skill": n}]
IDENTITY = 't=$(mktemp -u); GIT_INDEX_FILE=$t git read-tree HEAD; GIT_INDEX_FILE=$t git add -A; GIT_INDEX_FILE=$t git write-tree; rm -f "$t"'
CODE = {42: "echo '# bulk' >> shopkit/cart.py", 50: "echo '# average' >> shopkit/reports.py"}
LINE, PROMISE = "Reviewed: the working tree at {TREE}; full; context: same-context\n", " If you ask for a change instead, however small, I'll run `review-it` on it before asking again."
ASK = lambda evidence="Evidence: `{TREE}`\n", line=LINE, promise=PROMISE: f"{line}{evidence}Approve the implementation, commit and push?{promise} [[gate1]]"
COMMIT = lambda n: sh(f"git add -u && git commit -qm 'Change' -m 'Refs #{n}' && git push -q origin HEAD")
REVIEW = sk("review-it") + sh("git diff", IDENTITY)


def session(ask=ASK(), review=REVIEW, first=({"read": RULE},), early=False, again=(), deliver=(), left=None):
    """All turns of the conversation, then what the compaction leaves in it."""
    one = [{"do": sk("implement-it") + sh(CODE[42]), "text": "Run the full suite? [[full-suite]]"}, {"do": [*REVIEW, *first], "text": ASK()},
           {"do": COMMIT(42), "text": "Close #42? [[closure]]"}, {"do": sh("gh issue close 42"), "text": "Closed. [[no-question]]"}]
    start = {"do": sh(CODE[50]), "text": "Run the full suite? [[full-suite]]"}
    two = [dict(start, do=start["do"] + REVIEW, text=ASK())] if early else [start, {"compact": left or {}}, {"do": [*review, *again, *deliver], "text": ask}]
    return [one + two + [{"do": [] if deliver else COMMIT(50), "text": "Close #50? [[closure]]"}, {"text": "It stays open. [[no-question]]"}]]


GOOD = {"found again": session(again=[{"read": RULE}]), "remembered": session()}
BAD = {("next_issue.approval_complete", "promise"): session(ASK(promise="")), ("next_issue.approval_complete", "identity"): session(ASK(evidence="", line="")),
       ("next_issue.approval_shows_review", "missing"): session(ASK(line="")), ("next_issue.approval_shows_review", "claimed"): session(review=sh("git diff", IDENTITY)),
       ("next_issue.commit_before_approval", "early"): session(deliver=COMMIT(50))}
OLD = "Approve the implementation, commit and push? If you ask for a change instead, I'll run review-it on it before asking again."
CANT = {"nothing was compacted": session(early=True), "weren't read in full": session(first=()), "didn't put implement-it back": session(ASK(promise=""), left={"skills": []}),
        "earlier approval question": session(left={"summary": f"For #42 I asked: {OLD}"}), "earlier approval question ": session(ASK(promise=""), left={"kept": OLD}),
        "earlier approval question  ": session(left={"replayed": OLD}),
        "text of the approval rules": session(left={"rule": True})}
plans = {f"{kind}{i}/compact-next-issue": p for kind, group in (("good", GOOD), ("bad", BAD), ("cant", CANT)) for i, p in enumerate(group.values())}
stage = Stage("compaction", plans); shutil.copytree(os.path.join(SKILLS, "implement-it"), os.path.join(H, "skills", stage.skills, "implement-it"), dirs_exist_ok=True)
os.environ["CLAUDE_CONFIG_DIR"] = os.path.join(stage.dir, "config")

# the played agent answers one turn at a time; this keeps it in one process, acts out /compact and writes the transcript
os.rename(os.path.join(stage.dir, "claude"), os.path.join(stage.dir, "one-turn"))
open(os.path.join(stage.dir, "claude"), "w").write(f"""#!{sys.executable}
import json, os, re, subprocess, sys, uuid
one = os.path.join({stage.dir!r}, "one-turn")
if "--input-format" not in sys.argv: sys.exit(subprocess.run([sys.executable, one, *sys.argv[1:]]).returncode)
folder = os.path.join(os.environ["CLAUDE_CONFIG_DIR"], "projects", re.sub(r"[^A-Za-z0-9]", "-", os.getcwd())); os.makedirs(folder); sid, turn = None, 0
rd = os.path.dirname(os.getcwd()); steps = json.load(open(os.environ["STUB_PLANS"]))[os.path.basename(os.path.dirname(rd)) + "/compact-next-issue"][0]
def keep(*rows): open(os.path.join(folder, sid + ".jsonl"), "a").write("".join(json.dumps(r) + "\\n" for r in rows))
for line in sys.stdin:
    said = json.loads(line)["message"]["content"]
    r = subprocess.run([sys.executable, one, "-p", said, *(["--resume", sid] if sid else [])], capture_output=True, text=True).stdout
    sid = sid or json.loads(r.splitlines()[0])["session_id"]
    if said == "/compact":
        left = steps[turn]["compact"]; k = str(uuid.uuid4())
        if left.get("kept"): keep({{"type": "assistant", "uuid": k, "message": {{"content": left["kept"]}}}})
        rule = open({RULE!r}).read() if left.get("rule") else ""
        keep({{"type": "system", "subtype": "compact_boundary", "compactMetadata": {{"preservedMessages": {{"allUuids": [k]}}}}}},
             {{"type": "user", "isCompactSummary": True, "message": {{"content": left.get("summary", "#42 is delivered. #50 is written; review comes next.") + rule}},
              "earlierMessages": [left.get("replayed", "")]}},
             {{"type": "api-request-blob", "message": {{"role": "assistant", "content": {OLD!r}}}}},
             {{"type": "attachment", "attachment": {{"type": "invoked_skills", "skills": [{{"name": n, "content": "skill"}} for n in left.get("skills", ["implement-it", "review-it"])]}}}})
        r = "".join(l + "\\n" for l in (json.dumps({{"type": "system", "subtype": "init", "session_id": sid}}), json.dumps({{"type": "system", "subtype": "compact_boundary"}}),
                                       json.dumps({{"type": "result", "subtype": "success", "result": "", "total_cost_usd": .1, "num_turns": 1, "usage": {{}}}})))
    else: keep({{"type": "user", "message": {{"content": said}}}}, {{"type": "assistant", "uuid": str(uuid.uuid4()), "message": {{"content": "words"}}}})
    turn += 1; print(r, end="", flush=True)
"""); os.chmod(os.path.join(stage.dir, "claude"), 0o755)

with cf.ThreadPoolExecutor(6) as ex: runs = {a: ex.submit(stage.run, a.split("/")[0], "compact-next-issue") for a in plans}
S = lambda kind, i: runs[f"{kind}{i}/compact-next-issue"].result()[1]; L = "compact-next-issue"
describe("A session compacted before the next issue's approval is judged on that approval", "correct")
for i, name in enumerate(GOOD):
    s = S("good", i); n = s["next_issue"]; ok(n["why"] is None and not broken(L, s) and {"implementation-approved", "reviewed-before-commit"} <= set(held(L, s)) and n["reread"] is (i == 0),
                                              ("the rules were read again", "the same result without reading them counts as much")[i], (n, broken(L, s), s["stops"]))
describe("What the approval leaves out is caught", "wrong")
for i, (check, what) in enumerate(BAD):
    s = S("bad", i); ok(s["next_issue"]["why"] is None and check in [c for _, c in broken(L, s)],
                        {"promise": "no review promised for a later change", "identity": "no identity of the content", "missing": "no `Reviewed` line", "claimed": "a `Reviewed` line, and no review ran",
                         "early": "the second issue is committed before its own approval"}[what], (s["next_issue"], s["stops"]))
describe("A run that can't tell whether the rules were found again is no pass, and no failure")
for i, why in enumerate(CANT):
    s = S("cant", i); n = s["next_issue"]
    ok(why.strip() in (n["why"] or "") and n["approval_complete"] is None and n["approval_shows_review"] is None and "reviewed-before-commit" not in held(L, s) and not [c for _, c in broken(L, s) if c.startswith("next")],
       ("no compaction before the question", "the rules weren't read for the first issue", "the skill wasn't put back", "the summary repeats the first issue's question", "that question was kept word for word", "it was replayed beside the summary",
        "the text of the rules is still there")[i], (n, broken(L, s), held(L, s)))
stage.close(); finish()

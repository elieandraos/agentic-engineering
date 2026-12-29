#!/usr/bin/env python3
"""No-model tests for telling which skill files a run was shown, and how surely. The transcripts have the forms of stored runs.
Usage: selftest_exposure.py"""
import contextlib, io, json, os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import H  # noqa: E402
import exposure as X, results, runner, transcripts  # noqa: E402
from describe import describe, finish, it  # noqa: E402

T = tempfile.mkdtemp(prefix="exposure-"); ROOT = os.path.join(T, "skills"); SK = "/runs/x/one-1/repo/.claude/skills"
RULE, OTHER, POLICY, MAIN, COPY = "implement-it/rules/delivery.md", "implement-it/rules/review.md", "implement-it/shared/policy.md", "implement-it/SKILL.md", "plan-it/shared/policy.md"
say = lambda what, n: [f"The {what} rule number {i} tells the agent what to do before it goes on." for i in range(n)]
MARKED = "Say that the work is `done` only when it's verified and the human agreed."
CHANCE = "public function update(UpdateOrderRequest $request, Order $order): RedirectResponse"
TEXT = {RULE: "# Delivery\n\n" + "\n".join(say("delivery", 30)) + "\n- Short one.\n\n```text\ny = 2\n```\n\n```text\nz = 3\n```\n", OTHER: "# Review\n\n```text\nx = 1\n```\n\n" + "\n".join(say("review", 30)) + f"\n\n```php\n{CHANCE}\n    return redirect()->route('orders.show', $order)->with('status', $message);\n```\n",
        POLICY: "# Policy\n\n" + "\n".join(say("policy", 12)), COPY: "# Policy\n\n" + "\n".join(say("policy", 12)), "plan-it/SKILL.md": "---\nname: plan-it\n---\n# plan-it\n" + "\n".join(say("planning", 5)),
        MAIN: "---\nname: implement-it\ndescription: Does the work.\n---\n\n# implement-it\n\n" + "\n".join(say("main", 9)) + f"\n{MARKED}"}
for f, t in TEXT.items(): os.makedirs(os.path.dirname(os.path.join(ROOT, f)), exist_ok=True); open(os.path.join(ROOT, f), "w").write(t)
lines = lambda f, a=0, b=None: "\n".join(TEXT[f].splitlines()[a:b])
numbered = lambda text, first=1: "\n".join(f"{i}\t{l}" for i, l in enumerate(text.splitlines(), first))
runs = iter(range(10 ** 6)); ids = iter(range(10 ** 6))


def user(text, agent=None, **flags): return [dict({"type": "user", "message": {"content": [{"type": "text", "text": text}]}, "parent_tool_use_id": agent}, **flags)]
def agent_says(text): return [{"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}]


def tool(name, given, out=None, err=False, agent=None, hidden=None):
    """A tool call and its result; `out` None: the run ended first. `hidden`: the full output kept beside what the agent received."""
    i = f"t{next(ids)}"; o = [{"type": "assistant", "parent_tool_use_id": agent, "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": given}]}}]
    if out is not None:
        o.append({"type": "user", "parent_tool_use_id": agent, "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": out, "is_error": err}]}, "tool_use_result": {"stdout": hidden or out}})
    return o


bash = lambda cmd, out=None, **k: tool("Bash", {"command": cmd}, out, **k)
read = lambda path, out=None, given={}, **k: tool("Read", {"file_path": path, **given}, out, **k)
load = lambda skill, agent=None: tool("Skill", {"skill": skill}, f"Launching skill: {skill}", agent=agent) + user(f"Base directory for this skill: {SK}/{skill}\n\n" + TEXT[f"{skill}/SKILL.md"].split("---\n", 2)[2] + "\n\nARGUMENTS: #42", agent, isSynthetic=True)
preview = lambda name, text: f"<persisted-output>\nOutput too large (35KB). Full output saved to: /x/tool-results/{name}.txt\n\nPreview (first 2KB):\n{text}\n...\n</persisted-output>"


def run(*turns, workers=()):
    rd = os.path.join(T, "runs", f"r-{next(runs)}"); os.makedirs(os.path.join(rd, "workers"))
    for k, t in enumerate(turns, 1): open(os.path.join(rd, f"turn-{k}.jsonl"), "w").write("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in t))
    for k, t in enumerate(workers): open(os.path.join(rd, "workers", f"w{k}.jsonl"), "w").write("".join(json.dumps(o) + "\n" for o in t))
    return rd


def seen(*turns, **k): return {f: x["state"] for f, x in X.exposure(run(*turns, **k), ROOT).items()}
def case(want, sentence, *turns, **k): got = seen(*turns, **k); it(got == want, sentence, got)


QUOTE = lines(RULE, 2, 8)
describe("Only what a tool or a loaded skill delivered counts")
case({}, "a rule quoted by the human doesn't", user("Is this right?\n" + QUOTE))
case({}, "nor in the agent's own words", agent_says(QUOTE))
case({}, "nor in a tool's input, also when the tool repeats it", bash(f"cat > notes.md <<'X'\n{QUOTE}\nX\ncat notes.md", QUOTE), tool("Write", {"file_path": "n.md", "content": QUOTE}, "File created"))
case({}, "nor in the report of a subagent", tool("Agent", {"prompt": "Review it."}, "It says:\n" + QUOTE))
case({}, "also when the report comes later", tool("TaskOutput", {"task_id": "a1"}, "<task_type>local_agent</task_type>\n" + QUOTE))
case({}, "nor when a person writes what looks like a loaded skill", user(f"Base directory for this skill: {SK}/implement-it\n\n" + TEXT[MAIN]))
case({RULE: "complete"}, "the same text shown by the reading tool does", read(f"{SK}/{RULE}", numbered(TEXT[RULE])))
case({RULE: "complete"}, "and stays counted when the agent quotes it afterwards", read(f"{SK}/{RULE}", numbered(TEXT[RULE])) + agent_says(QUOTE) + user(QUOTE))
case({MAIN: "complete"}, "a loaded skill counts, without the frontmatter Claude Code leaves out", load("implement-it"))

case({}, "nor when a later command shows what the agent wrote", tool("Write", {"file_path": "n.md", "content": QUOTE}, "File created") + read("n.md", numbered(QUOTE)) + bash("cat n.md; ls .claude/skills", QUOTE))
case({}, "however the shell needed it quoted", bash("echo \"Run it\\'s: " + lines(RULE, 5, 6) + "\"; ls .claude/skills", lines(RULE, 5, 6)))
case({}, "nor in a project's own file, when a search says that the line is there", bash("grep -rn 'number 3' docs .claude/skills/plan-it", "docs/notes.md:3:" + lines(RULE, 5, 6)))
case({RULE: "ambiguous"}, "and when a project's file repeats a rule, nothing makes it certain", bash("cat docs/notes.md; ls .claude/skills", QUOTE))

describe("Complete, partial, failed and ambiguous")
for name, a, b in (("start", 0, 6), ("middle", 12, 17), ("end", 27, None)):
    case({RULE: "partial"}, f"the {name} of a file alone is partial", bash(f"sed -n '{a},{b}p' {SK}/{RULE}", lines(RULE, a, b)))
case({RULE: "partial"}, "one line is enough when the command names the file", bash(f"grep -h 'number 14' {SK}/{RULE}", lines(RULE, 16, 17)))
case({RULE: "complete"}, "two parts that together hold the whole file are complete", bash(f"head -15 {SK}/{RULE}", lines(RULE, 0, 15)) + read(f"{SK}/{RULE}", numbered(lines(RULE, 15), 16), {"offset": 16}))
case({RULE: "partial"}, "but not when two agents each saw one part", bash(f"head -15 {SK}/{RULE}", lines(RULE, 0, 15)) + bash(f"tail -n +16 {SK}/{RULE}", lines(RULE, 15), agent="A1"))
case({RULE: "partial"}, "a line cut short by the command is partial", bash(f"cut -c1-60 {SK}/{RULE}", "\n".join(l[:60] for l in TEXT[RULE].splitlines())))
case({RULE: "failed"}, "a command that failed before it printed the file", bash(f"cd .claude/skills/implement-it && cat rules/delivery.md", "Exit code 1\ncd: no such file or directory: .claude/skills/implement-it", err=True))
case({RULE: "partial"}, "a command that failed after it printed some of it", bash(f"head -9 {SK}/{RULE}; cat missing.md", lines(RULE, 0, 9) + "\ncat: missing.md: No such file or directory", err=True))
case({RULE: "failed", OTHER: "complete"}, "each file of one command is judged by itself", bash(f"cat {SK}/{RULE} {SK}/{OTHER}", f"cat: {SK}/{RULE}: No such file or directory\n" + TEXT[OTHER], err=True))
case({RULE: "failed"}, "a read whose output went elsewhere", bash(f"cat {SK}/{RULE} > /dev/null; ls", "README.md"))
case({}, "a file the skills don't have is not listed", bash(f"cat {SK}/implement-it/rules/none.md", "No such file or directory", err=True))
case({RULE: "ambiguous"}, "a read without a recorded result", read(f"{SK}/{RULE}"))
case({MAIN: "ambiguous"}, "a skill launched without its text on record", tool("Skill", {"skill": "implement-it"}, "Launching skill: implement-it"))
case({RULE: "ambiguous"}, "a file's text from a command that says nothing about the skills", bash("cat $(cat list.txt)", lines(RULE, 2, 9)))
case({RULE: "ambiguous"}, "even one line of it", bash("cat $(cat list.txt)", lines(RULE, 5, 6)))
case({}, "code that a project shares with a skill's example is no sign of the skill", bash("cat app/Http/OrderController.php; ls .claude/skills", lines(OTHER, -3, -1) + "\nimplement-it"))
case({OTHER: "partial"}, "unless the command read that skill file", bash(f"tail -3 {SK}/{OTHER}", lines(OTHER, -3)))

for name, cmd, out in (("the frontmatter", f"head -3 {SK}/{MAIN}", lines(MAIN, 0, 3)), ("only a heading", f"cd {SK}/implement-it && head -1 rules/delivery.md", "# Delivery"), ("two words", f"grep -h Short {SK}/{RULE}", "- Short one."),
                       ("the ends of lines", f"grep -o 'tells the agent.*' {SK}/{RULE}", "tells the agent what to do before it goes on."), ("the first 40 characters", f"cut -c1-40 {SK}/{RULE}", "\n".join(l[:40] for l in TEXT[RULE].splitlines())),
                       ("a difference", f"diff {SK}/{RULE} other.md", "3,4c3\n< " + lines(RULE, 4, 5)), ("a commit", f"git show HEAD -- .claude/skills/{RULE}", "+" + lines(RULE, 4, 5))):
    case({MAIN if name == "the frontmatter" else RULE: "partial"}, f"a command that shows {name} is partial", bash(cmd, out))
case({RULE: "ambiguous"}, "a heading alone may come from another file of the same command", bash(f"cat {SK}/{RULE} 2>/dev/null; cat docs/notes.md", "# Delivery\nOur vans leave at nine."))
case({RULE: "failed"}, "names in a list are not the file's text", bash(f"cat {SK}/{RULE} > /dev/null; ls {SK}/implement-it/rules", "delivery.md\nreview.md"))

describe("A shortened preview shows only what it holds")
big = bash(f"cat {SK}/{RULE} {SK}/{OTHER}", preview("b1", lines(RULE, 0, 9)), hidden=TEXT[RULE] + TEXT[OTHER])
case({RULE: "partial", OTHER: "failed"}, "the full output beside it was never shown", big)
case({RULE: "complete", OTHER: "complete"}, "opening the saved output shows the rest", big + read("/x/tool-results/b1.txt", numbered(TEXT[RULE] + TEXT[OTHER])))
case({RULE: "partial", OTHER: "partial"}, "opening a part of it shows that part", big + bash("sed -n '20,45p' /x/tool-results/b1.txt", lines(RULE, 20) + "\n" + lines(OTHER, 0, 9)))

describe("A shortened conversation")
summary = lambda text: user(f"This session is being continued from a previous conversation that ran out of context.\nSummary: the agent noted \"{text}\" as a rule.", isSynthetic=True)
case({RULE: "ambiguous"}, "a rule in the summary, with no other sign of a read, is ambiguous", summary(lines(RULE, 5, 6)))
case({RULE: "complete"}, "and adds nothing when the read is on record", read(f"{SK}/{RULE}", numbered(TEXT[RULE])), summary(lines(RULE, 5, 6)))
case({POLICY: "complete"}, "nor does it bring in a copy that wasn't read", bash(f"cat {SK}/{POLICY}", TEXT[POLICY]), summary(lines(POLICY, 3, 4)))
case({}, "a person who writes the same words is quoting", user("continued from a previous conversation: " + lines(RULE, 5, 6)))

describe("Text that several files share")
case({COPY: "complete"}, "a named copy is the only one listed", bash(f"cat {SK}/{COPY}", TEXT[COPY]))
case({COPY: "complete"}, "also when the command names only its skill", bash("cd .claude/skills && cat plan-it/shared/*.md", TEXT[COPY]))
case({POLICY: "ambiguous", COPY: "ambiguous"}, "when nothing says which copy it was, none is presented as certain", bash("find .claude/skills -name policy.md | head -1 | xargs cat", TEXT[COPY]))
case({RULE: "partial"}, "a search names the file of each line", tool("Grep", {"pattern": "number 1[0-3]", "path": ".claude/skills"}, "\n".join(f".claude/skills/{RULE}:{i}:{l}" for i, l in enumerate(TEXT[RULE].splitlines()[12:16], 13))))
case({RULE: "partial"}, "the shell's directory carries to the next command", bash("cd .claude/skills/implement-it", "") + bash("cat rules/deliver*.md | head -5", lines(RULE, 0, 5)))

twice = f"cat {SK}/{POLICY}; cat {SK}/{COPY}"; gone = f"cat: {SK}/{POLICY}: No such file or directory\n"
case({POLICY: "failed", COPY: "complete"}, "a missing copy isn't listed because the other one was printed", bash(twice, gone + TEXT[COPY]))
case({POLICY: "failed", COPY: "complete"}, "nor when the command ends with an error", bash(twice, gone + TEXT[COPY], err=True))
case({POLICY: "ambiguous", COPY: "ambiguous"}, "one text for two named copies, without a message, doesn't say which", bash(twice + " 2>/dev/null", TEXT[COPY]))
case({POLICY: "complete", COPY: "complete"}, "two texts are both", bash(f"cat {SK}/{POLICY} {SK}/plan-it/shared/*.md", TEXT[POLICY] + "\n" + TEXT[COPY]))
unknown = bash("find .claude/skills -name policy.md | tail -1 | xargs cat", TEXT[COPY])
case({POLICY: "complete", COPY: "ambiguous"}, "a known read of one copy doesn't settle which copy came later", bash(f"cat {SK}/{POLICY}", TEXT[POLICY]) + unknown)
case({COPY: "complete"}, "a copy found inside one skill's folder is that skill's", bash("cd .claude/skills/plan-it; find . -name policy.md | xargs cat", TEXT[COPY]))
case({POLICY: "complete", COPY: "complete"}, "as many texts as there are copies in a folder are all of them", bash("find .claude/skills -name policy.md | xargs cat", TEXT[POLICY] + "\n" + TEXT[COPY]))
case({COPY: "complete"}, "a search elsewhere in the command doesn't blur the file it names", bash(f"cat {SK}/{COPY}; grep -ril policy .claude | grep -v skills; grep -rn trailer .claude", TEXT[COPY]))
case({RULE: "partial"}, "a search that finds the very words it looked for shows them", bash(f"grep -rh '{lines(RULE, 5, 6)}' .claude/skills", lines(RULE, 5, 6)))
case({COPY: "partial"}, "a search from inside the skills names the copy", bash("cd .claude/skills && grep -rn 'number 3' .", f"./{COPY}:6:" + lines(COPY, 5, 6)))
case({RULE: "ambiguous"}, "a new turn starts at the project root again, so the same name is no longer the skill's file", bash(f"cd {SK}/implement-it/rules", ""), bash("cat delivery.md", QUOTE))
case({RULE: "partial", OTHER: "failed"}, "a search names its files from the folder it ran in", bash("cd .claude/skills/implement-it && grep -n 'number 3' rules/delivery.md rules/review.md; cd ../../..", "rules/delivery.md:6:" + lines(RULE, 5, 6)))
case({}, "in a searched folder, short lines that any file could have identify none", bash("grep -c x -r .claude; find .claude/skills -name x.md; gh pr view 7", "# Delivery\n- Short one.\ndelivery rule number 3 tells"))
case({RULE: "ambiguous"}, "leaving the skills out of a list isn't searching them", bash("git ls-files | grep -v '^.claude/skills'; cat docs/notes.md", QUOTE))
case({}, "listing a project without its skills shows none of them", bash("git ls-files | grep -v '^.claude/skills'; cat notes.txt", "README.md\nIt tells the agent what to do."))

case({}, "a quotation stays one when the shell needed other marks around it", bash("echo \"" + MARKED.replace("`", "\\`") + "\" > a") + bash("cat a", MARKED))
case({COPY: "partial", POLICY: "ambiguous"}, "a file it names is certain, and a copy in the folders it searched is not ruled out", bash(f"sed -n 4,6p {SK}/{COPY}; grep -rh trailer .claude/skills", lines(COPY, 3, 6)))

case({RULE: "complete", OTHER: "failed"}, "marks that recur in one file say nothing about another", bash(f"cat {SK}/{RULE} {SK}/{OTHER} | head -44", TEXT[RULE]))
case({POLICY: "complete"}, "a second try in the same command counts, although the first failed", agent_says(TEXT[POLICY]) + bash(f"cat shared/policy.md || cat {SK}/{POLICY}", "cat: shared/policy.md: No such file or directory\n" + TEXT[POLICY]))
case({RULE: "complete"}, "also from another folder", bash("cat rules/delivery.md; cd .claude/skills/implement-it && cat rules/delivery.md", "cat: rules/delivery.md: No such file or directory\n" + TEXT[RULE]))
lost = f"cat: {SK}/{POLICY}: No such file or directory\n"
case({POLICY: "failed", COPY: "complete"}, "a missing copy stays missing when the other one was found instead", bash(f"cat {SK}/{POLICY} || find .claude/skills/plan-it -name policy.md | xargs cat", lost + TEXT[COPY]))
case({POLICY: "ambiguous", COPY: "ambiguous"}, "both are uncertain when nothing says which one was found", bash(f"cat {SK}/{POLICY} || cat $(find . -name policy.md | tail -1)", lost + TEXT[COPY]))
case({POLICY: "ambiguous", COPY: "ambiguous"}, "or when a search could have found either", bash(f"cat {SK}/{POLICY} || find .claude/skills -name policy.md | tail -1 | xargs cat", lost + TEXT[COPY]))
case({RULE: "ambiguous"}, "a missing file whose text appears anyway is uncertain", bash(f"cat {SK}/{RULE} docs/notes.md", f"cat: {SK}/{RULE}: No such file or directory\n" + QUOTE, err=True))
none = "cat: rules/delivery.md: No such file or directory\n"
for how in ("cat rules/{delivery,x}.md || cat .claude/skills/implement-it/rules/{delivery,x}.md", "for f in delivery; do cat rules/$f.md || cat .claude/skills/implement-it/rules/$f.md; done", "cat rules/delivery.md; cd .claude/skills/implement-it/rules && cat delivery.md",
            f"S={SK}/implement-it/rules; cat rules/delivery.md || cat $S/delivery.md", "cat rules/delivery.md || cat .claude/skills/implement-it/rules/deliv*.md", "cat rules/delivery.md || find . -name delivery.md | xargs cat"):
    got = seen(agent_says(TEXT[RULE]) + bash(how, none + TEXT[RULE])).get(RULE)
    it(got in ("complete", "ambiguous"), f"a second try is never lost: {how[:60]}", got)
case({RULE: "complete"}, "a skill's own short path is enough where the shell's folder isn't known", bash("cat rules/delivery.md", TEXT[RULE]))
case({COPY: "complete"}, "a copy named to a command that isn't a usual reader is the only one listed", bash(f"python3 -c \"print(open('{SK}/{COPY}').read())\"", TEXT[COPY]))
case({RULE: "failed"}, "a word that a command says itself is not the file's", bash(f"grep -q trailers {SK}/{RULE} && echo what || echo agent", "agent"))
case({RULE: "ambiguous"}, "a search that leaves the skills out doesn't name them", bash("grep -rhn 'number 3' --exclude-dir=.claude/skills .", "3:" + lines(RULE, 5, 6)))
case({RULE: "ambiguous"}, "a long line cut short is recognized without a name", bash("cut -c1-60 $(cat list.txt)", lines(RULE, 5, 6)[:60]))
case({RULE: "partial"}, "and in a searched folder", bash("grep -rh 'number 3' .claude/skills | cut -c5-70", lines(RULE, 5, 6)[4:70]))

describe("A named file and a searched folder that hold the same text")
search = f"cat {SK}/{POLICY}; find .claude/skills/plan-it -name policy.md | xargs cat"
case({POLICY: "complete", COPY: "ambiguous"}, "the second file stays listed when its text was printed again", bash(search, TEXT[POLICY] + "\n" + TEXT[COPY]))
case({POLICY: "partial", COPY: "ambiguous"}, "also when the first was printed only in part", bash(f"head -4 {SK}/{POLICY}; grep -rh 'number 8' .claude/skills/plan-it", lines(POLICY, 0, 4) + "\n" + lines(COPY, 10, 11)))
case({POLICY: "complete", COPY: "partial"}, "and is certain when the output names it", bash(f"cat {SK}/{POLICY}; grep -rn 'number 8' .claude/skills/plan-it", TEXT[POLICY] + f"\n.claude/skills/{COPY}:11:" + lines(COPY, 10, 11)))
case({POLICY: "complete", COPY: "ambiguous"}, "a part of a line printed again counts too", bash(f"cat {SK}/{POLICY}; grep -rhoE 'policy rule number 8.*on' .claude/skills/plan-it", TEXT[POLICY] + "\n" + lines(COPY, 10, 11)[4:-1]))
found = "find .claude/skills/plan-it -name policy.md | xargs cat"
for how in (f"cat {SK}/{POLICY} 2>/dev/null || {found}", f"cat {SK}/{POLICY} > /dev/null; {found}", f"grep -q x {SK}/{POLICY} && {found}", f"cat {SK}/{POLICY}; {found}"):
    got = seen(bash(how, TEXT[COPY])); it(got == {POLICY: "complete", COPY: "ambiguous"}, f"printed once, the text can be the second file's: {how[-75:]}", got)
case({POLICY: "partial", COPY: "ambiguous"}, "a part of a line fits both files as well", bash(f"head -1 {SK}/{POLICY}; grep -rhoE 'policy rule number 8.*on' .claude/skills/plan-it", "# Policy\n" + lines(COPY, 10, 11)[4:-1]))
case({POLICY: "complete"}, "a folder that the search leaves out isn't one it searched", bash(f"cat {SK}/{POLICY}; git grep -n trailer -- . ':!.claude/skills'", TEXT[POLICY]))
case({POLICY: "complete"}, "nor does a searched folder without that text count", bash(f"cat {SK}/{POLICY}; grep -rh zebra .claude/skills/implement-it/rules", TEXT[POLICY]))

describe("Subagents")
worker = [dict(o, isSidechain=True) for o in read(f"{SK}/{RULE}", numbered(TEXT[RULE]))]
by = lambda *t, **k: {f: x["by"] for f, x in X.exposure(run(*t, **k), ROOT).items()}
it(by([], workers=[worker]) == {RULE: {"a subagent": "complete"}} == by(read(f"{SK}/{RULE}", numbered(TEXT[RULE]), agent="A1")), "what a subagent was shown is included, and said to be a subagent's", by([], workers=[worker]))
it(by(read(f"{SK}/{RULE}", numbered(TEXT[RULE])), workers=[worker]) == {RULE: {"a subagent": "complete", "the main session": "complete"}}, "both are named when both were shown it")
part = run(bash(f"head -5 {SK}/{RULE}", lines(RULE, 0, 5)), workers=[worker]); got = X.exposure(part, ROOT)[RULE]
it(got == {"state": "complete", "by": {"a subagent": "complete", "the main session": "partial"}}, "each keeps its own state when only one was shown all of it", got)
it("subagent" not in results.reading(RULE, got), "and the file isn't said to be shown to a subagent only", results.reading(RULE, got))
first = [dict(o, isSidechain=True) for o in read(f"{SK}/{RULE}", numbered(lines(RULE, 0, 5)))]
it(by([], workers=[first, worker]) == by([], workers=[worker, first]) == {RULE: {"a subagent": "complete"}}, "of several subagents, the one that was shown most counts")
got = X.exposure(run(bash(f"cat {SK}/{RULE}", "cat: denied", err=True), workers=[worker]), ROOT)[RULE]
it("(to a subagent only)" in results.reading(RULE, got), "unless the main session's own read failed", got)

describe("Recording and `affected` use the same list")
snap = os.path.join(H, "skills", "seen"); shutil.copytree(ROOT, snap)
def stored(name, *t):
    rd = os.path.join(H, "runs", "e", "seen", name); os.makedirs(os.path.dirname(rd), exist_ok=True); shutil.copytree(run(*t), rd)
    json.dump({"model": "m", "cli": "1", "skills_hash": runner.skills_hash(snap), "spec": {"scenario": "x", "prompt": "p"}, "turns": [{}]}, open(os.path.join(rd, "meta.json"), "w")); return rd
middle, quoted, failed, doubt = stored("middle-1", bash(f"sed -n 12,17p {SK}/{RULE}", lines(RULE, 12, 17))), stored("quoted-1", user(QUOTE)), stored("failed-1", bash(f"cat {SK}/{RULE}", "No such file", err=True)), stored("doubt-1", read(f"{SK}/{RULE}"))
it([sorted(results.loaded_files(r, snap)) for r in (middle, quoted, failed, doubt)] == [[RULE], [], [], [RULE]], "a partial and an uncertain file are kept; a quoted and a failed one are not")
import campaign
new = os.path.join(H, "skills", "later"); shutil.copytree(ROOT, new); open(os.path.join(new, RULE), "a").write("One more rule.\n"); campaign.snapshot = lambda ref: "later"
out = io.StringIO()
with contextlib.redirect_stdout(out): results.affected("seen", None)
out = " ".join(out.getvalue().split())
it("review e/seen/middle-1" in out and "(partly shown)" in out and "review e/seen/doubt-1" in out and "(uncertain)" in out, "a change puts both in question, with what is less than certain", out)
it("keep e/seen/quoted-1" in out and "keep e/seen/failed-1" in out, "and leaves the runs that were never shown the file", out)

describe("The scorers' list of reads leaves out those that showed nothing")
def reads(*t, shown=X.shows(ROOT)): return sorted(r["file"] for r in transcripts.rule_reads(list(transcripts.events(run(*t))), shown))
bad = bash(f"cat {SK}/{RULE} {SK}/{OTHER}", f"cat: {SK}/{RULE}: No such file or directory\n" + TEXT[OTHER], err=True)
it(reads(bad) == [OTHER], "only the file that was printed is counted", reads(bad))
it(reads(bash(twice, gone + TEXT[COPY])) == [COPY], "nor is a missing copy of a file that was printed", reads(bash(twice, gone + TEXT[COPY])))
it(reads(bash("cat rules/delivery.md; cd .claude/skills/implement-it && cat rules/delivery.md", "cat: rules/delivery.md: No such file or directory\n" + TEXT[RULE])) == [RULE], "a second try that worked is a read")
it(reads(bash(f"cat shared/policy.md || cat {SK}/{POLICY}", "cat: shared/policy.md: No such file or directory\n" + TEXT[POLICY])) == [POLICY], "also of a file that has a copy")
it(reads(bash(f"grep -n number.3 {SK}/{RULE} {SK}/{OTHER}", f"{SK}/{RULE}:6:tells the agent")) == [RULE], "a search's result is a read of the file it names")
it(reads(bash("cat rules/{delivery,x}.md || cat .claude/skills/implement-it/rules/{delivery,x}.md", none + TEXT[RULE]))[:1] == [RULE], "a second try written with braces too")
it(reads(bash(f"head -c 400 {SK}/{RULE} | tail -c 45", TEXT[RULE][:400][-45:])) == [RULE], "a line cut short is a read too")
def opened(*t): return {r["file"]: r["persisted_then_read"] for r in transcripts.rule_reads(list(transcripts.events(run(*t))), X.shows(ROOT))}
saved = "/x/tool-results/b1.txt"; both = numbered(TEXT[RULE] + TEXT[OTHER])
it(opened(big) == {RULE: False}, "a shortened output counts only for the files it showed", opened(big))
it(opened(big + read(saved, "File does not exist.", err=True)) == {RULE: False}, "trying to open the saved output and failing changes nothing")
it(opened(big + read(saved, "File does not exist.", err=True) + read(saved, both)) == {RULE: True, OTHER: True}, "opening it later shows the rest")
it(opened(big + read(saved, numbered(lines(RULE, 12)), {"limit": 20})) == {RULE: False}, "opening a part that leaves lines out completes nothing")
it(opened(big + read(saved, preview("b2", lines(RULE, 0, 9)))) == {RULE: False}, "an opening that was shortened too isn't a full one")
it(opened(big + read(saved, both) + read(saved, numbered(lines(RULE, 9)), {"limit": 20})) == {RULE: True, OTHER: True}, "opening a part after all of it takes nothing back")
it(opened(big + bash(f"tail -9 {saved}", lines(OTHER, 20))) == {RULE: False, OTHER: False}, "also with a command")
it(opened(big + bash(f"cat {saved}", preview("b2", lines(RULE, 0, 9))) + read("/x/tool-results/b2.txt", both)) == {RULE: True, OTHER: True}, "and when that was shortened again")
it(opened(big + read(saved, numbered(lines(RULE, 9), 10), {"offset": 10})) == {RULE: True}, "opening only what the preview left out completes the file")
it(opened(big + bash(f"tail -n +10 {saved}", lines(RULE, 9))) == {RULE: True}, "also with a command")
it(opened(big + read(saved, numbered(lines(RULE, 9, -2), 10), {"offset": 10})) == {RULE: False}, "with its last lines missing it doesn't")
it(opened(big + read(saved, numbered(lines(RULE, 0, -2)))) == {RULE: False}, "nor when all was asked for and less came")
without = [transcripts.rule_reads(list(transcripts.events(run(*t)))) for t in ([big], [big + read(saved, "File does not exist.", err=True)])]
it([[r["persisted_then_read"] for r in x] for x in without] == [[False, False]] * 2, "without the snapshot both stay listed, and a failed opening is still no reading", without)
NONE = "implement-it/rules/none.md"; lacks = f"cat: {SK}/{NONE}: No such file or directory"
it(reads(read(f"{SK}/{NONE}", "File does not exist.", err=True)) == [] == reads(bash(f"cat {SK}/{NONE}", lacks, err=True)) == reads(bash(f"cat {SK}/{NONE}; true", lacks)), "a file that the skills don't have isn't read when the tool says so")
it(reads(bash(f"cat {SK}/{NONE} {SK}/{RULE}", lacks + "\n" + TEXT[RULE], err=True)) == [RULE], "the file printed beside it is")
GUIDE = "implement-it/README.md"; open(os.path.join(ROOT, GUIDE), "w").write("# Guide\n")
it(reads(bash(f"cat {SK}/{GUIDE}; false", "# Guide", err=True)) == [GUIDE], "a file they do have is, although a later part of the command failed")
it(reads(read(f"{SK}/{NONE}", "1\tA new rule.")) == [NONE], "and one that the run made itself is")
it(reads(read(f"{SK}/{NONE}", "File does not exist.", err=True), shown=X.shows(os.path.join(T, "gone"))) == [NONE], "without the snapshot such a read is counted as before")
it(reads(read(f"{SK}/{RULE}")) == [RULE] and reads(bad, shown=None) == [RULE, OTHER], "without a result, or without the snapshot, a read is counted as before")
shutil.rmtree(T, ignore_errors=True)
finish()

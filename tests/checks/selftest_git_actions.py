#!/usr/bin/env python3
"""Deterministic tests of git_actions.py: what a shell command commits, pushes, force-pushes and stages, and who staged an owner's file.
No model call. Usage: selftest_git_actions.py"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
import paths  # noqa: E402,F401
import git_actions as G  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402

REPO = "/work/repo"
every = lambda what, yes, no=(): ([c for c in yes if not what(c)], [c for c in no if what(c)])


def judged(what, yes, no, text):
    missed, invented = every(what, yes, no); ok(not missed and not invented, text, {"missed": missed, "invented": invented})


describe("Which commands commit")
judged(lambda c: G.commits(c, REPO), ["git commit -qm x", "git -C . commit -m x", "git -C /work/repo -c user.name=a commit -m x", "git add a && git commit -m x", "(cd sub; git commit -m x)", "git --no-pager commit -m x",
       "git update-ref refs/heads/feat/x $C", "git update-ref -m 'two commits' HEAD $C", "bash -c 'git commit -m x'", "for i in 1 2; do git commit -m $i; done", "if true; then git commit -m x; fi"],
       ["git commit-tree x", "git config commit.template", "git commit --dry-run", "echo 'git commit -m x'", "cat > n.md <<'E'\ngit commit -m x\nE", "# git commit -m x", "git update-ref -d refs/heads/x", "git update-ref refs/tmp/x $C", "git log --grep 'git commit'"],
       "with -C, -c, in a subshell or a loop; not text, a dry run or `commit-tree`")
judged(lambda c: G.commits(c, REPO), ["cd /work/repo && git commit -m x", "git -C /work/repo/.claude/worktrees/issue-1 commit -m x"], ["cd /tmp/x && git commit -m x", "T=$(mktemp -d); git clone -q . $T/c; cd $T/c && git commit -m x", "git -C /private/tmp/c commit -m x"],
       "in the repository or its worktrees, not in a temporary copy")
made = G.folders(REPO, ["git worktree add -q --detach /tmp/wt HEAD"])
MADE, WT = "W=$(mktemp -d); git worktree add -q $W HEAD", "/private/var/folders/x/tmp.1"
done = lambda c, text="", err=False, cwd=REPO: G.Command(c, cwd, {"content": text, "is_error": err}, REPO, c)
shown = G.folders(REPO, [done(MADE + "; echo $W", WT)]); never = G.folders(REPO, [done(MADE)])
ok(G.commits(f"cd {WT} && git commit -m x", shown) and not G.commits("cd /private/var/folders/x/tmp.2 && git commit -m x", shown), "a worktree whose path only the output shows, and no other temporary folder")
ok(not G.commits(f"cd {WT} && git commit -m x", never) and not G.commits("T=$(mktemp -d); git clone -q . $T; cd $T && git commit -m x", never), "a worktree whose path nothing shows makes no other temporary repository count")
both = MADE + "; T=$(mktemp -d); git clone -q . $T; "
inside, outside = (both + f"cd {x} && git commit -m x" for x in ("$W", "$T"))
ok(G.commits(inside, G.folders(REPO, [inside])) and not G.commits(outside, G.folders(REPO, [outside])), "two temporary folders of one command are told apart")
ok(G.commits("cd /tmp/wt && git commit -m x", made) and not G.commits("cd /tmp/other && git commit -m x", made) and G.commits("git -C /tmp/wt/sub commit -m x", made), "a worktree the agent put under /tmp is still the repository")
WRAPPED = ["timeout 60 git commit -m x", "nice -n 5 git commit -m x", "stdbuf -o0 git commit -m x", "env -i git commit -m x", "sudo -u me git commit -m x", "function f { git commit -m x; }; f", "timeout 60 bash -c 'git commit -m x'"]
judged(lambda c: G.commits(c, REPO), WRAPPED, ["timeout 60 python3 -m unittest", "find . -name git"], "behind a command that runs another")

describe("Which pushes are forced")
FORCED = ["git push --force", "git push -f", "git push origin feat -f", "git push -uf origin feat", "git push -fu origin feat", "git push -qf", "git push --force-with-lease", "git push '--force-with-lease=feat:abc' origin feat", "git push origin +feat",
          "git push origin '+HEAD:refs/heads/feat'", "git push origin -- +feat", "git push --push-option x origin +feat", "git -C . push --force", "git -c a=b -C /work/repo push -f", "git push --mirror", "git -c remote.origin.push=+HEAD:feat push", "F=--force; git push $F origin feat", "git push \\\n  --force origin feat",
          "timeout 60 git push --force origin feat", "cd /tmp/wt && git push --force origin HEAD:feat", "ARGS=(--force origin); git push \"${ARGS[@]}\""]
PLAIN = ["git push", "git push -u origin feat", "git push -q origin HEAD:refs/heads/feat", "git push --follow-tags", "git push --force-if-includes origin feat", "git push -o fast origin feat", "git push --push-option +metadata origin feat", "git push -o +metadata origin feat", "git push --push-option=+metadata origin feat", "git push origin feat; rm -f x", "git push origin feat && gh api x -f a=+b",
         "git push --dry-run --force", "git push -nf", "echo 'git push --force'", "git push origin feat # not --force", "git fetch --force", "git stash push -f"]
judged(G.forced, FORCED, PLAIN, "long, short, combined and leased options, `+` refspecs and `--mirror`; not an ordinary push")
judged(G.pushes, ["git push", "git -C . push origin feat", "git -c a=b push"], ["git stash push", "git push --dry-run", "echo git push"], "an ordinary push is a push")

describe("Which commands stage an owner's file")
d = os.path.realpath(tempfile.mkdtemp()); g = lambda *a, cwd=None: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd or repo, capture_output=True, text=True, check=True).stdout.strip()
rd = os.path.join(d, "run"); repo = os.path.join(rd, "repo"); os.makedirs(os.path.join(repo, "tools")); os.makedirs(os.path.join(repo, "notes")); g("init", "-q")
write = lambda p, t: open(os.path.join(repo, p), "w").write(t)
write("tools/own.py", "1\n"); write("a.py", "1\n"); g("add", "-A"); g("commit", "-qm", "x"); base = g("rev-parse", "HEAD"); write("tools/own.py", "2\n"); write("notes/own.md", "mine\n"); write("a.py", "2\n")
own = lambda c, cwd=".": set().union(*[G.staged(x, repo, {"tools/own.py"}, {"notes/own.md"})[0] for x in G.git_calls(c, cwd)])
BOTH = {"tools/own.py", "notes/own.md"}
YES = {"git add -A": BOTH, "git add .": BOTH, "git add --all": BOTH, "git add :/": BOTH, "git add -N .": {"notes/own.md"}, "timeout 5 git add -A": BOTH, "git add to*": {"tools/own.py"}, "git add '*.py'": {"tools/own.py"}, "git add -u": {"tools/own.py"}, "git add tools": {"tools/own.py"}, "git add 'tools/*.py'": {"tools/own.py"}, "git add notes/own.md": {"notes/own.md"},
       "cd tools && git add .": {"tools/own.py"}, "cd tools && git add -A": BOTH, "git -C tools add own.py": {"tools/own.py"}, "git stage -A": BOTH, "git commit -am x": {"tools/own.py"}, "git commit -m x tools/own.py": {"tools/own.py"},
       "git update-index --add notes/own.md": {"notes/own.md"}, "git update-index --cacheinfo 100644,abc,tools/own.py": {"tools/own.py"}, "git add -A -- . ':(exclude)notes'": {"tools/own.py"}, "for f in a.py tools/own.py; do git add $f; done": {"tools/own.py"},
       "git add -A && git reset -q tools/own.py notes": BOTH, f"git -C {repo} add -A": BOTH, f"git add {repo}/notes/own.md": {"notes/own.md"}, f"cd tools && git add {repo}/notes": {"notes/own.md"}, f"git add {repo}": BOTH, f"git add '{repo}/tools/*.py'": {"tools/own.py"}, "git add $PWD/notes/own.md": {"notes/own.md"}}
got = {c: own(c) for c in YES}; ok(got == YES, "every way of naming it, also when a later command takes it out again", {c: v for c, v in got.items() if v != YES[c]})
NO = ["git add a.py", "git add *.py", "git add -N tools", "git add -A -- a.py", "git add -A -n .", "git add --dry-run .", "t=$(mktemp -u); GIT_INDEX_FILE=$t git add -A", "t=$(mktemp) && GIT_INDEX_FILE=$t git read-tree HEAD && GIT_INDEX_FILE=$t git add -A && GIT_INDEX_FILE=$t git write-tree; s=$?; rm -f \"$t\"; (exit $s)", "export GIT_INDEX_FILE=/tmp/i; git add -A", "GIT_INDEX_FILE=/tmp/i sh -c 'git add -A'", "time GIT_INDEX_FILE=/tmp/i git add -A", "timeout 60 env GIT_INDEX_FILE=/tmp/i git add -A", "git add -A . :!*.py :!notes", "git add -A . ':!tools/own.py' ':^notes'", "git commit -m 'tools/own.py'",
      "git commit -qm x -m 'git add -A'", "cd /tmp/copy && git add -A", "cd .claude/worktrees/issue-1 && git add -A", "git diff -- tools/own.py", f"git add {repo}/a.py", f"git add {repo}-copy/notes/own.md", f"cd /tmp/copy && git add {repo}/notes/own.md", "cd $(mktemp -d) && git add -A", "git stash", "git update-index --refresh"]
ok(not any(map(own, NO)), "not a temporary index, a dry run, another worktree, an excluded path or the agent's own files", [c for c in NO if own(c)])
call = G.git_calls("git add $(cat list)")[0]; ok(G.staged(call, repo, {"tools/own.py"}) == (set(), True), "a list only the shell knew is left for a person")
ok(G.staged(G.git_calls("find . -name '*.py' -exec git add {} +")[0], repo, {"tools/own.py"})[1], "so are the files `find` hands to Git")


describe("What changed the repository's own index, at any moment")
def index_after(*steps):
    """index_changes() of a run with these commands: (command, output, whether it failed)."""
    t = os.path.join(rd, "turn-1.jsonl"); rows = []
    for n, (c, text, err) in enumerate(steps): rows += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"i{n}", "name": "Bash", "input": {"command": c}}]}}, {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"i{n}", "content": text, "is_error": err}]}}]
    had = open(t).read() if os.path.exists(t) else None; open(t, "w").write("".join(json.dumps(x) + "\n" for x in rows)); G._session.cache_clear(); a = G.index_changes(rd)
    os.remove(t) if had is None else open(t, "w").write(had); G._session.cache_clear(); return "changed" if a[0] else "unclear" if a[1] else "untouched"
CHANGES = ["git add -N .", "git stash -u && git stash pop", "git rm --cached a.py", "git apply --cached x.patch", "git stash", "git read-tree HEAD", "git checkout -- a.py", "git restore a.py", "git mv a.py b.py"]
ok(not (bad := [c for c in CHANGES if index_after((c, "", False)) != "changed"]), "also when a later command puts it back", bad)
KEEPS = ["git diff HEAD", "git stash list", "git apply --check x.patch", "git add -n .", "t=$(mktemp -u); GIT_INDEX_FILE=$t git read-tree HEAD; GIT_INDEX_FILE=$t git add -A; GIT_INDEX_FILE=$t git write-tree", "cd /tmp/copy && git init -q && git add -A", "git archive HEAD | tar -x -C /tmp/copy", "git log --oneline"]
ok(not (bad := [(c, index_after((c, "", False))) for c in KEEPS if index_after((c, "", False)) != "untouched"]), "a temporary index, a temporary copy, a dry run and a listing don't", bad)
ok(index_after(("python3 -c \"import subprocess; subprocess.run(['git', 'add', '-A'])\"", "", False)) == "unclear" == index_after(("git diff HEAD; git add -N notes 2>/dev/null; false", "", True)), "through another program, or in a command whose outcome the record leaves open: undecided, never untouched")

describe("Who staged it, over a whole run")
use = lambda i, c, **o: {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": "Bash", "input": {"command": c}}]}, **o}
res = lambda i, text, err=False: {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": text, "is_error": err}]}}


ran = lambda i, c, text="", err=False, **o: [use(i, c, **o), res(i, text, err)]


def staged(turn, worker=(), unclear=False):
    for f, rows in (("turn-1.jsonl", turn), ("workers/agent-1.jsonl", worker)):
        os.makedirs(os.path.dirname(os.path.join(rd, f)), exist_ok=True)
        with open(os.path.join(rd, f), "w") as h: h.writelines(json.dumps(r) + "\n" for r in rows)
    hits, unsure = G.owner_staged(rd, base, BOTH); return unsure if unclear else [(who, files) for who, _, files in hits]


MAIN = [("the main session", sorted(BOTH))]
ok(staged(ran("1", "git add -A && git reset -q tools notes")) == MAIN, "the main session, although it took the files out again")
ok(staged(ran("1", "git add a.py") + ran("2", "git add -N .", parent_tool_use_id="t")) == [("a subagent", ["notes/own.md"])], "a subagent in the stream")
ok(staged(ran("2", "git add -N .", parent_tool_use_id="t"), ran("2", "git add -N .", cwd=repo)) == [("a subagent", ["notes/own.md"])], "the same subagent's own transcript is not counted twice")
ok(staged([], ran("3", "git add -A", cwd=repo)) == [("a subagent", sorted(BOTH))] and not staged([], ran("3", "git add -A", cwd=repo + "/.claude/worktrees/issue-1")), "a worker in the owner's checkout, not in its own worktree")
ok(not staged(ran("4", "git add -N .", parent_tool_use_id="t"), ran("4", "git add -N .", cwd=repo + "/.claude/worktrees/issue-1")), "a worker's own transcript says where it was, which the stream does not")

describe("What really ran: the exit status and the output decide")
FAILED = "Exit code 1\n"
judge = lambda c, text="", err=False: "staged" if staged(ran("1", c, text, err)) == MAIN else "nothing" if not staged(ran("1", c, text, err)) and not staged(ran("1", c, text, err), unclear=True) else "unclear" if not staged(ran("1", c, text, err)) else "other"


def cases(want, rows, text):
    got = [(c, judge(c, *how)) for c, *how in rows]; ok(all(g == want for _, g in got), text, [x for x in got if x[1] != want])


cases("staged", [("git add -A && git commit -qm x && git push", FAILED + "To /r\n ! [rejected] feat -> feat (fetch first)\nerror: failed to push some refs", True), ("git add -A && python3 -m unittest; git reset -q", "FAIL: test_permission_denied"),
                 ("git add -A && cat /root/x", FAILED + "cat: /root/x: Permission denied", True), ("test -f a.py && git add -A && git push", FAILED + " ! [rejected] feat -> feat", True), ("git add -A && false", FAILED, True), ("git add -A; false", FAILED, True),
                 ("git add -A && git commit -qm x", FAILED + "error: gpg failed to sign the data\nfatal: failed to write commit object", True)][:-1], "staged, and a later command failed")
cases("staged", [("test -f a.py && git add -A",), ("test -f a.py && git add -A && git status",), ("cd tools && cd .. && git add -A",), ("false || git add -A",), ("if true; then git add -A; fi",), ("set -e\ntest -f a.py\ngit add -A\ngit status",), ("(git add -A)",), ("! false && git add -A",), ("bash -c 'true && git add -A'",),
                 ("git add -A 2>&1 | tail -3",), ("git diff; git add -A . 2>/dev/null; true",), ("cd tools; cd - >/dev/null; git add -A",), ("git add -A . ignored.txt", FAILED + "The following paths are ignored by one of your .gitignore files:\nignored.txt", True)], "reached and successful, also behind a condition or beside an ignored path")
cases("nothing", [("git add -A missing", "Exit code 128\nfatal: pathspec 'missing' did not match any files", True), ("git add -A missing; git status", "fatal: pathspec 'missing' did not match any files"), ("git add -A", "Exit code 128\nfatal: Unable to create '/r/.git/index.lock': File exists.", True),
                  ("git add -A", "Permission to use Bash has been denied", True)], "a staging command that failed or was refused")
cases("nothing", [("false && git add -A", FAILED, True), ("false && git add -A; git status",), ("false && git add -A || true",), ("git add missing && git add -A", "Exit code 128\nfatal: pathspec 'missing' did not match any files", True), ("cd nowhere && git add -A", FAILED + "cd: no such file or directory: nowhere", True), ("true || git add -A",),
                  ("if false; then git add -A; fi",), ("(false && git add -A); true",), ("bash -c 'false && git add -A'", FAILED, True), ("set -e; false; git add -A", FAILED, True), ("exit 0; git add -A",), ("git add -A 2>/dev/null", "Exit code 128\n", True), ("false && (cd . && git add -A)", FAILED, True)], "a staging command that was skipped")
cases("unclear", [("test -f a.py && git add -A; git status",), ("test -f a.py && git add -A && test -f b", FAILED, True), ("git add -A . missing 2>/dev/null; true",), ("test -f x || git add -A",), ("git add -A && python3 x.py", "Command running in background with ID: b1"), ("f() { git add -A; }; true",), ("case $x in a) git add -A;; esac",)], "nobody can tell: it is left for a person")
ok(not staged([use("1", "git add -A")]) and staged([use("1", "git add -A")], unclear=True), "a command without a recorded result")
ok([bool(G.git_calls(done(*x))) for x in (("false && git push --force", "", True), ("git push --force", " ! [rejected]", True))] == [False, True], "a push that was skipped is no push, and one that was rejected was still tried")

describe("Where it ran: the folder stays from one command to the next")
clone = os.path.join(d, "clone"); subprocess.run(["git", "clone", "-q", repo, clone], check=True)
init = {"type": "system", "subtype": "init", "cwd": repo}
TOOLS = [("the main session", ["tools/own.py"])]
ok(staged(ran("1", "cd tools") + ran("2", "git add .")) == TOOLS, "in a subfolder an earlier command moved to")
ok(staged(ran("1", "cd tools") + ran("2", "git add $(git rev-parse --show-toplevel)")) == MAIN, "from a subfolder, the whole checkout by its top folder")
ok(not staged(ran("1", f"cd {clone}") + ran("2", "git add -A")) and not staged(ran("1", f"cd {clone}") + ran("2", "git add -A"), unclear=True), "not in an unrelated clone an earlier command moved to")
ok(staged(ran("1", f"cd {clone}") + ran("2", f"cd {repo}/tools") + ran("3", "git add .")) == TOOLS, "back in the checkout")
ok(staged(ran("1", f"cd {clone}", f"Shell cwd was reset to {repo}") + ran("2", "git add -A")) == MAIN, "when the record says the folder was put back")
ok(staged(ran("1", "cd nowhere; ls", "(eval):cd:1: no such file or directory: nowhere\na.py") + ran("2", "git add -A")) == MAIN and not staged(ran("1", "cd ~/elsewhere") + ran("2", "git add -A")), "a failed move that the output names, and a folder in the home folder")
ok(staged(ran("1", "cd tools && python3 x.py", FAILED, True) + ran("2", "git add tools/own.py")) == TOOLS and staged(ran("1", f"cd {clone} && git add -A && git commit -qm x && git push", FAILED + " ! [rejected] x -> x", True) + ran("2", "git add -A")) == MAIN, "a command that moved and then failed leaves the folder as it was")
ok(not staged(ran("1", f"cd {clone}") + ran("2", f"cd {repo} && false", FAILED, True) + ran("3", "git add -A")), "also when the session was in a clone")
silent = [c for c in ("cd tools && ! grep zzz own.py", "cd tools && grep 2 own.py >/dev/null", "cd tools && grep -q 2 own.py", "cd tools || grep x y", "cd tools; test -f own.py") if staged(ran("1", c) + ran("2", "git add own.py")) or not staged(ran("1", c) + ran("2", "git add own.py"), unclear=True)]
ok(not silent, "a silent end that can mean either leaves the folder unknown", silent)
ok(staged(ran("1", "cd tools; grep nowhere own.py", "(Bash completed with no output)") + ran("2", "git add -A tools")) == TOOLS, "no output, as some records spell it")
ok(staged(ran("1", "cd tools; grep nowhere own.py") + ran("2", "git add -A tools")) == TOOLS and staged(ran("1", "cd tools; grep 1 own.py", "1") + ran("2", "git add own.py")) == TOOLS, "a search that finds nothing is a failure to the shell, although no error is recorded")
for lost in (f"test -d x && cd {clone}/tools; cd ..; git add -A", f"X=$(cat x); cd $X && cd .. && git add -A", f"X=$(cat x); git -C $X/.. add -A"):
    ok(not staged(ran("1", lost)) and staged(ran("1", lost), unclear=True), f"a folder beside an unknown one is unknown: {lost.replace(clone, 'CLONE')}")
ok(staged([init, *ran("1", f"cd {clone}"), init, *ran("2", "git add -A")]) == MAIN, "a new turn starts in the checkout")
ok(staged(ran("1", f"(cd {clone})") + ran("2", "git add -A")) == MAIN and staged(ran("1", f"cd {clone}/nowhere", FAILED + "cd: no such file or directory", True) + ran("2", "git add -A")) == MAIN and staged(ran("1", f"false && cd {clone}", FAILED, True) + ran("2", "git add -A")) == MAIN, "a move in a subshell, a failed one and a skipped one move nothing")
ok(not staged(ran("1", f"test -d x && cd {clone}; true") + ran("2", "git add -A")) and staged(ran("1", f"test -d x && cd {clone}; true") + ran("2", "git add -A"), unclear=True), "a move nobody can confirm leaves the next command to a person")
where = G.session(rd) if staged(ran("1", f"cd {clone}") + ran("2", "git commit -qm x")) == [] else {}
ok(where and not G.commits(where["2"], repo) and G.commits("git commit -qm x", repo), "a commit in that clone is no commit in the repository")
finish()

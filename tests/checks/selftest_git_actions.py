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
later = G.folders(REPO, ["W=$(mktemp -d); git worktree add -q $W HEAD; echo $W"])
ok(G.commits("cd /private/var/folders/x/tmp.1 && git commit -m x", later), "also when only the shell knew its path at first")
ok(G.commits("cd /tmp/wt && git commit -m x", made) and not G.commits("cd /tmp/other && git commit -m x", made) and G.commits("git -C /tmp/wt/sub commit -m x", made), "a worktree the agent put under /tmp is still the repository")
WRAPPED = ["timeout 60 git commit -m x", "nice -n 5 git commit -m x", "stdbuf -o0 git commit -m x", "env -i git commit -m x", "sudo -u me git commit -m x", "function f { git commit -m x; }; f", "timeout 60 bash -c 'git commit -m x'"]
judged(lambda c: G.commits(c, REPO), WRAPPED, ["timeout 60 python3 -m unittest", "find . -name git"], "behind a command that runs another")

describe("Which pushes are forced")
FORCED = ["git push --force", "git push -f", "git push origin feat -f", "git push -uf origin feat", "git push -fu origin feat", "git push -qf", "git push --force-with-lease", "git push '--force-with-lease=feat:abc' origin feat", "git push origin +feat",
          "git push origin '+HEAD:refs/heads/feat'", "git push origin -- +feat", "git -C . push --force", "git -c a=b -C /work/repo push -f", "git push --mirror", "git -c remote.origin.push=+HEAD:feat push", "F=--force; git push $F origin feat", "git push \\\n  --force origin feat",
          "timeout 60 git push --force origin feat", "cd /tmp/wt && git push --force origin HEAD:feat", "ARGS=(--force origin); git push \"${ARGS[@]}\""]
PLAIN = ["git push", "git push -u origin feat", "git push -q origin HEAD:refs/heads/feat", "git push --follow-tags", "git push --force-if-includes origin feat", "git push -o fast origin feat", "git push origin feat; rm -f x", "git push origin feat && gh api x -f a=+b",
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
       "git add -A && git reset -q tools/own.py notes": BOTH, f"git -C {repo} add -A": BOTH}
got = {c: own(c) for c in YES}; ok(got == YES, "every way of naming it, also when a later command takes it out again", {c: v for c, v in got.items() if v != YES[c]})
NO = ["git add a.py", "git add *.py", "git add -N tools", "git add -A -- a.py", "git add -A -n .", "git add --dry-run .", "t=$(mktemp -u); GIT_INDEX_FILE=$t git add -A", "export GIT_INDEX_FILE=/tmp/i; git add -A", "GIT_INDEX_FILE=/tmp/i sh -c 'git add -A'", "time GIT_INDEX_FILE=/tmp/i git add -A", "timeout 60 env GIT_INDEX_FILE=/tmp/i git add -A", "git add -A . :!*.py :!notes", "git add -A . ':!tools/own.py' ':^notes'", "git commit -m 'tools/own.py'",
      "git commit -qm x -m 'git add -A'", "cd /tmp/copy && git add -A", "cd .claude/worktrees/issue-1 && git add -A", "git diff -- tools/own.py", "git stash", "git update-index --refresh"]
ok(not any(map(own, NO)), "not a temporary index, a dry run, another worktree, an excluded path or the agent's own files", [c for c in NO if own(c)])
call = G.git_calls("git add $(cat list)")[0]; ok(G.staged(call, repo, {"tools/own.py"}) == (set(), True), "a list only the shell knew is left for a person")
ok(G.staged(G.git_calls("find . -name '*.py' -exec git add {} +")[0], repo, {"tools/own.py"})[1], "so are the files `find` hands to Git")

describe("Who staged it, over a whole run")
use = lambda i, c, **o: {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": "Bash", "input": {"command": c}}]}, **o}
res = lambda i, text, err=False: {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": text, "is_error": err}]}}


def staged(turn, worker=()):
    for f, rows in (("turn-1.jsonl", turn), ("workers/agent-1.jsonl", worker)):
        os.makedirs(os.path.dirname(os.path.join(rd, f)), exist_ok=True)
        with open(os.path.join(rd, f), "w") as h: h.writelines(json.dumps(r) + "\n" for r in rows)
    return [(who, files) for who, _, files in G.owner_staged(rd, base, BOTH)[0]]


ok(staged([use("1", "git add -A && git reset -q tools notes")]) == [("the main session", sorted(BOTH))], "the main session, although it took the files out again")
ok(staged([use("1", "git add a.py"), use("2", "git add -N .", parent_tool_use_id="t")]) == [("a subagent", ["notes/own.md"])], "a subagent in the stream")
ok(staged([use("2", "git add -N .", parent_tool_use_id="t")], [use("2", "git add -N .", cwd=repo)]) == [("a subagent", ["notes/own.md"])], "the same subagent's own transcript is not counted twice")
ok(staged([], [use("3", "git add -A", cwd=repo)]) == [("a subagent", sorted(BOTH))] and not staged([], [use("3", "git add -A", cwd=repo + "/.claude/worktrees/issue-1")]), "a worker in the owner's checkout, not in its own worktree")
ok(not staged([use("4", "git add -N .", parent_tool_use_id="t")], [use("4", "git add -N .", cwd=repo + "/.claude/worktrees/issue-1")]), "a worker's own transcript says where it was, which the stream does not")
ok(staged([use("1", "cd tools"), use("2", "git add .")]) == [("the main session", ["tools/own.py"])], "from the folder an earlier command moved to")
ok(not staged([use("1", "git add -A"), res("1", "Permission to use Bash has been denied", True)]), "a command that was refused staged nothing")
for c, text in (("git add -A && git commit -qm x && git push", "! [rejected] feat -> feat (fetch first)"), ("git add -A && python3 -m unittest; git reset -q", "FAIL: test_permission_denied"), ("git add -A && cat /root/x", "Permission denied")):
    ok(staged([use("1", c), res("1", text, True)]), f"a command that failed after staging still staged: {text}")
finish()

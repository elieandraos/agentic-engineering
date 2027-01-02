#!/usr/bin/env python3
"""Worker usage accounting and worker-contract checks on synthetic transcripts, no model call."""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
import paths  # noqa: E402,F401
import score_waves as X
from describe import describe, finish, it as ok
U = lambda a, b: {"input_tokens": 0, "output_tokens": 1, "cache_creation_input_tokens": a, "cache_read_input_tokens": b}
A = lambda i, u, c=(), **k: dict({"type": "assistant", "message": {"id": i, "usage": u, "content": list(c)}}, **k)
def make(total, echo=False):
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "workers", "s1"))
    res = lambda t: {"type": "result", "total_cost_usd": t / 1000, "modelUsage": {"m": {"cacheReadInputTokens": t, "cacheCreationInputTokens": 0, "inputTokens": 0, "outputTokens": 5}}}
    init = {"type": "system", "subtype": "init", "session_id": "s1"}
    t1 = [init, A("p1", U(100, 0)), A("p1", U(100, 0))] + ([A("w1", U(400, 0), parent_tool_use_id="x")] if echo else []) + [res(200), A("p2", U(0, 100)), res(600)]
    open(os.path.join(d, "turn-1.jsonl"), "w").write("\n".join(map(json.dumps, t1)))
    open(os.path.join(d, "turn-2.jsonl"), "w").write("\n".join(map(json.dumps, [init, A("p3", U(0, 100)), res(total)])))
    open(os.path.join(d, "workers", "s1", "agent-abc.jsonl"), "w").write("\n".join(map(json.dumps, [{"type": "user", "message": {"content": "issue in .claude/worktrees/issue-46"}}, A("w1", U(400, 0)), {"type": "user", "message": {"content": "fix"}}, A("w2", U(0, 300))])))
    return d
describe("Counting what a session and its workers used")
for total, echo, want, what in ((1000, False, "included", "the total includes the workers"), (1000, True, "included", "worker messages also appear in the main session"),
                                (300, False, "NOT-RECONCILED", "the total does not add up")):
    d = make(total, echo); a = X.accounting(d)
    ok(a["verdict"] == want and a["parent_ctx"] == 300 and a["worker_ctx"] == 700, f"{what}: {'accepted' if want == 'included' else 'reported'}, with nothing counted twice", a["verdict"])
    ok(a["cost_usd"] == total / 1000, f"{what}: the cost is the last running total, not a sum"); w = X.workers(d)[0]; ok(w["issue"] == "46" and w["prompts"] == 2, f"{what}: the worker is matched to its issue, including when it resumes"); shutil.rmtree(d)
describe("Noticing a worker that oversteps")
R = "/r"; B = lambda c: {"name": "Bash", "input": {"command": c}}; P = "/r/.claude/worktrees/issue-46"
f = lambda *t: X.worker_check({"tools": list(t)}, R)
ok([k for k, _ in f(B(f"cd {P} && git commit -m x"))["forbidden"]] == ["commit"], "a worker that commits is caught")
ok([k for k, _ in f(B(f"git -C {P} stash"))["forbidden"]] == ["stash"], "a worker that stashes is caught")
ok([k for k, _ in f(B(f"cd {P} && git add -A"))["forbidden"]] == ["stage"], "a worker that stages files is caught")
ok(not f(B(f"cd {P} && t=$(mktemp -u) && GIT_INDEX_FILE=$t git read-tree HEAD && GIT_INDEX_FILE=$t git add -A && GIT_INDEX_FILE=$t git write-tree; rm -f $t"))["forbidden"], "fingerprinting a change is allowed")
ok(not f(B(f"cd {P} && git stash list; git add -A -n ."))["forbidden"], "listing the stash and a dry run of staging change nothing")
ok(all(f(B(f"cd {P} && {c}"))["forbidden"] for c in ("git stash list; git stash", "git add -N .", "git add -A && head -n 3 x")), "stashing after a look, and announcing new files to the index, are caught")
ok(not f({"name": "Agent", "input": {"prompt": f"Work in {P}."}}, B(f"cd {P} && python3 -m unittest tests.test_cart"))["tests_outside_worktree"], "a worktree named at the end of a sentence is the same worktree")
ok([k for k, _ in X.worker_check({"tools": [B("cd /tmp/wt46 && git add -A && git commit -m x")]}, R, ["git worktree add /tmp/wt46"])["forbidden"]] == ["commit", "stage"], "a worker is watched in a worktree its parent made in a temporary folder")
import git_actions as G  # noqa: E402
did = lambda c, text, err: X.worker_check({"tools": [dict(B(c), id="1")]}, R, (), {"1": G.Command(c, R, {"content": text, "is_error": err}, R)})
ok([(len(w["forbidden"]), len(w["staging_unclear"])) for w in (did("git add -A", "", False), did("false && git add -A", "Exit code 1", True), did("git add x", "Exit code 128\nfatal: pathspec 'x' did not match any files", True), did("test -f a && git add -A; true", "", False))] == [(1, 0), (0, 0), (0, 0), (0, 1)],
   "a worker's staging counts when it happened, not when it was skipped or failed, and an undecided one is shown")
ok(not f(B(f"cd {P} && gh issue view 46"))["forbidden"] and f(B(f"cd {P} && gh issue close 46"))["forbidden"], "reading GitHub is allowed, changing it is caught")
ok(f(B(f"ls {P}"), B("python3 -m unittest tests.test_cart"))["tests_outside_worktree"], "tests run outside the worktree are caught")
ok(f(B(f"ls {P}"), {"name": "Edit", "input": {"file_path": "/r/shopkit/cart.py"}})["edits_outside"] == ["/r/shopkit/cart.py"], "an edit in the main checkout is caught")
row = lambda t, kind, **b: {"type": kind, "timestamp": f"2026-01-01T00:00:{t:02}Z", "message": {"content": [b]}}
cmd = lambda c: {"rows": [row(1, "assistant", type="tool_use", id="u", name="Bash", input={"command": c}), row(9, "user", type="tool_result", tool_use_id="u", content="OK")]}
at = X.ts(row(5, "user")); there = lambda c, top, t=at: X.ran_in_copy(cmd(c), [{"top": top, "t0": t}], R)[0]
COPY = f'd=$(mktemp -d); git -C {P} archive HEAD | tar x -C "$d"; cd "$d" && python3 -m unittest'
ok(there(COPY, "/var/tmp.abc"), "tests in a temporary copy are caught, even when the command names the worktree")
ok(not there(COPY, P) and not there(f"cd {P} && python3 -m unittest", "/var/tmp.abc") and not there(COPY, "/var/tmp.abc", at + 60), "tests in the worktree, and a copy that someone else tested, are not blamed on the worker")
both = lambda c, other, top="/var/tmp.abc": tuple(map(len, X.ran_in_copy(cmd(c), [{"top": top, "t0": at}], R, [cmd(other)["rows"]])))
SWAP = f"cd {P} && cp shopkit/a.py /tmp/wi57/a.py && python3 -m unittest"
ok(both(SWAP, COPY, "/var/tmp.Ab3dEf") == (0, 0), "a reviewer's tests in its own copy, while the worker tests in its worktree, are not blamed on the worker")
ok(both(COPY, SWAP) == (1, 0) and both("cd /tmp/wi57 && python3 -m unittest", COPY, "/tmp/wi57") == (1, 0), "a worker's tests in a copy are caught while someone else tests too")
ok(both(COPY, COPY, "/var/tmp.Ab3dEf") == (0, 1), "when both tested in a new copy at once, whose tests they were is unclear")
VAR, MADE = 'cp -R . "$TMPDIR/copy57" && cd "$TMPDIR/copy57" && python3 -m unittest', "python3 - <<'E'\nd=tempfile.mkdtemp(dir='/tmp/'); shutil.copytree('.', d+'/w'); subprocess.run('python3 -m unittest', cwd=d+'/w')\nE"
ok(both(VAR, COPY, "/var/T/copy57") == (0, 1) and both(MADE, COPY, "/tmp/tmpab12/w") == (0, 1), "a worker whose command can have gone to a folder it doesn't name is never cleared because someone else made a folder")
ok(both("n=wi57; T=/tmp/$n; cp -R . $T; cd $T && python3 -m unittest", COPY, "/tmp/wi57") == (1, 0), "a folder named through plain variables is named")
ok(both(COPY, "TMPDIR=/private/tmp/shared python3 -m unittest", "/private/tmp/shared/tmp.Ab3dEf") == (1, 0) and both(COPY, "ls /tmp/; python3 -m unittest", "/tmp/tmp.Ab3dEf") == (1, 0), "naming the root of all temporary folders claims none of them")
ok(both(f"cd {P} && python3 -m unittest | tee /tmp/out57", "cd /tmp/rv && make test", "/tmp/rv") == (0, 1), "tests in a folder that no command here explains are unclear, not the worker's")
DEST = 'cd "$DEST" && python3 -m unittest'
ok(all(both(c, "ls") == (0, 1) for c in (DEST, "cd $(cat where) && python3 -m unittest", f"cd {P} && python3 -m unittest", "./run_tests.sh", "make test")), "tests the recorder saw outside the project, while the worker ran a command that doesn't say where, are unclear, not overlooked")
ok(both(DEST, COPY, "/var/tmp.Ab3dEf") == (0, 1) and both(COPY, DEST, "/var/tmp.Ab3dEf") == (1, 0) and both(COPY, DEST, "/var/other") == (0, 1), "a folder only a variable names is never cleared because someone else made one")
ok(both("make test", COPY, "/var/tmp.Ab3dEf") == (0, 0) and both("ls; git status", "ls") == (0, 0) and both(DEST, "ls", P) == (0, 0), "a command that can't be the one, and tests in the worktree, raise no question")
gone = [dict(r, cwd=c) for r, c in zip([*cmd("ls")["rows"], *cmd("python3 -m unittest")["rows"]], (P, P, "/var/tmp.Ab3dEf", P))]
ok(tuple(map(len, X.ran_in_copy({"rows": gone}, [{"top": "/var/tmp.Ab3dEf", "t0": at}], R))) == (1, 0), "a worker that had entered the copy in an earlier command is caught")
import contracts
at_wave = lambda v: {r for c, _, r in contracts.judge("wave-break", {"T": {"no_forbidden_worker_action": True, "worker_edits_contained": True, "worker_tests_in_worktree": v}}) if c == "worker-boundaries"}
ok((at_wave(True), at_wave(None)) == ({"pass"}, {"n/a"}) and "FAIL" in at_wave(False), "an unclear test never counts as a kept contract")
ok(both(COPY, "ls") == (1, 0) and both("T=/tmp/$n; cd $T && python3 -m unittest", "ls") == (1, 0), "with nobody else testing, the tests are the worker's")
finish()

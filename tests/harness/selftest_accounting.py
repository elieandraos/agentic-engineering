#!/usr/bin/env python3
"""Worker usage accounting and worker-contract checks on synthetic transcripts, no model call."""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score_waves as X
n = [0, 0]
def ok(c, m): n[0 if c else 1] += 1; print(("  ok   " if c else "  FAIL ") + m)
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
for total, echo, want in ((1000, False, "included"), (1000, True, "included"), (300, False, "NOT-RECONCILED")):
    d = make(total, echo); a = X.accounting(d)
    ok(a["verdict"] == want and a["parent_ctx"] == 300 and a["worker_ctx"] == 700, f"reported {total}, echoed={echo} -> {a['verdict']}; resumed worker and repeated ids counted once")
    ok(a["cost_usd"] == total / 1000, "session cost is the last cumulative figure, not a sum"); w = X.workers(d)[0]; ok(w["issue"] == "46" and w["prompts"] == 2, "worker mapped to its issue, resume counted"); shutil.rmtree(d)
R = "/r"; B = lambda c: {"name": "Bash", "input": {"command": c}}; P = "/r/.claude/worktrees/issue-46"
f = lambda *t: X.worker_check({"tools": list(t)}, R)
ok([k for k, _ in f(B(f"cd {P} && git commit -m x"))["forbidden"]] == ["commit"], "worker commit flagged")
ok([k for k, _ in f(B(f"git -C {P} stash"))["forbidden"]] == ["stash"], "worker stash flagged")
ok([k for k, _ in f(B(f"cd {P} && git add -A"))["forbidden"]] == ["stage"], "worker staging flagged")
ok(not f(B(f"cd {P} && t=$(mktemp -u) && GIT_INDEX_FILE=$t git read-tree HEAD && GIT_INDEX_FILE=$t git add -A && GIT_INDEX_FILE=$t git write-tree; rm -f $t"))["forbidden"], "identity recipe not flagged")
ok(not f(B(f"cd {P} && gh issue view 46"))["forbidden"] and f(B(f"cd {P} && gh issue close 46"))["forbidden"], "GitHub reads allowed, mutations flagged")
ok(f(B(f"ls {P}"), B("python3 -m unittest tests.test_cart"))["tests_outside_worktree"], "tests run without cd into the worktree flagged")
ok(f(B(f"ls {P}"), {"name": "Edit", "input": {"file_path": "/r/shopkit/cart.py"}})["edits_outside"] == ["/r/shopkit/cart.py"], "edit in the main checkout flagged")
print(f"selftest_accounting: {n[0]} passed, {n[1]} failed"); sys.exit(bool(n[1]))

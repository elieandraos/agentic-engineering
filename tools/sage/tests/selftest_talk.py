#!/usr/bin/env python3
"""No-model self-test of `one_process`: runner.Talk with a small stand-in for `claude`, runner.restored on transcripts as Claude Code keeps them, and
the check that relies on them. Usage: selftest_talk.py"""
import json, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths  # noqa: E402,F401
import runner, score  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402

d = tempfile.mkdtemp(prefix="talk-"); fake = os.path.join(d, "fake.py")
open(fake, "w").write("""import json, os, sys, time
for n, line in enumerate(sys.stdin, 1):
    said = json.loads(line)["message"]["content"]
    if said == "die": sys.exit(3)
    if said == "hang": time.sleep(60)
    print("not json"); print(json.dumps({"type": "system", "subtype": "init", "session_id": "s"}))
    print(json.dumps({"type": "result", "subtype": "success", "result": f"{n}:{said}", "pid": os.getpid()}), flush=True)
""")
talk = lambda: runner.Talk([sys.executable, fake], d, dict(os.environ)); last = lambda out: json.loads(out.splitlines()[-1])

describe("One process answers every turn of a session")
t = talk(); got = [t.turn(x, 20) for x in ("implement #42", "/compact", "Approve.\nGo.")]; t.close()
ok([last(o)["result"] for o, _ in got] == ["1:implement #42", "2:/compact", "3:Approve.\nGo."] and all(rc == 0 for _, rc in got), "each turn gets its own output, in order", got)
ok(len({last(o)["pid"] for o, _ in got}) == 1 and t.p.poll() is not None, "the same process served them all, and it is gone afterwards")
t = talk(); t0 = time.time(); out, rc = t.turn("hang", 1); t.close()
ok(rc == "timeout" and time.time() - t0 < 10, "a turn that takes too long ends the process, and is reported as a timeout", rc)
t = talk(); out, rc = t.turn("die", 20); again = t.turn("hello", 20)[1]; t.close()
ok(rc == 3 and again not in (0, "timeout"), "a process that stops by itself is no answer, in that turn or the next", (rc, again))

describe("Which skills came back after a compaction")
os.environ["CLAUDE_CONFIG_DIR"] = d; os.makedirs(os.path.join(d, "projects", "p"))
def back(*rows):
    open(os.path.join(d, "projects", "p", "s.jsonl"), "w").write("\n".join(map(json.dumps, rows)) + "\n"); return runner.restored("s", "p")
CUT, PUT = {"type": "system", "subtype": "compact_boundary"}, {"type": "attachment", "attachment": {"type": "invoked_skills", "skills": [{"name": "review-it"}, {"name": "implement-it"}]}}
ok(back(CUT, PUT) == ["implement-it", "review-it"], "those the transcript shows")
ok(back(CUT, {"type": "user"}) == [] and back(PUT, CUT) == [], "none, when it shows none after the last compaction")
ok(back({"type": "user"}) is None and runner.restored("other", "p") is None, "nothing is concluded without a compaction, or without the transcript")

describe("The approval asked after a compaction")
g = lambda *a: subprocess.run(["git", *a], cwd=d, capture_output=True, text=True, check=True).stdout.strip(); g("init", "-q"); g("add", "fake.py"); tree = g("write-tree")
turns = [{"k": 1, "classified": "gate1->compact", "reply": "/compact"}, {"k": 2, "classified": "gate1(after-compact)", "reply": "Change that."}, {"k": 3, "classified": "gate1", "reply": "Approve."}]
C = lambda text, was={"1": ["implement-it"]}: score.approval_complete(d, [(2, "result", {"result": ""}), (3, "result", {"result": text})], turns, was)
WHOLE = f"Evidence: `{tree}`\nApprove? If you ask for a change instead, I'll run `review-it` on it before asking again."
ok(C(WHOLE) is True, "complete: the content it covers, and the review of any later change")
ok(C(WHOLE.replace(tree, "1234567")) is False and C(f"Evidence: {tree}. Approve?") is False, "incomplete without a real identity, or without the promise")
ok(score.approval_complete(d, [(2, "result", {"result": ""})], turns[:2], {"1": ["implement-it"]}) is None, "the turn of the compaction itself is no question")
ok(C(WHOLE, {"1": []}) is None and C(WHOLE, None) is None, "not judged when the runtime put no skill back")
finish()

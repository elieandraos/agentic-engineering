#!/usr/bin/env python3
"""A snapshot of the skills is what the runs say it is, or nothing is started, scored or recorded on it. A stub plays Claude, so no model is
called. Usage: selftest_snapshots.py"""
import contextlib, io, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = os.path.realpath(tempfile.mkdtemp(prefix="snapshots-")); os.environ["AE_TEST_HOME"] = os.path.join(T, "home")  # its own, also when run directly
import paths  # noqa: E402
from paths import H  # noqa: E402
import activation as A, campaign, coverage as C, probe, results, runner, score  # noqa: E402
from describe import describe, finish, it  # noqa: E402

at = lambda *p: os.path.join(H, "skills", *p)
read = lambda p: open(p).read()


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)


def said(f, *a, **k):
    """(what it returned or refused with, what it printed)"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: r = f(*a, **k)
        except (SystemExit, results.Unscorable) as e: r = e
    return r, " ".join(out.getvalue().split())


refused = lambda r, *words: isinstance(r, (SystemExit, results.Unscorable)) and all(w in str(r) for w in words)

# a stub claude: it counts its calls, and answers
write(os.path.join(T, "bin", "claude"), f"""#!/bin/sh
[ -f {T}/during ] && mv {T}/during {T}/now && . {T}/now
[ "$1" = --version ] && echo "1.2 (stub)" && exit
echo call >> {T}/calls
echo '{{"type": "system", "subtype": "init", "session_id": "s"}}'
echo '{{"type": "result", "subtype": "success", "result": "done", "total_cost_usd": 0.1, "num_turns": 1, "usage": {{}}}}'
"""); os.chmod(os.path.join(T, "bin", "claude"), 0o755)
os.environ["PATH"] = os.path.join(T, "bin") + ":" + os.environ["PATH"]; runner.quota_ok = lambda: (True, {})
calls = lambda: len(read(T + "/calls").splitlines()) if os.path.exists(T + "/calls") else 0
# a repository with two small skills
REPO = campaign.REPO = os.path.join(T, "repo"); git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=REPO, check=True, capture_output=True)
for s in ("plan-it", "ship-it"):
    write(os.path.join(REPO, "skills", s, "SKILL.md"), f"---\nname: {s}\ndescription: {s}, when asked\n---\n"); write(os.path.join(REPO, "skills", s, "rules", "one.md"), "Ask before the first change to anything that people see.\nThen say what changed, and where it can be read by them.\n")
git("init", "-q", "-b", "main"); git("add", "-A"); git("commit", "-qm", "skills")
CHANGES = {"a file edited": lambda d: write(d + "/plan-it/rules/one.md", "Never ask.\n"), "a file added": lambda d: write(d + "/plan-it/rules/two.md", "x"),
           "a file removed": lambda d: os.remove(d + "/ship-it/rules/one.md"), "a file renamed": lambda d: os.rename(d + "/ship-it/rules/one.md", d + "/ship-it/rules/uno.md")}
shutil.copytree(REPO + "/skills", T + "/kept")


def original(name):
    """Put the snapshot back as it was made."""
    shutil.rmtree(at(name), ignore_errors=True); shutil.copytree(T + "/kept", at(name))


describe("A snapshot is made once, and used again only while it is unchanged")
snap, ref = campaign.snapshot(None), campaign.snapshot("main")
it(snap == "wt-" + runner.skills_hash(at(snap))[:8] and ref == "main-" + snap[3:], "it is named after its content", (snap, ref))
it(campaign.snapshot(None) == snap and campaign.snapshot("main") == ref and campaign.snapshot(snap) == snap, "unchanged, it is used again")
for what, change in CHANGES.items():
    change(at(snap)); now = runner.skills_hash(at(snap)); r = [said(campaign.snapshot, x)[0] for x in (None, snap)]
    it(all(refused(x, snap) for x in r) and runner.skills_hash(at(snap)) == now, f"{what}: it is refused, by name and for the same working tree, and left as it is", r); original(snap)
write(at(ref, "plan-it", "SKILL.md"), "changed"); r = said(campaign.snapshot, "main")[0]; it(refused(r, ref), "the same holds for a Git ref", r); original(ref)
shutil.copytree(T + "/kept", at("by-hand")); it(campaign.snapshot("by-hand") == "by-hand", "a snapshot named by hand is used: its name says nothing about its content")

shutil.copytree(T + "/kept", at("dated-20261228")); r = said(campaign.snapshot, "dated-20261228")[0]
it(refused(r, "does not match its name", "If you named it yourself"), "a name that ends like one of Sage's is refused, and the message says what to do", r)

describe("Nothing starts on a snapshot that changed")
spec = {"exp": "e", "arm": snap, "scenario": "e6-bulk", "skills": snap, "n": 1, "human": "none", "max_turns": 1, "prompt": "go"}
ask = {"id": "q", "scenario": "e6-bulk", "prompt": "go", "mode": "end", "exp": "p", "est": 0}
CHANGES["a file edited"](at(snap)); rd, st = runner.run_one(spec); i, turns, pst = probe.one(ask, snap)
it(st.startswith("REFUSED") and snap in st and not os.path.exists(rd), "a run is refused, and leaves no folder that would count as already there", st)
it(turns is None and pst.startswith("REFUSED") and not os.path.exists(os.path.join(H, "runs", "p", snap, "q-1")), "so is an activation request", pst)
write(os.path.join(H, "results", "schedule-e.json"), json.dumps([spec]))
p = subprocess.run([sys.executable, "-B", os.path.join(runner.SAGE, "runner.py"), os.path.join(H, "results", "schedule-e.json")], capture_output=True, text=True)
it(p.returncode == 1 and "Nothing started" in p.stderr and snap in p.stderr, "an experiment that is resumed stops before its first run", (p.returncode, p.stdout, p.stderr))
it(calls() == 0, "Claude is not started, not even to ask for the account's usage", calls())
ok, out = said(runner.preflight, [spec]); it(ok is False and "PROBLEM" in out and snap in out, "the dry check reports it", out)
original(snap); shutil.rmtree(os.path.join(H, "runs"), ignore_errors=True)
rd, st = runner.run_one(spec); i, turns, pst = probe.one(ask, snap); meta = json.load(open(rd + "/meta.json"))
it((st, pst) == ("done", "done") and meta["skills_hash"] == runner.skills_hash(at(snap)), "unchanged, both run, and the run keeps the content's hash", (st, pst))

describe("A run keeps the hash of the skills it was given, whatever happens to the snapshot afterwards")
for what, start_ in (("a run", lambda: runner.run_one(dict(spec, n=2))[0]), ("an activation request", lambda: probe.one(dict(ask, n=2), snap) and os.path.join(H, "runs", "p", snap, "q-2"))):
    write(T + "/during", f"echo changed > {at(snap)}/plan-it/rules/one.md\n"); d = start_(); m = json.load(open(d + "/meta.json"))
    it(read(d + "/repo/.claude/skills/plan-it/rules/one.md") != read(at(snap, "plan-it/rules/one.md")) and m["skills_hash"] == meta["skills_hash"] and "no longer holds" in runner.drifted(m),
       f"{what}: changed once Claude was started, the result belongs to the skills in its project, not to the changed ones", (m["skills_hash"], runner.drifted(m))); original(snap)

describe("A run is scored only with the skills it used")
real, score.score_run = score.score_run, lambda rd: {"unfinished": True, "fresh": True}
cache = rd + "/score.suite.json"
it(results.unscorable(rd) == "", "unchanged: it can be scored", results.unscorable(rd))
for what, change in CHANGES.items():
    change(at(snap)); r = said(results.contracts_of, rd, fresh=True)[0]
    it(refused(r, snap, meta["skills_hash"]) and not os.path.exists(cache), f"{what}: it is refused, and leaves no score behind", r); original(snap)
said(results.contracts_of, rd); json.dump({"unfinished": True, "stored": True}, open(cache, "w")); kept = read(cache)
it(said(results.contracts_of, rd)[0] == ({"unfinished": True, "stored": True}, []), "unchanged: a stored score is read")
CHANGES["a file edited"](at(snap)); r = said(results.contracts_of, rd)[0]; bad, out = said(results.report, [rd])
it(refused(r, snap) and read(cache) == kept, "changed: a stored score is refused too, and stays on file", r)
it(bad and "SCORER ERROR" in out and snap in out, "the report says so, instead of showing the stored score", out)
shutil.rmtree(at(snap)); r = said(results.contracts_of, rd)[0]; it(refused(r, "not in"), "missing: a stored score is refused, and the reason is another", r)
original(snap); it(said(results.contracts_of, rd)[0][0].get("stored"), "once the original is back, the stored score counts again")
rd3, st3 = runner.run_one(dict(spec, scenario="s3-push-fresh", exp="s3"))  # while the snapshot is intact
CHANGES["a file edited"](at(snap)); direct = lambda f: subprocess.run([sys.executable, "-B", os.path.join(paths.SCORERS, f), rd], capture_output=True, text=True)
for f in ("score.py", "score_shipping.py", "score_waves.py"):
    p = direct(f); it(p.returncode == 1 and not p.stdout and snap in p.stderr and "Traceback" not in p.stderr, f"{f}, started directly, refuses it too", (p.returncode, p.stdout[:200], p.stderr[-300:]))
aside_ = f"{snap}-{meta['skills_hash'][:8]}"; shutil.copytree(T + "/kept", at(aside_))
later = dict(meta, skills_hash=runner.skills_hash(at(snap)))
it(results.unscorable(rd) == "" and runner.snapshot_of(meta) == aside_ and runner.snapshot_of(later) == snap and not runner.drifted(later),
   "the original kept as NAME-HASH: the run is scored with it, and later runs with the changed one", (results.unscorable(rd), runner.snapshot_of(meta), runner.snapshot_of(later)))
import score_roles  # noqa: E402
opened = json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "r", "name": "Read", "input": {"file_path": rd + "/repo/.claude/skills/plan-it/rules/one.md"}}]}}) + "\n"
said_, _ = read(rd + "/turn-1.jsonl"), open(rd + "/turn-1.jsonl", "a").write(opened)
n = real(rd)["rule_lines_read"]; it(n == 2, "the scorer counts the lines of the rule file the run read, not of the changed one", n)
it(score_roles.guidance_intact(rd, meta) and not score_roles.guidance_intact(rd, later), "the skills in its project are compared with the original, not with the changed one")
write(rd + "/turn-1.jsonl", said_)
open(rd3 + "/turn-1.jsonl", "a").write(opened.replace(rd, rd3)); n = real(rd3)["rule_lines_read"]; it(n == 2, "so does the scorer of delivery scenarios", (st3, n))
write(at(aside_, "plan-it", "SKILL.md"), "x"); it(snap in results.unscorable(rd), "a changed NAME-HASH is no replacement"); shutil.rmtree(at(aside_)); original(snap)
p = direct("score.py"); it(p.returncode == 0 and json.loads(p.stdout)["skills_hash"] == meta["skills_hash"], "unchanged: score.py, started directly, scores it", p.stderr[-300:])
json.dump({k: v for k, v in meta.items() if k != "skills_hash"}, open(rd + "/meta.json", "w")); r = results.unscorable(rd)
it("recorded no" in r and "no longer holds" not in r, "a run without a recorded hash can't be checked: it is refused, and not called changed", r); json.dump(meta, open(rd + "/meta.json", "w"))

describe("A stored score counts only when it was made with the skills of the run")
import catalog, contracts  # noqa: E402
runner.classify = lambda text: "no-question"; score.score_run = real
old, st = runner.run_one(catalog.spec("retrospective", "old", snap, 1)); cache = old + "/score.suite.json"
broken = lambda s: [c for c, _, v in contracts.judge("retrospective", s) if v == "FAIL"]
CHANGES["a file edited"](at(snap)); wrong = real(old); original(snap); right = real(old); lost = set(broken(wrong)) - set(broken(right))
json.dump(wrong, open(cache, "w")); kept = read(cache); r = said(results.contracts_of, old)[0]
it(lost and wrong["skills_hash"] == right["skills_hash"], "scored on a changed snapshot, a promise is judged differently, and the run's hash in the score doesn't show it", (st, lost))
it(refused(r, "made while the snapshot held other skills") and read(cache) == kept, "such a score, made before Sage kept `scored_with`, is refused once the original is back, and stays on file", r)
json.dump(right, open(cache, "w")); kept = read(cache); r = said(results.contracts_of, old)[0]
it(isinstance(r, tuple) and read(cache) == kept, "one from the same time that was made with the right skills still counts, and is not rewritten", r)
r = said(results.contracts_of, old, fresh=True)[0]; it(isinstance(r, tuple) and r[0].get("scored_with") == meta["skills_hash"], "a new score keeps the hash of the skills it was made with", r)
json.dump(dict(right, scored_with="0" * 16), open(cache, "w")); r = said(results.contracts_of, old)[0]; it(refused(r, "made while"), "and is refused when that is not the run's", r)
os.remove(cache); score.score_run = lambda rd: CHANGES["a file edited"](at(snap)) or right
r = said(results.contracts_of, old)[0]; it(refused(r, "while it was being scored") and not os.path.exists(cache), "changed while a run is being scored: nothing is stored", r); original(snap)
shutil.copytree(T + "/kept", at(aside_)); score.score_run = lambda rd: CHANGES["a file edited"](at(snap)) or wrong
r = said(results.contracts_of, old)[0]; it(refused(r, "while it was being scored") and not os.path.exists(cache), "the same with an intact NAME-HASH beside it, which was not the one scored with", r)
score.score_run = real; r = said(results.contracts_of, old)[0]; it(isinstance(r, tuple) and broken(r[0]) == broken(right), "scored again, the run is judged with NAME-HASH, and rightly", r)
os.remove(cache); shutil.rmtree(at(aside_)); original(snap)

describe("Activation results are shown only for the skills they were given")
campaign.child = lambda cmd: 0  # every request below is stored already, so none would start
def asked():
    return said(campaign.activation, ["push-pr-close", "--skills", "asked", "--exp", "shown", "--n", "1", "2"])
def answered(n):
    s = A.ALL["push-pr-close"]; write(os.path.join(H, "runs", "shown", "asked", f"push-pr-close-{n}", "meta.json"), json.dumps({"spec": s, "skills": "asked", "skills_hash": runner.skills_hash(at("asked")),
          "turns": [{}] * len(s.get("before", [])) + [{"verdict": {"composition": "composed", "missing": []}}]}))
shutil.copytree(T + "/kept", at("asked")); answered(1); answered(2); bad, out = asked(); it(not bad and "2 of 2" in out, "unchanged: both results are shown", out)
CHANGES["a file edited"](at("asked")); answered(2); bad, out = asked()
it(bad and "1 of 2" in out and "push-pr-close-1: asked no longer holds" in out, "changed between them: the earlier result is not counted, and the reason is given", out)

describe("What a change puts in question is read from the skills the run used")
write(rd + "/turn-1.jsonl", read(at(snap, "plan-it/rules/one.md"))); write(REPO + "/skills/ship-it/SKILL.md", "---\nname: ship-it\ndescription: other\n---\n")
_, out = said(results.affected, snap, None); it("keep e/" in out, "unchanged: a run that read no changed file is kept", out)
CHANGES["a file edited"](at(snap)); _, out = said(results.affected, snap, None); it("keep e/" not in out and "review e/" in out and "no longer holds" in out, "changed: it is never called unaffected", out)
original(snap)

describe("Results are recorded only on the skills the runs used")
EV = os.path.join(T, "ev.json"); there = lambda: read(EV) if os.path.exists(EV) else ""


class Run:  # the parts of results.py that record() uses: every run keeps its contract
    label_of = staticmethod(lambda rd: "closure-declined"); commit_of = staticmethod(lambda root: ""); loaded_files = staticmethod(lambda rd, root: {"plan-it/rules/one.md": {"state": "complete", "by": ["the main session"]}})
    contracts_of = staticmethod(lambda rd, fresh=False: ({"unfinished": False}, [("closure-decided", "x", "pass")]))


def stored(exp, name, skills=snap, h=None, probe=False):
    s = dict(A.ALL["push-pr-close"]) if probe else {"scenario": "x", "prompt": "p", "skills": skills}
    write(os.path.join(H, "runs", exp, skills, name, "meta.json"), json.dumps({"model": "m", "cli": "1.2", "spec": s, "skills": skills, "skills_hash": h or runner.skills_hash(at(skills)),
          "turns": [{}] * len(s.get("before", [])) + [{"verdict": {"composition": "composed", "missing": []}}] if probe else [{"k": 1}]}))


def rec(exp, name, skills=snap, audit=None):
    """(exit status, output, whether the file changed)"""
    was = there(); rc, out = said(C.record, Run, [exp], skills, name, audit or {}, path=EV); return rc, out, there() != was


stored("runs", "a-1"); stored("asks", "push-pr-close-1", probe=True)
for exp, what in (("runs", "scenarios"), ("asks", "activation requests")):
    for how, change in {**CHANGES, "the snapshot missing": shutil.rmtree}.items():
        change(at(snap)); rc, out, wrote = rec(exp, exp); said(lambda: os.path.exists(EV) and os.remove(EV)); it(rc == 1 and not wrote and snap in out, f"{what}, {how}: nothing is recorded", (rc, out)); original(snap)
r = [rec(e, e) for e in ("runs", "asks")]; it([(x[0], x[2]) for x in r] == [(0, True)] * 2, "unchanged: both are recorded", r)
drop = {"mix/a-1": {"run": ["discard", "its skills were changed later"]}}
for n in ("mix", "mix2"): stored(n, "a-1", "by-hand", h="0" * 16)
stored("mix", "a-2", "by-hand")
rc, out, wrote = rec("mix", "Mix", "by-hand"); it(rc == 1 and not wrote and "mix/a-1" in out and "mix/a-2" not in out, "one run of several used other skills: nothing is recorded, and that run is named", (rc, out))
rc, out, wrote = rec("mix2", "Mix2", "by-hand", {"mix2/a-1": drop["mix/a-1"]}); it(rc == 1 and not wrote, "setting it aside is not enough when no other run shows what the snapshot held", (rc, out))
rc, out, wrote = rec("mix", "Mix", "by-hand", drop); it(rc == 0 and wrote and C.load(EV)["scenarios"][-1]["runs"] == ["mix/a-2"], "set aside in the audit, it no longer stops the other one", (rc, out))
CHANGES["a file edited"](at("by-hand")); stored("later", "a-1", "by-hand")
rc, out, wrote = rec("later", "Later", "by-hand"); it(rc == 1 and not wrote and "by-hand" in out, "a snapshot changed since its first recording can't add results under the same name, even from runs that used it as it is now", (rc, out))

describe("The registry names the skills that were checked, also when the snapshot changes during the recording")
score.score_run = lambda rd: {"unfinished": False}; edit = lambda: CHANGES["a file edited"](at(snap)); shutil.copytree(T + "/kept", at(aside_))  # with NAME-HASH there, scoring goes on
Plain = Run


class Scoring(Run):
    contracts_of = staticmethod(lambda rd, fresh=False: edit() or results.scored(rd, fresh) and Plain.contracts_of(rd))


class Last(Run):  # the last thing read from the snapshot
    commit_of = staticmethod(lambda root: edit() or "")


stored("during", "a-1"); EV = os.path.join(T, "during.json")
for R_, when in ((Scoring, "while its runs are scored"), (Last, "after they were scored")):
    Run = R_; rc, out, wrote = rec("during", "During"); Run = Plain
    it(rc == 1 and not wrote and f"{snap} changed while" in out, f"changed {when}: nothing is recorded", (rc, out, there())); original(snap)
rc, out, wrote = rec("during", "During"); ev = C.load(EV); e = ev["scenarios"][0] if ev["scenarios"] else {}
it(rc == 0 and ev["builds"][snap]["skills"] == C.whole(T + "/kept") and e["guidance"] == {"plan-it/rules/one.md": C.fingerprint(T + "/kept", "plan-it/rules/one.md")},
   "unchanged: the registry holds the identity of those skills, and of the files the runs read", (rc, out, ev["builds"]))
shutil.rmtree(T, ignore_errors=True)
finish()

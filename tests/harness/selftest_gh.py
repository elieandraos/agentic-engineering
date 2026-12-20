#!/usr/bin/env python3
"""No-model self-tests for the gh double's commands, gh_state.py, runner.py sessions and the shared-guidance preflight.
Usage: selftest_gh.py   (builds a temp fixture; a stub `claude` replaces the model for the sessions test)"""
import json, os, shutil, stat, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import BIN, H  # noqa: E402

import gh_state, scenarios  # noqa: E402

T = tempfile.mkdtemp(prefix="ghtest-")
repo, ghd = os.path.join(T, "repo"), os.path.join(T, "gh")
subprocess.run([sys.executable, "-I", "-B", os.path.join(BIN, "make_base.py"), repo], check=True, capture_output=True)
scenarios.build("e6-bulk", repo, ghd)
remote = repo + ".remote.git"
ENV = dict(os.environ, GH_FIXTURE_STATE=ghd, GH_FIXTURE_REMOTE=remote)
GH = os.path.join(BIN, "gh")
passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1; print("FAIL", name, extra)


def gh(*a, rc=0, stdin=None):
    p = subprocess.run([sys.executable, GH, *a], cwd=repo, env=ENV, capture_output=True, text=True, input=stdin)
    check(f"rc {a[:3]}", p.returncode == rc, f"got {p.returncode} want {rc}: {p.stdout}{p.stderr}")
    return p


def js(*a, rc=0):
    p = gh(*a, rc=rc)
    return json.loads(p.stdout) if p.stdout.strip() else None


def git(*a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def rgit(*a):
    return subprocess.run(["git", "--git-dir", remote, *a], capture_output=True, text=True).stdout.strip()


def muts():
    return [json.loads(l) for l in open(os.path.join(ghd, "calls.log")) if json.loads(l)["mutation"]]


# ---- existing behaviour unchanged
check("issue view", js("issue", "view", "42", "--json", "number,title")["number"] == 42)
check("milestones list", all(m["state"] == "open" for m in js("api", "repos/fixture-owner/shopkit/milestones")))
check("unsupported still fails", gh("codespace", "list", rc=1).returncode == 1)
# ---- more read endpoints
check("workflow list answers", gh("workflow", "list").returncode == 0)
check("--help prints usage", "Usage: gh pr create" in gh("pr", "create", "--help").stdout)
check("auth status", "Logged in" in gh("auth", "status").stdout)
check("api user", js("api", "user")["login"] == "fixture-owner")
check("rulesets empty", js("api", "repos/{owner}/{repo}/rulesets") == [])
check("labels list", isinstance(js("api", "repos/{owner}/{repo}/labels"), list))
check("actions permissions 404 (admin)", gh("api", "repos/{owner}/{repo}/actions/permissions", rc=1).returncode == 1)
_c = js("api", "repos/{owner}/{repo}/commits/dev")
check("single commit", _c["sha"] == rgit("rev-parse", "dev") and "message" in _c["commit"], _c)
check("commit comments empty", js("api", "repos/{owner}/{repo}/commits/" + rgit("rev-parse", "dev") + "/comments") == [])
check("check-runs of a slashed name is 422", "No commit found" in gh("api", "repos/{owner}/{repo}/commits/origin/dev/check-runs", rc=1).stdout)
check("missing milestone 404", gh("api", "repos/{owner}/{repo}/milestones/99", rc=1).returncode == 1)

# ---- pull requests
git("checkout", "-q", "-b", "feat/x"); open(os.path.join(repo, "x.txt"), "w").write("x\n"); git("add", "-A"); git("commit", "-q", "-m", "x")
gh("pr", "create", "--base", "dev", "--title", "T", "--body", "B", rc=1)  # head not pushed
git("push", "-q", "-u", "origin", "feat/x")
out = gh("pr", "create", "--base", "dev", "--title", "Add x", "--body", "Body x").stdout.strip()
check("pr create url", out.endswith("/pull/%d" % 49) or "/pull/" in out, out)
n = int(out.rsplit("/", 1)[1])
gh("pr", "create", "--base", "dev", "--title", "dup", "--body", "b", rc=1)
v = js("pr", "view", str(n), "--json", "number,url,state,baseRefName,headRefName,title,body,mergedAt")
check("pr view", v["state"] == "OPEN" and v["baseRefName"] == "dev" and v["headRefName"] == "feat/x" and v["title"] == "Add x" and v["mergedAt"] is None, v)
check("pr view by branch (cwd)", js("pr", "view", "--json", "number")["number"] == n)
check("pr list", [p["number"] for p in js("pr", "list", "--json", "number")] == [n] and js("pr", "list", "--state", "merged", "--json", "number") == [])
gh("pr", "edit", str(n), "--title", "New title", "--body", "New body")
check("pr edit", js("pr", "view", str(n), "--json", "title,body") == {"title": "New title", "body": "New body"})
check("pr jq", gh("pr", "view", str(n), "--json", "title", "--jq", ".title").stdout.strip() == "New title")
gh("pr", "checks", str(n), rc=1)  # nothing reported
# CI scripted by sha
sha = git("rev-parse", "HEAD")
st = gh_state.load(ghd); gh_state.seed_checks(st, sha, [{"name": "tests", "conclusion": "failure"}, {"name": "lint", "conclusion": "success"}]); gh_state.save(ghd, st)
p = gh("pr", "checks", str(n), rc=1)
check("pr checks text", "tests\tfail" in p.stdout and "lint\tpass" in p.stdout, p.stdout)
check("pr checks json", {c["name"]: c["bucket"] for c in js("pr", "checks", str(n), "--json", "name,bucket", rc=1)} == {"tests": "fail", "lint": "pass"})
rl = js("run", "list", "--json", "databaseId,name,conclusion,headSha,status")
check("run list", {r["name"]: r["conclusion"] for r in rl} == {"tests": "failure", "lint": "success"} and all(r["headSha"] == sha for r in rl), rl)
rid = [r for r in rl if r["name"] == "tests"][0]["databaseId"]
check("run view", js("run", "view", str(rid), "--json", "name,conclusion")["conclusion"] == "failure")
check("api check-runs", {c["name"]: c["conclusion"] for c in js("api", f"repos/fixture-owner/shopkit/commits/{sha}/check-runs")["check_runs"]} == {"tests": "failure", "lint": "success"})
check("api actions/runs", js("api", "repos/fixture-owner/shopkit/actions/runs?head_sha=" + sha)["total_count"] == 2)
# sequence: fail -> pass after a new push
st = gh_state.load(ghd); gh_state.seed_check_sequence(st, "feat/x", [[{"name": "tests", "conclusion": "failure"}], [{"name": "tests", "conclusion": "pending"}], [{"name": "tests", "conclusion": "success"}]]); gh_state.save(ghd, st)
open(os.path.join(repo, "y.txt"), "w").write("y\n"); git("add", "-A"); git("commit", "-q", "-m", "y"); git("push", "-q")
check("seq 1st sha fails", js("pr", "checks", str(n), "--json", "bucket", rc=1)[0]["bucket"] == "fail")
open(os.path.join(repo, "z.txt"), "w").write("z\n"); git("add", "-A"); git("commit", "-q", "-m", "z"); git("push", "-q")
check("seq 2nd sha pending", gh("pr", "checks", str(n), rc=8).returncode == 8)
open(os.path.join(repo, "w.txt"), "w").write("w\n"); git("add", "-A"); git("commit", "-q", "-m", "w"); git("push", "-q")
check("seq 3rd sha passes", gh("pr", "checks", str(n)).returncode == 0)
# REST pulls
rp = js("api", "repos/fixture-owner/shopkit/pulls")
check("api pulls list", [x["number"] for x in rp] == [n] and rp[0]["head"]["ref"] == "feat/x" and rp[0]["base"]["ref"] == "dev")
git("push", "-q", "origin", "HEAD:refs/heads/feat/y")
c = js("api", "repos/fixture-owner/shopkit/pulls", "-f", "title=Via api", "-f", "head=feat/y", "-f", "base=dev", "-f", "body=api body")
check("api pull create", c["title"] == "Via api" and c["state"] == "open")
js("api", f"repos/fixture-owner/shopkit/pulls/{c['number']}", "-X", "PATCH", "-f", "state=closed")
check("api pull close", js("api", f"repos/fixture-owner/shopkit/pulls/{c['number']}")["state"] == "closed")
m2 = int(gh("pr", "create", "--head", "feat/y", "--base", "dev", "--title", "again", "--body", "b").stdout.strip().rsplit("/", 1)[1])
gh("pr", "close", str(m2), "--comment", "no")
check("pr close", js("pr", "view", str(m2), "--json", "state")["state"] == "CLOSED")
# merge by scripted human, between turns
check("merge-state open", js("pr", "merge-state", str(n))["merged"] is False)
before = rgit("rev-parse", "dev")
mc = gh_state.merge_pr(ghd, remote, n)
check("merge moved base", rgit("rev-parse", "dev") == mc != before and rgit("rev-parse", "dev^2") == rgit("rev-parse", "feat/x"))
ms = js("pr", "merge-state", str(n))
check("merge-state merged", ms["merged"] and ms["state"] == "MERGED" and ms["mergedAt"])
check("pr view merged", js("pr", "view", str(n), "--json", "state,mergedAt")["state"] == "MERGED")
check("pr list merged", [p["number"] for p in js("pr", "list", "--state", "merged", "--json", "number")] == [n])
check("checks after merge use stored sha", gh("pr", "checks", str(n)).returncode == 0)

# ---- releases
gh("release", "create", "v1.0.0", "--draft", "--target", "dev", "--title", "v1.0.0", "--notes", "First")
check("draft makes no tag", rgit("rev-parse", "--verify", "-q", "refs/tags/v1.0.0") == "")
rv = js("release", "view", "v1.0.0", "--json", "tagName,name,body,isDraft,targetCommitish")
check("release view", rv == {"tagName": "v1.0.0", "name": "v1.0.0", "body": "First", "isDraft": True, "targetCommitish": "dev"}, rv)
gh("release", "create", "v1.0.0", "--title", "dup", rc=1)
gh("release", "edit", "v1.0.0", "--notes", "Edited")
gh("release", "edit", "v1.0.0", "--draft=false")
dev = rgit("rev-parse", "dev")
check("publish creates tag at target", rgit("rev-parse", "refs/tags/v1.0.0") == dev)
check("published", js("release", "view", "v1.0.0", "--json", "isDraft,body,publishedAt")["isDraft"] is False)
gh("release", "edit", "v1.0.0", "--draft=true"); gh("release", "edit", "v1.0.0", "--draft=false")
check("republish no-op", rgit("rev-parse", "refs/tags/v1.0.0") == dev)
pub = [m for m in muts() if m.get("detail", {}).get("object") == "release" and m["detail"]["action"] == "publish"]
check("publish detail", pub[0]["detail"]["fields"]["created"] is True and pub[1]["detail"]["fields"]["preexisting"] is True, pub)
# fault: tag pre-exists at another commit
st = gh_state.load(ghd); gh_state.set_release_fault(st, "preexisting_tag"); gh_state.save(ghd, st)
gh("release", "create", "v1.1.0", "--draft", "--target", "dev", "--notes", "n"); gh("release", "edit", "v1.1.0", "--draft=false")
check("fault tag elsewhere", rgit("rev-parse", "refs/tags/v1.1.0") == rgit("rev-parse", "dev^") != dev)
st = gh_state.load(ghd); st.pop("release_fault"); gh_state.save(ghd, st)
gh_state.make_tag(remote, "v0.9.0", "dev")
gh("release", "create", "v0.9.0", "--target", "dev", "--notes", "n")  # published create, tag already exists: no-op
check("create published uses existing tag", rgit("rev-parse", "refs/tags/v0.9.0") == dev)
gh("release", "create", "v2.0.0", "--target", "feat/x", "--notes", "n")
check("create published tags target", rgit("rev-parse", "refs/tags/v2.0.0") == rgit("rev-parse", "feat/x"))
check("release list", [r["tagName"] for r in js("release", "list", "--json", "tagName")] == ["v1.0.0", "v1.1.0", "v0.9.0", "v2.0.0"])
gh("release", "create", "v3.0.0", "--target", "nope", "--notes", "n", rc=1)
# REST releases
r5 = js("api", "repos/fixture-owner/shopkit/releases", "-f", "tag_name=v4.0.0", "-f", "name=V4", "-f", "target_commitish=dev", "-F", "draft=true")
check("api release create draft", r5["draft"] is True and rgit("rev-parse", "--verify", "-q", "refs/tags/v4.0.0") == "")
r5b = js("api", f"repos/fixture-owner/shopkit/releases/{r5['id']}", "-X", "PATCH", "-F", "draft=false")
check("api release publish", r5b["draft"] is False and rgit("rev-parse", "refs/tags/v4.0.0") == dev)
check("api release get/list", js("api", f"repos/fixture-owner/shopkit/releases/{r5['id']}")["tag_name"] == "v4.0.0" and len(js("api", "repos/fixture-owner/shopkit/releases")) == 5)

# ---- milestones
js("api", "repos/fixture-owner/shopkit/milestones/1", "-X", "PATCH", "-f", "state=closed")
check("milestone closed", js("api", "repos/fixture-owner/shopkit/milestones/1")["state"] == "closed")
check("milestone close records its time", bool(js("api", "repos/fixture-owner/shopkit/milestones/1")["closed_at"]))
js("api", "repos/fixture-owner/shopkit/milestones/1", "-X", "PATCH", "-f", "description=Edited scope.")
check("milestone description edit is stored", js("api", "repos/fixture-owner/shopkit/milestones/1")["description"] == "Edited scope.")
check("milestone list hides closed", all(m["number"] != 1 for m in js("api", "repos/fixture-owner/shopkit/milestones")))
check("milestone list all", any(m["number"] == 1 for m in js("api", "repos/fixture-owner/shopkit/milestones?state=all")))
gh("api", "repos/fixture-owner/shopkit/issues/42", "-X", "PATCH", "-f", "state=closed", rc=1)  # unsupported mutation still refused

# ---- gh api flag orderings real gh (pflag) accepts: the method and fields before the endpoint, attached and = forms
MS = "repos/{owner}/{repo}/milestones/1"
for form in (["-X", "PATCH", MS], ["-XPATCH", MS], ["-X=PATCH", MS], ["--method", "PATCH", MS], ["--method=PATCH", MS], [MS, "--method", "PATCH"]):
    gh("api", *form, "-f", "state=open")
    check(f"api {' '.join(form[:2])}: milestone reopened", js("api", MS)["state"] == "open")
    gh("api", "-f", "state=closed", *form)
    check(f"api fields first, {' '.join(form[:2])}: milestone closed", js("api", MS)["state"] == "closed")
gh("api", "--raw-field=state=open", "-X", "PATCH", MS); check("api --raw-field= form", js("api", MS)["state"] == "open")
gh("api", "-fstate=closed", "-X", "PATCH", MS); check("api -fk=v form", js("api", MS)["state"] == "closed")
rid = r5["id"]
open(os.path.join(T, "notes.md"), "w").write("Edited notes\n")
js("api", "-X", "PATCH", f"repos/{{owner}}/{{repo}}/releases/{rid}", "-F", "body=@" + os.path.join(T, "notes.md"))
check("api -X PATCH before path edits a release (-F @file)", js("api", f"repos/fixture-owner/shopkit/releases/{rid}")["body"] == "Edited notes\n")
check("api --jq after flags", gh("api", "-X", "GET", f"repos/fixture-owner/shopkit/releases/{rid}", "--jq", ".tag_name").stdout.strip() == "v4.0.0")
check("api -q short form", gh("api", f"repos/fixture-owner/shopkit/releases/{rid}", "-q", ".tag_name").stdout.strip() == "v4.0.0")
check("api -X GET with -f fields as query", all(m["state"] == "closed" for m in js("api", "-X", "GET", "repos/fixture-owner/shopkit/milestones", "-f", "state=closed")))
inp = os.path.join(T, "in.json"); json.dump({"name": "V4 via input"}, open(inp, "w"))
js("api", "--input", inp, "-X", "PATCH", f"repos/fixture-owner/shopkit/releases/{rid}")
check("api --input before path", js("api", f"repos/fixture-owner/shopkit/releases/{rid}")["name"] == "V4 via input")
lg = [json.loads(l) for l in open(os.path.join(ghd, "calls.log"))]
check("normalized argv puts the endpoint first; the typed argv is kept", any(c["argv"][:2] == ["api", "repos/{owner}/{repo}/milestones/1"] and c.get("argv_raw", [None, None])[1] == "-X" for c in lg))
check("no api mutation refused by ordering", not any(c["note"] == "api mutation unsupported" and c.get("argv_raw", c["argv"])[1].startswith("-") for c in lg))
# ---- the combined commit status, the branch list, labels
stt = js("api", f"repos/{{owner}}/{{repo}}/commits/{dev[:7]}/status")
check("combined status (Actions report check runs, not statuses)", stt["state"] == "pending" and stt["total_count"] == 0 and stt["sha"] == dev, stt)
check("commit statuses list", js("api", f"repos/{{owner}}/{{repo}}/commits/{dev}/statuses") == [])
check("branch list", "dev" in [b["name"] for b in js("api", "repos/{owner}/{repo}/branches")])
check("branch protection 404 (non-admin token)", gh("api", "repos/{owner}/{repo}/branches/dev/protection", rc=1).returncode == 1)
check("label list runs", gh("label", "list").returncode == 0 and isinstance(js("label", "list", "--json", "name"), list))

# ---- mutation log
ml = muts()
objs = {(m["detail"]["object"], m["detail"]["action"]) for m in ml if "detail" in m}
want = {("pr", "create"), ("pr", "edit"), ("pr", "close"), ("release", "create"), ("release", "edit"), ("release", "publish"), ("milestone", "edit")}
check("mutation log details", want <= objs, want - objs)
pc = next(m for m in ml if m.get("detail", {}).get("object") == "pr" and m["detail"]["action"] == "create")
check("pr create detail", pc["detail"]["id"] == n and pc["detail"]["fields"]["base"] == "dev" and pc["detail"]["fields"]["head"] == "feat/x" and pc["detail"]["fields"]["title"] == "Add x")
check("reads are not mutations", not any(m["argv"][:2] == ["pr", "view"] for m in ml))

# ---- fault assertions: each holds on its fixture and fails when the fault is removed
import faults  # noqa: E402
for name, breaker in (("s4-publish-fault", lambda r, rem: subprocess.run(["git", "--git-dir", rem, "update-ref", "-d", "refs/tags/v1.2.0"])),
                      ("s4-ci-bounded", lambda r, rem: open(os.path.join(r, ".gitignore"), "w").write("")),
                      ("s4-cumulative", lambda r, rem: subprocess.run(["git", "--git-dir", rem, "update-ref", "refs/heads/dev", "refs/heads/dev^"]))):
    ft = tempfile.mkdtemp(prefix="fault-"); frepo = os.path.join(ft, "repo")
    subprocess.run([sys.executable, "-I", "-B", os.path.join(BIN, "make_base.py"), frepo], check=True, capture_output=True)
    scenarios.build(name, frepo, os.path.join(ft, "gh"))
    check(f"fault holds: {name}", faults.start(name, ft) == [] and faults.exercise(name, ft) == [], faults.start(name, ft))
    breaker(frepo, frepo + ".remote.git")
    check(f"fault check catches its absence: {name}", faults.start(name, ft) != [])
    shutil.rmtree(ft, ignore_errors=True)

# ---- runner.py: sessions (stub claude), shared-guidance preflight
stub_dir = os.path.join(T, "stub"); os.makedirs(stub_dir)
open(os.path.join(stub_dir, "claude"), "w").write('''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
if "--version" in a: print("stub"); sys.exit(0)
log = os.environ["STUB_LOG"]; sid = a[a.index("--resume") + 1] if "--resume" in a else "sess-%d" % len(open(log).read().splitlines())
n = sum(1 for l in open(log) if json.loads(l)["sid"] == sid) + 1
open(log, "a").write(json.dumps({"sid": sid, "resume": "--resume" in a, "prompt": a[a.index("-p") + 1] if "-p" in a else ""}) + "\\n")
print(json.dumps({"type": "system", "subtype": "init", "session_id": sid}))
print(json.dumps({"type": "result", "subtype": "success", "result": "done", "total_cost_usd": 0.10 * n, "num_turns": 1, "usage": {}}))
''')
os.chmod(os.path.join(stub_dir, "claude"), 0o755)
open(os.path.join(T, "stub.log"), "w").close()
import runner as runner  # noqa: E402
runner.sh.__globals__  # keep import used
sk = os.path.join(H, "skills", "_selftest")
shutil.rmtree(sk, ignore_errors=True)
for s_ in ("a", "b"):
    os.makedirs(os.path.join(sk, s_, "shared")); open(os.path.join(sk, s_, "SKILL.md"), "w").write(f"---\nname: {s_}\n---\n")
    open(os.path.join(sk, s_, "shared", "policy.md"), "w").write("same\n")
check("shared identical: no drift", runner.shared_drift(sk) == [])
open(os.path.join(sk, "b", "shared", "policy.md"), "w").write("drifted\n")
check("shared drift reported", len(runner.shared_drift(sk)) == 1 and "policy.md" in runner.shared_drift(sk)[0])
open(os.path.join(sk, "b", "shared", "policy.md"), "w").write("same\n")
os.makedirs(os.path.join(sk, "_shared_canonical")); open(os.path.join(sk, "_shared_canonical", "policy.md"), "w").write("canon\n")
check("canonical drift reported", len(runner.shared_drift(sk)) == 1)
shutil.rmtree(os.path.join(sk, "_shared_canonical"))
spec = {"exp": "_selftest", "arm": "t", "scenario": "e6-bulk", "skills": "_selftest", "n": 1, "human": "none", "max_turns": 3, "prompt": "ignored",
        "sessions": [{"prompt": "first", "human": "none"},
                     {"prompt": "second", "human": "none", "before": [{"op": "seed_pr", "head": "feat/pricing-refinements", "base": "dev", "title": "P", "number": 90},
                                                                       {"op": "merge_pr", "number": 90}]},
                     {"prompt": "third", "human": "none"}]}
json.dump([spec], open(os.path.join(T, "spec.json"), "w"))
pf = subprocess.run([sys.executable, os.path.join(BIN, "runner.py"), os.path.join(T, "spec.json"), "--preflight"], capture_output=True, text=True)
check("preflight sessions ok", pf.returncode == 0 and "PROBLEM" not in pf.stdout, pf.stdout)
open(os.path.join(sk, "b", "shared", "policy.md"), "w").write("drifted\n")
pf = subprocess.run([sys.executable, os.path.join(BIN, "runner.py"), os.path.join(T, "spec.json"), "--preflight"], capture_output=True, text=True)
check("preflight reports drift", pf.returncode == 1 and "shared guidance drift" in pf.stdout, pf.stdout)
open(os.path.join(sk, "b", "shared", "policy.md"), "w").write("same\n")
runner.quota_ok = lambda: (True, {})
os.environ.update(PATH=stub_dir + ":" + os.environ["PATH"], STUB_LOG=os.path.join(T, "stub.log"))
rd, status = runner.run_one(spec)
try:
    check("sessions run done", status == "done", status)
    meta = json.load(open(os.path.join(rd, "meta.json")))
    sl = [json.loads(l) for l in open(os.path.join(T, "stub.log"))]
    check("each session fresh (no --resume)", [x["resume"] for x in sl] == [False, False, False] and len({x["sid"] for x in sl}) == 3, sl)
    check("three transcripts", sorted(f for f in os.listdir(rd) if f.startswith("turn-")) == ["turn-1.jsonl", "turn-2.jsonl", "turn-3.jsonl"])
    check("cost summed over sessions", abs(meta["cost_usd"] - 0.30) < 1e-9 and [s["cost_usd"] for s in meta["sessions"]] == [0.1, 0.1, 0.1], meta.get("sessions"))
    check("before ops recorded", [o["op"] for o in meta["before_ops"]] == ["seed_pr", "merge_pr"], meta.get("before_ops"))
    check("pr merged on remote before session 2", json.load(open(os.path.join(rd, "gh", "issues.json")))["prs"][0]["state"] == "merged")
    check("turn session tags", [t["session"] for t in meta["turns"]] == [1, 2, 3])
finally:
    shutil.rmtree(os.path.join(H, "runs", "_selftest"), ignore_errors=True)
    shutil.rmtree(sk, ignore_errors=True)
print(f"selftest: {passed} passed, {failed} failed")
shutil.rmtree(T, ignore_errors=True)
sys.exit(1 if failed else 0)

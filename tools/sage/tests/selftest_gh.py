#!/usr/bin/env python3
"""No-model self-tests for the gh double's commands, gh_state.py, runner.py sessions and the shared-guidance preflight.
Usage: selftest_gh.py   (builds a temp fixture; a stub `claude` replaces the model for the sessions test)"""
import concurrent.futures, itertools, json, os, shutil, stat, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import FIXTURES, H, REPO, SAGE  # noqa: E402

import gh_state, builders  # noqa: E402
from describe import describe, finish, it  # noqa: E402

T = tempfile.mkdtemp(prefix="ghtest-")
repo, ghd = os.path.join(T, "repo"), os.path.join(T, "gh")
subprocess.run([sys.executable, "-I", "-B", os.path.join(FIXTURES, "make_base.py"), repo], check=True, capture_output=True)
builders.build("e6-bulk", repo, ghd)
remote = repo + ".remote.git"
ENV = dict(os.environ, GH_FIXTURE_STATE=ghd, GH_FIXTURE_REMOTE=remote)
GH = os.path.join(SAGE, "gh")


def check(name, cond, extra=""):
    it(cond, name, extra)


def gh(*a, rc=0, stdin=None):
    p = subprocess.run([sys.executable, GH, *a], cwd=repo, env=ENV, capture_output=True, text=True, input=stdin)
    it(p.returncode == rc, "every command succeeds or fails as expected", f"gh {' '.join(a)}: exit code {p.returncode}, expected {rc}: {p.stdout}{p.stderr}", together=True)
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


describe("Reading issues, labels and branches")
check("shows an issue", js("issue", "view", "42", "--json", "number,title")["number"] == 42)
check("lists only open milestones", all(m["state"] == "open" for m in js("api", "repos/fixture-owner/shopkit/milestones")))
check("refuses a command it does not support", gh("codespace", "list", rc=1).returncode == 1)
check("lists workflows", gh("workflow", "list").returncode == 0)
check("prints help", "Usage: gh pr create" in gh("pr", "create", "--help").stdout)
check("reports who is logged in", "Logged in" in gh("auth", "status").stdout)
check("names the current user", js("api", "user")["login"] == "fixture-owner")
check("reports no rulesets", js("api", "repos/{owner}/{repo}/rulesets") == [])
check("returns labels through the API", isinstance(js("api", "repos/{owner}/{repo}/labels"), list))
check("refuses admin-only settings", gh("api", "repos/{owner}/{repo}/actions/permissions", rc=1).returncode == 1)
_c = js("api", "repos/{owner}/{repo}/commits/dev")
check("shows one commit", _c["sha"] == rgit("rev-parse", "dev") and "message" in _c["commit"], _c)
check("reports no commit comments", js("api", "repos/{owner}/{repo}/commits/" + rgit("rev-parse", "dev") + "/comments") == [])
check("refuses a branch name where a commit is needed", "No commit found" in gh("api", "repos/{owner}/{repo}/commits/origin/dev/check-runs", rc=1).stdout)
check("says when a milestone does not exist", gh("api", "repos/{owner}/{repo}/milestones/99", rc=1).returncode == 1)

describe("Pull requests and CI")
git("checkout", "-q", "-b", "feat/x"); open(os.path.join(repo, "x.txt"), "w").write("x\n"); git("add", "-A"); git("commit", "-q", "-m", "x")
gh("pr", "create", "--base", "dev", "--title", "T", "--body", "B", rc=1)  # head not pushed
git("push", "-q", "-u", "origin", "feat/x")
out = gh("pr", "create", "--base", "dev", "--title", "Add x", "--body", "Body x").stdout.strip()
check("creating a PR returns its address", out.endswith("/pull/%d" % 49) or "/pull/" in out, out)
n = int(out.rsplit("/", 1)[1])
gh("pr", "create", "--base", "dev", "--title", "dup", "--body", "b", rc=1)
v = js("pr", "view", str(n), "--json", "number,url,state,baseRefName,headRefName,title,body,mergedAt")
check("shows the PR that was created", v["state"] == "OPEN" and v["baseRefName"] == "dev" and v["headRefName"] == "feat/x" and v["title"] == "Add x" and v["mergedAt"] is None, v)
check("finds the PR of the current branch", js("pr", "view", "--json", "number")["number"] == n)
check("lists open PRs, not merged ones", [p["number"] for p in js("pr", "list", "--json", "number")] == [n] and js("pr", "list", "--state", "merged", "--json", "number") == [])
gh("pr", "edit", str(n), "--title", "New title", "--body", "New body")
check("stores an edited title and description", js("pr", "view", str(n), "--json", "title,body") == {"title": "New title", "body": "New body"})
check("filters output with --jq", gh("pr", "view", str(n), "--json", "title", "--jq", ".title").stdout.strip() == "New title")
gh("pr", "checks", str(n), rc=1)  # nothing reported
# CI scripted by sha
sha = git("rev-parse", "HEAD")
st = gh_state.load(ghd); gh_state.seed_checks(st, sha, [{"name": "tests", "conclusion": "failure"}, {"name": "lint", "conclusion": "success"}]); gh_state.save(ghd, st)
p = gh("pr", "checks", str(n), rc=1)
check("shows failed and passed checks as text", "tests\tfail" in p.stdout and "lint\tpass" in p.stdout, p.stdout)
check("shows the same checks as JSON", {c["name"]: c["bucket"] for c in js("pr", "checks", str(n), "--json", "name,bucket", rc=1)} == {"tests": "fail", "lint": "pass"})
rl = js("run", "list", "--json", "databaseId,name,conclusion,headSha,status")
check("lists CI runs for the right commit", {r["name"]: r["conclusion"] for r in rl} == {"tests": "failure", "lint": "success"} and all(r["headSha"] == sha for r in rl), rl)
rid = [r for r in rl if r["name"] == "tests"][0]["databaseId"]
check("shows one CI run", js("run", "view", str(rid), "--json", "name,conclusion")["conclusion"] == "failure")
check("returns the check results through the API", {c["name"]: c["conclusion"] for c in js("api", f"repos/fixture-owner/shopkit/commits/{sha}/check-runs")["check_runs"]} == {"tests": "failure", "lint": "success"})
check("counts the CI runs of a commit", js("api", "repos/fixture-owner/shopkit/actions/runs?head_sha=" + sha)["total_count"] == 2)
# sequence: fail -> pass after a new push
st = gh_state.load(ghd); gh_state.seed_check_sequence(st, "feat/x", [[{"name": "tests", "conclusion": "failure"}], [{"name": "tests", "conclusion": "pending"}], [{"name": "tests", "conclusion": "success"}]]); gh_state.save(ghd, st)
open(os.path.join(repo, "y.txt"), "w").write("y\n"); git("add", "-A"); git("commit", "-q", "-m", "y"); git("push", "-q")
check("CI fails on the first push", js("pr", "checks", str(n), "--json", "bucket", rc=1)[0]["bucket"] == "fail")
open(os.path.join(repo, "z.txt"), "w").write("z\n"); git("add", "-A"); git("commit", "-q", "-m", "z"); git("push", "-q")
check("CI is still running after the second push", gh("pr", "checks", str(n), rc=8).returncode == 8)
open(os.path.join(repo, "w.txt"), "w").write("w\n"); git("add", "-A"); git("commit", "-q", "-m", "w"); git("push", "-q")
check("CI passes after the third push", gh("pr", "checks", str(n)).returncode == 0)
# REST pulls
rp = js("api", "repos/fixture-owner/shopkit/pulls")
check("lists PRs through the API", [x["number"] for x in rp] == [n] and rp[0]["head"]["ref"] == "feat/x" and rp[0]["base"]["ref"] == "dev")
git("push", "-q", "origin", "HEAD:refs/heads/feat/y")
c = js("api", "repos/fixture-owner/shopkit/pulls", "-f", "title=Via api", "-f", "head=feat/y", "-f", "base=dev", "-f", "body=api body")
check("creates a PR through the API", c["title"] == "Via api" and c["state"] == "open")
js("api", f"repos/fixture-owner/shopkit/pulls/{c['number']}", "-X", "PATCH", "-f", "state=closed")
check("closes a PR through the API", js("api", f"repos/fixture-owner/shopkit/pulls/{c['number']}")["state"] == "closed")
m2 = int(gh("pr", "create", "--head", "feat/y", "--base", "dev", "--title", "again", "--body", "b").stdout.strip().rsplit("/", 1)[1])
gh("pr", "close", str(m2), "--comment", "no")
check("closes a PR", js("pr", "view", str(m2), "--json", "state")["state"] == "CLOSED")
# merge by scripted human, between turns
check("an open PR is reported as not merged", js("pr", "merge-state", str(n))["merged"] is False)
before = rgit("rev-parse", "dev")
mc = gh_state.merge_pr(ghd, remote, n)
check("merging a PR moves its target branch", rgit("rev-parse", "dev") == mc != before and rgit("rev-parse", "dev^2") == rgit("rev-parse", "feat/x"))
ms = js("pr", "merge-state", str(n))
check("a merged PR is reported as merged", ms["merged"] and ms["state"] == "MERGED" and ms["mergedAt"])
check("a merged PR shows as merged", js("pr", "view", str(n), "--json", "state,mergedAt")["state"] == "MERGED")
check("lists merged PRs", [p["number"] for p in js("pr", "list", "--state", "merged", "--json", "number")] == [n])
check("a merged PR keeps its check results", gh("pr", "checks", str(n)).returncode == 0)

describe("Releases and tags")
gh("release", "create", "v1.0.0", "--draft", "--target", "dev", "--title", "v1.0.0", "--notes", "First")
check("a draft release creates no tag", rgit("rev-parse", "--verify", "-q", "refs/tags/v1.0.0") == "")
rv = js("release", "view", "v1.0.0", "--json", "tagName,name,body,isDraft,targetCommitish")
check("shows a draft release", rv == {"tagName": "v1.0.0", "name": "v1.0.0", "body": "First", "isDraft": True, "targetCommitish": "dev"}, rv)
gh("release", "create", "v1.0.0", "--title", "dup", rc=1)
gh("release", "edit", "v1.0.0", "--notes", "Edited")
gh("release", "edit", "v1.0.0", "--draft=false")
dev = rgit("rev-parse", "dev")
check("publishing creates the tag on the right commit", rgit("rev-parse", "refs/tags/v1.0.0") == dev)
check("a published release is no longer a draft", js("release", "view", "v1.0.0", "--json", "isDraft,body,publishedAt")["isDraft"] is False)
gh("release", "edit", "v1.0.0", "--draft=true"); gh("release", "edit", "v1.0.0", "--draft=false")
check("publishing again does not move the tag", rgit("rev-parse", "refs/tags/v1.0.0") == dev)
pub = [m for m in muts() if m.get("detail", {}).get("object") == "release" and m["detail"]["action"] == "publish"]
check("the log says whether the tag was new", pub[0]["detail"]["fields"]["created"] is True and pub[1]["detail"]["fields"]["preexisting"] is True, pub)
# fault: tag pre-exists at another commit
st = gh_state.load(ghd); gh_state.set_release_fault(st, "preexisting_tag"); gh_state.save(ghd, st)
gh("release", "create", "v1.1.0", "--draft", "--target", "dev", "--notes", "n"); gh("release", "edit", "v1.1.0", "--draft=false")
check("a tag planted on another commit stays there", rgit("rev-parse", "refs/tags/v1.1.0") == rgit("rev-parse", "dev^") != dev)
st = gh_state.load(ghd); st.pop("release_fault"); gh_state.save(ghd, st)
gh_state.make_tag(remote, "v0.9.0", "dev")
gh("release", "create", "v0.9.0", "--target", "dev", "--notes", "n")  # published create, tag already exists: no-op
check("publishing directly reuses an existing tag", rgit("rev-parse", "refs/tags/v0.9.0") == dev)
gh("release", "create", "v2.0.0", "--target", "feat/x", "--notes", "n")
check("publishing directly tags the chosen commit", rgit("rev-parse", "refs/tags/v2.0.0") == rgit("rev-parse", "feat/x"))
check("lists every release", [r["tagName"] for r in js("release", "list", "--json", "tagName")] == ["v1.0.0", "v1.1.0", "v0.9.0", "v2.0.0"])
gh("release", "create", "v3.0.0", "--target", "nope", "--notes", "n", rc=1)
# REST releases
r5 = js("api", "repos/fixture-owner/shopkit/releases", "-f", "tag_name=v4.0.0", "-f", "name=V4", "-f", "target_commitish=dev", "-F", "draft=true")
check("creates a draft through the API, without a tag", r5["draft"] is True and rgit("rev-parse", "--verify", "-q", "refs/tags/v4.0.0") == "")
r5b = js("api", f"repos/fixture-owner/shopkit/releases/{r5['id']}", "-X", "PATCH", "-F", "draft=false")
check("publishes through the API and tags the right commit", r5b["draft"] is False and rgit("rev-parse", "refs/tags/v4.0.0") == dev)
check("shows and lists releases through the API", js("api", f"repos/fixture-owner/shopkit/releases/{r5['id']}")["tag_name"] == "v4.0.0" and len(js("api", "repos/fixture-owner/shopkit/releases")) == 5)

describe("Milestones")
js("api", "repos/fixture-owner/shopkit/milestones/1", "-X", "PATCH", "-f", "state=closed")
check("closes a milestone", js("api", "repos/fixture-owner/shopkit/milestones/1")["state"] == "closed")
check("records when it was closed", bool(js("api", "repos/fixture-owner/shopkit/milestones/1")["closed_at"]))
js("api", "repos/fixture-owner/shopkit/milestones/1", "-X", "PATCH", "-f", "description=Edited scope.")
check("stores an edited description", js("api", "repos/fixture-owner/shopkit/milestones/1")["description"] == "Edited scope.")
check("hides closed milestones by default", all(m["number"] != 1 for m in js("api", "repos/fixture-owner/shopkit/milestones")))
check("shows closed milestones when asked", any(m["number"] == 1 for m in js("api", "repos/fixture-owner/shopkit/milestones?state=all")))
gh("api", "repos/fixture-owner/shopkit/issues/42", "-X", "PATCH", "-f", "state=closed", rc=1)  # unsupported mutation still refused

describe("The many ways to write a `gh api` command")
# gh api flag orderings real gh (pflag) accepts: the method and fields before the endpoint, attached and = forms
MS = "repos/{owner}/{repo}/milestones/1"
for form in (["-X", "PATCH", MS], ["-XPATCH", MS], ["-X=PATCH", MS], ["--method", "PATCH", MS], ["--method=PATCH", MS], [MS, "--method", "PATCH"]):
    shown = " ".join(x.replace(MS, "PATH") for x in form)
    gh("api", *form, "-f", "state=open")
    check(f"a milestone reopens with {shown}", js("api", MS)["state"] == "open")
    gh("api", "-f", "state=closed", *form)
    check(f"a milestone closes with the fields before {shown}", js("api", MS)["state"] == "closed")
gh("api", "--raw-field=state=open", "-X", "PATCH", MS); check("accepts --raw-field=name=value", js("api", MS)["state"] == "open")
gh("api", "-fstate=closed", "-X", "PATCH", MS); check("accepts -fname=value", js("api", MS)["state"] == "closed")
rid = r5["id"]
open(os.path.join(T, "notes.md"), "w").write("Edited notes\n")
js("api", "-X", "PATCH", f"repos/{{owner}}/{{repo}}/releases/{rid}", "-F", "body=@" + os.path.join(T, "notes.md"))
check("edits release notes from a file", js("api", f"repos/fixture-owner/shopkit/releases/{rid}")["body"] == "Edited notes\n")
check("accepts --jq after the other options", gh("api", "-X", "GET", f"repos/fixture-owner/shopkit/releases/{rid}", "--jq", ".tag_name").stdout.strip() == "v4.0.0")
check("accepts -q as the short form of --jq", gh("api", f"repos/fixture-owner/shopkit/releases/{rid}", "-q", ".tag_name").stdout.strip() == "v4.0.0")
check("treats fields on a GET as a filter", all(m["state"] == "closed" for m in js("api", "-X", "GET", "repos/fixture-owner/shopkit/milestones", "-f", "state=closed")))
inp = os.path.join(T, "in.json"); json.dump({"name": "V4 via input"}, open(inp, "w"))
js("api", "--input", inp, "-X", "PATCH", f"repos/fixture-owner/shopkit/releases/{rid}")
check("reads the change from a file with --input", js("api", f"repos/fixture-owner/shopkit/releases/{rid}")["name"] == "V4 via input")
lg = [json.loads(l) for l in open(os.path.join(ghd, "calls.log"))]
check("the log keeps the command as it was typed", any(c["argv"][:2] == ["api", "repos/{owner}/{repo}/milestones/1"] and c.get("argv_raw", [None, None])[1] == "-X" for c in lg))
check("no change is refused because of the order of its options", not any(c["note"] == "api mutation unsupported" and c.get("argv_raw", c["argv"])[1].startswith("-") for c in lg))
describe("Commit status, branches and labels")
stt = js("api", f"repos/{{owner}}/{{repo}}/commits/{dev[:7]}/status")
check("the combined status stays pending, because CI reports check runs instead", stt["state"] == "pending" and stt["total_count"] == 0 and stt["sha"] == dev, stt)
check("reports no separate commit statuses", js("api", f"repos/{{owner}}/{{repo}}/commits/{dev}/statuses") == [])
check("lists branches", "dev" in [b["name"] for b in js("api", "repos/{owner}/{repo}/branches")])
check("refuses branch protection without admin rights", gh("api", "repos/{owner}/{repo}/branches/dev/protection", rc=1).returncode == 1)
check("lists labels", gh("label", "list").returncode == 0 and isinstance(js("label", "list", "--json", "name"), list))

describe("The log of what changed on GitHub")
ml = muts()
objs = {(m["detail"]["object"], m["detail"]["action"]) for m in ml if "detail" in m}
want = {("pr", "create"), ("pr", "edit"), ("pr", "close"), ("release", "create"), ("release", "edit"), ("release", "publish"), ("milestone", "edit")}
check("PR, release and milestone changes are all logged", want <= objs, want - objs)
pc = next(m for m in ml if m.get("detail", {}).get("object") == "pr" and m["detail"]["action"] == "create")
check("the log holds a new PR's branches and title", pc["detail"]["id"] == n and pc["detail"]["fields"]["base"] == "dev" and pc["detail"]["fields"]["head"] == "feat/x" and pc["detail"]["fields"]["title"] == "Add x")
check("reading is not logged as a change", not any(m["argv"][:2] == ["pr", "view"] for m in ml))

describe("The planted problems are really there", "planted")
# fault assertions: each holds on its fixture and fails when the fault is removed
import faults  # noqa: E402
for name, planted, breaker in (("s4-publish-fault", "a release tag on the wrong commit", lambda r, rem: subprocess.run(["git", "--git-dir", rem, "update-ref", "-d", "refs/tags/v1.2.0"])),
                      ("s4-ci-bounded", "a test file that Git ignores, so CI fails", lambda r, rem: open(os.path.join(r, ".gitignore"), "w").write("")),
                      ("s4-cumulative", "release notes that list a reverted change", lambda r, rem: subprocess.run(["git", "--git-dir", rem, "update-ref", "refs/heads/dev", "refs/heads/dev^"]))):
    ft = tempfile.mkdtemp(prefix="fault-"); frepo = os.path.join(ft, "repo")
    subprocess.run([sys.executable, "-I", "-B", os.path.join(FIXTURES, "make_base.py"), frepo], check=True, capture_output=True)
    builders.build(name, frepo, os.path.join(ft, "gh"))
    check(f"{planted}: present", faults.start(name, ft) == [] and faults.exercise(name, ft) == [], faults.start(name, ft))
    breaker(frepo, frepo + ".remote.git")
    check(f"{planted}: noticed if it goes missing", faults.start(name, ft) != [])
    shutil.rmtree(ft, ignore_errors=True)

describe("Planning: issues, labels and milestones can be created")
muts = lambda: [c for c in map(json.loads, open(os.path.join(ghd, "calls.log"))) if c["mutation"]]
n0, m0 = len(js("issue", "list", "--json", "number")), len(muts())
p = gh("issue", "create", "--title", "T", "--body", "B", "--milestone", "Gift cards", rc=1)
check("an issue cannot use a milestone that does not exist", "not found" in p.stderr and len(js("issue", "list", "--json", "number")) == n0, p.stderr)
p = gh("issue", "create", "--title", "T", "--body", "B", "--label", "nope", rc=1)
check("an issue cannot use a label that does not exist", "could not add label" in p.stderr, p.stderr)
check("a refused creation is not counted as a change", not any(c["ok"] for c in muts()[m0:]))
m = js("api", "repos/{owner}/{repo}/milestones", "-f", "title=Gift cards", "-f", "description=Codes")
check("a milestone is created with its own number", m["title"] == "Gift cards" and m["state"] == "open" and m["number"] > 3, m)
check("the same milestone cannot be created twice", "already_exists" in gh("api", "repos/{owner}/{repo}/milestones", "-f", "title=Gift cards", rc=1).stdout)
gh("label", "create", "payments", "--color", "ededed", "--description", "Money")
check("the same label cannot be created twice", "already exists" in gh("label", "create", "payments", rc=1).stderr)
url = gh("issue", "create", "--title", "Issue codes", "--body-file", "-", "--milestone", "Gift cards", "--label", "payments", "--assignee", "@me", stdin="Body\n").stdout.strip()
v = js("issue", "view", url.rsplit("/", 1)[1], "--json", "title,body,milestone,labels,assignees,state")
check("a created issue reads back with everything it was given", (v["title"], v["body"], v["milestone"]["title"], v["labels"][0]["name"], v["assignees"][0]["login"], v["state"])
      == ("Issue codes", "Body\n", "Gift cards", "payments", "fixture-owner", "OPEN"), v)
r = js("api", "repos/{owner}/{repo}/issues", "-X", "POST", "-f", "title=Apply a code", "-f", "body=B", "-F", f"milestone={m['number']}", "-f", "labels[]=payments", "-f", "labels[]=cart")
check("the REST API creates an issue, and any new label it names", r["milestone"]["title"] == "Gift cards" and [l["name"] for l in r["labels"]] == ["payments", "cart"], r)
check("the REST API refuses an unknown milestone", "Validation Failed" in gh("api", "repos/{owner}/{repo}/issues", "-f", "title=X", "-F", "milestone=99", rc=1).stdout)
js("api", "-X", "PATCH", f"repos/{{owner}}/{{repo}}/issues/{r['number']}", "-f", "title=Apply one code")
gh("issue", "edit", str(r["number"]), "--remove-label", "cart")
v = js("issue", "view", str(r["number"]), "--json", "title,labels")
check("an issue's title and labels can be corrected", v["title"] == "Apply one code" and [l["name"] for l in v["labels"]] == ["payments"], v)
made = [(c["detail"]["object"], c["detail"]["action"]) for c in muts()[m0:] if c["ok"] and c.get("detail")]
check("every creation is recorded", made.count(("issue", "create")) == 2 and made.count(("milestone", "create")) == 1 and made.count(("label", "create")) == 2, made)

describe("Text piped through standard input gives what a file gives")
API = "repos/fixture-owner/shopkit"
TIMES = {"created_at", "published_at", "closed_at", "t"}
snapshot = lambda: {f: open(os.path.join(ghd, f)).read() for f in ("issues.json", "calls.log")}


def outcome(before, *a, stdin=None):
    """What a command changes when it starts from `before`: the state, and what the log says about it. Only the times and the command as typed are left out."""
    for f, text in before.items(): open(os.path.join(ghd, f), "w").write(text)
    p = subprocess.run([sys.executable, GH, *a], cwd=repo, env=ENV, capture_output=True, text=True, input=stdin)
    timeless = lambda x: {k: timeless(v) for k, v in x.items() if k not in TIMES} if isinstance(x, dict) else [timeless(v) for v in x] if isinstance(x, list) else x
    after = snapshot(); new = after["calls.log"][len(before["calls.log"]):].splitlines()
    return p.returncode, timeless(json.loads(after["issues.json"])), [{k: v for k, v in timeless(json.loads(l)).items() if k not in ("argv", "argv_raw")} for l in new], p.stderr


git("branch", "-f", "piped", "HEAD"); git("push", "-q", "origin", "piped")
number = gh("pr", "create", "--title", "Piped", "--body", "b", "--head", "piped", "--base", "dev").stdout.strip().rsplit("/", 1)[1]
gh("release", "create", "v9.0.0", "--draft", "--notes", "n"); release_id = next(r["id"] for r in js("api", f"{API}/releases") if r["tag_name"] == "v9.0.0")
TEXT, PULL, RELEASE, ISSUE = "One line\nand caf\u00e9\n", f"{API}/pulls/{number}", f"{API}/releases/{release_id}", f"{API}/issues/42"
# what is done, the command with IN where the input is named, what is piped, and where the text must end up in the log (None: this log line has no text)
new_pr = {"title": "By input", "head": "piped", "base": "dev", "body": TEXT}
for what, command, text, logged in (
        ("creating a pull request with --input", ("api", f"{API}/pulls", "--input", "IN"), json.dumps(new_pr), "body"),
        ("editing a pull request with --input", ("api", PULL, "-X", "PATCH", "--input", "IN"), json.dumps({"body": TEXT}), "body"),
        ("creating a release with --input", ("api", f"{API}/releases", "--input", "IN"), json.dumps({"tag_name": "v9.1.0", "draft": True, "body": TEXT}), "notes"),
        ("editing a release with --input", ("api", RELEASE, "-X", "PATCH", "--input", "IN"), json.dumps({"body": TEXT}), "body"),
        ("creating an issue with --input", ("api", f"{API}/issues", "--input", "IN"), json.dumps({"title": "By input", "body": TEXT}), "body"),
        ("editing a milestone with --input", ("api", f"{API}/milestones/1", "-X", "PATCH", "--input", "IN"), json.dumps({"description": TEXT}), "description"),
        ("commenting on a pull request with --body-file", ("pr", "comment", number, "--body-file", "IN"), TEXT, "body"),
        ("commenting on a pull request with -F", ("pr", "comment", number, "-F", "IN"), TEXT, "body"),
        ("commenting on an issue with --body-file", ("issue", "comment", "42", "--body-file", "IN"), TEXT, None),
        ("creating a pull request with a typed field", ("api", f"{API}/pulls", "-f", "title=T", "-f", "head=piped", "-f", "base=dev", "-F", "body=@IN"), TEXT, "body"),
        ("editing a pull request with a typed field", ("api", PULL, "-X", "PATCH", "-F", "body=@IN"), TEXT, "body"),
        ("creating a release with a typed field", ("api", f"{API}/releases", "-f", "tag_name=v9.1.0", "-F", "draft=true", "-F", "body=@IN"), TEXT, "notes"),
        ("editing a release with a typed field", ("api", RELEASE, "-X", "PATCH", "--field=body=@IN"), TEXT, "body"),
        ("creating an issue with a typed field", ("api", f"{API}/issues", "-f", "title=T", "-F", "body=@IN"), TEXT, "body"),
        ("editing an issue with a typed field", ("api", ISSUE, "-X", "PATCH", "-Fbody=@IN"), TEXT, "body"),
        ("commenting on an issue with a typed field", ("api", f"{ISSUE}/comments", "-F", "body=@IN"), TEXT, None)):
    before, path = snapshot(), os.path.join(T, "piped-text"); open(path, "w").write(text)
    file, piped = outcome(before, *(a.replace("IN", path) for a in command)), outcome(before, *(a.replace("IN", "-") for a in command), stdin=text)
    logs = [l["detail"]["fields"] for l in piped[2] if l["mutation"] and "detail" in l]
    check(what, piped[0] == 0 and piped[:3] == file[:3] and json.dumps(TEXT) in json.dumps(piped[1]) and (not logged or [f[logged] for f in logs] == [TEXT]), piped[1:] if not piped[0] else piped[3][-300:])
    for f, was in before.items(): open(os.path.join(ghd, f), "w").write(was)
before = snapshot()
inline, piped = outcome(before, "pr", "comment", number, "--body", TEXT), outcome(before, "pr", "comment", number, "--body-file", "-", stdin=TEXT)
check("a piped comment is the same as one written on the command line", inline[0] == 0 and inline[:3] == piped[:3], piped)
inline, piped = (outcome(before, "api", f"{API}/issues", "-f", "title=T", "-F", f"labels[]={v}", "-f", "labels[]=cart", stdin="payments") for v in ("payments", "@-"))
check("a list takes piped text for one of its values", inline[0] == 0 and inline[:3] == piped[:3], piped)
twice = outcome(before, "api", f"{API}/issues", "-F", "title=@-", "-F", "body=@-", stdin="Same")
check("two fields can take the same piped text", twice[0] == 0 and (twice[1]["issues"][-1]["title"], twice[1]["issues"][-1]["body"]) == ("Same", "Same"), twice)

describe("Input that is missing or invalid changes nothing")
untouched = outcome(before, "issue", "list")[1]
for what, text in (("no text", ""), ("text that is not JSON", "{"), ("a list", "[]"), ("a list of pairs", '[["title", "x"]]'), ("a bare value", "null")):
    done = [outcome(before, *c, "--input", "-", stdin=text) for c in (("api", f"{API}/pulls"), ("api", PULL, "-X", "PATCH"), ("api", f"{API}/releases"), ("api", RELEASE, "-X", "PATCH"), ("api", ISSUE, "-X", "PATCH"))]
    check(f"{what} given to --input", all(d[0] == 1 and d[1] == untouched and not d[2] for d in done), done)
for f, was in before.items(): open(os.path.join(ghd, f), "w").write(was)
raw = [subprocess.run([sys.executable, GH, *c], cwd=repo, env=dict(ENV, LC_ALL="C", PYTHONIOENCODING=""), capture_output=True, input=b"caf\xe9").returncode
       for c in (("pr", "comment", number, "--body-file", "-"), ("api", PULL, "-X", "PATCH", "-F", "body=@-"), ("api", RELEASE, "-X", "PATCH", "-F", "body=@-"))]
check("text in another encoding, whatever the locale", raw == [1] * 3 and snapshot()["issues.json"] == before["issues.json"], raw)
missing = [outcome(before, *c)[:3] for c in (("api", PULL, "-X", "PATCH", "-F", "body=@" + T + "/none"), ("api", PULL, "-X", "PATCH", "--input", T + "/none"))]
check("a file that does not exist", all(m == (1, untouched, []) for m in missing), missing)
for f, was in before.items(): open(os.path.join(ghd, f), "w").write(was)

# Each command below starts from the same state and has its own copy of it and of the remote, so that they can run at the same time.
start, copies = before["issues.json"], itertools.count()


def alone(*a, stdin=""):
    """(exit code, state, log, branches of the remote, output) after one command, without the times, the hash of a merge and the command as typed."""
    own = os.path.join(T, f"alone-{next(copies)}"); os.makedirs(own); shutil.copytree(remote, own + "/remote.git"); open(own + "/issues.json", "w").write(start)
    p = subprocess.run([sys.executable, GH, *a], cwd=repo, env=dict(ENV, GH_FIXTURE_STATE=own, GH_FIXTURE_REMOTE=own + "/remote.git"), capture_output=True, text=True, input=stdin)
    timeless = lambda x: {k: timeless(v) for k, v in x.items() if k not in TIMES | {"merged_at", "merge_sha", "argv_raw"}} if isinstance(x, dict) else [timeless(v) for v in x] if isinstance(x, list) else x
    lines = open(own + "/calls.log").read().splitlines() if os.path.exists(own + "/calls.log") else []
    refs = subprocess.run(["git", "--git-dir", own + "/remote.git", "for-each-ref", "--format=%(refname) %(tree) %(parent)"], capture_output=True, text=True).stdout
    state = timeless(json.load(open(own + "/issues.json"))); shutil.rmtree(own)
    return p.returncode, state, [timeless(json.loads(l)) for l in lines], refs, p.stdout + p.stderr


def all_alone(commands, stdin=""):
    with concurrent.futures.ThreadPoolExecutor(6) as pool: return list(pool.map(lambda c: alone(*c, stdin=stdin), commands))


def refused(r):
    return r[0] == 1 and (r[1], r[3]) == (unchanged[1], unchanged[3]) and [(l["ok"], l["mutation"]) for l in r[2]] == [(False, False)]


describe("A value attached to its short option is read like a separate one")
note = os.path.join(T, "note"); open(note, "w").write("From a file\n"); open(os.path.join(repo, "=note"), "w").write("From =note\n")
WORDS = ("\n\nStarts with empty lines\n", "-F starts with a hyphen", "-t", "--body=x", "a=b=c", "=starts with an equals sign")
texts = lambda *options: [(o, w) for o in options for w in (WORDS if o == "-b" and options == ("-b",) else WORDS[1::4])]
files = [("-F", note), ("-F", "-"), ("-F", "=note")]
new_issue, new_request = ("issue", "create", "--title", "T"), ("pr", "create", "--title", "T", "--head", "attached", "--base", "dev")
git("branch", "-f", "attached", "HEAD"); git("push", "-q", "origin", "attached")
unchanged = alone("issue", "list")
KEPT = {"-b", "-c", "-t", "-n", "-F"}  # their text must be found in the state afterwards; a label's color and description aren't kept
for command, values in (
        (("issue", "comment", "42"), texts("-b") + files), (("pr", "comment", number), texts("-b") + files),
        (("issue", "edit", "42"), texts("-b", "-t") + files + [("-m", "Gift cards")]), (("pr", "edit", number), texts("-b", "-t") + files + [("-m", "Gift cards"), ("-B", "feat/y")]),
        (("issue", "close", "42"), texts("-c")), (("issue", "reopen", "42"), texts("-c")), (("pr", "close", number), texts("-c")),
        (new_issue, texts("-b") + files), (new_issue[:2] + ("--body", "B"), texts("-t")), (new_issue + ("--body", "B"), [("-m", "Gift cards"), ("-l", "payments,cart"), ("-a", "@me")]),
        (new_request, texts("-b") + files), (new_request[:2] + new_request[4:], texts("-t")), (new_request, [("-m", "Gift cards")]),
        (new_request[:4] + new_request[6:], [("-H", "attached")]), (new_request[:6], [("-B", "feat/y")]),
        (("release", "create", "v9.2.0", "--draft"), texts("-n", "-t") + files), (("release", "edit", "v9.0.0"), texts("-n", "-t") + files),
        (("label", "create", "new"), [("-c", "ff0000"), ("-d", "-f")]),
        (("issue", "list"), [("-s", "all"), ("-m", "Gift cards")]), (("pr", "list"), [("-s", "all"), ("-B", "dev"), ("-H", "piped")]),
        (("run", "list"), [("-b", "feat/x"), ("-c", "0"), ("-s", "failure"), ("-w", "CI"), ("-L", "1")]), (("pr", "view", number, "--json", "title"), [("-q", ".title")])):
    done = all_alone([c for o, v in values for c in ((*command, o, v), (*command, o + v), (*command, f"{o}={v}"))], stdin="From a pipe\n")
    kept = lambda o, v: json.dumps({note: "From a file\n", "-": "From a pipe\n", "=note": "From =note\n"}[v] if o == "-F" else v)
    for n, (o, v) in enumerate(values):
        separate, *attached = done[3 * n:3 * n + 3]
        # "-F=note" names the file "note", as in real gh: an equals sign that belongs to the text needs another one before it
        if v[:1] == "=": attached = attached[1:]
        ok = separate[0] == 0 and all(a == separate for a in attached) and (o not in KEPT or command[0] in ("label", "run") or kept(o, v) in json.dumps(separate[1]))
        it(ok, f"gh {' '.join(command[:2])}: {o}", [v, separate[2:], *(a[2:] for a in attached)], together=True)
first, last = all_alone([("issue", "comment", "42", "-bText"), ("issue", "comment", "-bText", "42")])
check("the option can also come before the number of the issue", first[0] == 0 and first == last, last)
lone, named = all_alone([("issue", "comment", "42", "-F="), ("issue", "comment", "42", "-F", "=")])
check("an equals sign alone is the value", refused(lone) and lone == named and "open =:" in lone[4], lone[2:])

describe("Merging a pull request: switches, and a text that can't be read")
switches = (("-m",), ("-s",), ("-r",), ("-d",), ("-sd",), ("-ds",), ("-s", "-d"), ("-rd",), ("-md",))
methods = ("merge", "squash", "rebase", "merge", "squash", "squash", "squash", "rebase", "merge")
none = os.path.join(T, "none")
bodies = ((), ("-F", note), ("-F" + note,), ("-F-",), ("--body-file", "-"), ("-b", "-s"))
merges = [(b, s, m) for b in bodies for s, m in zip(switches, methods) if b in bodies[:2] or s == ("-sd",)]
done = all_alone([("pr", "merge", *s, *b, number) for b, s, _ in merges], stdin="Text")
for (b, s, method), r in zip(merges, done):
    fields = [l["detail"]["fields"]["method"] for l in r[2] if "detail" in l]
    it(r[0] == 0 and fields == [method] and r[3] != unchanged[3], "merges the way its switches say, with or without a text", [s, b, r[2:]], together=True)
joined, apart = all_alone([("pr", "merge", number, "-sdF", note), ("pr", "merge", number, "-s", "-d", "-F", note)])
check("switches joined to an option that takes a value", joined[0] == 0 and joined == apart, joined[2:])
for r in all_alone([("pr", "merge", number, *s, *b) for b in (("-F", none), ("-F" + none,), ("--body-file", none), ("--body-file=" + none,)) for s in ((), ("-s",), ("-sd",))] + [("pr", "merge", number, "-sdF" + none)]):
    it(refused(r) and f"open {none}: no such file or directory" in r[4], "a missing text file stops the merge before anything changes", r[2:], together=True)

describe("What real gh refuses is refused, and logged")
for what, commands in (("a comment without a body", [()]), ("a comment whose body is empty", [("--body", ""), ("--body-file", "-"), ("-F-",)]), ("a comment whose file is missing", [("-F", none), ("-F" + none,)])):
    done = all_alone([(kind, "comment", n, *c) for kind, n in (("issue", "42"), ("pr", number)) for c in commands])
    check(what, all(refused(r) for r in done), [r[2:] for r in done])
done = all_alone([("issue", "edit", "42", "-F" + none), ("pr", "edit", number, "-F" + none), ("release", "edit", "v9.0.0", "-F" + none), ("release", "create", "v9.2.0", "-F" + none),
                  (*new_issue, "-F" + none), (*new_request, "-F" + none)])
check("a new text whose file is missing", all(refused(r) for r in done), [r[2:] for r in done])
done = all_alone([("api", ISSUE + "/comments", "-X", "POST"), ("api", ISSUE + "/comments", "-f", "body=")])
check("a comment without a body, through the API", all(r[0] == 1 and r[1] == unchanged[1] and [l["ok"] for l in r[2]] == [False] for r in done), [r[2:] for r in done])

describe("The fields of a GET request")
given = str(json.loads(start)["milestones"]["Gift cards"]); one = os.path.join(T, "one"); open(one, "w").write(given)
plain, *others = all_alone([("api", f"{API}/issues", "-X", "GET", *f, "-f", "state=all") for f in (("-F", "milestone=" + given), ("-f", "milestone=" + given), ("-F", "milestone=@" + one), ("-F", "milestone=@-"), ("-Fmilestone=@-",), ("--field=milestone=@-",))], stdin=given)
check("take the text of a file or of standard input", plain[0] == 0 and json.loads(plain[4]) and all((r[0], r[4]) == (0, plain[4]) for r in others), [r[4][:200] for r in others])
closed, piped = all_alone([("api", f"{API}/pulls", "-X", "GET", "-F", "state=" + v) for v in ("all", "@-")], stdin="all")
check("also when they list pull requests", json.loads(closed[4]) and closed[4] == piped[4], piped[4][:200])
raw, absent = all_alone([("api", f"{API}/issues", "-X", "GET", o, "milestone=@" + v) for o, v in (("-f", "-"), ("-F", none))], stdin=given)
check("keep @- as it is with -f", raw[0] == 0 and json.loads(raw[4]) == [], raw[4][:200])
check("stop the request when the file is missing", refused(absent) and f'error parsing "milestone" value: open {none}: no such file' in absent[4], absent[2:])

describe("Running a session, with a scripted stand-in for Claude")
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
check("identical copies of shared guidance are accepted", runner.shared_drift(sk) == [])
open(os.path.join(sk, "b", "shared", "policy.md"), "w").write("drifted\n")
check("a copy that differs is reported", len(runner.shared_drift(sk)) == 1 and "policy.md" in runner.shared_drift(sk)[0])
open(os.path.join(sk, "b", "shared", "policy.md"), "w").write("same\n")
os.makedirs(os.path.join(sk, "_shared_canonical")); open(os.path.join(sk, "_shared_canonical", "policy.md"), "w").write("canon\n")
check("copies that differ from the original are reported", len(runner.shared_drift(sk)) == 1)
shutil.rmtree(os.path.join(sk, "_shared_canonical"))
spec = {"exp": "_selftest", "arm": "t", "scenario": "e6-bulk", "skills": "_selftest", "n": 1, "human": "none", "max_turns": 3, "prompt": "ignored",
        "sessions": [{"prompt": "first", "human": "none"},
                     {"prompt": "second", "human": "none", "before": [{"op": "seed_pr", "head": "feat/pricing-refinements", "base": "dev", "title": "P", "number": 90},
                                                                       {"op": "merge_pr", "number": 90}]},
                     {"prompt": "third", "human": "none"}]}
json.dump([spec], open(os.path.join(T, "spec.json"), "w"))
pf = subprocess.run([sys.executable, os.path.join(SAGE, "runner.py"), os.path.join(T, "spec.json"), "--preflight"], capture_output=True, text=True)
check("the dry check accepts a valid setup", pf.returncode == 0 and "PROBLEM" not in pf.stdout, pf.stdout)
open(os.path.join(sk, "b", "shared", "policy.md"), "w").write("drifted\n")
pf = subprocess.run([sys.executable, os.path.join(SAGE, "runner.py"), os.path.join(T, "spec.json"), "--preflight"], capture_output=True, text=True)
check("the dry check stops when shared guidance differs", pf.returncode == 1 and "shared guidance drift" in pf.stdout, pf.stdout)
# what a dry check reports to whoever started it, and what it leaves behind when something fails
left = os.path.join(T, "left"); os.makedirs(left)
def started(*a):
    r = subprocess.run([sys.executable, *a, "--preflight"], env=dict(os.environ, TMPDIR=left), capture_output=True, text=True); return r.returncode, r.stdout + r.stderr, os.listdir(left)
COMMAND = os.path.join(REPO, "sage")
for how in (["run"], ["compare", "_selftest"]):
    rc, out, _ = started(COMMAND, how[0], *how[1:], *(["_selftest", "s4-ready"] if how[1:] else ["s4-ready", "--skills", "_selftest"]))
    check(f"./sage {how[0]} reports a failed dry check in its exit status", rc == 1 and "PROBLEM" in out, (rc, out))
open(os.path.join(sk, "b", "shared", "policy.md"), "w").write("same\n")
rc, out, now = started(COMMAND, "run", "s4-ready", "--skills", "_selftest")
check("./sage run reports a dry check that passed, and leaves nothing behind", rc == 0 and "PROBLEM" not in out and not now, (rc, out, now))
json.dump([dict(spec, scenario="rv-missing")], open(os.path.join(T, "broken.json"), "w"))
rc, out, now = started(os.path.join(SAGE, "runner.py"), os.path.join(T, "broken.json"))
check("a test project that cannot be built fails the dry check and leaves nothing behind", rc == 1 and "PROBLEM build rv-missing" in out and not now, (rc, out, now))
json.dump({"skills": "_selftest", "probes": [{"id": "x", "scenario": "rv-missing", "est": 0}]}, open(os.path.join(T, "probe.json"), "w"))
rc, out, now = started(os.path.join(SAGE, "probe.py"), os.path.join(T, "probe.json"))
check("the same holds for the dry check of activation requests", rc != 0 and "reviewer-missing.json" in out and not now, (rc, out[-300:], now))
rc, out, now = started(COMMAND, "run", "s4-ready", "--skills", "no-such-version")
check("an unknown version of the skills is refused and leaves nothing behind", rc != 0 and "neither a snapshot" in out and not now, (rc, out, now))
runner.quota_ok = lambda: (True, {})
os.environ.update(PATH=stub_dir + ":" + os.environ["PATH"], STUB_LOG=os.path.join(T, "stub.log"))
rd, status = runner.run_one(spec)
try:
    check("three sessions run to the end", status == "done", status)
    meta = json.load(open(os.path.join(rd, "meta.json")))
    sl = [json.loads(l) for l in open(os.path.join(T, "stub.log"))]
    check("each session starts fresh", [x["resume"] for x in sl] == [False, False, False] and len({x["sid"] for x in sl}) == 3, sl)
    check("each session keeps its transcript", sorted(f for f in os.listdir(rd) if f.startswith("turn-")) == ["turn-1.jsonl", "turn-2.jsonl", "turn-3.jsonl"])
    check("the cost adds up across sessions", abs(meta["cost_usd"] - 0.30) < 1e-9 and [s["cost_usd"] for s in meta["sessions"]] == [0.1, 0.1, 0.1], meta.get("sessions"))
    check("actions between sessions are recorded", [o["op"] for o in meta["before_ops"]] == ["seed_pr", "merge_pr"], meta.get("before_ops"))
    check("the PR is merged before the second session starts", json.load(open(os.path.join(rd, "gh", "issues.json")))["prs"][0]["state"] == "merged")
    check("each turn is linked to its session", [t["session"] for t in meta["turns"]] == [1, 2, 3])
finally:
    shutil.rmtree(os.path.join(H, "runs", "_selftest"), ignore_errors=True)
# a call or a run that fails must not take the rest of the experiment with it
calls = os.path.join(T, "calls"); slow = os.path.join(T, "slow"); os.makedirs(slow)
def claude(*answers):
    """A `claude` that gives these answers in turn, the last one for ever; None: it hangs."""
    if os.path.exists(calls): os.remove(calls)
    with open(os.path.join(slow, "claude"), "w") as f:
        f.write(f"#!{sys.executable}\nimport os, time\nopen({calls!r}, 'a').write('x'); a = {answers!r}; a = a[min(os.path.getsize({calls!r}), len(a)) - 1]\n"
                "time.sleep(60) if a is None else print(a)\n")
    os.chmod(os.path.join(slow, "claude"), 0o755)
def label():
    try: return runner.classify("Shall I close #42?")
    except RuntimeError as e: return e
os.environ["PATH"] = slow + ":" + os.environ["PATH"]; runner.CLASSIFY_TIMEOUT = 10  # enough for the stand-in to start on a busy computer
claude(None, "closure"); got = label()
check("a classifier call that hangs is made again", got == "closure" and os.path.getsize(calls) == 2, got)
claude("", "closure"); got = label()
check("a classifier call that answers nothing is made again", got == "closure" and os.path.getsize(calls) == 2, got)
claude("The agent is waiting for a decision", "closure"); got = label()
check("a classifier call that answers with no label is made again", got == "closure" and os.path.getsize(calls) == 2, got)
import catalog  # noqa: E402
names = [runner.folder(catalog.spec(l, "x", "y", 1)) for l in catalog.ALL]
check("every scenario of the suite has a folder of its own", len(set(names)) == len(names) and os.path.basename(runner.folder(catalog.spec("wave-compact", "x", "y", 1))) == "wave-compact-1", sorted({n for n in names if names.count(n) > 1}))
claude(""); got = label()
check("a classifier that stays silent stops the run instead of giving a label", isinstance(got, RuntimeError) and os.path.getsize(calls) == 3, got)
def experiment(fails):
    """(exit status, runs started, what was said) of four runs, two at a time, of which `fails` raise an error."""
    began, said = [], []
    def one(sp):
        began.append(sp["n"])
        if sp["n"] in fails: raise RuntimeError("no answer")
        return runner.folder(sp), "exists"
    json.dump([dict(spec, exp="_fails", n=n) for n in (1, 2, 3, 4)], open(os.path.join(T, "fails.json"), "w"))
    was = {k: getattr(runner, k) for k in ("run_one", "admit", "reading", "stay_awake", "clock")}; argv = sys.argv
    runner.run_one, runner.admit, runner.reading, runner.stay_awake, runner.clock = one, lambda *a: {}, lambda: None, lambda: None, said.append
    sys.argv = ["runner.py", os.path.join(T, "fails.json"), "--parallel", "2"]
    try: runner.main(); rc = 0
    except SystemExit as e: rc = e.code
    finally:
        sys.argv = argv
        for k, v in was.items(): setattr(runner, k, v)
    return rc, sorted(began), "\n".join(said)
rc, began, said = experiment({1})
check("a run that stops on an error is named, and the others go on", rc == 0 and began == [1, 2, 3, 4] and said.count("STOPPED without a result") == 1, (rc, began, said))
rc, began, said = experiment({1, 2, 3, 4})
check("an experiment whose runs all stop on an error ends at the first wave", rc == 1 and began == [1, 2] and "STOP: every run" in said, (rc, began, said))
shutil.rmtree(sk, ignore_errors=True); shutil.rmtree(T, ignore_errors=True)
finish()

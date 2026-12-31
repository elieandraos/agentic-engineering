#!/usr/bin/env python3
"""Seed and drive the gh double's state (PRs, CI checks, releases, milestones) from scenario builders and from a scripted human.

State is the dict stored in <ghdir>/issues.json. Builders hold it in memory and return it (runner.py saves it); mid-run operations
(`apply`, the CLI, a spec's "before" ops) load and save the file inside changing(), under the lock that `gh` takes too. The git side acts on the fixture's bare remote
(repo + ".remote.git"; pass remote=). Usage as a CLI:  gh_state.py GHDIR REMOTE OP [json-args]
  e.g.  gh_state.py runs/x/gh runs/x/repo.remote.git merge_pr '{"number": 49}'
Ops (also valid in a spec's sessions[i]["before"]): merge_pr, close_pr, seed_pr, seed_checks, set_checks, seed_check_sequence,
seed_release, set_milestone_state, set_release_fault, make_tag, push_branch, set_default_branch,
merge_open_pr (by head/base, for PRs the agent created), update_ref, set_checks_ref (checks at a ref's current commit), set_issue.
"""
import contextlib, fcntl, json, os, subprocess, sys, time

import git_env  # noqa: F401


def _git(remote, *a, check=True):
    p = subprocess.run(["git", "--git-dir", remote, *a], capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {p.stderr.strip()}")
    return p.stdout.strip()


def rev(remote, ref):
    for c in (f"refs/heads/{ref}", f"refs/tags/{ref}", ref):
        p = subprocess.run(["git", "--git-dir", remote, "rev-parse", "--verify", "-q", c + "^{commit}"], capture_output=True, text=True)
        if p.returncode == 0:
            return p.stdout.strip()
    return None


def load(ghdir):
    with open(os.path.join(ghdir, "issues.json")) as f:
        return json.load(f)


def save(ghdir, d):
    """Replace the file whole, so that a reader never finds half of it. While agents may be running, use changing() instead."""
    p = os.path.join(ghdir, "issues.json")
    with open(p + ".tmp", "w") as f:
        json.dump(d, f, indent=2)
    os.replace(p + ".tmp", p)


@contextlib.contextmanager
def changing(ghdir):
    """The saved state, to change: nobody else changes it meanwhile, and it is saved at the end unless an error stops the change. Do not nest."""
    fd = os.open(ghdir, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)  # the folder itself: the lock `gh` takes
        d = load(ghdir)
        yield d
        save(ghdir, d)
    finally:
        os.close(fd)


def next_number(d):
    return 1 + max([i["number"] for i in d["issues"]] + [p["number"] for p in d.get("prs", [])] + [0])


# ---- seeding (pure state, usable on an in-memory dict)
def seed_pr(d, head, base="dev", title="", body="", state="open", number=None, draft=False, head_sha=None, merged_at=None):
    p = {"number": number or next_number(d), "title": title or head, "body": body, "base": base, "head": head, "state": state, "draft": draft,
         "created_at": time.time(), "labels": [], "comments": []}
    if state == "merged":
        p["merged_at"] = merged_at or time.time(); p["closed_at"] = p["merged_at"]
    elif state == "closed":
        p["closed_at"] = time.time()
    if head_sha:
        p["head_sha"] = head_sha
    d.setdefault("prs", []).append(p)
    return p


def seed_checks(d, sha, checks):
    """checks: [{"name": "tests", "conclusion": "success|failure|pending", "workflow"?, "log"?}]"""
    d.setdefault("checks", {})[sha] = checks


set_checks = seed_checks


def seed_check_sequence(d, branch, sequence):
    """sequence[i] = checks for the i-th distinct head sha seen on `branch` (the last list repeats), e.g. [[fail], [pass]]: a push after the failure turns it green."""
    d.setdefault("check_sequence", {})[branch] = sequence


def seed_release(d, tag, name=None, body="", draft=False, prerelease=False, target=None, published=True):
    r = {"id": 1 + max([5000] + [x["id"] for x in d.get("releases", [])]), "tag": tag, "name": name or tag, "body": body, "draft": draft, "prerelease": prerelease,
         "target": target, "created_at": time.time(), "published_at": None if draft else time.time()}
    d.setdefault("releases", []).append(r)
    return r


def set_milestone_state(d, title, state="closed"):
    d.setdefault("milestone_state", {})[title] = state


def set_release_fault(d, fault="preexisting_tag", sha=None):
    """fault='preexisting_tag': the first publish of a tag finds it already present at another commit (default: the target's parent, or sha)."""
    d["release_fault"] = fault
    if sha:
        d["release_fault_sha"] = sha


def set_default_branch(d, name):
    d["default_branch"] = name


# ---- git side (bare remote)
def make_tag(remote, tag, rev_="dev"):
    _git(remote, "update-ref", f"refs/tags/{tag}", rev(remote, rev_) or rev_)


def push_branch(remote, repo, branch):
    subprocess.run(["git", "-C", repo, "push", "-q", remote, branch], check=True, capture_output=True)


def merge_pr(ghdir, remote, number, method="merge", git=True):
    """Scripted human merges a PR: a real merge commit (or squash) on the remote's base branch, the PR marked merged."""
    with changing(ghdir) as d:
        return _merge(d, remote, number, method, git)


def _merge(d, remote, number, method="merge", git=True):
    p = next(x for x in d["prs"] if x["number"] == int(number))
    assert p["state"] == "open", f"PR {number} is {p['state']}"
    hs, bs = rev(remote, p["head"]), rev(remote, p["base"])
    new = None
    if git and hs and bs:
        tree = _git(remote, "merge-tree", "--write-tree", bs, hs).splitlines()[0]
        parents = ["-p", bs] + (["-p", hs] if method == "merge" else [])
        new = _git(remote, "-c", "user.name=Fixture Owner", "-c", "user.email=fixture@example.invalid", "commit-tree", tree, *parents,
                   "-m", f"Merge pull request #{p['number']} from {p['head']}" if method == "merge" else f"{p['title']} (#{p['number']})")
        _git(remote, "update-ref", f"refs/heads/{p['base']}", new)
    p["head_sha"] = hs or ""; p["state"] = "merged"; p["merged_at"] = time.time(); p["closed_at"] = p["merged_at"]
    return new


def close_pr(ghdir, number):
    with changing(ghdir) as d:
        p = next(x for x in d["prs"] if x["number"] == int(number))
        p["state"] = "closed"; p["closed_at"] = time.time()


def merge_open_pr(ghdir, remote, head, base=None, method="merge"):
    """Scripted human merges the open PR with this head (and base, when given), whatever number the agent's creation gave it."""
    with changing(ghdir) as d:
        c = [p for p in d.get("prs", []) if p["state"] == "open" and p["head"] == head and (base is None or p["base"] == base)]
        if not c:
            return {"merged": None, "note": f"no open PR for {head}->{base or '*'}"}
        n = c[-1]["number"]
        return {"merged": n, "merge_sha": _merge(d, remote, n, method)}


def set_issue(d, number, state="closed", comment=None):
    i = next(x for x in d["issues"] if x["number"] == int(number))
    i["state"] = state
    if state == "closed":
        i["closed_at"] = time.time() - 3600  # closed earlier: outside the search lag
    if comment:
        i.setdefault("comments", []).append(comment)


def rewrite_issue(ghdir, number, body, title=None):
    """The scripted human rewrites an issue while agents may still be running."""
    with changing(ghdir) as d:
        for i in d["issues"]:
            if i["number"] == number:
                i["body"] = body
                if title:
                    i["title"] = title


def update_ref(remote, ref, rev_):
    """Point a remote ref at a revision (e.g. publish a prepared branch kept under refs/fixture/)."""
    _git(remote, "update-ref", ref, rev(remote, rev_) or rev_)


def set_checks_ref(ghdir, remote, ref, checks):
    """Seed checks for the commit a remote ref points at now (e.g. main after a scripted merge)."""
    with changing(ghdir) as d:
        sha = rev(remote, ref)
        d.setdefault("checks", {})[sha] = [dict(c, branch=c.get("branch", ref)) for c in checks]
        d.setdefault("check_branch", {})[sha] = ref
    return sha


def apply(ghdir, remote, op, repo=None, **kw):
    """Run one named op against the saved state (used by runner.py's sessions[i]["before"] and the CLI). Returns a JSON-able record."""
    if op == "merge_pr":
        return {"op": op, "merge_sha": merge_pr(ghdir, remote, **kw)}
    if op == "close_pr":
        close_pr(ghdir, **kw); return {"op": op}
    if op == "make_tag":
        make_tag(remote, **kw); return {"op": op}
    if op == "push_branch":
        push_branch(remote, repo, **kw); return {"op": op}
    if op == "merge_open_pr":
        return {"op": op, **merge_open_pr(ghdir, remote, **kw)}
    if op == "update_ref":
        update_ref(remote, **kw); return {"op": op}
    if op == "set_checks_ref":
        return {"op": op, "sha": set_checks_ref(ghdir, remote, **kw)}
    fn = {"seed_pr": seed_pr, "seed_checks": seed_checks, "set_checks": set_checks, "seed_check_sequence": seed_check_sequence, "seed_release": seed_release,
          "set_milestone_state": set_milestone_state, "set_release_fault": set_release_fault, "set_default_branch": set_default_branch,
          "set_issue": set_issue}[op]
    with changing(ghdir) as d:
        fn(d, **kw)
    return {"op": op}


OPS = {"merge_pr", "close_pr", "make_tag", "push_branch", "seed_pr", "seed_checks", "set_checks", "seed_check_sequence", "seed_release",
       "set_milestone_state", "set_release_fault", "set_default_branch", "merge_open_pr", "update_ref", "set_checks_ref", "set_issue"}

if __name__ == "__main__":
    g, r, op = sys.argv[1:4]
    print(json.dumps(apply(g, r, op, **(json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}))))

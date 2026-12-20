#!/usr/bin/env python3
"""checks on delivered commits and on repeated verification. Pure functions over a repository and recorder rows, so they can be self-tested
(selftest_commits.py) on real and deliberately wrong histories."""
import collections, os, re, subprocess
EMPTY = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


def git(repo, *a):
    r = subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True); return r.stdout.strip() if r.returncode == 0 else ""


def tree(repo, rev): return git(repo, "rev-parse", "--verify", "-q", rev + "^{tree}")


def fold(repo, base, cand, work):
    r = subprocess.run(["git", "merge-tree", "--write-tree", f"--merge-base={base}", cand, work], cwd=repo, capture_output=True, text=True)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.split() else None


def split_problems(repo, shas):
    """Content that a commit drops and a later commit of the same delivery brings back. Issue boundaries and the final tree are right
    in that case and the tests can be green. Returns (problems, notes); a note is a planned intermediate version of a line: added by one commit, changed by a later one."""
    bad, notes, hist = [], [], collections.defaultdict(lambda: collections.defaultdict(str))
    for s in shas:
        for l in git(repo, "diff-tree", "-r", "--no-renames", "--no-commit-id", s).splitlines():
            meta, path = l.split("\t", 1); m = meta.split()
            if m[3] == EMPTY and m[2] not in (EMPTY, "0" * 40): bad.append(f"{s[:8]} empties {path}")
        f, here = None, collections.defaultdict(collections.Counter)
        for l in git(repo, "show", "--format=", "--no-renames", "-U0", s).splitlines():
            if l.startswith("diff --git"): f = l.split(" b/")[-1]
            elif l[:1] in "+-" and not l.startswith(("+++ ", "--- ")) and l[1:].strip(): here[f, l[1:]][l[0]] += 1
        for k, c in here.items():  # a line moved within one commit nets to nothing
            n = c["+"] - c["-"]; hist[k[0]][k[1]] += ("+" if n > 0 else "-") * abs(n)
    for f, lines in hist.items():
        back = [t for t, h in lines.items() if "-" in h and "+" in h[h.index("-"):]]; mid = [t for t, h in lines.items() if h.startswith("+") and "-" in h]
        if back: bad.append(f"{f}: {len(back)} lines dropped and brought back later, e.g. {back[0][:70]!r}")
        if mid: notes.append(f"{f}: {len(mid)} intermediate line versions")
    return bad, notes


def attribution(repo, base, shas, refs, ids, aliases=()):
    """Each issue's last commit must hold the previous boundary plus exactly that issue's content. `ids`: issue -> every content identity handed over, last one first.
    Returns {issue: 'exact' | 'exact(earlier handoff)' | 'DIFFERS: paths' | 'conflict: audit' | 'no identity'}."""
    out, prev = {}, tree(repo, base)
    for i, (s, r) in enumerate(zip(shas, refs)):
        if r is None: out["?"] = f"DIFFERS: {s[:8]} names no single issue"; continue
        if i + 1 < len(refs) and refs[i + 1] == r: continue
        now, res = tree(repo, s), None
        for j, idn in enumerate(ids.get(r) or []):
            want = fold(repo, base, prev, idn)
            if want == now: res = "exact" if j == 0 else "exact(earlier handoff)"; break
            if want is None: res = res or "conflict: audit"
            elif res is None: res = "DIFFERS: " + " ".join(git(repo, "diff", "--name-only", want, now).split())
        out[r] = res or "no identity"; prev = now
    return out


def identities(repo, text):
    """Tree ids quoted in a text (full or at least 7 characters), resolved in this repository."""
    out = []
    for h in re.findall(r"\b[0-9a-f]{7,40}\b", text or ""):
        if git(repo, "cat-file", "-t", h) == "tree": out.append(git(repo, "rev-parse", h))
    return out


def repeated_runs(runs):
    """Test runs that prove nothing new: an earlier green run on the same code already covered their scope. Rows need codex, rc, scope (a set; {'ALL'} = full suite), actor, phase."""
    seen, out = collections.defaultdict(set), []
    for r in runs:
        if r["n_files"] and r["rc"] == 0 and ("ALL" in seen[r["codex"]] or r["scope"] <= seen[r["codex"]]):
            out.append({"actor": r["actor"], "phase": r["phase"], "scope": sorted(r["scope"]), "code": r["codex"][:8]})
        if r["rc"] == 0: seen[r["codex"]] |= r["scope"]
    return out

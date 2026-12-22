"""Starting agent runs: which skills, which scenarios, and handing the schedule to the runner or the activation probes."""
import json, os, re, shutil, subprocess, sys, tempfile

from paths import ENGINE, H, REPO
import activation as A, contracts, runner


def take(args, flag, n=1, default=None):
    if flag not in args:
        return default
    i = args.index(flag); v = args[i + 1:i + 1 + n]; del args[i:i + 1 + n]
    return v if n > 1 else v[0] if n else True


def snapshot(name):
    """A stored copy of skills/: an existing snapshot, a Git ref, or (None) the working tree, named by its content."""
    if name and os.path.isdir(os.path.join(H, "skills", name)):
        return name
    tmp = tempfile.mkdtemp(prefix="skills-")
    try:
        if name:
            p = subprocess.run(["git", "archive", name, "skills"], cwd=REPO, capture_output=True)
            if p.returncode:
                raise SystemExit(f"{name}: neither a snapshot in {H}/skills nor a Git ref")
            subprocess.run(["tar", "-x", "-C", tmp], input=p.stdout, check=True)
        else:
            shutil.copytree(os.path.join(REPO, "skills"), os.path.join(tmp, "skills"))
        out = (re.sub(r"[^\w.-]", "-", name) + "-" if name else "wt-") + runner.skills_hash(os.path.join(tmp, "skills"))[:8]
        dst = os.path.join(H, "skills", out)
        if not os.path.isdir(dst):
            shutil.move(os.path.join(tmp, "skills"), dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def select(queries):
    out = []
    for q in queries:
        ls = contracts.labels(q)
        if not ls:
            raise SystemExit(f"nothing matches {q!r}; see ./sage list")
        out += ls
    return list(dict.fromkeys(out))


def campaign(specs, preflight=False, parallel=None):
    """Save the schedule, then hand it to the runner, which waits at the usage ceilings and skips finished runs."""
    p = os.path.join(H, "results", f"schedule-{specs[0]['exp']}.json")
    json.dump(specs, open(p if not preflight else p + ".preflight", "w"), indent=1)
    cmd = [sys.executable, "-B", "-u", os.path.join(ENGINE, "runner.py"), p + (".preflight" if preflight else "")] + (["--preflight"] if preflight else []) + (["--parallel", parallel] if parallel else [])
    print("Dry check of the test projects. No AI model is called." if preflight else "Agent-behaviour experiment: real Claude sessions on your account.")
    print(f"{len(specs)} runs, estimated ${sum(s.get('cost_est', 0) for s in specs):.1f} modeled", flush=True)
    return subprocess.run(cmd).returncode


def activation(a):
    """Natural requests against the skills they should load; a probe stops as soon as its question is settled."""
    lo, hi = map(int, take(a, "--n", 2, ["1", "1"])); exp = take(a, "--exp", 1, "activation"); pre = bool(take(a, "--preflight", 0)); arm = take(a, "--skills")
    ids = a or list(A.ALL); bad = [i for i in ids if i not in A.ALL]
    if bad:
        raise SystemExit(f"no activation scenario named {', '.join(bad)}; see ./sage list activation")
    if not os.environ.get("LARAVEL_BOOST_SKILLS"):
        out = [i for i in ids if A.ALL[i]["scenario"] == "laravel"]; ids = [i for i in ids if i not in out]
        if out:
            print(f"NOT RUN, LARAVEL_BOOST_SKILLS is not set: {', '.join(out)}", flush=True)
        if not ids:
            return 1
    arm = snapshot(arm); p = os.path.join(H, "results", f"activation-{exp}.json")
    json.dump({"skills": arm, "probes": [dict(A.ALL[i], id=i, n=n, exp=exp) for n in range(lo, hi + 1) for i in ids]}, open(p, "w"), indent=1)
    print("Dry check of the test projects. No AI model is called." if pre else "Agent-behaviour experiment: real Claude sessions on your account.", flush=True)
    rc = subprocess.run([sys.executable, "-B", "-u", os.path.join(ENGINE, "probe.py"), p] + (["--preflight"] if pre else [])).returncode
    if rc or pre:
        return rc
    flags = 0
    for i in ids:
        got = []
        for n in range(lo, hi + 1):
            m = os.path.join(H, "runs", exp, arm, f"{i}-{n}", "meta.json")
            got.append(A.verdict(json.load(open(m))) if os.path.exists(m) else (None, "not run"))
        odd = [f"{i}-{n}: {seen}" for n, (ok, seen) in enumerate(got, lo) if not ok]; flags += len(odd)
        print(f"  {i:16} {sum(ok is True for ok, _ in got)} of {len(got)}" + (f"  {'; '.join(odd)}" if odd else ""))
    return bool(flags)

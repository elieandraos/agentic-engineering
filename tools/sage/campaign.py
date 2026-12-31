"""Starting agent runs: which skills, which scenarios, and handing the schedule to the runner or the activation probes."""
import glob, json, os, re, shutil, signal, subprocess, sys, tempfile

from paths import H, REPO, SAGE
import activation as A, contracts, git_env, runner, ui


def take(args, flag, n=1, default=None):
    if flag not in args:
        return default
    i = args.index(flag); v = args[i + 1:i + 1 + n]; del args[i:i + 1 + n]
    if len(v) < n or flag == "--n" and not all(x.isdigit() for x in v):
        raise SystemExit(f"{flag} needs " + ("two numbers, such as --n 1 3" if flag == "--n" else "a value"))
    return v if n > 1 else v[0] if n else True


def snapshot(name):
    """A stored copy of skills/: an existing snapshot, a Git ref, or (None) the working tree, named by its content."""
    if name and os.path.isdir(os.path.join(H, "skills", name)):
        if why := runner.altered(name): raise SystemExit(why)
        return name
    tmp = tempfile.mkdtemp(prefix="skills-")
    try:
        if name:
            p = subprocess.run(["git", "archive", name, "skills"], cwd=REPO, env=git_env.given(), capture_output=True)
            if p.returncode:
                raise SystemExit(f"{name}: neither a snapshot in {H}/skills nor a Git ref")
            subprocess.run(["tar", "-x", "-C", tmp], input=p.stdout, check=True)
        else:
            shutil.copytree(os.path.join(REPO, "skills"), os.path.join(tmp, "skills"))
        made = runner.skills_hash(os.path.join(tmp, "skills")); out = (re.sub(r"[^\w.-]", "-", name) + "-" if name else "wt-") + made[:8]
        dst = os.path.join(H, "skills", out)
        if not os.path.isdir(dst):
            shutil.move(os.path.join(tmp, "skills"), dst)
        if why := runner.altered(out, made): raise SystemExit(why)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def against(arm):
    """How a stored snapshot compares with the skills in the working tree. Testing another version is fine; not noticing it is not."""
    a, b = os.path.join(H, "skills", arm), os.path.join(REPO, "skills"); files = lambda r: {os.path.relpath(p, r): open(p, "rb").read() for p in glob.glob(r + "/[!_]*/**/*", recursive=True) if os.path.isfile(p)}
    a, b = files(a), files(b); odd = sorted(f for f in {*a, *b} if a.get(f) != b.get(f))
    return ui.good("the same skills") if not odd else ui.warn(f"DIFFERENT skills: {ui.count(len(odd), 'file')} not as in {arm}") + f" ({', '.join(odd[:3])}{f' and {len(odd) - 3} more' if len(odd) > 3 else ''})"


def working_tree(arms):
    """The line that says so before a run, for every version that isn't the working tree itself."""
    return [("Working tree" + (f" / {arm}" if len(arms) > 1 else ""), against(arm)) for arm in arms]


def select(queries):
    out = []
    for q in queries:
        ls = contracts.labels(q)
        if not ls:
            raise SystemExit(f"nothing matches {q!r}; see ./sage list")
        out += ls
    return list(dict.fromkeys(out))


def start(title, preflight, about, rows, idle=False):
    """Say what is about to happen, who does it and where it goes, before anything starts. `idle`: every run exists, so no session will start."""
    if idle and not preflight: ui.title(title, "recorded", about="Every one of these runs already exists, so nothing starts and no AI model is called.")
    elif preflight: ui.title(title + " --preflight", "deterministic", about="Builds and checks the test projects.")
    else: ui.title(title, "live", runner.MODEL, about)
    ui.say(); ui.facts(*rows); ui.say()


def child(cmd):
    """Run the runner or the probes in their own process. An interruption is passed on, and they get a moment to end their sessions."""
    p = subprocess.Popen(cmd, env=git_env.given())
    try:
        rc = p.wait()
        if rc == 130: raise KeyboardInterrupt  # it was interrupted, and this process was not: a job started in the background ignores Ctrl-C
        return rc
    except KeyboardInterrupt:
        if p.poll() is not None: raise
        p.send_signal(signal.SIGINT)
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill()
        raise


def unused(exp):
    """A name for a fresh experiment that no earlier one has: EXP-2, EXP-3 and so on."""
    n = 2
    while glob.glob(os.path.join(H, "runs", f"{exp}-{n}")) or glob.glob(os.path.join(H, "results", f"*-{exp}-{n}.json")): n += 1
    return f"{exp}-{n}"


def cut_short(runs, again, command, exp):
    """After an interruption: what is kept, what has a folder but no result, and how to go on without touching either.
    `runs`: (folder, the name that selects it, version of the skills, repetition)."""
    done = [r for r in runs if os.path.exists(os.path.join(r[0], "meta.json"))]; cut = [r for r in runs if os.path.isdir(r[0]) and r not in done]
    ui.say(); ui.say(f"  {ui.label('stopped')}  {len(done)} of {ui.count(len(runs), 'run')} finished" + ("; their results are kept." if done else ".")); ui.say()
    rows = [(again, "start the runs that have not begun", "ai")] if len(done) + len(cut) < len(runs) else []
    if cut:
        ui.text(f"{ui.count(len(cut), 'run')} cut short, without a result. What was saved so far stays here, and may be the only copy:", paint=ui.warn)
        for folder, *_ in cut: ui.say("    " + ui.home(folder))
        ui.say(); ui.text("./sage resume skips these runs, because their folders exist. To run them again, start a fresh experiment under a new name; it leaves these folders as they are."); ui.say()
        new = unused(exp)
        for arm in dict.fromkeys(r[2] for r in cut):
            mine = [r for r in cut if r[2] == arm]; ns = [r[3] for r in mine]
            rows.append((" ".join([command, *dict.fromkeys(r[1] for r in mine), "--skills", arm, *(["--n", str(min(ns)), str(max(ns))] if set(ns) != {1} else []), "--exp", new]), "run them again in a fresh experiment", "ai"))
    if rows: ui.commands(*rows); ui.say()


def campaign(specs, preflight=False, parallel=None, title="run", versions=()):
    """Save the schedule, then hand it to the runner, which waits at the usage ceilings and skips finished runs."""
    exp = specs[0]["exp"]; p = os.path.join(H, "results", f"schedule-{exp}.json"); names = list(dict.fromkeys(s.get("contract_label") or s["label"] for s in specs))
    json.dump(specs, open(p if not preflight else p + ".preflight", "w"), indent=1)
    cmd = [sys.executable, "-B", "-u", os.path.join(SAGE, "runner.py"), p + (".preflight" if preflight else "")] + (["--preflight"] if preflight else []) + (["--parallel", parallel] if parallel else [])
    folders = [runner.folder(s) for s in specs]; there = sum(map(os.path.exists, folders))
    start(title, preflight, "Real Claude sessions on your account.",
          [("Experiment", exp), ("Skills", " and ".join(versions or dict.fromkeys(s["skills"] for s in specs))), *working_tree([a for a in dict.fromkeys(s["skills"] for s in specs) if f"{a} (the working tree)" not in versions]), ("Scenarios", ", ".join(names)),
           ("Runs", str(len(specs)) + (f", {there} already there and skipped" if there else "") + ("" if preflight else f", {parallel or runner.PARALLEL} at a time")),
           *([] if preflight else [("Estimate", f"${sum(s.get('cost_est', 0) for s, d in zip(specs, folders) if not os.path.exists(d)):.1f} modeled, for planning only"),
                                   ("Limits", f"waits at {runner.LIMITS['five_hour']:.0%} of the 5-hour and {runner.LIMITS['seven_day']:.0%} of the weekly usage"),
                                   ("Results", ui.home(os.path.join(H, "runs", exp)))])], there == len(specs))
    try: return child(cmd)
    except KeyboardInterrupt:
        if preflight: raise
        cut_short([(d, x.get("contract_label") or x["label"], x["arm"], x["n"]) for d, x in zip(folders, specs)], f"./sage resume {exp}", "./sage run", exp); raise SystemExit(130)


def activation(a):
    """Natural requests against the skills they should load; a probe stops as soon as its question is settled."""
    lo, hi = map(int, take(a, "--n", 2, ["1", "1"])); exp = take(a, "--exp", 1, "activation"); pre = bool(take(a, "--preflight", 0)); arm = take(a, "--skills")
    ids = a or list(A.ALL); bad = [i for i in ids if i not in A.ALL]
    if bad:
        raise SystemExit(f"no activation scenario named {', '.join(bad)}; see ./sage list activation")
    if not os.environ.get("LARAVEL_BOOST_SKILLS"):
        out = [i for i in ids if A.ALL[i]["scenario"] == "laravel"]; ids = [i for i in ids if i not in out]
        if out:
            ui.say(); ui.text(f"NOT RUN, LARAVEL_BOOST_SKILLS is not set: {', '.join(out)}", paint=ui.warn)
        if not ids:
            return 1
    named, arm = arm, snapshot(arm); p = os.path.join(H, "results", f"activation-{exp}.json")
    json.dump({"skills": arm, "probes": [dict(A.ALL[i], id=i, n=n, exp=exp) for n in range(lo, hi + 1) for i in ids]}, open(p, "w"), indent=1)
    folders = [os.path.join(H, "runs", exp, arm, f"{i}-{n}") for n in range(lo, hi + 1) for i in ids]
    start("activation", pre, "Everyday requests to real Claude sessions on your account. Each stops as soon as its question is settled.",
          [("Experiment", exp), ("Skills", arm), *working_tree([arm] if named else []), ("Requests", f"{len(folders)}" + ("" if pre else f", {runner.PARALLEL} at a time")), *([] if pre else [("Results", ui.home(os.path.join(H, "runs", exp, arm)))])], all(map(os.path.exists, folders)))
    try: rc = child([sys.executable, "-B", "-u", os.path.join(SAGE, "probe.py"), p] + (["--preflight"] if pre else []))
    except KeyboardInterrupt:
        if pre: raise
        again = ["./sage activation", *ids, "--skills", arm, *(["--n", str(lo), str(hi)] if (lo, hi) != (1, 1) else []), "--exp", exp]
        cut_short([(d, i, arm, n) for d, (n, i) in zip(folders, ((n, i) for n in range(lo, hi + 1) for i in ids))], " ".join(again), "./sage activation", exp); raise SystemExit(130)
    if rc or pre:
        return rc
    flags = 0; ui.section("Did each request load the right skills?"); ui.say()
    for i in ids:
        got = []
        for n in range(lo, hi + 1):
            m = os.path.join(H, "runs", exp, arm, f"{i}-{n}", "meta.json")
            meta = json.load(open(m)) if os.path.exists(m) else None; why = "not run" if meta is None else runner.drifted(meta, arm)
            got.append((None, why) if why else A.verdict(meta))
        odd = [f"{i}-{n}: {seen}" for n, (ok, seen) in enumerate(got, lo) if not ok]; flags += len(odd); yes = sum(ok is True for ok, _ in got)
        sign, paint = (ui.NO, ui.bad) if any(ok is False for ok, _ in got) else (ui.OLD, ui.warn) if odd else (ui.YES, ui.good)
        ui.item(paint(sign), f"\"{A.ALL[i]['prompt']}\"", paint(f"{yes} of {len(got)}"), "; ".join(odd) or i, paint=str if sign == ui.OLD else paint)
    ui.say(); return bool(flags)

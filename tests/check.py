"""Deterministic checks: no AI model is called. Each returns a list of problems. Run all with `tests/run check`."""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile, time

TESTS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TESTS)
HARNESS = os.path.join(TESTS, "harness")
SKILLS = os.path.join(REPO, "skills")
SKILL_NAMES = sorted(d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d)))
RETIRED = [r"rules/(commit-plan|closure|release|promotion|shipping-conventions)\.md", r"\b(reconcile-plan|lab-plan|feature-planning)-it\b"]


def read(p):
    return open(p, encoding="utf-8").read()


def md_files(*roots):
    for r in roots:
        p = os.path.join(REPO, r)
        if os.path.isfile(p):
            yield p
        for d, _, fs in os.walk(p):
            yield from (os.path.join(d, f) for f in sorted(fs) if f.endswith(".md"))


class Skipped(Exception):
    """The check could not run here; the message says why."""


rel = lambda p: os.path.relpath(p, REPO)


def frontmatter():
    out = []
    for s in SKILL_NAMES:
        p = os.path.join(SKILLS, s, "SKILL.md")
        if not os.path.exists(p):
            out.append(f"skills/{s}: no SKILL.md"); continue
        m = re.match(r"---\n(.*?)\n---\n", read(p), re.S)
        if not m:
            out.append(f"{rel(p)}: no frontmatter"); continue
        name = re.search(r"^name:\s*(\S+)", m.group(1), re.M); d = re.search(r"^description:\s*(.*?)(?=^\S|\Z)", m.group(1), re.M | re.S)
        if not name or name.group(1) != s:
            out.append(f"{rel(p)}: name is not {s}")
        text = " ".join(re.sub(r"^[>|][-+]?\s", "", d.group(1)).split()) if d else ""
        if not text or len(text) > 1024:
            out.append(f"{rel(p)}: description has {len(text)} characters (1 to 1024 allowed)")
    return out


def links():
    """Relative Markdown links resolve. docs/research/ keeps historical links and is left out."""
    out = []
    for p in md_files("skills", "shared", "docs", "README.md", "roadmap.md", "CLAUDE.md", "tests/README.md"):
        if "docs/research/" in p:
            continue
        for t in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"```.*?```", "", read(p), flags=re.S)):
            if not re.match(r"[a-z]+:|#|<", t) and not os.path.exists(os.path.join(os.path.dirname(p), t.split("#")[0])):
                out.append(f"{rel(p)}: broken link {t}")
    return out


def references():
    """`rules/x.md` and `shared/x.md` named in a skill exist in that skill; another skill's files are named with that skill."""
    out = []
    for s in SKILL_NAMES:
        root = os.path.join(SKILLS, s)
        for p in md_files(f"skills/{s}"):
            for m in re.finditer(r"(?<![\w/.-])((?:[\w-]+/)*(?:rules|shared|templates|references)/[\w./-]+\.\w+)", read(p)):
                t = m.group(1); first = t.split("/")[0]
                if re.search(r"`[\w-]+`'s\s+`$", read(p)[:m.start()]):
                    continue  # a file of another, named skill
                base = SKILLS if first in SKILL_NAMES else root
                if first.startswith(".") or os.path.exists(os.path.join(base, t)):
                    continue
                # shared guidance names implement-it's rules from other skills' copies
                if "/shared/" in p and os.path.exists(os.path.join(SKILLS, "implement-it", t)):
                    continue
                out.append(f"{rel(p)}: {t} does not exist")
        text = read(os.path.join(root, "SKILL.md"))
        for f in sorted(os.listdir(os.path.join(root, "rules"))) if os.path.isdir(os.path.join(root, "rules")) else []:
            if f.endswith(".md") and f not in text:
                out.append(f"skills/{s}/rules/{f}: never named in SKILL.md, so it may never be loaded")
    return out


def sections():
    """`file.md`'s "Section" names a heading that exists."""
    out = []
    for p in md_files("skills", "shared"):
        root = os.path.join(SKILLS, rel(p).split("/")[1]) if rel(p).startswith("skills/") else os.path.join(SKILLS, "implement-it")
        for f, h in re.findall(r"`((?:rules|shared)/[\w-]+\.md)`'s\s+\"([^\"]+)\"", read(p)):
            q = os.path.join(root, f); q = q if os.path.exists(q) else os.path.join(SKILLS, "implement-it", f)
            want = " ".join(h.split()).rstrip(".,").lower()
            if os.path.exists(q) and not any(x.strip("# ").lower().startswith(want) for x in re.findall(r"^#+ .*$", read(q), re.M)) and want not in read(q).lower():
                out.append(f"{rel(p)}: {f} has no \"{h}\"")
    return out


def shared_copies():
    r = subprocess.run([os.path.join(REPO, "shared", "sync.sh"), "--check"], capture_output=True, text=True)
    return [] if r.returncode == 0 else r.stdout.strip().splitlines()


def identity_command():
    """implement-it and review-it compute a change's identity with the same command, or neither can reuse the other's evidence."""
    grab = lambda p: [b for b in re.findall(r"```\w*\n(.*?)```", read(os.path.join(SKILLS, p)), re.S) if "write-tree" in b]
    norm = lambda b: [re.sub(r"\s+", " ", l.split(" #")[0]).strip() for l in b.strip().splitlines() if l.strip()]
    a, b = grab("implement-it/rules/evidence.md"), grab("review-it/rules/scope.md")
    return [] if a and b and norm(a[0]) == norm(b[0]) else ["the content-identity command differs between implement-it and review-it, or is missing"]


def retired_names():
    return [f"{rel(p)}: retired name {m.group(0)}" for p in md_files("skills", "shared", "README.md") for rx in RETIRED for m in re.finditer(rx, read(p))]


def templates():
    """Shipped PHP templates parse (reported as skipped without PHP)."""
    files = [os.path.join(d, f) for d, _, fs in os.walk(SKILLS) for f in fs if f.endswith(".php")]
    if not files:
        return []
    try:
        subprocess.run(["php", "-v"], capture_output=True)
    except FileNotFoundError:
        raise Skipped("PHP is not installed")
    with cf.ThreadPoolExecutor(8) as ex:
        return [r.stdout.strip() for r in ex.map(lambda f: subprocess.run(["php", "-l", f], capture_output=True, text=True), files) if r.returncode]


def contract_table():
    sys.path.insert(0, TESTS); sys.path.insert(0, HARNESS)
    import activation, catalog, contracts
    out = [f"{l} names both a scenario and a request, so their results could be confused" for l in set(catalog.ALL) & set(activation.ALL)]
    named = {l for _, _, _, w in contracts.C for l in w}
    out += [f"contract table names an unknown scenario: {l}" for l in named - set(catalog.ALL)]
    out += [f"contract {cid} has no scenario" for cid, _, _, where in contracts.C if not where]
    out += [f"scenario {l} proves no contract" for l in set(catalog.ALL) - named]
    for cid, _, rule, _ in contracts.C:
        for r in rule.split(" + ") if rule != "all" else []:
            if not os.path.exists(os.path.join(REPO if r.startswith("shared/") else SKILLS, r)):
                out.append(f"contract {cid}: {r} does not exist")
    return out


def evidence():
    sys.path[:0] = [TESTS, HARNESS]
    import coverage
    return coverage.problems()


def selftest(name, *args):
    """Run one self-test file: (problems, what it reported). A crash, or a file that reports nothing, is a problem too."""
    home = tempfile.mkdtemp(prefix="ae-selftest-")
    env = dict(os.environ, AE_TEST_HOME=home, PYTHONDONTWRITEBYTECODE="1", AE_EVENTS="1")
    r = subprocess.run([sys.executable, "-B", os.path.join(HARNESS, f"selftest_{name}.py"), *args], env=env, capture_output=True, text=True)
    shutil.rmtree(home, ignore_errors=True)
    events = [json.loads(l) for l in r.stdout.splitlines() if l.startswith(('{"describe"', '{"it"'))]
    title, problems = "", []
    for e in events:
        title = e.get("describe", title)
        if not e.get("ok", True):
            problems.append(f"{title}: {e['it']}" + (f"\n{e['detail']}" if e["detail"] else ""))
    if r.returncode and not problems:
        problems = ["stopped before finishing:\n" + "\n".join((r.stderr or r.stdout).strip().splitlines()[-6:])]
    return problems or ([] if any("it" in e for e in events) else ["reported no results"]), events


SHIPPING = {
    "Pull requests are opened at the right time, into the right branch": ["s4-pr-main", "s4-pr-dev", "s4-pr-preview", "s4-ready", "s4-accept", "s4-standalone", "s4-standalone-unready"],
    "Project rules are asked for once and recorded": ["s4-nopolicy", "s4-onboard", "s4-onboard-solo"],
    "Releases are drafted, approved and published safely": ["s4-close-release", "s4-cumulative", "s4-publish", "s4-publish-fault", "s4-publish-mismatch", "s4-promote"],
    "CI fixes stay small and interrupted work resumes": ["s4-ci-bounded", "s4-ci-expand", "s4-recover"],
}


def structure():
    """Fast checks on the skills and documents."""
    return {
        "The skills are complete": {
            "Every skill has a valid name and a description that fits the limit": frontmatter,
            "Every PHP template is valid PHP": templates,
            "No skill uses a name we have retired": retired_names},
        "Everything the skills refer to exists": {
            "Links between documents work": links,
            "Every rule file exists, and its skill mentions it": references,
            "Every section a skill points to exists": sections},
        "Skills that share guidance agree": {
            "Every copy of the shared guidance is identical": shared_copies,
            "implement-it and review-it identify a change in the same way": identity_command},
        "The recorded test results can be trusted": {
            "evidence.json names real scenarios and contracts, explains every broken one and holds nothing private": evidence},
        "Every registered contract has a test scenario": {
            "Each contract names a real rule and at least one real scenario, and no scenario is unused": contract_table},
    }


def harness():
    """The suite's own self-tests, split so they run side by side."""
    sys.path.insert(0, HARNESS)
    import specs_shipping as SP
    groups = {k: list(v) for k, v in SHIPPING.items()}
    list(groups.values())[-1].extend(l for l in SP.SCEN if l not in sum(SHIPPING.values(), []))  # a new scenario is never left out
    t = lambda *a: (lambda: selftest(*a))
    return {
        "The test tools work": {
            "The simulated GitHub answers like the parts of GitHub we use": t("gh"),
            "Time, cost and worker activity are counted correctly": t("accounting"),
            "Loading a skill is recognised correctly": t("probe"),
            "Reading a skill's rule files is recognised correctly": t("reads"),
            "Committed documentation is bound to the review that inspected it": t("docbind"),
            "Coverage reports what was tested, on which version, and never more": t("coverage"),
            "Messages and commands are understood correctly": t("shipping", "--vectors")},
        "Parallel work and commits are judged correctly": {
            "Work from several issues is combined and separated safely": t("worktrees"),
            "The planted difficulties in parallel work are real": t("waves"),
            "Wrong commits and repeated tests are caught": t("commits")},
        "Good work passes and mistakes are caught (played by a script, not an AI)": {
            "From issue to release: commits, reviews and milestones": t("flows"),
            "The planted defects of the specialist-surface reviews are real": t("surfaces"),
            "Planning, investigating, auditing, pairing, documenting and looking back": t("roles"),
            **{k: t("shipping", *v) for k, v in groups.items()}},
    }


def colour(code, text):
    return f"\033[{code}m{text}\033[0m" if sys.stdout.isatty() and not os.environ.get("NO_COLOR") else text


def show(events):
    """Every sentence of a self-test. Passing results that share one sentence become a single line with their number."""
    blocks = []
    for e in events:
        if "describe" in e:
            blocks.append((e["describe"], []))
        else:
            if not blocks:
                blocks.append(("", []))
            blocks[-1][1].append(e)
    for title, its in blocks:
        print(f"        {colour('1', title)}")
        shared = {}
        for e in its:
            if e["together"] and e["ok"]:
                shared[e["it"]] = shared.get(e["it"], 0) + 1
            else:
                print(f"          {colour('32', '✓') if e['ok'] else colour('31', '✗')} {colour('2', e['it'])}")
        for sentence, n in shared.items():
            print(f"          {colour('32', '✓')} {colour('2', f'{sentence} ({n} commands)')}")


def main(quick=False, verbose=False):
    """Print the report and return the number of failed checks."""
    start = time.time(); passed, cases, failures, skipped = 0, 0, [], []
    print(f"\n{colour('1', 'Deterministic checks')}\nThese check the skills and the test tools. No AI model is called.")
    parts = [("The skills", structure())] + ([] if quick else [("The test suite itself", harness())])
    with cf.ThreadPoolExecutor(6) as ex:
        parts = [(part, {g: {k: ex.submit(f) for k, f in checks.items()} for g, checks in groups.items()}) for part, groups in parts]
        for part, groups in parts:
            print(f"\n{colour('1;36', part.upper())}")
            for group, checks in groups.items():
                print(f"\n  {colour('1', group)}")
                for name, future in checks.items():
                    events = []
                    try:
                        problems = future.result()
                        if isinstance(problems, tuple):
                            problems, events = problems
                    except Skipped as e:
                        skipped.append(name); print(f"    {colour('33', '-')} {name}  {colour('33', f'skipped: {e}')}", flush=True); continue
                    except Exception as e:
                        problems = [repr(e)]
                    n = sum("it" in e for e in events); cases += n
                    print(f"    {colour('31', '✗') if problems else colour('32', '✓')} {name}" + (colour("2", f"  {n} cases") if n else ""), flush=True)
                    if problems:
                        failures.append((name, problems))
                    else:
                        passed += 1
                    if verbose:
                        show(events)
    if failures:
        print(f"\n{colour('1;31', 'WHAT FAILED')}")
        for name, problems in failures:
            print(f"\n  {colour('31', '✗')} {name}")
            for p in problems:
                print("      " + p.replace("\n", "\n        "))
    total = passed + len(failures) + len(skipped)
    print(f"\n{colour('1', 'Checks:')}  " + ", ".join([f"{passed} passed"] + ([f"{len(failures)} failed"] if failures else []) + ([f"{len(skipped)} skipped"] if skipped else [])) + f" ({total} in total)")
    if cases:
        print(f"{colour('1', 'Cases:')}   {cases} inside the test suite's own checks" + ("" if verbose else "; list them with --verbose"))
    print(f"{colour('1', 'Time:')}    {time.time() - start:.1f}s")
    if quick:
        print("\nQuick run: the test suite's own checks were left out. Run `tests/run check` before committing.")
    print("\nThis does not show how AI agents behave. To test that, run a scenario, such as `tests/run trailer-convention`.\nIt starts real Claude sessions and uses your account.\n")
    return len(failures)

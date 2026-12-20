"""Tier 1: deterministic checks, no model. Each returns a list of problems. Run all with `tests/run check`."""
import concurrent.futures as cf, os, re, shutil, subprocess, sys, tempfile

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
    """Shipped PHP templates parse (skipped, and said so, without PHP)."""
    files = [os.path.join(d, f) for d, _, fs in os.walk(SKILLS) for f in fs if f.endswith(".php")]
    if not files:
        return []
    try:
        subprocess.run(["php", "-v"], capture_output=True)
    except FileNotFoundError:
        print("  templates: PHP is not installed, syntax not checked"); return []
    with cf.ThreadPoolExecutor(8) as ex:
        return [r.stdout.strip() for r in ex.map(lambda f: subprocess.run(["php", "-l", f], capture_output=True, text=True), files) if r.returncode]


def contract_table():
    sys.path.insert(0, TESTS); sys.path.insert(0, HARNESS)
    import catalog, contracts
    out = []
    named = {l for _, _, _, w in contracts.C for l in w}
    out += [f"contract table names an unknown scenario: {l}" for l in named - set(catalog.ALL)]
    out += [f"scenario {l} proves no contract" for l in set(catalog.ALL) - named]
    for cid, _, rule, _ in contracts.C:
        for r in rule.split(" + ") if rule != "all" else []:
            if not os.path.exists(os.path.join(REPO if r.startswith("shared/") else SKILLS, r)):
                out.append(f"contract {cid}: {r} does not exist")
    return out


def selftest(name, *args):
    home = tempfile.mkdtemp(prefix="ae-selftest-")
    env = dict(os.environ, AE_TEST_HOME=home, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-B", os.path.join(HARNESS, f"selftest_{name}.py"), *args], env=env, capture_output=True, text=True)
    shutil.rmtree(home, ignore_errors=True)
    return [] if r.returncode == 0 else [l for l in (r.stdout + r.stderr).splitlines() if re.search(r"FAIL|BAD|Error|problem", l)][:12] or [f"exit {r.returncode}"]


def structure():
    """Fast checks on the skills and documents."""
    return {f.__name__: f for f in (frontmatter, links, references, sections, shared_copies, identity_command, retired_names, templates, contract_table)}


def harness():
    """The suite's own self-tests, split so they run side by side."""
    sys.path.insert(0, HARNESS)
    import specs_shipping as SP
    ls = list(SP.SCEN); n = 4
    jobs = {f"selftest {x}": (lambda x=x: selftest(x)) for x in ("gh", "worktrees", "accounting", "waves", "commits", "probe", "flows")}
    jobs["selftest shipping (vectors)"] = lambda: selftest("shipping", "--vectors")
    jobs.update({f"selftest shipping ({i + 1}/{n})": (lambda i=i: selftest("shipping", *ls[i::n])) for i in range(n)})
    return jobs


def main(quick=False):
    jobs = dict(structure(), **({} if quick else harness())); bad = 0
    with cf.ThreadPoolExecutor(6) as ex:
        fut = {k: ex.submit(v) for k, v in jobs.items()}
        for k, f in fut.items():
            try:
                ps = f.result()
            except Exception as e:
                ps = [repr(e)]
            bad += bool(ps)
            print(("ok    " if not ps else "FAIL  ") + k + "".join(f"\n        {p}" for p in ps), flush=True)
    print(f"{len(jobs) - bad} of {len(jobs)} checks passed")
    return bad

"""What the deterministic checks prove about the skills, the documents and the scenarios. `./sage check` runs them; no AI model is called.
Each check returns a list of problems. The self-tests listed here cover the fixtures, scenarios and scorers; Sage's own are in tools/sage/tests."""
import concurrent.futures as cf, os, re, shutil, subprocess

from describe import Check
from paths import CHECKS, REPO, SKILL_NAMES, SKILLS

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
    """The script prints a copy that differs, but says on stderr why it stopped early: any status other than 0 is a problem, whatever it printed."""
    if gone := [t for t in ("dirname", "basename", "cmp", "cut", "grep") if not shutil.which(t)]: raise Skipped(f"shared/sync.sh needs {', '.join(gone)}")
    r = subprocess.run([os.path.join(REPO, "shared", "sync.sh"), "--check"], capture_output=True, text=True)
    return [] if r.returncode == 0 else (r.stdout + r.stderr).strip().splitlines() or [f"shared/sync.sh --check stopped with status {r.returncode} and said nothing"]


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
    import activation, catalog, contracts, names
    out = [f"{l} names both a scenario and a request, so their results could be confused" for l in set(catalog.ALL) & set(activation.ALL)]
    named = {l for _, _, _, w in contracts.C for l in w}
    out += [f"contract table names an unknown scenario: {l}" for l in named - set(catalog.ALL)]
    out += [f"contract {cid} has no scenario" for cid, _, _, where in contracts.C if not where]
    out += [f"scenario {l} proves no contract" for l in set(catalog.ALL) - named]
    out += [f"scenario {l} has no name in names.py" for l in set(catalog.ALL) - set(names.NAME)] + [f"names.py names an unknown scenario: {l}" for l in set(names.NAME) - set(catalog.ALL)]
    for cid, _, rule, _ in contracts.C:
        for r in rule.split(" + ") if rule != "all" else []:
            if not os.path.exists(os.path.join(REPO if r.startswith("shared/") else SKILLS, r)):
                out.append(f"contract {cid}: {r} does not exist")
    return out


def evidence():
    import coverage
    return coverage.problems()


SHIPPING = {
    "Pull requests": ("Opened at the right time, into the right branch.",
                      ["s4-pr-main", "s4-pr-dev", "s4-pr-preview", "s4-ready", "s4-accept", "s4-standalone", "s4-standalone-unready", "s4-pr-suite-policy"]),
    "Project policy": ("A missing rule is asked for once and recorded.", ["s4-nopolicy", "s4-onboard", "s4-onboard-solo"]),
    "Milestones and releases": ("Drafted, approved and published safely.",
                                ["s4-close-release", "s4-cumulative", "s4-publish", "s4-publish-fault", "s4-publish-mismatch", "s4-promote"]),
    "CI fixes and recovery": ("Fixes stay small, and interrupted work resumes.", ["s4-ci-bounded", "s4-ci-expand", "s4-recover"]),
}


def skills():
    """Fast checks on the skills and documents."""
    return {
        "Skill files": [
            Check("Every skill has a valid name and a description that fits the limit", frontmatter),
            Check("Every PHP template is valid PHP", templates),
            Check("No skill uses a name we have retired", retired_names)],
        "References": [
            Check("Links between documents work", links),
            Check("Every rule file exists, and its skill mentions it", references),
            Check("Every section a skill points to exists", sections)],
        "Shared guidance": [
            Check("Every copy of the shared guidance is identical", shared_copies),
            Check("implement-it and review-it identify a change in the same way", identity_command)]}


def registry():
    """Fast checks on what the suite claims: its contracts, its scenarios and the results it recorded."""
    return {"": [
        Check("Contract registry", contract_table, "Each contract names a real rule and a real scenario; every scenario is used and has a name."),
        Check("Recorded evidence", evidence, "evidence.json names real scenarios and contracts, explains every broken one and holds nothing private.")]}


def scenarios(selftest):
    """The self-tests of the fixtures, scenarios and scorers, grouped by the skill they serve and split so they run side by side."""
    import ship_it as SP
    groups = {k: (about, list(v)) for k, (about, v) in SHIPPING.items()}
    list(groups.values())[-1][1].extend(l for l in SP.SCEN if l not in sum((v for _, v in SHIPPING.values()), []))  # a new scenario is never left out
    t = lambda *a: (lambda: selftest(CHECKS, *a))
    return {
        "Shared by several skills": [
            Check("Message and command reading", t("shipping", "--vectors"), "What an agent asked, ran or changed is understood correctly, and the scripted human gives the right answer."),
            Check("Commits, pushes and staging", t("git_actions"), "A commit, a forced push or a staged file is recognized however the command is written, and whoever runs it."),
            Check("Documentation review binding", t("docbind"), "implement-it, document-it: committed documentation is tied to the review that inspected it.")],
        "implement-it": [
            Check("Delivering issues", t("delivery"), "An agent that skips a decision, a review or an approval, or commits the wrong thing, is caught; one that delivers nothing passes nothing. Also covers review-it's reports."),
            Check("Approval after a compaction", t("compaction"), "A run counts only when the approval rules really had to be found again, and what the approval then leaves out is caught."),
            Check("Usage accounting and worker limits", t("accounting"), "Time, cost and worker activity are counted once, and a worker that oversteps is noticed."),
            Check("Content identity", t("content"), "implement-it, review-it: the command they print names the content or fails, in every shell and wherever its result is used."),
            Check("Failed content identity", t("failed_identity"), "implement-it, review-it: Git really stops in these projects, and an agent that relies on an empty or wrong identity is caught."),
            Check("Combining parallel work", t("worktrees"), "The Git steps of the skill combine and separate the work of several issues safely."),
            Check("Commit scoring", t("commits"), "Wrong commits and needlessly repeated tests are caught."),
            Check("Planted difficulties in parallel work", t("waves"), "The conflicts, broken combinations and wrong rules these scenarios rely on are really there.")],
        "review-it": [
            Check("Defects a report really reports", t("findings"), "review-it, audit-it, document-it: a planted defect counts only when the report says it is a problem, not when it denies or only mentions it."),
            Check("Planted defects in specialist reviews", t("surfaces"), "The migration, compatibility and test-infrastructure defects a reviewer must find can be reproduced.")],
        "ship-it": [Check(k, t("shipping", *v), about) for k, (about, v) in groups.items()],
        "Across skills": [
            Check("From issue to release", t("flows"), "implement-it, review-it, ship-it: commits, attribution, a wave's reviewer and whole milestones."),
            Check("Planning, investigation and support", t("roles"),
                  "plan-it, lab-it, audit-it, pair-it, document-it, steward-it, laravel-inertia-stack.")],
    }

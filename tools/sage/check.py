"""`./sage check`: runs the deterministic checks and prints them. No AI model is called. It has two parts, which can run alone: `engine`, Sage's own
self-tests, listed here; and `suite`, what the checks prove about the skills and the scenarios, listed in tests/checks/structure.py."""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile, time
from typing import NamedTuple

import structure, ui
from describe import TAG, Check
from paths import SAGE_TESTS

CASES = []  # one entry per case as it finishes, for the live count
STARTED, ENDED = {}, {}  # check name -> when it started, and when it finished
PROCS, STOP = set(), []  # running self-tests; whether the user stopped the run
WORKERS = 6  # checks at the same time
LONGEST = ["What a result was obtained with", "Independence from the computer's Git settings", "GitHub simulation", "Command line", "Snapshot integrity", "Protection of other repositories",  # of each part, the checks that take 20 seconds or more, longest first
           "Planning, investigation and support", "Pull requests", "Milestones and releases", "From issue to release", "Delivering issues", "CI fixes and recovery", "Project policy",
           "Planted difficulties in parallel work"]
NEEDS = {"commits": ("zsh", "shasum"), "content": ("zsh",), "delivery": ("shasum",), "flows": ("shasum",), "waves": ("tar",), "cli": ("shasum",), "snapshots": ("shasum", "tar"), "gh": ("jq",)}  # self-test -> the programs it starts besides Git, bash and those of every system
PASSED, FAILED, INCOMPLETE, STOPPED = 0, 1, 2, 130  # the exit status: all that was asked for ran and passed; a check failed; none failed, but one could not run; the user stopped it
POLICY = "Before an issue is delivered, ./sage check must pass in full on the final content."
KIND = {"planted": "defects planted on purpose; ✓ means the planted defect is really there",
        "wrong": "a scripted agent misbehaves on purpose; ✓ means the scorer caught it",
        "correct": "a scripted agent does the work well; ✓ means the scorer accepted it"}


def selftest(folder, name, *args):
    """Run one self-test file: (problems, what it reported). A crash, or a file that reports nothing, is a problem too. Without a program it needs, it is
    skipped: its failures would look like defects."""
    if STOP: return ["not run"], []
    if gone := [x for x in ("git", "bash", *NEEDS.get(name, ())) if not shutil.which(x)]: raise structure.Skipped(f"{' and '.join(gone)} {'is' if len(gone) == 1 else 'are'} not installed")
    home = tempfile.mkdtemp(prefix="ae-selftest-"); events = []
    try:
        scratch = os.path.join(home, "tmp"); os.mkdir(scratch)  # the test projects' own suites leave temporary folders behind: they go with this one
        env = dict(os.environ, AE_TEST_HOME=home, TMPDIR=scratch, PYTHONDONTWRITEBYTECODE="1", AE_EVENTS="1")
        with open(os.path.join(home, "stderr"), "w+") as err:
            p = subprocess.Popen([sys.executable, "-B", os.path.join(folder, f"selftest_{name}.py"), *args], env=env, stdout=subprocess.PIPE, stderr=err, text=True)
            PROCS.add(p); other = []
            for l in p.stdout:
                if l.startswith(('{"describe"', '{"it"')):
                    events.append(json.loads(l)); CASES.extend(["case"] * ("it" in events[-1]))
                else: other.append(l)
            p.wait(); PROCS.discard(p); err.seek(0); said = err.read() or "".join(other)
    finally:
        shutil.rmtree(home, ignore_errors=True)
    title, problems = "", []
    for e in events:
        title = e.get("describe", title)
        if not e.get("ok", True):
            problems.append(f"{title}: {verdict(e)}{e['it']}" + (f"\n{e['detail']}" if e["detail"] else ""))
    if p.returncode and not problems:
        problems = ["stopped before finishing:\n" + "\n".join(said.strip().splitlines()[-6:])]
    return problems or ([] if any("it" in e for e in events) else ["reported no results"]), events


def engine():
    """Sage's own self-tests, by what they cover."""
    t = lambda name: (lambda: selftest(SAGE_TESTS, name))
    return {"": [
        Check("GitHub simulation", t("gh"), "The simulated GitHub answers like the parts of GitHub we use, and a session runs from start to end."),
        Check("Simultaneous GitHub commands", t("concurrency"), "Agents that use the simulated GitHub at once get different numbers and lose nothing."),
        Check("Protection of other repositories", t("repositories"), "Git variables inherited from a hook or a shell never lead Sage, its tests or an agent's session to another repository."),
        Check("Independence from the computer's Git settings", t("settings"), "A test project is the same whatever Git settings the computer has, and an agent's session still gets them."),
        Check("Usage limits", t("usage"), "Nothing starts on an unknown, simulated, stale or excessive usage reading."),
        Check("One process for a whole session", t("talk"), "A session kept in one Claude process gets its turns in order, ends on time, and says which skills came back after a compaction."),
        Check("Skill activation detection", t("probe"), "Loading a skill is told apart from reading about it, loading it late or never."),
        Check("Transcript reading", t("reads"), "Reading a skill's rule files is recognised, however the agent opened them."),
        Check("Skill file exposure", t("exposure"), "A skill file counts as shown only when a tool or a loaded skill delivered it, and doubt is marked."),
        Check("Snapshot integrity", t("snapshots"), "Nothing starts, is scored or is recorded on a snapshot of the skills that changed."),
        Check("What a result was obtained with", t("identity"), "A changed question, project, promise, grader or description has its own effect on a result, and a session counts once."),
        Check("Archive portability", t("restore"), "A run restored to another folder scores the same, or is refused."),
        Check("Coverage reporting", t("coverage"), "Coverage says what was tested, on which version, and never more."),
        Check("Command line", t("cli"), "Output fits its terminal, says when AI is used, and help or an interruption starts and leaves nothing.")]}


class Part(NamedTuple):
    key: str  # what selects it
    title: str
    about: str
    blocks: list  # [(title, what it asks, {group: [Check]})]; the engine has one, without a title
    def checks(self): return [c for *_, groups in self.blocks for checks in groups.values() for c in checks]


def parts(quick=False):
    """The two parts of the check, in the order they are shown. `quick`: only the checks that take seconds, all of which belong to the suite."""
    fast = [("Skill integrity", "Are the skills complete, and does everything they refer to exist?", structure.skills()),
            ("Contracts and evidence", "Does every contract name a real rule and a real scenario, and is the recorded evidence valid?", structure.registry())]
    return [Part("engine", "Sage Engine", "Does the tool that runs, scores and records experiments work?", [] if quick else [("", "", engine())]),
            Part("suite", "Agentic Engineering Suite", "Are the skills in order, and can the tests that judge them be trusted?", fast if quick else [
                *fast, ("Scenarios, test projects and scorers", "Can the scenarios be trusted? This tests the test projects and the scorers, not an AI agent: where an agent is needed, a script plays it.",
                        structure.scenarios(selftest))])]


def asked(words):
    """What the words after `./sage check` ask for. Anything unknown is refused, so a typing mistake never passes for the check that was meant."""
    options = {"--quick": "quick", "--verbose": "verbose", "-v": "verbose"}; keys = [p.key for p in parts()]; named = [w for w in words if w not in options]
    for w in named:
        if w not in keys: raise SystemExit(f"{w}: not {'an option' if w.startswith('-') else 'a part'} of ./sage check. Its parts are {' and '.join(keys)}; without one, both run. More: ./sage help check")
    if len(named) > 1: raise SystemExit("Name one part, engine or suite. To run both: ./sage check")
    if named == ["engine"] and "--quick" in words: raise SystemExit("The engine has no quick checks. Run ./sage check engine, or the suite's quick checks with ./sage check --quick.")
    return {"only": named[0] if named else None, **{options[w]: True for w in words if w in options}}


def in_order(checks):
    """The order to start them in: the long ones first, so that none is left to run alone at the end. What is shown keeps its own order."""
    return sorted(checks, key=lambda c: LONGEST.index(c.name) if c.name in LONGEST else len(LONGEST))


def verdict(e):
    return TAG[e["kind"]][not e["ok"]] + ": " if e.get("kind") in TAG else ""


def readable(sentence):
    """(words, identifiers): a sentence that starts with the identifier of a scenario or its fixture gets that scenario's name instead."""
    import catalog, names
    m = re.match(r"([\w-]+): (.+)", sentence, re.S)
    if not m: return "", sentence, ""
    if m[1] in names.NAME: return names.NAME[m[1]][0], m[2], m[1]
    users = [l for l, s in catalog.ALL.items() if s["scenario"] == m[1]]
    return (names.NAME[users[0]][0], m[2], f"{users[0]}, fixture {m[1]}") if len(users) == 1 else ("", sentence, "")


def cases(events, indent=8):
    """Every sentence of a self-test. Passing results that share one sentence become a single line with their number."""
    shared = {}
    def flush():
        for sentence, n in shared.items(): ui.passed(f"{sentence} ({n} commands)", indent=indent + 2)
        shared.clear()
    for e in events:
        if "describe" in e:
            flush(); _, words, ref = readable(e["describe"])
            ui.say(); ui.text(words[0].upper() + words[1:], indent, ui.accent)
            for x in (KIND.get(e["kind"], ""), ref):
                if x: ui.text(x, indent, ui.dim)
        elif e["together"] and e["ok"]:
            shared[e["it"]] = shared.get(e["it"], 0) + 1
        else:
            name, words, ref = readable(e["it"]); refs = ", ".join(x for x in (ref, e.get("ref", "")) if x)
            (ui.passed if e["ok"] else ui.failed)(verdict(e) + (f"{name}: " if name else "") + words, indent=indent, note=refs if name else "",
              note_paint=ui.info, right=ui.info(refs) if refs and not name else "")
    flush(); ui.say()


def run(check):
    """(problems, events, why it was skipped)"""
    STARTED[check.name] = time.time()
    try:
        found = check.run()
        return (*found, "") if isinstance(found, tuple) else (found, [], "")
    except structure.Skipped as e: return [], [], str(e)
    except Exception as e: return [repr(e)], [], ""
    finally: ENDED[check.name] = time.time()


def stop(pool):
    """End the running self-tests; each removes its own folder."""
    STOP.append(True); pool.shutdown(wait=False, cancel_futures=True)
    for p in list(PROCS): p.terminate()
    pool.shutdown(wait=True)


class Tally:
    """The results of one part, as they come in."""
    def __init__(self, part, quick):
        self.part, self.name = part, part.title + (", quick checks" if quick else ""); self.total, self.passed, self.cases, self.failed, self.skipped = len(part.checks()), 0, 0, [], []

    def time(self):
        """From its first check starting to its last one finishing. The parts share their workers, so their times overlap."""
        names = [c.name for c in self.part.checks()]; return ui.elapsed(max(ENDED[n] for n in names) - min(STARTED[n] for n in names))

    def paint(self): return ui.bad if self.failed else ui.warn if self.skipped else ui.good

    def line(self):
        """Its own result, below its checks."""
        n = [f"{self.passed} of {self.total} checks passed"] + ([f"{len(self.failed)} failed"] if self.failed else []) + ([f"{len(self.skipped)} skipped"] if self.skipped else [])
        ui.say(); ui.text(" · ".join([f"{ui.NO if self.failed else ui.SKIP if self.skipped else ui.YES} {self.name}: {', '.join(n)}", *([f"{self.cases:,} cases"] if self.cases else []), self.time()]), 2, self.paint(), 2)


def show(t, jobs, verbose):
    """Print a part and count its results, each check as soon as it and those above it are done."""
    part = t.part; ui.section(part.title, part.about)
    for title, about, groups in part.blocks:
        if title: ui.say(); ui.say(f"  {ui.bold(title)}"); ui.text(about, paint=ui.dim)
        for group, checks in groups.items():
            ui.say(); indent = 6 if group else 4
            if group: ui.say(f"    {ui.accent(group)}")
            for c in checks:
                problems, events, why = jobs[c.name].result(); n = sum("it" in e for e in events); t.cases += n
                if why: t.skipped.append((c.name, why)); ui.item(ui.warn(ui.SKIP), c.name, ui.warn(f"skipped: {why}"), c.about, indent)
                elif problems: t.failed.append((c.name, problems)); ui.failed(c.name, ui.bad("failed"), c.about, indent)
                else: t.passed += 1; ui.passed(c.name, ui.good(ui.count(n, "case")) if n else "", c.about, indent)
                if verbose and events: cases(events, indent + 4)
    t.line()


def result(tallies, left_out, everything, quick, took):
    """The overall result. One that leaves something out says so in its label, its sentence and its table."""
    failed, skipped = ([x for t in tallies for x in getattr(t, k)] for k in ("failed", "skipped")); ran, passed = (sum(getattr(t, k) for t in tallies) for k in ("total", "passed"))
    partial = quick or bool(left_out); broken = [t.part.title for t in tallies if t.failed]
    ui.section("Result"); ui.say()
    label = ui.label("fail" if failed else "incomplete" if skipped else "pass", " · ".join([*(["QUICK CHECKS ONLY"] if quick else [f"{tallies[0].part.key.upper()} ONLY"] if partial else []), *([f"{len(skipped)} SKIPPED"] if skipped else [])]))
    absent = f"nothing failed, but {ui.count(len(skipped), 'check')} could not run."
    if quick: words = f"{ran - len(skipped)} of {everything} checks ran" + (f", and {len(failed)} failed." if failed else f": {absent}" if skipped else ", and passed.")
    elif failed: words = ("" if partial else "Complete check: ") + ("both parts" if len(broken) > 1 else broken[0]) + " failed."
    elif skipped: words = ("" if partial else "Complete check: ") + absent
    else: words = f"{tallies[0].part.title} passed." if partial else "Complete check: both parts passed."
    words = words[0].upper() + words[1:] + (" This is not the complete check." if partial else "")
    if ui.size(label) + len(words) + 4 <= ui.width(): ui.say(f"  {label}  {words}")
    else: ui.say(f"  {label}"); ui.text(words)
    row = lambda name, p, n, k, time, paint: (name, paint(f"{p}/{n}"), f"{k:,}" if k else "-", time)
    done = {t.part.key: row(t.name, t.passed, t.total, t.cases, t.time(), t.paint()) for t in tallies}
    rows = [done.get(p.key) or (p.title, ui.dim("not run"), "-", "-") for p in parts()]
    if not partial: rows.append(row("complete check", passed, ran, sum(t.cases for t in tallies), ui.elapsed(took), ui.bad if failed else ui.warn if skipped else ui.good))
    ui.say(); ui.table(["", "Checks", "Cases", "Time"], rows, last=not partial)
    ui.say(); ui.facts(("Failures", ui.bad(str(len(failed))) if failed else "0"), ("Skipped", ui.warn(str(len(skipped))) if skipped else ""), ("AI calls", "0")); ui.say()
    if partial: ui.text(POLICY, paint=ui.warn)
    else:
        ui.text("The two parts overlap, so their times don't add up to the total.", paint=ui.dim)
        if skipped: ui.text("Before an issue is delivered, every check must run and pass on the final content.", paint=ui.warn)
        elif not failed: ui.text("This result holds while the content it checked is unchanged.", paint=ui.dim)
    ui.text("This does not show how AI agents behave with the skills. Only an experiment does.", paint=ui.dim)


def main(only=None, quick=False, verbose=False):
    """Print the report and return the exit status."""
    start = time.time(); chosen = [p for p in parts(quick) if p.blocks and only in (None, p.key)]; total = sum(len(p.checks()) for p in chosen); tallies = []
    ui.title("check" + (f" {only}" if only else "") + (" --quick" if quick else ""), "deterministic",
             about={"engine": "The health of Sage, the tool.", "suite": "The health of the skills and of their tests."}.get(only, "The health of Sage, of the skills and of their tests.")
             if not quick else "Only the checks that take seconds: on the skills, the contracts and the recorded evidence.")

    def status():
        now = [k for k in list(STARTED) if k not in ENDED]
        return ["", f"  {ui.spinner()} {len(ENDED)} of {total} checks finished · {ui.count(len(CASES), 'case')} · {ui.elapsed(int(time.time() - start) or .1)}",
                ui.dim(f"    {len(now)} running side by side: {', '.join(now)}" if len(now) > 1 else f"    running: {now[0]}" if now else "    finishing" if ENDED else "    starting")]
    pool = cf.ThreadPoolExecutor(WORKERS)
    try:
        jobs = {c.name: pool.submit(run, c) for p in chosen for c in in_order(p.checks())}
        with ui.Live(status):
            for p in chosen: tallies.append(Tally(p, quick)); show(tallies[-1], jobs, verbose)
        pool.shutdown()
    except KeyboardInterrupt:
        stop(pool); passed, failed = sum(t.passed for t in tallies), sum(len(t.failed) for t in tallies); shown = passed + failed + sum(len(t.skipped) for t in tallies)
        ui.say(); ui.say(f"  {ui.label('stopped')}"); ui.text(f"After {ui.elapsed(time.time() - start)}: {shown} of {total} results shown, {passed} passed, {failed} failed. This is not a complete check.")
        ui.say(); return STOPPED
    failures = [x for t in tallies for x in t.failed]
    if failures:
        ui.say(); ui.say(f"  {ui.heading('What failed')}")
        for name, problems in failures:
            ui.say(); ui.failed(name, indent=2)
            for p in problems: ui.say("      " + p.replace("\n", "\n        "))
    skipped = [x for t in tallies for x in t.skipped]
    if skipped:
        ui.say(); ui.say(f"  {ui.heading('What could not run')}"); ui.say()
        for name, why in skipped: ui.item(ui.warn(ui.SKIP), name, ui.warn(why), indent=2)
    result(tallies, [p for p in parts() if p.key not in {c.key for c in chosen}], sum(len(p.checks()) for p in parts()), quick, time.time() - start)
    ui.say(); ui.commands(*([("./sage check", "the complete check")] if only or quick else [("./sage check engine", "only Sage itself"), ("./sage check suite", "only the skills and their tests")]),
                          *([] if verbose or quick else [(f"./sage check {only or ''}".strip() + " --verbose", "every case")]), ("./sage coverage", "what agents have been tested on"))
    ui.say(); return FAILED if failures else INCOMPLETE if skipped else PASSED

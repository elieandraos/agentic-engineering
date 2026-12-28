"""`./sage check`: runs the deterministic checks and prints them. No AI model is called. What they prove about the skills and the scenarios is
listed in tests/checks/structure.py; Sage's own self-tests are listed here."""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile, time

import structure, ui
from describe import TAG, Check
from paths import SAGE_TESTS

CASES = []  # one entry per case as it finishes, for the live count
STARTED, ENDED = {}, set()  # check name -> when it started; the names of the finished ones
PROCS, STOP = set(), []  # running self-tests; whether the user stopped the run
KIND = {"planted": "defects planted on purpose; ✓ means the planted defect is really there",
        "wrong": "a scripted agent misbehaves on purpose; ✓ means the scorer caught it",
        "correct": "a scripted agent does the work well; ✓ means the scorer accepted it"}


def selftest(folder, name, *args):
    """Run one self-test file: (problems, what it reported). A crash, or a file that reports nothing, is a problem too."""
    if STOP: return ["not run"], []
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
        Check("Usage limits", t("usage"), "Nothing starts on an unknown, simulated, stale or excessive usage reading."),
        Check("Skill activation detection", t("probe"), "Loading a skill is told apart from reading about it, loading it late or never."),
        Check("Transcript reading", t("reads"), "Reading a skill's rule files is recognised, however the agent opened them."),
        Check("Skill file exposure", t("exposure"), "A skill file counts as shown only when a tool or a loaded skill delivered it, and doubt is marked."),
        Check("Snapshot integrity", t("snapshots"), "Nothing starts, is scored or is recorded on a snapshot of the skills that changed."),
        Check("What a result was obtained with", t("identity"), "A changed question, project, promise, grader or description has its own effect on a result, and a session counts once."),
        Check("Archive portability", t("restore"), "A run restored to another folder scores the same, or is refused."),
        Check("Coverage reporting", t("coverage"), "Coverage says what was tested, on which version, and never more."),
        Check("Command line", t("cli"), "Output fits its terminal, says when AI is used, and help or an interruption starts and leaves nothing.")]}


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


def cases(events):
    """Every sentence of a self-test. Passing results that share one sentence become a single line with their number."""
    shared = {}
    def flush():
        for sentence, n in shared.items(): ui.passed(f"{sentence} ({n} commands)", indent=10)
        shared.clear()
    for e in events:
        if "describe" in e:
            flush(); _, words, ref = readable(e["describe"])
            ui.say(); ui.text(words[0].upper() + words[1:], 8, ui.accent)
            for x in (KIND.get(e["kind"], ""), ref):
                if x: ui.text(x, 8, ui.dim)
        elif e["together"] and e["ok"]:
            shared[e["it"]] = shared.get(e["it"], 0) + 1
        else:
            name, words, ref = readable(e["it"]); refs = ", ".join(x for x in (ref, e.get("ref", "")) if x)
            (ui.passed if e["ok"] else ui.failed)(verdict(e) + (f"{name}: " if name else "") + words, indent=8, note=refs if name else "",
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
    finally: ENDED.add(check.name)


def stop(pool):
    """End the running self-tests; each removes its own folder."""
    STOP.append(True); pool.shutdown(wait=False, cancel_futures=True)
    for p in list(PROCS): p.terminate()
    pool.shutdown(wait=True)


def main(quick=False, verbose=False):
    """Print the report and return the exit status."""
    start = time.time(); passed, failures, skipped, n_cases = 0, [], [], 0
    parts = [("Skill Integrity", "Are the skills complete, and does everything they refer to exist?", structure.skills())]
    if not quick: parts += [("Sage Engine", "Does the tool that runs and reads experiments work?", engine())]
    parts += [("Scenario & Scorer Validation", "Can the scenarios be trusted? This tests the test projects and the scorers, not an AI agent: where an agent is needed, a script plays it.",
               {**structure.registry(), **({} if quick else structure.scenarios(selftest))})]
    total = sum(len(checks) for *_, groups in parts for checks in groups.values())
    ui.title("check", "deterministic", about="The health of the skills, of Sage and of the scenarios.")

    def status():
        now = [k for k in list(STARTED) if k not in ENDED]
        return ["", f"  {ui.spinner()} {len(ENDED)} of {total} checks finished · {ui.count(len(CASES), 'case')} · {ui.elapsed(int(time.time() - start) or .1)}",
                ui.dim(f"    {len(now)} running side by side: {', '.join(now)}" if len(now) > 1 else f"    running: {now[0]}" if now else "    finishing" if ENDED else "    starting")]
    pool = cf.ThreadPoolExecutor(6)
    try:
        jobs = {c.name: pool.submit(run, c) for *_, groups in parts for checks in groups.values() for c in checks}
        with ui.Live(status):
            for part, about, groups in parts:
                ui.section(part, about)
                for group, checks in groups.items():
                    ui.say()
                    if group: ui.say(f"  {ui.accent(group)}")
                    for c in checks:
                        problems, events, why = jobs[c.name].result(); n = sum("it" in e for e in events); n_cases += n
                        if why: skipped.append(c.name)
                        elif problems: failures.append((c.name, problems))
                        else: passed += 1
                        if why: ui.item(ui.warn(ui.SKIP), c.name, ui.warn(f"skipped: {why}"), c.about)
                        elif problems: ui.failed(c.name, ui.bad("failed"), c.about)
                        else: ui.passed(c.name, ui.good(ui.count(n, "case")) if n else "", c.about)
                        if verbose and events: cases(events)
        pool.shutdown()
    except KeyboardInterrupt:
        stop(pool)
        ui.say(); ui.say(f"  {ui.label('stopped')}  after {ui.elapsed(time.time() - start)}: {passed + len(failures)} of {total} results shown, {passed} passed, {len(failures)} failed. This is not a complete check.")
        ui.say(); return 130
    if failures:
        ui.say(); ui.say(f"  {ui.heading('What failed')}")
        for name, problems in failures:
            ui.say(); ui.failed(name, indent=2)
            for p in problems: ui.say("      " + p.replace("\n", "\n        "))
    ui.say(); ui.say(f"  {ui.label('fail' if failures else 'pass')}"); ui.say()
    ui.facts(("Checks", ui.good(f"{passed} passed") + f" / {total}" + (f", {ui.warn(f'{len(skipped)} skipped')}" if skipped else "")),
             ("Failures", ui.bad(str(len(failures))) if failures else "0"), ("Cases", (str if failures else ui.good)(f"{n_cases} deterministic") if n_cases else ""), ("Time", ui.elapsed(time.time() - start)), ("AI calls", "0"))
    ui.say()
    if quick: ui.text("Quick run: Sage's own tests and the scenarios' tests were left out. Run ./sage check before committing.", paint=ui.warn); ui.say()
    ui.text("This does not show how AI agents behave with the skills. Only an experiment does.")
    ui.say(); ui.commands(("./sage list", "find a scenario"), *([] if verbose else [("./sage check --verbose", "show every case")]),
                          ("./sage coverage", "what agents have been tested on"), ("./sage run trailer-convention", "test real behaviour, on your account", "ai"))
    ui.say(); return 1 if failures else 0

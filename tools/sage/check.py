"""`./sage check`: runs the deterministic checks and prints them. No AI model is called. What they prove about the skills and the scenarios is
listed in tests/checks/structure.py; Sage's own self-tests are listed here."""
import concurrent.futures as cf, json, os, shutil, subprocess, sys, tempfile, time

from paths import SAGE_TESTS
from results import colour
import structure


def selftest(folder, name, *args):
    """Run one self-test file: (problems, what it reported). A crash, or a file that reports nothing, is a problem too."""
    home = tempfile.mkdtemp(prefix="ae-selftest-")
    scratch = os.path.join(home, "tmp"); os.mkdir(scratch)  # the test projects' own suites leave temporary folders behind: they go with this one
    env = dict(os.environ, AE_TEST_HOME=home, TMPDIR=scratch, PYTHONDONTWRITEBYTECODE="1", AE_EVENTS="1")
    r = subprocess.run([sys.executable, "-B", os.path.join(folder, f"selftest_{name}.py"), *args], env=env, capture_output=True, text=True)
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


def tools():
    """Sage's own self-tests."""
    t = lambda *a: (lambda: selftest(SAGE_TESTS, *a))
    return {
        "The test tools work": {
            "The simulated GitHub answers like the parts of GitHub we use": t("gh"),
            "Loading a skill is recognised correctly": t("probe"),
            "Reading a skill's rule files is recognised correctly": t("reads"),
            "A run restored to another folder scores the same, or is refused": t("restore"),
            "Coverage reports what was tested, on which version, and never more": t("coverage")},
    }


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
    parts = [("The skills", structure.structure())] + ([] if quick else [("Sage itself", tools()), ("The scenarios and their scoring", structure.scenarios(selftest))])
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
                    except structure.Skipped as e:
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
        print("\nQuick run: the test suite's own checks were left out. Run `./sage check` before committing.")
    print("\nThis does not show how AI agents behave. To test that, run a scenario, such as `./sage run trailer-convention`.\nIt starts real Claude sessions and uses your account.\n")
    return len(failures)

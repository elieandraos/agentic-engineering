#!/usr/bin/env python3
"""No-model self-test of the command line: what it prints with and without a terminal, what it says about AI, that help starts nothing, and what an
interruption leaves behind. A scripted stand-in plays `claude` and logs each time it is called. Usage: selftest_cli.py"""
import fcntl, glob, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import H, REPO, SAGE  # noqa: E402
import campaign, catalog, contracts, coverage, helptext, ui  # noqa: E402
from describe import describe, finish, it  # noqa: E402

T = tempfile.mkdtemp(prefix="cli-"); SAGE_CMD = os.path.join(REPO, "sage"); LOG = os.path.join(T, "calls"); PIDS = os.path.join(T, "pids")
os.makedirs(os.path.join(T, "bin"))
open(os.path.join(T, "bin", "claude"), "w").write(f'''#!{sys.executable}
import json, os, sys, time
a = sys.argv[1:]
if "--version" in a: print("stub"); sys.exit(0)
if "claude-haiku-5-5" in a: sys.exit(0)
open({LOG!r}, "a").write("call\\n"); open({PIDS!r}, "a").write(f"{{os.getpid()}}\\n")
print(json.dumps({{"type": "system", "subtype": "init", "session_id": "s"}}), flush=True)
time.sleep(float(os.environ.get("STUB_SECS", "0")))
print(json.dumps({{"type": "result", "subtype": "success", "result": "Which branch?", "total_cost_usd": .1, "num_turns": 1, "usage": {{}}}}))
''')
os.chmod(os.path.join(T, "bin", "claude"), 0o755)
ENV = {k: v for k, v in os.environ.items() if k not in ("NO_COLOR", "COLUMNS", "AE_EVENTS")} | {"PATH": os.path.join(T, "bin") + ":" + os.environ["PATH"], "TERM": "xterm-256color"}
calls = lambda: len(open(LOG).read().split()) if os.path.exists(LOG) else 0
plain = lambda t: ui.ANSI.sub("", t)


def sage(*a, **env):
    """(exit status, standard output, standard error) without a terminal."""
    r = subprocess.run([SAGE_CMD, *a], env=ENV | env, capture_output=True, text=True); return r.returncode, r.stdout, r.stderr


def in_terminal(cmd, cols=90, stop_at=None, ignore=False, **env):
    """(exit status, everything the terminal received). `stop_at`: press Ctrl-C once that text has appeared, or once that function returns true.
    `ignore`: start it as a background job of a script does, with Ctrl-C ignored."""
    main, side = pty.openpty(); fcntl.ioctl(side, termios.TIOCSWINSZ, struct.pack("HHHH", 40, cols, 0, 0))
    p = subprocess.Popen(cmd, env=ENV | env, stdin=side, stdout=side, stderr=side, start_new_session=True, preexec_fn=lambda: (
        fcntl.ioctl(0, termios.TIOCSCTTY, 0), signal.signal(signal.SIGINT, signal.SIG_IGN if ignore else signal.SIG_DFL)))
    os.close(side); got, end = b"", time.time() + 60
    while time.time() < end:
        if select.select([main], [], [], .1)[0]:
            try: b = os.read(main, 65536)
            except OSError: break
            if not b: break
            got += b
            if stop_at and (stop_at() if callable(stop_at) else stop_at.encode() in got): time.sleep(.4); os.write(main, b"\x03"); stop_at = None
        elif p.poll() is not None: break
    else: p.kill()
    os.close(main); return p.wait(), got.decode(errors="replace")


describe("Output fits where it goes")
views = {" ".join(a): sage(*a) for a in (["help"], ["help", "run"], ["list"], ["list", "implement-it", "--verbose"], ["list", "activation"], ["coverage"], ["coverage", "implement-it"], ["coverage", "plan-it", "--verbose"])}
it(all(rc == 0 and out for rc, out, _ in views.values()), "every view prints and succeeds", {k: v[0] for k, v in views.items()})
it(not [k for k, (_, out, _) in views.items() if "\033" in out], "without a terminal there are no colour or cursor codes")
long = [l for w in ("80", "100") for a in (["help"], ["list"], ["coverage"], ["coverage", "implement-it"]) for l in sage(*a, COLUMNS=w)[1].splitlines() if len(l) > int(w)]
it(not long, "no line is wider than the terminal", long[:5])
rc, shown = in_terminal([SAGE_CMD, "coverage"]); rc2, quiet = in_terminal([SAGE_CMD, "coverage"], NO_COLOR="1")
it("\033[" in shown and "\033[" not in quiet, "a terminal gets colour, and NO_COLOR turns it off")
it(plain(shown).replace("[", " ").replace("]", " ") == quiet.replace("[", " ").replace("]", " "), "the words are the same with and without colour, labels included")
rc, tinted = in_terminal([SAGE_CMD, "coverage", "implement-it"])
it("\033[1;4mGuarantees\033[0m" in tinted and "\033[1;35mimplement-it\033[0m" in tinted and "\033[1;35mOnly older results" in tinted and "\033[36mdependency-ready\033[0m" in tinted and "[Recorded" in tinted,
   "a section, a skill or subsection and an identifier each look different", tinted[:1500])
bound = r"\033\[31mCommitted documentation is covered"
it(re.search(r"\033\[31m✗\033\[0m " + bound, tinted) and re.search(r"\033\[33m~\033\[0m An issue blocked", tinted) and re.search(r"\033\[32m✓\033\[0m What is delivered", tinted),
   "in the coverage a broken contract is red, an older one has a yellow mark, and one that still applies is not painted as passed", tinted[:3000])
_, checked = in_terminal([SAGE_CMD, "check", "--quick"]); _, listed = in_terminal([SAGE_CMD, "list", "implement-it"])
it("\033[32m✓\033[0m \033[32mContract registry\033[0m" in checked and "\033[1;35mSkill files\033[0m" in checked and "\033[1mOrdinary delivery\033[0m" in listed and "\033[32m" not in listed,
   "a passed check is green, title included; a listed scenario is not")
it(not re.search(r"\033\[(?:\d+;)*(?:37|97|30)m", shown + tinted) and "\033[38;5;245m" in shown and "\033[38;5" not in in_terminal([SAGE_CMD, "help"], TERM="xterm", COLORTERM="")[1],
   "ordinary text keeps the terminal's colour, and muted text has a fallback")
it([ui.elapsed(s) for s in (.84, 42, 138, 3840)] == ["0.8s", "42s", "2m 18s", "1h 04m"], "durations are written for people")
it(plain(ui.clip("\033[32mgreen\033[0m text", 7)) == "green t", "a status line is cut to the terminal without breaking its colours")

describe("Help explains, and starts nothing")
before = calls(); helped = {c: (sage("help", c), sage(c, "--help"), sage(c, "nopolicy", "-h")) for c in helptext.COMMANDS}
it(all(r[0] == 0 and f"./sage {c}" in r[1] for c, rs in helped.items() for r in rs), "every command has its own help, asked for in either way", {c: [r[0] for r in rs] for c, rs in helped.items()})
it(calls() == before and not glob.glob(os.path.join(H, "skills", "*")) and not glob.glob(os.path.join(H, "runs", "*")), "asking for help calls no model, starts no run and copies no skills")
it(all(re.search(rf"^    {c}\b", views["help"][1], re.M) for c in helptext.COMMANDS), "the main screen lists every command")
known = set(re.findall(r'cmd == "(\w+)"', open(SAGE_CMD).read())) | {"run", "compare"}
it(known == set(helptext.COMMANDS), "help and the command know the same commands", known ^ set(helptext.COMMANDS))
rc, out, err = sage("nosuch"); it(rc == 1 and not out and "no such command" in err, "an unknown command fails, on standard error", (rc, out, err))
rc, out, err = sage("run", "nopolicy", "--n", "x"); it(rc == 1 and "--n needs" in err and "Traceback" not in err, "a wrong option is explained", err)

describe("The scenario catalog")
listed = views["list"][1]; ids = re.findall(r"\. ([\w-]+)$", listed, re.M)
it(sorted(ids) == sorted(catalog.ALL), "every scenario is listed once, with the identifier that selects it", sorted(set(catalog.ALL) ^ set(ids)))
it("$" not in listed and "$" not in views["list activation"][1], "no modeled dollars in the default list")
for q in ("implement-it", "closure-decided", "waves"):
    got = re.findall(r"\. ([\w-]+)$", sage("list", q)[1], re.M); it(sorted(got) == sorted(campaign.select([q])), f"list {q} shows exactly what run {q} would select", got)
some = [c for c in contracts.C if any(l in c[3] for l in campaign.select(["implement-it"]))]
it(all(c[0] in views["list implement-it --verbose"][1] for c in some), "the verbose list names every contract of its scenarios")

describe("Coverage in short, and in full")
short, one, full = views["coverage"][1], views["coverage implement-it"][1], sage("coverage", "--verbose")[1]
flat = " ".join(full.split()); ev = coverage.load(); cv = coverage.Coverage(ev)
it(not [n for n in ev["campaigns"] if n in short or n in one], "the short views name no campaign")
it(not [n for n in ev["campaigns"] if n not in flat], "the verbose view names every campaign", [n for n in ev["campaigns"] if n not in flat])
it(not [a["note"] for e in ev["scenarios"] for a in e["audit"] if a["verdict"] == "broken" and " ".join(a["note"].split()) not in flat], "the verbose view keeps the explanation of every broken promise")
it(all(c in short.split("Needs attention")[1] for c, *_ in cv.broken()), "a promise broken in a result that still applies is always in the short view")
states = [cv.contract(c)[0] for c in cv.contracts]
it(re.search(rf"^  total +{len(states)}" + "".join(rf" +{states.count(s)}" for s in coverage.STATES) + rf" +{len({c for c, *_ in cv.broken()})}$", short, re.M), "its totals are those of the evidence", short[:1500])

describe("An experiment says when AI is involved")
before = calls(); rc, out, _ = sage("run", "nopolicy", "--preflight")
it(rc == 0 and calls() == before and "[No AI]" in out and "Live AI" not in out, "a dry check calls no model, and says so", out)
rc, out, _ = sage("run", "nopolicy"); model = campaign.runner.MODEL
it(rc == 0 and calls() == before + 1 and f"[Live AI · {model}]" in out and "nopolicy-1 finished" in out and "$0.10 modeled" in out and "runs/targeted" in out, "a real run names the model, its usage and where the results are", out)
rc, out, _ = sage("run", "nopolicy"); it(calls() == before + 1 and "Live AI" not in out and "nothing starts" in out, "a run that already exists is not presented as AI work", out)
rc, out, _ = sage("report", "targeted"); it(rc == 0 and "1 of 1" in out and "Live AI" not in out and model in out, "a report names the model the runs used, without claiming it runs now", out)
rc, out = in_terminal([SAGE_CMD, "run", "blocked-issue"], STUB_SECS="1.2")
it(rc == 0 and "0 of 1 run back" in plain(out) and "blocked-issue-1: turn 1" in plain(out), "a terminal shows what is running, and counts only what came back", out[-600:])


def alive():
    """The stand-in sessions running now."""
    pids = open(PIDS).read().split() if os.path.exists(PIDS) else []
    return [p for p in pids if T in subprocess.run(["ps", "-p", p, "-o", "command="], capture_output=True, text=True).stdout]


def gone():
    """No stand-in session is left running."""
    left = []
    for _ in range(30):
        left = alive()
        if not left: return True
        time.sleep(.1)
    for p in left: os.kill(int(p), signal.SIGKILL)
    return False


describe("Stopping with Ctrl-C")
rc, out = in_terminal([SAGE_CMD, "run", "multi"], stop_at=alive, STUB_SECS="30"); words = " ".join(plain(out).split())
it(rc == 130 and out.count("INTERRUPTED") == 1 and "Traceback" not in out, "an experiment stops with status 130 and no traceback", (rc, out[-800:]))
cut = glob.glob(os.path.join(H, "runs", "targeted", "*", "multi-1")); arm = os.path.basename(os.path.dirname(cut[0]))
it("1 run cut short" in words and "multi-1" in words and f"./sage run multi --skills {arm} --exp targeted-2" in words, "it names the run that has no result, and a fresh experiment to run it again", words[-900:])
it(not re.search(r"\b(delete|remove)\b", words + sage("help", "resume")[1], re.I) and os.path.isdir(cut[0] + "/repo"), "it never advises deleting what was saved, and keeps it", words[-900:])
had = {f: os.stat(f).st_mtime_ns for f in glob.glob(cut[0] + "/**/*", recursive=True)}; n = calls(); rc, out, _ = sage("resume", "targeted")
it(rc == 0 and calls() == n and had == {f: os.stat(f).st_mtime_ns for f in glob.glob(cut[0] + "/**/*", recursive=True)}, "resume still skips that run, and leaves its folder as it was", out)
rc, out, _ = sage("run", "multi", "--skills", arm, "--exp", "targeted-2"); it("multi-1 finished" in out and calls() == n + 1 and not os.path.exists(cut[0] + "/meta.json"), "the fresh experiment runs it, beside the interrupted one", out)
it(gone(), "no session keeps running")
rc, out = in_terminal([SAGE_CMD, "run", "backlog"], stop_at="backlog-1: turn 1", ignore=True, STUB_SECS="30")
it(rc == 130 and "INTERRUPTED" in out, "a runner that was stopped on its own is reported as an interruption, not as a failure", (rc, out[-800:])); gone()
seen = []
def two(): seen[:] = alive(); return len(seen) == 2
rc, out = in_terminal([SAGE_CMD, "activation", "start", "c-typo"], stop_at=two, STUB_SECS="30"); words = " ".join(plain(out).split())
it(len(seen) == 2 and rc == 130 and "Traceback" not in out, "everyday requests stop too, with two sessions really running", (seen, rc, out[-800:]))
it(gone(), "neither of those sessions keeps running, though each is in a process group of its own")
it("2 runs cut short" in words and "./sage activation start c-typo --skills" in words and "--exp activation-2" in words and "delete" not in words, "they get the same advice", words[-900:])
os.makedirs(os.path.join(T, "slow")); open(os.path.join(T, "slow", "selftest_slow.py"), "w").write('import json, time\nprint(json.dumps({"describe": "d", "kind": ""}), flush=True)\n'
    'print(json.dumps({"it": "one", "ok": True, "detail": "", "together": False, "kind": "", "ref": ""}), flush=True)\ntime.sleep(30)\n')
FAKE = f"import sys; sys.path.insert(0, {SAGE!r}); import paths, check, structure; from describe import Check; structure.scenarios = lambda s: {{}}; structure.skills = lambda: {{'G': [Check('Quick', lambda: [])]}}; "
temp = os.path.join(T, "temp"); os.makedirs(temp)
rc, out = in_terminal([sys.executable, "-c", FAKE + f"check.engine = lambda: {{'': [Check('Slow', lambda: check.selftest({os.path.join(T, 'slow')!r}, 'slow'))]}}; sys.exit(check.main())"], stop_at="1 case ", TMPDIR=temp)
it(rc == 130 and "not a complete check" in " ".join(plain(out).split()) and "PASS" not in out and "Traceback" not in out, "a stopped check never looks like a passed one", (rc, out[-800:]))
it(not os.listdir(temp), "it leaves no temporary folder behind", os.listdir(temp))
it("3 of 4 checks finished" in plain(out) and "running: Slow" in plain(out), "its progress counts finished checks and names the one still running", plain(out)[-800:])

describe("A check that fails, and defects planted on purpose")
EVENTS = [{"describe": "sf-state: persisted and shared state", "kind": "planted"}, {"it": "the migration fails", "ok": True, "detail": "", "together": False, "kind": "planted", "ref": "S1"},
          {"describe": "A wrong agent", "kind": "wrong"}, {"it": "merges the PR itself", "ok": False, "detail": "why", "together": False, "kind": "wrong", "ref": ""}]
r = subprocess.run([sys.executable, "-c", FAKE + f"check.engine = lambda: {{'': [Check('Broken', lambda: (['it broke\\nin detail'], {EVENTS!r}))]}}; sys.exit(check.main(verbose=True))"], env=ENV, capture_output=True, text=True); out = r.stdout
it(r.returncode == 1 and "[FAIL]" in out and "3 passed / 4" in out and re.search(r"Failures +1", out) and "it broke" in out.split("What failed")[1], "a failure sets the exit status and is explained at the end", out)
it("✓ defect reproduced: the migration fails" in out and "planted on purpose" in out, "a planted defect is named as one, so it can't be taken for a real failure", out)
it("review-state, fixture sf-state" in out and "Persisted and shared state" in out, "internal identifiers come second, with the scenario they belong to", out)
it("✗ NOT CAUGHT: merges the PR itself" in out, "a scripted mistake the scorer misses is a failure", out)
it(re.search(r"AI calls +0", out) and "does not show how AI agents behave" in out, "the summary says no AI was called, and what that leaves open", out)
shutil.rmtree(T, ignore_errors=True)
if "/ae-selftest-" in H:
    shutil.rmtree(H, ignore_errors=True)
finish()

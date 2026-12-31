#!/usr/bin/env python3
"""No-model self-test of the command line: what it prints with and without a terminal, what it says about AI, that help starts nothing, and what an
interruption leaves behind. A scripted stand-in plays `claude` and logs each time it is called. Usage: selftest_cli.py"""
import fcntl, glob, os, pty, re, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import H, REPO, SAGE  # noqa: E402
import campaign, catalog, check, contracts, coverage, coverage_view, helptext, ui  # noqa: E402
from describe import describe, finish, it  # noqa: E402

T = tempfile.mkdtemp(prefix="cli-"); SAGE_CMD = os.path.join(REPO, "sage"); LOG = os.path.join(T, "calls"); PIDS = os.path.join(T, "pids")
os.makedirs(os.path.join(T, "bin"))
open(os.path.join(T, "bin", "claude"), "w").write(f'''#!{sys.executable}
import json, os, sys, time
a = sys.argv[1:]
if "--version" in a: print("stub"); sys.exit(0)
if "Reply OK." in a:  # the question about usage: an account with plenty left
    use = {{"utilization": .01, "resetsAt": time.time() + 3600}}
    print(json.dumps({{"type": "rate_limit_event", "rate_limit_info": {{"unifiedWindows": {{"five_hour": use, "seven_day": use}}}}}})); sys.exit(0)
if "claude-haiku-5-5" in a: print("no-question"); sys.exit(0)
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
AMBER, GREY, CYAN = "\033[1;38;5;136m", "\033[38;5;243m", "\033[36m"
_, checked = in_terminal([SAGE_CMD, "check", "--quick"]); _, listed = in_terminal([SAGE_CMD, "list", "implement-it"])
it("\033[32m✓\033[0m \033[32mContract registry\033[0m" in checked and AMBER + "Skill files\033[0m" in checked and "\033[1mSkill integrity\033[0m" in checked and "\033[1;4mAgentic Engineering Suite\033[0m" in checked and "\033[1mOrdinary delivery\033[0m" in listed and "\033[32m" not in listed,
   "a passed check is green, title included; a listed scenario is not")
_, main_help = in_terminal([SAGE_CMD, "help"]); _, run_help = in_terminal([SAGE_CMD, "help", "run"])
it(all(f"{CYAN}{c:11}\033[0m{GREY} " in main_help for c in helptext.COMMANDS) and f"{CYAN}--preflight\033[0m{GREY} builds" in main_help and f"{CYAN}NO_COLOR\033[0m" in main_help and "\033[1;4mGood to know\033[0m" in main_help
   and f"{GREY}repetitions A to B" in run_help and re.search(re.escape(CYAN) + r"--n A B *\033\[0m", run_help), "in the help, commands and options stand out from muted explanations", main_help[:1500])
basic = in_terminal([SAGE_CMD, "list", "implement-it"], TERM="xterm", COLORTERM="")[1]
it(not re.search(r"\033\[(?:\d+;)*(?:37|97|30)m", shown + main_help) and GREY in shown and "\033[38;5" not in basic and "\033[1;33mimplement-it" in basic and "\033[2m" in basic,
   "ordinary text keeps the terminal's colour, and grey and amber have a fallback")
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
it(not [a["note"] for e in ev["scenarios"] for a in e["audit"] if a["verdict"] == "broken" and " ".join(a["note"].split()) not in flat], "the verbose view keeps the explanation of every failure")
needs, limits = short.split("4. What requires attention?")[1].split("5. What are"); limits = limits.split("Combinations without")[0]
it(all(c in (needs if cv.unresolved(c, e) else limits) for c, _, _, e in cv.broken()), "a contract that failed in current evidence is always listed: as unresolved, or as an accepted limitation")
it(all(x["reason"] in flat and f"for {x['run']} only" in flat for x in ev["accepted"]), "the verbose view names the run each acceptance covers")
every = [s for c in cv.contracts for s in cv.within(c).values()]; now = sum(s in coverage_view.CURRENT for s in every)
it(f"{now} of {len(every)} have current evidence" in short and all(l in limits or l in short for c in cv.contracts for l, s in cv.within(c).items() if s not in coverage_view.CURRENT), "contract and scenario combinations are counted apart, and those without current evidence are named")
states = [cv.contract(c)[0] for c in cv.contracts]; now = sum(x in coverage_view.CURRENT for x in states); rest = [states.count("older"), states.count("untested")]
line = lambda name, *n: re.search(rf"^  {name} +" + " +".join(map(str, n)) + "$", short, re.M)
it(line("total", len(states), now, *rest, len({c for c, *_ in cv.broken()})) and line("Contracts", len(states), now, *rest), "its totals are those of the evidence", short[:2500])
it(line("total", len(states), *(states.count(x) for x in coverage.STATES)) is None and re.search(r"^  Contracts +" + " +".join(map(str, [len(states), *(states.count(x) for x in coverage.STATES)])) + "$", full, re.M),
   "exact, unchanged and reused are one number in the short view, and three in the verbose one", full[:200])
asked_for = [short.find(f"{n}. {q}") for n, q in enumerate(coverage_view.QUESTIONS, 1)]
it(-1 not in asked_for and asked_for == sorted(asked_for), "the five questions come in order", asked_for)
it(all(re.search(rf"^  {k} +\d+ +\d+ +\d+ +\d+$", short, re.M) for k in ("Contracts", "Scenarios", "Activation requests", "Handoffs")), "contracts, scenarios, requests and handoffs are counted separately")
own = " ".join((short + one).split())
for x in ev["accepted"]: own = own.replace(x["reason"], "")  # quoted from the evidence, in the owner's words
mixed = re.findall(r".{30}\b(?:guarantees?|exact|unchanged|reused|untested|broken|promises)\b", own, re.I); it(not mixed, "the short views use one word for one thing", mixed[:3])
it(re.search("Contract ◀─+▶ Scenario ─+▶ Run", short) and "is #42 still" in short and "Contract ◀" not in one and max(map(len, sage("coverage", COLUMNS="60")[1].splitlines())) <= 70, "the overview explains its words, one skill's view doesn't, and both have a form for a narrow terminal")

describe("Every coverage state, from made-up contracts and results")  # so new evidence, or a repaired contract, changes nothing here
MADE_UP = f"""
import sys; sys.path.insert(0, {SAGE!r})
import paths, activation, catalog, contracts, coverage, names, coverage_view
F = "implement-it/SKILL.md"; now = coverage.fingerprint(paths.SKILLS, F)
kinds = {{  # contract: (campaign, fingerprint its runs read, (held, broken, not reached))
    "exact": ("same", now, (2, 0, 0)), "unchanged": ("other", now, (2, 0, 0)), "reused": ("accepted", "old", (2, 0, 0)), "older": ("other", "old", (2, 0, 0)),
    "broken": ("same", now, (1, 1, 0)), "broken-older": ("other", "old", (1, 1, 0)), "untested": None}}
contracts.C = [(k + "-id", f"The {{k}} promise", F, ["in-" + k]) for k in kinds]; catalog.ALL = {{"in-" + k: {{}} for k in kinds}}; activation.ALL = {{}}
names.NAME = {{"in-" + k: (f"The {{k}} situation", "What happens.") for k in kinds}}
C = lambda build: {{"date": "2026-01-01", "build": build, "model": "a-model", "runtime": "1"}}
ev = {{"builds": {{"b1": {{"skills": coverage.whole(paths.SKILLS), "commit": ""}}, "b2": {{"skills": "x", "commit": ""}}}},
      "campaigns": {{"same": C("b1"), "other": C("b2"), "accepted": C("b2")}}, "requests": [],
      "reuse": [{{"campaign": "accepted", "scenarios": ["in-reused"], "files": {{F: ["old", now]}}, "reason": "r", "accepted": "someone"}}],
      "scenarios": [{{"scenario": "in-" + k, "campaign": v[0], "date": "2026-01-01", "runs": ["a", "b"], "contracts": {{k + "-id": list(v[2])}}, "guidance": {{F: v[1]}},
                     "audit": [{{"run": "a", "contract": k + "-id", "verdict": "broken", "note": f"why {{k}} failed"}}] if v[2][1] else []}} for k, v in kinds.items() if v]}}
coverage_view.show(*{{}}, ev=ev)
"""
def made_up(args, **env):
    rc, out = in_terminal([sys.executable, "-B", "-c", MADE_UP.replace("*{}", args)], **env); return out.replace("\r", "") if rc == 0 else f"exit {rc}: {out}"
brief, deep, everything = made_up("'implement-it'"), made_up("'implement-it', True"), made_up("None")
row = lambda out, sign, title, state: re.search(re.escape(sign) + " " + re.escape(title) + r" \S*\.{2,}\S* " + re.escape(state), out)
paint = lambda code, t: f"\033[{code}m{t}\033[0m"
for state, sign, code, short_word, full_word in (("exact", "✓", 32, "current", "exact"), ("unchanged", "✓", 32, "current", "unchanged"), ("reused", "✓", 36, "current", "reused"), ("older", "~", 33, "outdated", "outdated"), ("untested", "-", 33, "never tested", "never tested")):
    it(row(brief, paint(code, sign), f"The {state} promise", paint(32 if short_word == "current" else 33, short_word)) and row(deep, paint(code, sign), f"The {state} promise", paint(code, full_word)), f"{state}: its mark and state have their colour, and its title is neutral, so nothing looks passed or failed", brief[:3000])
it(all(row(o, paint(31, "✗"), paint(31, "The broken promise"), paint(32, w) + paint(31, ", with failures")) for o, w in ((brief, "current"), (deep, "exact"))), "a failure: red cross and title, and still said to be current", brief[:3000])
it(paint(31, "✗") + " " + paint(31, "exact, held in 1 of 2 runs, same") in deep and paint(33, "~") + " outdated, held in 1 of 2 runs, other" in deep, "a result with a failure has a red cross while it applies, and the outdated mark once it doesn't", deep[:4000])
needs = plain(brief).split("What requires attention?")[1]; order = ["Unresolved: contracts with failures (1)", "The broken promise", "Contracts never tested (1)", "The untested promise", "Failed in results now outdated", "The broken-older promise", "Contracts with only outdated results (2)", "History: 1 result"]
it(all(x in needs for x in order) and [needs.index(x) for x in order] == sorted(needs.index(x) for x in order), "the short view keeps unresolved failures, gaps and earlier failures apart, each under its own heading", needs)
it("why broken failed" in deep and "why broken-older failed" in deep, "the verbose view explains every failure", deep[:4000])
it(re.search(r"^  total +7 +4 +2 +1 +1$", plain(everything), re.M) and "Not reached: 6 missing" in " ".join(plain(everything).split()), "the totals count each contract once, failures separately, and say what the release objective lacks", plain(everything)[:2000])
it("\033[1;4mWhat requires attention?\033[0m" in brief and AMBER + "implement-it\033[0m" in brief and AMBER + "Contracts with only outdated results" in brief and CYAN + "exact-id\033[0m" in brief and CYAN + "[Recorded · a-model]" in brief,
   "a section, a skill or subsection, an identifier and the label each look different", brief[:1500])
it("\033[" not in made_up("'implement-it'", NO_COLOR="1") and "✗ The broken promise" in made_up("'implement-it'", NO_COLOR="1"), "without colour, the marks and words still tell the states apart")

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
rc, out = in_terminal([sys.executable, "-c", FAKE + f"check.engine = lambda: {{'': [Check('Slow', lambda: check.selftest({os.path.join(T, 'slow')!r}, 'slow'))]}}; sys.exit(check.main())"], stop_at="3 of 4 checks finished · 1 case ", TMPDIR=temp)
it(rc == 130 and "not a complete check" in " ".join(plain(out).split()) and "PASS" not in out and "Traceback" not in out, "a stopped check never looks like a passed one", (rc, out[-800:]))
it(not os.listdir(temp), "it leaves no temporary folder behind", os.listdir(temp))
it("3 of 4 checks finished" in plain(out) and "running: Slow" in plain(out), "its progress counts finished checks and names the one still running", plain(out)[-800:])

describe("The two parts of the check")
engine, suite = (p.checks() for p in check.parts()); quick = [c.name for p in check.parts(quick=True) for c in p.checks()]; names_ = [c.name for c in engine + suite]
it(engine and suite and len(set(names_)) == len(names_), "no check is in both parts, and none is listed twice", names_)
files = {f[9:-3] for d in (os.path.join(SAGE, "tests"), check.structure.CHECKS) for f in os.listdir(d) if re.fullmatch(r"selftest_\w+\.py", f)}; ran = []; own, check.selftest = check.selftest, lambda d, name, *a: (ran.append(name), ([], []))[1]
for c in [c for p in check.parts() for c in p.checks() if c.name not in quick]: c.run()
check.selftest = own; it(set(ran) == files, "together they run every self-test file", files ^ set(ran))
it(set(quick) < {c.name for c in suite}, "the quick checks all belong to the suite", quick)
it(set(check.LONGEST) <= set(names_), "every check that starts early exists", set(check.LONGEST) - set(names_))
early = [c.name for c in check.in_order(suite)]; it(sorted(early) == sorted(c.name for c in suite) and early[0] == next(n for n in check.LONGEST if n in early), "starting the longest first loses none")
PAIR = f"""import sys, threading, time; sys.path.insert(0, {SAGE!r}); import paths, check, structure; from describe import Check; lock = threading.Lock(); now, most, began = 0, 0, []
def job(name, problems=(), secs=0):
    def go():
        global now, most
        with lock: began.append(name); now += 1; most = max(most, now)
        time.sleep(secs)
        with lock: now -= 1
        return list(problems), [{{'describe': 'Block', 'kind': ''}}, {{'it': 'a case of ' + name, 'ok': not problems, 'detail': '', 'together': False, 'kind': '', 'ref': ''}}]
    return Check(name, go)
ENGINE, SUITE = [job('Tool', secs=.1)], [job('Scorer', secs=.1)]
structure.skills = lambda: {{'G': [Check('Quick', lambda: [])]}}; structure.registry = lambda: {{}}; check.engine = lambda: {{'': ENGINE}}; structure.scenarios = lambda s: {{'S': SUITE}}
"""
def paired(*words, change="", after="", **env):
    r = subprocess.run([sys.executable, "-c", PAIR + change + f"\nrc = check.main(**check.asked({list(words)!r}))\n{after}\nsys.exit(rc)"], env=ENV | env, capture_output=True, text=True); return r.returncode, r.stdout, r.stderr
both, one_, two_, fast, fast_ = (paired(*w.split()) for w in ("", "engine", "suite", "--quick", "suite --quick"))
it(both[0] == 0 and "[PASS]  Complete check: both parts passed." in both[1] and all(re.search(p, both[1]) for p in (r"✓ Sage Engine: 1 of 1 checks passed · 1 cases? · ", r"✓ Agentic Engineering Suite: 2 of 2 checks passed", r"  Sage Engine +1/1 +1 ", r"  complete check +3/3 +2 ", r"Failures +0\n +AI calls +0")),
   "both parts give their own result, then one result for all", both)
it(both[1].index("  Sage Engine\n") < both[1].index("Tool") < both[1].index("  Agentic Engineering Suite\n") < both[1].index("Scorer") < both[1].index("  Result\n"), "the engine comes first, then the suite, then the result")
for (rc, out, _), label, has, lacks, other in ((one_, "ENGINE ONLY", "Tool", "Scorer", "Agentic Engineering Suite"), (two_, "SUITE ONLY", "Scorer", "Tool", "Sage Engine"), (fast, "QUICK CHECKS ONLY", "Quick", "Scorer", "Sage Engine"), (fast_, "QUICK CHECKS ONLY", "Quick", "Tool", "Sage Engine")):
    it(rc == 0 and f"[PASS · {label}]" in out and has in out and lacks not in out and re.search(rf"  {other} +not run", out) and "This is not the complete check." in out and check.POLICY in out and "[PASS]" not in out and "complete check  " not in out,
       f"{label.lower()}: it runs nothing else, and never looks like a complete pass", out)
it("1 of 3 checks ran, and passed" in fast[1], "a quick run says how much it left out", fast[1])
deep = [paired(*w, "--verbose") for w in ((), ("engine",), ("suite",))]; it(all(d[0] == 0 for d in deep) and [["a case of " + n in d[1] for n in ("Tool", "Scorer")] for d in deep] == [[True, True], [True, False], [False, True]], "--verbose shows the cases of the parts that ran", deep)
for side, title, rest in (("ENGINE", "Sage Engine", "suite"), ("SUITE", "Agentic Engineering Suite", "engine")):
    bad_ = f"{side}[:] = [job('Broken', ['it broke'])]"; whole_, alone, spared = paired(change=bad_), paired(side.lower(), change=bad_), paired(rest, change=bad_)
    it(whole_[0] == 1 and f"[FAIL]  Complete check: {title} failed." in whole_[1] and "PASS" not in whole_[1] and re.search(rf"✗ {title}: \d of \d checks passed, 1 failed", whole_[1]), f"a failure in the {side.lower()} fails the complete check", whole_)
    it(alone[0] == 1 and f"[FAIL · {side} ONLY]" in alone[1] and spared[0] == 0, "it fails that part alone, and not the other", (alone, spared[0]))
NO = "def no(): raise structure.Skipped('no PHP here')\nstructure.skills = lambda: {'G': [Check('Quick', lambda: [])"
SKIPS = NO + ", Check('Php', no)]}\n"; FAILS = "structure.skills = lambda: {'G': [Check('Quick', lambda: ['it broke'])]}\nENGINE[:] = [job('Tool', ['it broke'])]\n"
MIXED = NO.replace("lambda: []", "lambda: ['it broke']") + ", Check('Php', no)]}\n"; TOOL = "def no(): raise structure.Skipped('no PHP here')\n"; ONLY = {"": "", "engine": "ENGINE ONLY", "suite": "SUITE ONLY", "--quick": "QUICK CHECKS ONLY", "suite --quick": "QUICK CHECKS ONLY"}
for words, only in ONLY.items():
    for what, status, kind, change in (("passed", 0, "PASS", ""), ("failed", 1, "FAIL", FAILS), ("skipped", 2, "INCOMPLETE", TOOL + "ENGINE.append(Check('Php', no))" if words == "engine" else SKIPS),
                                       ("failed and skipped", 1, "FAIL", TOOL + "ENGINE[:] = [job('Tool', ['it broke']), Check('Php', no)]" if words == "engine" else MIXED)):
        rc, out, err = paired(*words.split(), change=change); skips = "skipped" in what; label = " · ".join(x for x in (kind, only, "1 SKIPPED" if skips else "") if x)
        it(rc == status and f"[{label}]" in out and ("PASS" in out) == (status == 0) and ("What could not run" in out) == skips and bool(re.search(r"- Php \.+ no PHP here", out)) == skips and ("This is not the complete check." in out) == bool(only) and not err,
           f"{f'check {words}'.strip()}, {what}: status {status}, and the label {label}", (rc, out, err))
rc, out, _ = paired(change=SKIPS); it("Complete check: nothing failed, but 1 check could not run." in out and "both parts passed" not in out and "- Agentic Engineering Suite: 2 of 3 checks passed, 1 skipped" in out and "every check must run" in out and "This result holds" not in out and "This result holds" in both[1], "a check that was skipped is not counted as passed, and such a result is not one to reuse", out)
rc, out, _ = paired("--quick", change=SKIPS); it("1 of 4 checks ran: nothing failed, but 1 check could not run." in " ".join(out.split()), "nor as one that ran", out)
bare = os.path.join(T, "no-php"); os.makedirs(bare)
TOOLS = ("dirname", "basename", "cmp", "cut", "grep")  # what shared/sync.sh needs
for name in ("git", "python3", *TOOLS): os.symlink(sys.executable if name == "python3" else shutil.which(name), os.path.join(bare, name))
rc, out, _ = sage("check", "--quick", PATH=bare); it(rc == 2 and "[INCOMPLETE · QUICK CHECKS ONLY · 1 SKIPPED]" in out and "PHP is not installed" in out, "the real command, on a computer without PHP, says that PHP is missing", (rc, out[-1500:]))
for name in TOOLS: os.remove(os.path.join(bare, name))
rc, out, _ = sage("check", "--quick", PATH=bare); it(rc == 2 and "2 SKIPPED]" in out and "shared/sync.sh needs dirname, basename, cmp, cut, grep" in " ".join(out.split()) and "✓ Every copy of the shared guidance" not in out, "without the programs that compare the shared guidance, that check is not a pass either", (rc, out[-1500:]))
home = os.path.join(T, "copies"); os.makedirs(os.path.join(home, "shared")); script = os.path.join(home, "shared", "sync.sh"); own, check.structure.REPO = check.structure.REPO, home
for what, body, want in (("stops early and explains it only on stderr", "echo 'unknown consumer: x' >&2; exit 1", ["unknown consumer: x"]), ("stops without a word", "exit 3", ["shared/sync.sh --check stopped with status 3 and said nothing"]),
                         ("finds a copy that differs", "echo 'drift: x'; exit 1", ["drift: x"]), ("finds nothing", "echo identical", [])):
    open(script, "w").write("#!/bin/sh\n" + body + "\n"); os.chmod(script, 0o755); found = check.structure.shared_copies(); it(found == want, f"when the comparison of the shared guidance {what}, the check {'fails with those words' if want else 'passes'}", found)
check.structure.REPO = own
def missing(name, *gone):
    """Why that self-test is skipped where those programs are missing, or "" when it is started."""
    real, start = shutil.which, subprocess.Popen; shutil.which = lambda x, *a, **k: None if x in gone else f"/bin/{x}"
    def started(*a, **k): raise OSError("started")
    subprocess.Popen = started
    try: check.selftest(check.SAGE_TESTS, name)
    except check.structure.Skipped as e: return str(e)
    except OSError: return ""
    finally: shutil.which, subprocess.Popen = real, start
it([missing("commits", "zsh"), missing("commits", "zsh", "shasum"), missing("usage", "git"), missing("usage", "zsh"), missing("commits")] == ["zsh is not installed", "zsh and shasum are not installed", "git is not installed", "", ""], "a self-test without a program it needs is skipped and names it, and the others still start", missing("commits", "zsh"))
it(set(check.NEEDS) <= files, "every self-test with needs of its own exists", set(check.NEEDS) - files)
said_ = " ".join(sage("help", "check")[1].split()); it(all(x in said_ for x in ("Exit status: 0 when every check you asked for ran and passed", "1 when a check failed", "2 when none failed but one could not run", "130 when you stop it")), "the help explains each status", said_)
rc, out, _ = paired(change="ENGINE[:] = [job(f'E{i}', secs=1) for i in range(12)]; SUITE[:] = [job('Scorer', secs=1)]\nstructure.skills = lambda: {}"); times = [float(x) for x in re.findall(r"^  (?:Sage Engine|Agentic Engineering Suite|complete check) .* ([\d.]+)s$", out, re.M)]
it(rc == 0 and len(times) == 3 and 2 <= times[0] < 6 and 1 <= times[1] < 2.5 and times[2] > times[0] + .5, "a part's time runs from its first check starting to its last one finishing, without the wait before it or the sum of its checks", times)
for words in (["engin"], ["engine", "--quick"], ["engine", "suite"], ["--quik"], ["suite", "all"]):
    rc, out, err = sage("check", *words); it(rc == 1 and not out and err.strip() and "Traceback" not in err, f"check {' '.join(words)}: refused, and nothing runs", (rc, out, err))
rc, out, _ = paired(change="ENGINE[:] = [job(f'E{i}', secs=.05) for i in range(12)] + [job('Slowest')]\ncheck.LONGEST = ['Slowest']", after="print('BEGAN', began[0], 'MOST', most)")
it(rc == 0 and "BEGAN Slowest MOST 6" in out and out.index("✓ E0") < out.index("✓ E11") < out.index("✓ Slowest"), "the longest starts first, six run at once, and the order shown stays the same", out)
narrow = [l for w in ("60", "80") for a in ("", "engine", "suite --quick") for l in paired(*a.split(), COLUMNS=w)[1].splitlines() if len(l) > int(w)]; it(not narrow, "the result fits a narrow terminal", narrow)
rc, out = in_terminal([sys.executable, "-c", PAIR + "SUITE[:] = [job('Slow', secs=5)]; structure.skills = lambda: {}\nsys.exit(check.main())"], stop_at="Sage Engine: 1 of 1"); it(rc == 130 and "INTERRUPTED" in out and "1 of 2 results shown" in " ".join(plain(out).split()) and "PASS" not in out and "Complete check" not in out,
   "stopped after one part passed, it is not a pass", (rc, out[-800:]))
said_ = " ".join((sage("help", "check")[1] + both[1] + one_[1]).split()); it("before every commit" not in said_ and "before an issue is delivered" in said_ and "Before an issue is delivered" in said_, "the help and the messages ask for the complete check before delivery, not before every commit", said_)

describe("A check that fails, and defects planted on purpose")
EVENTS = [{"describe": "sf-state: persisted and shared state", "kind": "planted"}, {"it": "the migration fails", "ok": True, "detail": "", "together": False, "kind": "planted", "ref": "S1"},
          {"describe": "A wrong agent", "kind": "wrong"}, {"it": "merges the PR itself", "ok": False, "detail": "why", "together": False, "kind": "wrong", "ref": ""}]
r = subprocess.run([sys.executable, "-c", FAKE + f"check.engine = lambda: {{'': [Check('Broken', lambda: (['it broke\\nin detail'], {EVENTS!r}))]}}; sys.exit(check.main(verbose=True))"], env=ENV, capture_output=True, text=True); out = r.stdout
it(r.returncode == 1 and "[FAIL]" in out and re.search(r"complete check +3/4 ", out) and re.search(r"Failures +1", out) and "it broke" in out.split("What failed")[1], "a failure sets the exit status and is explained at the end", out)
it("✓ defect reproduced: the migration fails" in out and "planted on purpose" in out, "a planted defect is named as one, so it can't be taken for a real failure", out)
it("review-state, fixture sf-state" in out and "Persisted and shared state" in out, "internal identifiers come second, with the scenario they belong to", out)
it("✗ NOT CAUGHT: merges the PR itself" in out, "a scripted mistake the scorer misses is a failure", out)
it(re.search(r"AI calls +0", out) and "does not show how AI agents behave" in out, "the summary says no AI was called, and what that leaves open", out)
shutil.rmtree(T, ignore_errors=True)
if "/ae-selftest-" in H:
    shutil.rmtree(H, ignore_errors=True)
finish()

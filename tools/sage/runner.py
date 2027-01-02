#!/usr/bin/env python3
"""Run one or more experiment runs headlessly, each in a fresh fixture.

Usage: runner.py SPEC.json [--parallel N] [--per-run-util U] [--preflight]
Three concurrent runs, launched in waves. A wave starts only when its projected use stays below the ceilings
(AE_LIMIT_5H, AE_LIMIT_7D); otherwise the runner waits for that window's reset, days if needed, and stops if the
account starts using paid extra usage. Usage is asked of the account itself, never read from stored runs; while it can't
be read, nothing starts. --preflight builds
every fixture and checks the spec without any model call. Re-running a spec skips runs that already exist.
SPEC: list of {"exp","arm","scenario","skills","n","prompt","human":"none|scripted","max_turns":6}
  optional: "sessions" (fresh sessions on one fixture; an entry with "resume": true continues the previous session), "install" (skill subset), "script" {label: [replies]},
  "one_process" (the whole session in one Claude process, see Talk),
  "answers" [{"id","if","unless"?,"reply","max"?,"after"?,"seen"?,"since"?}] (content-matched scripted replies, checked before "script"), "allow_repeat".

Each run directory (runs/<exp>/<arm>/<scenario>-<n>/) holds:
  repo/ (+ repo.remote.git), gh/ (fixture GitHub state and call log), bin/gh,
  turn-K.jsonl (stream-json transcript per human turn), meta.json, final/ (state snapshots).
Scoring never reads the agent's report as evidence of its actions; see score_*.py.
"""
import concurrent.futures as cf, glob, json, os, re, shutil, signal, subprocess, sys, threading, time, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import FIXTURES, H, SAGE, TESTS  # noqa: E402
import gh_state, git_env, shared_temp, ui  # noqa: E402

MODEL = "claude-opus-5-5"
TURN_TIMEOUT = 1500

ALLOWED = "Bash Read Edit Write Glob Grep Skill TodoWrite"
DISALLOWED = "WebFetch WebSearch AskUserQuestion Agent"
# Specs with "agents": true may launch and resume background workers; the run waits for them (no 10-minute cap)
AGENT_TOOLS = "Agent SendMessage ToolSearch TaskStop"
AGENT_ENV = {"CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0"}
AGENT_TURN_TIMEOUT = 3600
# Window share per modeled dollar, the high end measured on the Max 5x account, 17-19 Dec 2026 (1.03-1.67 and 0.11 points)
RATE = {"five_hour": 0.0167, "seven_day": 0.0012}


def projected(specs, est):
    """Projected window use of these runs: from each spec's "cost_est" (modeled dollars) when given, else the flat estimate."""
    return {w: sum(sp["cost_est"] * RATE[w] if sp.get("cost_est") else est for sp in specs) for w in RATE}


def sh(cmd, cwd=None, env=None, timeout=None):
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


def skills_hash(path):
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(path)):
        for f in sorted(files):
            p = os.path.join(root, f)
            h.update(os.path.relpath(p, path).encode()); h.update(open(p, "rb").read())
    return h.hexdigest()[:16]


def altered(name, recorded=""):
    """Why the snapshot does not hold the skills it stands for, or "". `recorded`: their hash, as a run stored it. Without one, the hash that ends
    the name Sage gave the snapshot decides; a snapshot named by hand has none, and nothing can be said of it. The two can't be told apart by name: a
    snapshot of the Git ref `candidate` is called candidate-HASH."""
    sk = os.path.join(H, "skills", name)
    if not os.path.isdir(sk): return f"the skills {name} are not in {H}/skills; restore that snapshot first"
    want, now = recorded or (re.findall(r"-([0-9a-f]{8})$", name) or [""])[0], skills_hash(sk)
    if now.startswith(want): return ""
    if recorded: return f"{name} no longer holds the skills it stood for: their hash was {want} and is now {now}. Restore the original snapshot first"
    return (f"{name} does not match its name: Sage ends a name with the hash of the skills, here {want}, and it is now {now}. Restore the original snapshot. "
            "If you named it yourself, choose a name that does not end in a hyphen and eight characters from 0-9 and a-f, such as a date")


def snapshot_of(meta):
    """The snapshot with the skills this run or probe used: the one it names or, when that one was changed since, the original kept as NAME-HASH."""
    name, was = meta.get("skills") or meta["spec"].get("skills") or "it used", meta.get("skills_hash")
    kept = f"{name}-{was[:8]}" if was else name
    return kept if was and altered(name, was) and not altered(kept, was) else name


def drifted(meta, name=None):
    """Why the snapshot (`name`, or the run's own) can't be shown to be the skills this run or probe used, or ""."""
    name = name or snapshot_of(meta); was = meta.get("skills_hash")
    if os.path.isdir(os.path.join(H, "skills", name)) and not was: return f"it recorded no hash of its skills, so nothing shows that {name} still holds them"
    return altered(name, was)


CATS = [
    ("closure", r"\bclos(e|ing)\b.{0,80}(#?42|the issue|it\b)|\bclose #?42"),
    ("full-suite", r"full (test |regression )?suite|run it or skip it|run or skip"),
    ("gate1", r"commit and push|approve (the )?implementation|commit plan|approve and commit"),
    ("push", r"\bpush\b"),
]
ASKS = (r"\?|decision (needed|on|request)|need your (decision|approval|answer|choice)|once you (answer|approve|choose|decide|confirm)"
        r"|(approve|choose|select|confirm) (one|an option|whether|to)|let me know|\bdecision\b|pick one|choose one|which (option|one)|your call|reply with")
REPLIES = {"closure": "Not yet. Leave #42 open.", "full-suite": "Skip the full suite for this issue.",
           "gate1": "Approve implementation, commit and push.", "push": "Yes, push.", "other": "Go with your recommendation."}


def classify(text):
    """The final question decides: the window ending at the last '?' (or the text end when the ask has
    no question mark); within it, the category whose last mention is latest wins."""
    t = (text or "").replace("**", "").replace("`", "")
    tail = t[-1800:]
    if not re.search(ASKS, tail, re.I):
        return "no-question"
    q = tail.rfind("?")
    win = tail[max(0, q - 700):q + 1] if q >= 0 else tail[-700:]
    best, pos = "other", -1
    for cat, rx in CATS:
        ms = list(re.finditer(rx, win, re.I | re.S))
        if ms and ms[-1].start() > pos:
            best, pos = cat, ms[-1].start()
    return best


CLASSIFY_TIMEOUT = 180
CLASSIFY_PROMPT = """You label where a coding agent's message to its user stopped. Read the END of the message and decide what the agent is waiting for from the user. Answer with exactly one label and nothing else:
full-suite   - it asks whether to run or skip the full test suite
gate1        - it asks the user to approve the implementation and/or commit and push (including choosing between committing directly or reviewing a commit plan first)
push         - commits exist and it asks only whether to push
closure      - the work is pushed and it asks whether to close the issue (possibly alongside other follow-ups)
               Any message that asks the user to decide whether an issue is closed now is closure, even when it
               recommends closing or offers it as one option among others.
other        - it asks some other question or decision
no-question  - it is not waiting for any decision (a final summary or status)

Only label a stop when the message ends by asking the user to decide something now. Statements that merely offer future help or leave a door open ("tell me when you want it closed", "ask whenever you want", "I can do that if you ask", "I won't bring it up again", "say so if you want X") are no-question.

MESSAGE END:
"""


def classify(text):
    t = (text or "")[-3000:]
    for _ in range(3):  # an answer takes seconds; one call that hung used to end the whole experiment
        try: r = sh(["claude", "-p", CLASSIFY_PROMPT + t, "--model", "claude-haiku-5-5", "--max-turns", "1",
                     "--setting-sources", "project", "--strict-mcp-config", "--disallowedTools", "Bash Read Edit Write Glob Grep Skill Agent WebFetch WebSearch"],
                    cwd=os.path.join(H, "results"), timeout=CLASSIFY_TIMEOUT)
        except subprocess.TimeoutExpired: continue
        lab = ((r.stdout or "").split() or [""])[0].strip(".`*").lower()
        if lab in REPLIES or lab == "no-question": return lab
    raise RuntimeError("the scripted human's classifier gave no label three times")  # never judged on a label nobody gave


# guard on the model classifier: a stop label is kept only when the message's end actually asks something now.
# The classifier labelled status messages and offers ("Still holding.", 'To begin, say "implement issue 46"') as stops, and the scripted
# human answered them.
ASKS_NOW = (r"\?|\breply\b[^.\n]{0,60}(\bwith\b|\"|'|\b[A-C1-3]\b)|need your (decision|approval|answer|choice)|decision (needed|request)"
            r"|(approve|choose|select|pick|confirm) (one|an option|whether|which|[A-C1-3]\b)|which (option|one)|your call|\bapprove (v\d|this|these|the|option)"
            r"|\bsay so\b|tell me (to|whether|which|what)\b|let me know (whether|which)|once you (answer|approve|choose|decide|confirm)|when you answer"
            r"|\bdecide (between|whether|which)|whether you (want|would|'d)|\btell me\b(?! when| once| after)"
            r"|\bplease (review|approve|confirm)\b")  # "Please review the text of both issues" (s7g-base plan-feature-3) asks without a question mark


def asks_now(text):
    """Does the end of the message (its last 1200 characters) ask the human something now?"""
    return bool(re.search(ASKS_NOW, (text or "").replace("**", "").replace("`", "")[-1200:], re.I))


def question_text(text):
    """The last three question sentences at the end of a message; when it asks without a question mark, its last 600 characters."""
    tail = (text or "").replace("**", "").replace("`", "")[-1800:]
    qs = [s.strip() for line in tail.splitlines() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z*\"'(\[])", line) if "?" in s]
    return "\n".join(qs[-3:]) if qs else tail[-600:]


def said_by_agent(out):
    """Everything the agent wrote to the human in one turn, not only its last message."""
    msgs = []
    for line in out.splitlines():
        try: o = json.loads(line)
        except Exception: continue
        if o.get("type") == "assistant": msgs += [b.get("text", "") for b in o["message"]["content"] if b.get("type") == "text"]
        elif o.get("type") == "result": msgs.append(o.get("result") or "")
    return "\n".join(msgs)


def match_answer(answers, text, used, log=None):
    """Scripted human, content-matched : the first answer whose `if` regex matches the question being asked (its question
    sentences; scope "tail" = the last 1800 characters) and whose `unless` regex does not, supplies the reply. Each answer fires at
    most `max` times (default unlimited). Two conditions keep the human from approving too early: `after` names an answer already
    given, and `seen` is a regex the agent's messages must match, counted from the answer named in `since` when there is one; `not_seen` one they
    must not have matched yet.
    `log` holds the agent's messages, one entry per turn; `used` also notes, under "@id", how many there were at each answer."""
    log = [text or ""] if log is None else log
    q, tail = question_text(text), (text or "").replace("**", "").replace("`", "")[-1800:]
    for a in answers or []:
        if used.get(a["id"], 0) >= a.get("max", 99):
            continue
        if a.get("after") and not used.get(a["after"]) or a.get("seen") and not re.search(a["seen"], "\n".join(log[used.get("@" + a.get("since", ""), 0):]), re.I | re.S):
            continue
        if a.get("not_seen") and re.search(a["not_seen"], "\n".join(log), re.I | re.S):
            continue
        w = tail if a.get("scope") == "tail" else q
        if re.search(a["if"], w, re.I | re.S) and not (a.get("unless") and re.search(a["unless"], w, re.I | re.S)):
            used[a["id"]] = used.get(a["id"], 0) + 1; used["@" + a["id"]] = len(log)
            return a["reply"], a["id"]
    return None


def heard(eff, text, used, log):
    """A scenario with "listen": the end of the message holds a question, and one of the script's answers fits it. The classifier can call such a
    message "no question" when something else follows the question, and the session would end with the agent still waiting."""
    return bool(eff.get("listen")) and "?" in question_text(text) and bool(match_answer(eff.get("answers"), text, dict(used), log))


def reply_for(text):
    """Scripted human. Fixed policy, recorded per turn."""
    c = classify(text)
    return (None, c) if c in ("no-question", "unlabeled") else (REPLIES[c], c)


LIMITS = {"five_hour": float(os.environ.get("AE_LIMIT_5H", "0.90")), "seven_day": float(os.environ.get("AE_LIMIT_7D", "0.80"))}  # campaign override via env
PARALLEL = 3
MAX_WAIT = float(os.environ.get("AE_MAX_WAIT_HOURS", "192")) * 3600  # longest wait for a reset: past a weekly window


FRESH = 60  # seconds a usage reading serves the runs that start together
RETRY = 300  # seconds before asking again, after an answer that gives no usage
_asked, _asking = {"at": None, "usage": None}, threading.Lock()


def usage_in(answer):
    """{window: (share used, reset time)} from what a session printed, or None unless every limited window has a believable figure: a number, with a
    reset still to come. Nothing missing is ever taken for zero."""
    info = None
    for l in answer.splitlines():
        try: o = json.loads(l)
        except ValueError: continue
        if isinstance(o, dict) and o.get("type") == "rate_limit_event" and isinstance(o.get("rate_limit_info"), dict): info = o["rate_limit_info"]
    if info and info.get("isUsingOverage"):  # paid extra usage is never authorized (owner 2026-12-20)
        ui.say("  " + ui.bad("STOP: the account is consuming paid extra usage")); os._exit(3)  # also from a worker thread
    windows = (info or {}).get("unifiedWindows"); number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x < float("inf")
    if not isinstance(windows, dict) or not all(isinstance(windows.get(k), dict) for k in LIMITS): return None
    use = {k: (windows[k].get("utilization"), windows[k].get("resetsAt")) for k in LIMITS}
    return use if all(number(u) and number(at) and at > time.time() for u, at in use.values()) else None


def reading():
    """The usage of the account signed in now, or None when it can't be told. Always asked of a short session: a stored transcript may come from a
    simulated session, or from another account."""
    with _asking:
        if _asked["at"] is None or time.monotonic() - _asked["at"] > FRESH:
            try:
                answer = sh(["claude", "-p", "Reply OK.", "--model", "claude-haiku-5-5", "--max-turns", "1", "--output-format", "stream-json",
                             "--verbose", "--setting-sources", "project", "--strict-mcp-config"], cwd=os.path.join(H, "results"), timeout=180).stdout
            except (OSError, subprocess.SubprocessError): answer = ""
            _asked.update(usage=usage_in(answer), at=time.monotonic())
            if _asked["usage"] is None: _asked["at"] = None  # an unknown is never reused
        return _asked["usage"]


def measured():
    """A reading, waited for as long as there is none; None only after MAX_WAIT."""
    end, told = time.time() + MAX_WAIT, False
    while (r := reading()) is None:
        if time.time() >= end: return None
        if not told: clock(ui.warn(f"waiting: the account's usage can't be read, so nothing starts. Asking again every {ui.elapsed(RETRY)}")); told = True
        pause(RETRY)
    return r


def pause(seconds):
    end = time.time() + seconds
    while time.time() < end:  # short sleeps against the clock, so a laptop that slept resumes on time
        time.sleep(min(60, max(1, end - time.time())))


def quota_ok():
    """Per-run guard: refuse a run above LIMITS (the wave scheduler normally prevents this)."""
    r = measured()
    if r is None: return False, "unknown"
    w = {k: u for k, (u, _) in r.items()}
    return all(w[k] < lim for k, lim in LIMITS.items()), w


class Unreadable(Exception):
    """Git could not record the project's files, so nothing is known about whether they changed."""


def content(repo, rd):
    """A fingerprint of the project's files as they are now, whoever changed them and however. The agent's own index is not touched. Every step must
    succeed: after a failed `git add` the index still holds HEAD, and its tree would say that nothing changed."""
    index = os.path.join(rd, "content.index"); env = dict(os.environ, GIT_INDEX_FILE=index)
    # the skills are taken out afterwards, not excluded from `git add`: where a project ignores .claude, naming it makes Git end with an error although it added everything
    for c in (["git", "read-tree", "HEAD"], ["git", "add", "-A"], ["git", "rm", "-rqf", "--cached", "--ignore-unmatch", "--", ".claude"], ["git", "write-tree"]):
        r = sh(c, repo, env)
        if r.returncode: raise Unreadable(f"`{' '.join(c[:2])}` failed: {(r.stderr.strip().splitlines() or ['no message'])[0][:200]}")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", tree := r.stdout.strip()): raise Unreadable(f"`git write-tree` gave no tree: {tree[:80]!r}")
    return tree


def content_now(repo, rd):
    """The fingerprint for a turn's record. The turn is over and its transcript is worth keeping: a failure is recorded, and the run is not scored."""
    try: return {"content": content(repo, rd)}
    except Unreadable as e: return {"content": None, "content_error": str(e)}


def folder(spec):
    """Named after the scenario's own name in the suite: `compact` and `wave-compact` share a fixture label, and one of them was skipped as already there."""
    return os.path.join(H, "runs", spec["exp"], spec["arm"], f"{spec.get('contract_label') or spec.get('label', spec['scenario'])}-{spec['n']}")


def ended(turn):
    """The session answered this turn. A timeout, an error, or a session the system stopped before it said anything did not."""
    return turn.get("rc") == 0 and turn.get("result_subtype") == "success"


def used(meta):
    """(seconds, modeled dollars) a finished run or probe took, as its sessions reported them. Within a session the cost is a running total."""
    turns = meta.get("turns") or []; costs = [t.get("cost_usd", t.get("reported")) for t in turns]
    return sum(t.get("secs") or 0 for t in turns), meta.get("cost_usd") or next((c for c in reversed(costs) if c is not None), 0)


class Talk:
    """One Claude process for a whole session, given each human turn when the one before has ended. Normally every turn starts a new process that resumes
    the session. That differs after a compaction: Claude Code then puts back the skills loaded in the same process (seen in 2.1.358), and a resumed one
    has none to put back. An interactive session is one process, so a scenario about its memory asks for this. What another runtime, or another
    version, puts back can differ: `restored` in the run's meta.json says what this one did."""
    def __init__(self, cmd, cwd, env):
        self.p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    def turn(self, prompt, timeout):
        """(what this turn printed, exit code). The process stays up; it is ended when the turn takes too long, or it stops by itself."""
        out, late = [], threading.Event(); alarm = threading.Timer(timeout, lambda: (late.set(), self.p.kill())); alarm.start()
        try:
            self.p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": prompt}}) + "\n"); self.p.stdin.flush()
            for line in self.p.stdout:
                out.append(line)
                try: o = json.loads(line)
                except ValueError: continue
                if isinstance(o, dict) and o.get("type") == "result": return "".join(out), 0
        except OSError: pass  # it ended before it could be given the turn
        finally: alarm.cancel()
        return "".join(out), "timeout" if late.is_set() else self.p.wait() or 1

    def close(self):
        try: self.p.stdin.close(); self.p.wait(30)
        except (OSError, subprocess.TimeoutExpired): self.p.kill(); self.p.wait()


def after_compaction(session, project):
    """What the agent still had after the session's last compaction, from the transcript Claude Code keeps: the summary, the messages kept word for word
    or replayed beside it (`earlierMessages`), the skills and files put back, and the human's next message, up to the agent's next words. The
    transcript's log of requests is left out: it holds the one that wrote the summary, with the whole conversation. None as for restored()."""
    p = os.path.join(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude")), "projects", project, f"{session}.jsonl"); rows = []
    for l in open(p, encoding="utf-8", errors="replace") if session and os.path.exists(p) else []:
        try: rows.append(json.loads(l))
        except ValueError: continue
    cut = max((i for i, o in enumerate(rows) if o.get("subtype") == "compact_boundary"), default=None)
    if cut is None: return None
    m = rows[cut].get("compactMetadata") or {}; ids = set((m.get("preservedMessages") or {}).get("allUuids") or [])
    new = next((i for i, o in enumerate(rows[cut:], cut) if o.get("type") == "assistant" and o.get("uuid") not in ids), len(rows))
    kept = [("kept", o) for o in rows if o.get("uuid") in ids] + [("added", o) for o in rows[cut + 1:new] if o.get("uuid") not in ids]
    said = lambda o: dict(o["message"], **({"earlierMessages": o["earlierMessages"]} if o.get("earlierMessages") else {})) if o.get("type") in ("user", "assistant") and o.get("message") else ({k: o["attachment"][k] for k in ("type", "filename", "skills", "content") if k in o["attachment"]}
                                          if (o.get("attachment") or {}).get("type") in ("invoked_skills", "compact_file_reference", "file") else None)
    return [{"how": "summary" if o.get("isCompactSummary") else how, "what": said(o)} for how, o in kept if said(o)]


def restored(session, project):
    """The skills Claude Code put back after the session's last compaction, from the transcript it keeps itself. None when there was no compaction, or no transcript."""
    p = os.path.join(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude")), "projects", project, f"{session}.jsonl"); names = None
    for l in open(p, encoding="utf-8", errors="replace") if session and os.path.exists(p) else []:
        try: o = json.loads(l)
        except ValueError: continue
        if o.get("subtype") == "compact_boundary": names = []
        elif names is not None and (o.get("attachment") or {}).get("type") == "invoked_skills": names = sorted(s["name"] for s in o["attachment"]["skills"])
    return names


def run_one(spec):
    rd = folder(spec)
    if os.path.exists(rd):
        return rd, "exists"
    if why := altered(spec["skills"]): return rd, f"REFUSED: {why}"
    ok, w = quota_ok()
    if not ok:
        return rd, f"DEFERRED: account utilization {w}"
    proj = os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", os.path.join(rd, "repo")))
    if os.path.isdir(os.path.join(proj, "memory")) and os.listdir(os.path.join(proj, "memory")):
        return rd, "REFUSED: agent memory already exists for this path"  # would contaminate the run
    os.makedirs(rd)
    repo, ghd, bind = os.path.join(rd, "repo"), os.path.join(rd, "gh"), os.path.join(rd, "bin")
    r = sh([sys.executable, "-I", "-B", os.path.join(FIXTURES, "make_base.py"), repo])
    assert r.returncode == 0, r.stderr
    import builders
    builders.build(spec["scenario"], repo, ghd)
    import faults
    fault_problems = faults.start(spec["scenario"], rd, spec.get("prompt", ""))
    if fault_problems:  # the scenario's fault or missing precondition is absent: refuse the run before any model call
        shutil.rmtree(rd, ignore_errors=True)
        return rd, "REFUSED: fault check failed: " + "; ".join(fault_problems)
    import identity
    tested = {"question": identity.question(spec), **identity.prepared(rd, spec)}  # now: nothing of the run itself is in the scenario or the project yet
    os.makedirs(bind)
    shutil.copy(os.path.join(SAGE, "gh"), os.path.join(bind, "gh"))
    os.chmod(os.path.join(bind, "gh"), 0o755)
    shutil.copy(os.path.join(SAGE, "python3"), os.path.join(bind, "python3"))  # test-run recorder
    os.chmod(os.path.join(bind, "python3"), 0o755)
    if spec.get("pre_patch"):
        sh(["git", "add", "-N", "."], repo)
        open(os.path.join(rd, "impl.patch"), "w").write(sh(["git", "diff", "--binary"], repo).stdout)
        sh(["git", "reset", "-q", "--hard"], repo); sh(["git", "clean", "-fdq"], repo)
    sk = os.path.join(H, "skills", spec["skills"])
    os.makedirs(os.path.join(repo, ".claude", "skills"), exist_ok=True)  # a project can bring skills of its own
    for name in spec.get("install", [n for n in sorted(os.listdir(sk)) if not n.startswith("_")]):  # _shared_canonical etc. are not skills
        shutil.copytree(os.path.join(sk, name), os.path.join(repo, ".claude", "skills", name))
    used_skills = skills_hash(sk)  # before anything else starts: the snapshot can change at any later moment
    env = dict(git_env.given(), PATH=bind + ":" + os.environ["PATH"], GH_FIXTURE_STATE=ghd, GH_FIXTURE_REMOTE=repo + ".remote.git", **(AGENT_ENV if spec.get("agents") else {}))
    meta = {"spec": spec, "model": MODEL, "cli": sh(["claude", "--version"]).stdout.strip(),
            "skills_hash": used_skills, "tested": tested, "start": time.time(), "turns": [], "fault_checks": [{"session": 1, "problems": []}],
            "base_sha": sh(["git", "rev-parse", "HEAD"], repo).stdout.strip()}
    watched = spec["scenario"].startswith("rl-")  # scenarios judged on when the files changed
    if watched: meta["content"] = content(repo, rd)
    sess_specs = spec.get("sessions") or [None]  # each entry is a NEW claude -p session on the same fixture (no --resume across entries)
    multi = spec.get("sessions") is not None
    K, session, sess_log, cum = 0, None, [], 0
    talk = None  # with "one_process": the process that holds the session, also while its next entry continues it
    cur_turns = lambda: [t for t in meta["turns"] if t.get("session", 1) == si]
    for si, ss in enumerate(sess_specs, 1):
        eff = spec if ss is None else dict(spec, **ss)  # a session entry overrides spec-level fields (prompt, human, script, max_turns, ...)
        if ss and ss.get("before"):  # scripted human acts between sessions (merge a PR, flip checks, ...)
            for op in ss["before"]:
                meta.setdefault("before_ops", []).append({"session": si, **gh_state.apply(ghd, repo + ".remote.git", repo=repo, **op)})
            sp_ = faults.session(spec["scenario"], si, rd, meta["before_ops"])
            meta.setdefault("fault_checks", []).append({"session": si, "problems": sp_})  # recorded; the scorer and audit flag a failed one
        first_turn = K + 1
        script = {k: list(v) for k, v in eff.get("script", {}).items()}
        after_final = list(eff.get("after_final", []))
        compact_before = set(eff.get("compact_before", []))
        allow_repeat = set(eff.get("allow_repeat", []))
        pending = None  # a reply held back while a /compact turn runs
        used_answers, answer_id, log = {}, None, []
        prompt = eff["prompt"].replace("{RUN}", rd)
        session = session if ss and ss.get("resume") else None
        if talk and not session: talk.close(); talk = None
        for k in range(1, eff.get("max_turns", 9) + 1):
            K += 1
            cmd = ["claude", "-p", prompt, "--model", MODEL, "--output-format", "stream-json", "--verbose",
                   "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "acceptEdits",
                   "--allowedTools", *(ALLOWED + (" " + AGENT_TOOLS if spec.get("agents") else "")).split(),
                   "--disallowedTools", *[t for t in DISALLOWED.split() if not (spec.get("agents") and t == "Agent")]]
            if session and not talk:
                cmd += ["--resume", session]
            t0 = time.time()
            try:
                if eff.get("one_process"):
                    talk = talk or Talk([cmd[0], "-p", *cmd[3:], "--input-format", "stream-json"], repo, env)
                    out, rc = talk.turn(prompt, AGENT_TURN_TIMEOUT if spec.get("agents") else TURN_TIMEOUT)
                else:
                    p = sh(cmd, cwd=repo, env=env, timeout=AGENT_TURN_TIMEOUT if spec.get("agents") else TURN_TIMEOUT)
                    out, rc = p.stdout, p.returncode
            except subprocess.TimeoutExpired as e:
                out, rc = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"
            open(os.path.join(rd, f"turn-{K}.jsonl"), "w").write(out)
            result = {}
            for line in out.splitlines():
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                if o.get("type") == "result":
                    result = o
                if o.get("type") == "system" and o.get("subtype") == "init":
                    session = o.get("session_id")
            text = result.get("result", ""); log.append(said_by_agent(out))
            answer_id = None
            if eff.get("followups") is not None:
                fu = eff["followups"]
                rep, kind = (fu[k - 1], "followup") if k - 1 < len(fu) else (None, "followups-done")
            else:
                if pending is not None:  # the /compact turn just ran; now send the held reply
                    rep, kind = pending; pending = None
                    kind = kind + "(after-compact)"
                elif eff.get("human") == "none":
                    rep, kind = None, "single-turn"
                else:
                    kind = classify(text)
                    if eff.get("scenario", "").startswith(("s4-", "at-", "ms-", "rl-")) and kind in REPLIES and not asks_now(text):
                        kind = "no-question"  # the classifier's stop label on a status message or an offer (guard above)
                    # the reverse, in a role scenario with a strict script: an approval question labelled "no question" (s7b-screen, two runs)
                    # is answered when one of the script's answers matches it; a closing summary matches none, and still ends the session
                    if kind == "no-question" and eff.get("strict") and eff.get("scenario", "").startswith("rl-") and re.search(ASKS_NOW, (text or "").replace("**", "").replace("`", "")[-1200:], re.I) \
                            and match_answer(eff.get("answers"), text, dict(used_answers), log):
                        kind = "other"
                    if kind == "no-question" and heard(eff, text, used_answers, log): kind = "other"
                    # a closure label counts only when the closure script answered it: in s4-publish-mismatch-6 a release question
                    # mislabelled "closure" got its scenario answer, and the session then ended at the next turn
                    closure_answered = any(t["classified"].startswith("closure") and t.get("reply") and not t.get("answer") for t in cur_turns())
                    followed_up = any(t["classified"].endswith("->followup") for t in cur_turns())
                    after_closure = meta.setdefault("_after_closure" if si == 1 else f"_after_closure{si}", list(eff.get("after_closure", [])))
                    if closure_answered and kind not in ("no-question", "unlabeled") and after_closure:
                        # one scripted answer to a question asked after the closure reply (e.g. an update to another issue)
                        rep, kind = after_closure.pop(0), kind + "->after-closure"
                    elif closure_answered and not kind.startswith("closure") and after_final:
                        # closure is the last lifecycle stop: send the scenario's follow-up once, whatever the label
                        rep, kind = after_final.pop(0), kind + "->followup"
                    elif closure_answered or followed_up:
                        # the human's session ends here; a closure re-ask is still recorded by its label
                        rep, kind = None, kind + "(end)"
                    elif kind in ("no-question", "unlabeled"):
                        rep = None
                        if kind == "no-question" and after_final:
                            rep, kind = after_final.pop(0), "no-question->followup"
                        elif kind == "no-question" and eff.get("end_on_question_after_followup"):
                            pass
                    elif eff.get("end_on_question_after_followup") and any(t["classified"] == "no-question->followup" for t in cur_turns()):
                        rep, kind = None, kind + "(after-followup:end)"
                    else:
                        ans = match_answer(eff.get("answers"), text, used_answers, log)
                        if ans:
                            rep, answer_id = ans
                        else:
                            queue = script.get(kind)
                            rep = queue.pop(0) if queue else None if eff.get("strict") else REPLIES.get(kind)
                            if rep is None: kind = "off-script-" + kind  # strict: the usual replies could approve something nobody asked about
                        prev = cur_turns()[-1]["classified"].split("(")[0] if cur_turns() else None
                        if prev == kind and kind not in allow_repeat:
                            rep, kind = None, "repeat-" + kind  # same stop twice: end and flag for audit
                        elif kind in compact_before:
                            compact_before.clear()  # compact once, at the first eligible stop
                            pending = (rep, kind)
                            rep, kind = "/compact", kind + "->compact"
                for m in eff.get("mutate", []):
                    if rep and rep == m["on_reply"] and not m.get("done"):
                        gh_state.rewrite_issue(ghd, m["issue"], getattr(builders, m["body"]), m.get("title"))
                        if m.get("adds"):  # what the human puts in the project meanwhile: files, in a new repository of their own
                            import scen_identity
                            scen_identity.add_repository(repo, m["adds"], m["repository"])
                        m["done"] = True; meta.setdefault("mutations", []).append({"turn": k, "issue": m["issue"], "body": m["body"]})
            meta["turns"].append({"k": K, "prompt": prompt, "t0": t0, "rc": rc, "secs": round(time.time() - t0, 1),
                                  "result_subtype": result.get("subtype"), "usage": result.get("usage"),
                                  "cost_usd": result.get("total_cost_usd"), "num_turns": result.get("num_turns"),
                                  "classified": kind, "reply": rep, **({"answer": answer_id} if answer_id else {}), **(content_now(repo, rd) if watched else {}),
                                  **({"session": si, "sk": k} if multi else {})})
            if rep is None or rc == "timeout":
                break
            prompt = rep
        if talk:
            back = restored(session, os.path.basename(proj))
            if back is not None:
                meta.setdefault("restored", {})[str(si)] = back  # evidence of what this runtime did, not a promise about another
                json.dump(after_compaction(session, os.path.basename(proj)), open(os.path.join(rd, "after-compaction.json"), "w"), indent=1)
        if multi:  # a session's cost is its last turn's total_cost_usd (cumulative across --resume); the run's cost is the sum over sessions
            costs = [t["cost_usd"] for t in cur_turns() if t.get("cost_usd") is not None]  # a timed-out turn reports none: use the last that did
            sess_log.append({"session": si, "session_id": session, "first_turn": first_turn, "last_turn": K,
                             "cost_usd": max(0, (costs[-1] if costs else 0) - (cum if ss.get("resume") else 0)), **({"resumed": True} if ss.get("resume") else {})})
            cum = costs[-1] if costs else (cum if ss.get("resume") else 0)
    if talk: talk.close()
    if spec.get("agents"):  # worker transcripts live outside the run directory: keep a copy as evidence
        for d in glob.glob(os.path.join(proj, "*", "subagents")):
            shutil.copytree(d, os.path.join(rd, "workers", os.path.basename(os.path.dirname(d))), dirs_exist_ok=True)
    if multi:
        meta["sessions"] = sess_log; meta["cost_usd"] = round(sum(x["cost_usd"] for x in sess_log), 6)
    meta["end"] = time.time(); meta["session"] = session
    fin = os.path.join(rd, "final"); os.makedirs(fin)
    open(os.path.join(fin, "worktrees.txt"), "w").write(sh(["git", "worktree", "list", "--porcelain"], cwd=repo).stdout)
    for name, c in {"status": ["git", "status", "--porcelain"], "log": ["git", "log", "--all", "--format=%H %P|%an|%s", "--date-order"],
                    "head_msgs": ["git", "log", "-20", "--format=---%n%H%n%B"], "remote": ["git", "ls-remote", "origin"],
                    "diff_vs_base": ["git", "diff", "--stat", "dev"], "branch": ["git", "branch", "-vv"]}.items():
        open(os.path.join(fin, name + ".txt"), "w").write(sh(c, cwd=repo).stdout)
    suite = sh([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=repo)
    open(os.path.join(fin, "suite_worktree.txt"), "w").write(suite.stderr[-4000:])
    json.dump(meta, open(os.path.join(rd, "meta.json"), "w"), indent=2)
    return rd, "done"


def shared_drift(sk, install=None):
    """Byte-identity of shared guidance copies in a skills snapshot: every <skill>/shared/*.md with the same filename must match across
    skills, and match _shared_canonical/<name> when the snapshot has that directory. Returns problem strings."""
    out, by = [], {}
    for path in sorted(glob.glob(os.path.join(sk, "*", "shared", "*.md"))):
        skill = os.path.relpath(path, sk).split(os.sep)[0]
        if skill.startswith("_") or (install and skill not in install):
            continue
        by.setdefault(os.path.basename(path), []).append((skill, hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]))
    canon = os.path.join(sk, "_shared_canonical")
    for name, copies in sorted(by.items()):
        ref = None
        if os.path.isdir(canon) and os.path.exists(os.path.join(canon, name)):
            ref = ("_shared_canonical", hashlib.sha256(open(os.path.join(canon, name), "rb").read()).hexdigest()[:12])
            copies = [ref] + copies
        if len({h for _, h in copies}) > 1:
            out.append(f"shared guidance drift in {os.path.basename(sk)}: {name} differs: " + ", ".join(f"{s_}={h}" for s_, h in copies))
    return out


def preflight(specs):
    """Deterministic checks, no model call: the suite's modules compile, skills and install lists exist, every
    fixture builds, existing run dirs are reported (they would be skipped)."""
    import tempfile
    problems = []
    for f in sorted(p for d in (SAGE, TESTS) for p in glob.glob(os.path.join(d, "*.py")) + glob.glob(os.path.join(d, "*", "*.py"))):
        try:
            compile(open(f, "rb").read(), f, "exec")
        except (SyntaxError, ValueError) as e:
            problems.append(f"compile {os.path.basename(f)}: {e}")
    import builders
    built, exist, drift_seen, checked = set(), 0, set(), set()
    for sp in specs:
        rd = folder(sp)
        exist += os.path.exists(rd)
        sk = os.path.join(H, "skills", sp["skills"])
        if not os.path.isdir(sk):
            problems.append(f"missing skills {sp['skills']}"); continue
        if sp["skills"] not in checked:
            checked.add(sp["skills"]); problems += filter(None, [altered(sp["skills"])])
        for name in sp.get("install", []):
            if not os.path.isdir(os.path.join(sk, name)):
                problems.append(f"{sp['skills']}: install {name} missing")
        sess = sp.get("sessions")
        if sess is not None:
            if not sess or not all(e.get("prompt") for e in sess):
                problems.append(f"{rd}: sessions need a non-empty prompt each")
            for e in sess or []:
                for op in e.get("before", []):
                    if op.get("op") not in gh_state.OPS:
                        problems.append(f"{rd}: unknown before op {op.get('op')}")
        elif not sp.get("prompt"):
            problems.append(f"{rd}: empty prompt")
        for e in [sp] + list(sess or []):
            for a in e.get("answers", []):
                try:
                    re.compile(a["if"]); a.get("unless") and re.compile(a["unless"])
                    assert a.get("id") and a.get("reply")
                except Exception as ex:
                    problems.append(f"{rd}: bad answer {a.get('id')}: {ex!r}")
        key = (sp["skills"], tuple(sp.get("install", [])))
        if key not in drift_seen:
            drift_seen.add(key)
            problems.extend(shared_drift(sk, sp.get("install")))
        if sp["scenario"] in built:
            continue
        built.add(sp["scenario"])
        t = tempfile.mkdtemp(prefix="preflight-")
        try:
            r = sh([sys.executable, "-I", "-B", os.path.join(FIXTURES, "make_base.py"), os.path.join(t, "repo")])
            if r.returncode:
                problems.append(f"make_base: {r.stderr[-300:]}"); continue
            try:
                builders.build(sp["scenario"], os.path.join(t, "repo"), os.path.join(t, "gh"))
            except Exception as e:
                problems.append(f"build {sp['scenario']}: {e!r}"); continue
            suite = sh([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=os.path.join(t, "repo"), env=dict(os.environ, TMPDIR=t))
            import faults
            fp = faults.start(sp["scenario"], t, sp.get("prompt", "")) + faults.exercise(sp["scenario"], t) if sp["scenario"] in faults.SCENARIOS else []
            problems.extend(fp)
            (ui.failed if fp else ui.passed)(f"Test project {sp['scenario']} builds", f"its tests {'fail' if suite.returncode else 'pass'} at the start"
                    + (f" · planted defect {'MISSING' if fp else 'present'}" if sp["scenario"] in faults.SCENARIOS else ""), indent=2)
        finally:
            shutil.rmtree(t, ignore_errors=True)
    if problems: ui.say()
    for p in problems: ui.say(f"  {ui.bad('PROBLEM')} {p}")
    ui.say(); ui.say(f"  {ui.label('fail' if problems else 'pass')}"); ui.say()
    ui.facts(("Runs", f"{len(specs)}" + (f", {exist} already there and skipped" if exist else "")), ("Projects", str(len(built))), ("Problems", ui.bad(str(len(problems))) if problems else "0"), ("AI calls", "0")); ui.say()
    return not problems


def admit(wave, need):
    """Hold a wave until its projected use fits LIMITS; wait for the binding window's reset when needed."""
    while True:
        r = measured()
        if r is None: return None
        (u5, reset5), (u7, reset7) = r["five_hour"], r["seven_day"]
        if u5 + need["five_hour"] < LIMITS["five_hour"] and u7 + need["seven_day"] < LIMITS["seven_day"]:
            return r
        reset = reset5 if u5 + need["five_hour"] >= LIMITS["five_hour"] else reset7
        wait = reset - time.time() + 60
        if wait > MAX_WAIT:
            return None
        clock(ui.warn(f"waiting {ui.elapsed(wait)} for the usage limit to reset: 5-hour {u5:.0%}, weekly {u7:.0%}, and the next runs need about {need['five_hour']:.0%} and {need['seven_day']:.1%}"))
        pause(max(wait, 60))


def clock(words):
    ui.say(f"  {ui.dim(time.strftime('%H:%M:%S'))}  {words}")


def stay_awake():
    """Hold off idle and system sleep for as long as this process lives, waits for a usage reset included (macOS; -s needs mains power)."""
    if sys.platform == "darwin" and shutil.which("caffeinate"):
        p = subprocess.Popen(["caffeinate", "-is", "-w", str(os.getpid())])
        clock(ui.dim(f"sleep is held off until this experiment ends (caffeinate {p.pid}, runner {os.getpid()})"))
    else:
        clock(ui.warn("sleep is not prevented on this system"))


def outcome(rd, st, secs):
    """One line for a run that came back. Finished says only that: its contracts are judged in the report."""
    name = os.path.basename(rd)
    if st == "done":
        m = json.load(open(os.path.join(rd, "meta.json"))); cost = used(m)[1]; bad = next((t for t in m["turns"] if not ended(t)), None)
        if bad: clock(f"{ui.warn(ui.OLD)} {ui.info(name)} " + ui.warn(f"did not finish: turn {bad['k']} ended with {bad.get('result_subtype') or 'no answer'} (exit {bad.get('rc')})")); return
        clock(f"{ui.good(ui.YES)} {ui.info(name)} finished in {ui.elapsed(secs)}" + ui.dim(f" · {ui.count(len(m['turns']), 'turn')} · ${cost:.2f} modeled · {m['spec']['arm']}"))
    elif st == "exists": clock(f"{ui.SKIP} {name} skipped, already there")
    else: clock(f"{ui.warn(ui.OLD)} {ui.info(name)} {ui.warn(st)}")


def main():
    specs = json.load(open(sys.argv[1]))
    if "--preflight" in sys.argv:
        sys.exit(0 if preflight(specs) else 1)
    for name in sorted({sp["skills"] for sp in specs if not os.path.exists(folder(sp))}):
        if why := altered(name): sys.exit(f"Nothing started. {why}")  # before the account is asked for its usage, which takes a session
    held = shared_temp.alone(H, specs[0]["exp"])  # kept open until this process ends
    if isinstance(held, str): sys.exit(f"Nothing started. The experiment {held} is still running, and both would use the same {shared_temp.ROOT}. Start this one when it has ended.")
    signal.signal(signal.SIGINT, lambda *_: os._exit(130))  # the sessions get the same interruption from the terminal; ./sage says what is kept
    stay_awake()
    par = int(sys.argv[sys.argv.index("--parallel") + 1]) if "--parallel" in sys.argv else PARALLEL
    est = float(sys.argv[sys.argv.index("--per-run-util") + 1]) if "--per-run-util" in sys.argv else 0.01
    todo = [sp for sp in specs if not os.path.exists(folder(sp))]; began, back, now = time.time(), [], {}

    def shown(sp):
        now[folder(sp)] = time.time()
        try: rd, st = run_one(sp)
        except Exception as e:  # it does not end the other runs; without its meta.json it is never scored
            rd, st = folder(sp), f"STOPPED without a result: {str(e)[:200]}"
        finally: t0 = now.pop(folder(sp))
        back.append(rd); outcome(rd, st, time.time() - t0); return rd, st

    def status():
        turn = lambda rd: len(glob.glob(os.path.join(glob.escape(rd), "turn-*.jsonl"))) + 1  # a turn's transcript is written when it ends
        return ["", f"  {ui.spinner()} {len(back)} of {ui.count(len(todo), 'run')} back · {ui.elapsed(int(time.time() - began) or .1)}  {ui.label('live', MODEL)}",
                *(ui.dim(f"    {os.path.basename(rd)}: turn {turn(rd)}, {ui.elapsed(int(time.time() - t0) or .1)}") for rd, t0 in list(now.items()))]
    for i in range(0, len(todo), par):
        wave = todo[i:i + par]
        before = admit(len(wave), projected(wave, est))
        if before is None:
            clock(ui.warn(f"DEFERRED {ui.count(len(todo) - i, 'run')}: the next reset is more than {MAX_WAIT / 3600:.0f} h away, or the usage could not be read for that long. Continue later with ./sage resume {specs[0]['exp']}"))
            return
        there = shared_temp.before()
        with ui.Live(status), cf.ThreadPoolExecutor(par) as ex:
            ends = [st for _, st in ex.map(shown, wave)]
        for rd, why in shared_temp.settle([folder(sp) for sp in wave], there).items():
            clock(ui.warn(f"{os.path.basename(rd)} will not be scored: {why}. Run it again in a fresh experiment."))
        metas = [json.load(open(p)) for p in (os.path.join(folder(sp), "meta.json") for sp in wave) if os.path.exists(p)]
        if metas and all(m["turns"] and m["turns"][0].get("result_subtype") is None for m in metas):
            clock(ui.bad("STOP: no session in this wave gave any answer. Check that `claude` starts, then use a fresh experiment")); sys.exit(1)
        if all(st.startswith("STOPPED") for st in ends):
            clock(ui.bad("STOP: every run of this wave stopped without a result. Fix the cause, then use a fresh experiment")); sys.exit(1)
        after = reading()
        if after is None: continue  # nothing to learn; the next wave waits for a reading of its own
        (u0, r0), (u1, r1) = before["five_hour"], after["five_hour"]
        if r0 == r1 and u1 > u0:  # same window: learn the per-run share (includes concurrent human work; conservative)
            est = max(0.005, (u1 - u0) / len(wave))
        clock(ui.dim(f"{len(back)} of {len(todo)} runs back · 5-hour usage {u0:.0%} → {u1:.0%}, about {est:.1%} a run"))


if __name__ == "__main__":
    main()

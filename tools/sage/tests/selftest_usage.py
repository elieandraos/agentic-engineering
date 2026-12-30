#!/usr/bin/env python3
"""Usage-limit self-tests: a run starts only on a usage reading of the account itself. No model call: `claude` is a stand-in."""
import json, os, shutil, sys, tempfile, time
T = tempfile.mkdtemp(prefix="selftest-usage-"); os.environ.update(AE_TEST_HOME=os.path.join(T, "home"), AE_LIMIT_5H="0.60", AE_LIMIT_7D="0.80")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import runner  # noqa: E402
from describe import describe, finish, it  # noqa: E402

os.makedirs(os.path.join(runner.H, "results"), exist_ok=True); BIN = os.path.join(T, "bin"); os.makedirs(BIN); CALLS = os.path.join(T, "calls")
os.environ["PATH"] = BIN + ":" + os.environ["PATH"]
now = time.time(); SOON = now + 3600


def event(five=.1, week=.1, at=SOON, **info):
    windows = {k: {"utilization": u, "resetsAt": at} for k, u in (("five_hour", five), ("seven_day", week)) if u != "absent"}
    return json.dumps({"type": "rate_limit_event", "rate_limit_info": dict({"unifiedWindows": windows, "isUsingOverage": False}, **info)})


def account(*answers):
    """The signed-in account answers these in turn, the last one for ever. Forgets the reading taken before."""
    if os.path.exists(CALLS): os.remove(CALLS)
    with open(os.path.join(BIN, "claude"), "w") as f:
        f.write(f"#!{sys.executable}\nimport os\nopen({CALLS!r}, 'a').write('x'); a = {answers!r}\nprint(a[min(os.path.getsize({CALLS!r}), len(a)) - 1])\n")
    os.chmod(os.path.join(BIN, "claude"), 0o755); runner._asked.update(at=None, usage=None)


def asked(): return os.path.getsize(CALLS) if os.path.exists(CALLS) else 0


def stored(name, text, age=0):
    d = os.path.join(runner.H, "runs", name, "ideal", "impl42-1"); os.makedirs(d, exist_ok=True); p = os.path.join(d, "turn-1.jsonl")
    open(p, "w").write(text + "\n"); os.utime(p, (now - age, now - age))


waits, said = [], []
real_pause, runner.pause, runner.clock = runner.pause, waits.append, said.append
def admitted(need=.01):
    """(admitted, waits before it) for one wave."""
    waits.clear(); said.clear(); r = runner.admit([1], {"five_hour": need, "seven_day": need / 10}); return r is not None, list(waits)


describe("Usage comes from the account, never from stored runs")
stored("_delivery", json.dumps({"type": "result", "subtype": "success"})); account(event(week=.9))
it(runner.reading()["seven_day"][0] == .9 and not runner.quota_ok()[0], "a simulated session that ended a moment ago doesn't hide a used-up account")
stored("_flows", event(five=0, week=0)); account(event(week=.9))
it(not runner.quota_ok()[0], "a simulated session that claims no usage isn't believed")
stored("fv-end", event(five=.99, week=.99)); account(event())
it(runner.quota_ok()[0] and admitted() == (True, []), "after a switch, the figures of the account used before don't count")
account(event()); [runner.quota_ok() for _ in range(3)]
it(asked() == 1, "runs that start together share one reading")
runner._asked["at"] -= runner.FRESH + 1; runner.quota_ok()
it(asked() == 2, "a reading that has aged is taken again")

describe("Without a reliable reading, Sage waits")
BAD = {"an answer with no usage in it": "OK", "no answer at all": "", "an error instead of an answer": "Invalid API key", "a usage event that is cut off": event()[:60],
       "a missing 5-hour figure": event(five="absent"), "a missing weekly figure": event(week="absent"), "an empty usage event": json.dumps({"type": "rate_limit_event", "rate_limit_info": {}}),
       "a figure that isn't a number": event(week="low"), "an empty figure": event(week=None), "a negative figure": event(week=-.1), "a figure whose window already ended": event(at=now - 60), "a window without a reset time": event(at=None)}
for what, answer in BAD.items():
    account(answer, answer, event()); got = admitted()
    it(got == (True, [runner.RETRY] * 2) and asked() == 3, f"{what} starts nothing, and is asked for again", (got, asked()))
account("OK", event()); waits.clear()
it(runner.quota_ok()[0] and waits == [runner.RETRY], "a single run waits too, instead of being skipped")
account("OK", "OK", event()); admitted()
it(sum("can't be read" in s for s in said) == 1, "the wait is explained once", said)
os.remove(os.path.join(BIN, "claude")); path, os.environ["PATH"] = os.environ["PATH"], BIN; runner._asked.update(at=None, usage=None)
it(runner.reading() is None, "without the `claude` command, usage is unknown"); os.environ["PATH"] = path
was, runner.MAX_WAIT = runner.MAX_WAIT, 0; account("OK")
it(runner.admit([1], {"five_hour": 0, "seven_day": 0}) is None and runner.quota_ok() == (False, "unknown"), "when the longest wait is over, nothing starts either"); runner.MAX_WAIT = was

describe("Limits hold")
account(event(week=.8)); it(not runner.quota_ok()[0], "usage exactly at a limit starts nothing")
account(event(five=.59), event(five=.1)); runner.pause = lambda s: (waits.append(s), runner._asked.update(at=None))
got = admitted(.02); it(got[0] and len(got[1]) == 1 and 3500 < got[1][0] < 3700, "runs that would cross a limit wait for its reset", got)
pid = os.fork()  # paid extra usage ends the process, so it is read in another one
if not pid:
    os.dup2(os.open(os.devnull, os.O_WRONLY), 1); account(event(isUsingOverage=True)); runner.reading(); os._exit(0)
it(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 3, "an account on paid extra usage stops the experiment")
shutil.rmtree(T, ignore_errors=True)
finish()

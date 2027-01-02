"""Parallel runs share one /tmp. A run that used the same path there as another run at the same moment, that read a path another run of its wave had
used before, or that used a path left by something earlier, may have read what it did not write: it is kept as evidence and never scored. What a wave leaves in /tmp is moved into the run that made it."""
import datetime, fcntl, glob, json, os, re, shutil

ROOT = ROOT_NAME = "/tmp"  # the folder, and what commands call it: a self-test moves only the first
PATH = re.compile(r"(?<![\w.$}~-])(?:/private)?(/tmp(?:/[\w.@%+-]+)*)(?![\w.@%+-])(/?[$*?\[{]|/)?")
OWN = re.compile(r"^/tmp/claude|X{3,}")  # the runtime's own folders, and mktemp templates, which are unique by construction
READS = re.compile(r"\b(?:cat|head|tail|less|grep|rg|find|ls|cp|mv|tar|wc|diff|sed|awk)\b[^;&|\n]*$")
REMOVES = re.compile(r"\brm\s+(?:-\w+\s+)*(?:[^\s;&|<>]+\s+)*[\"']?$")
WRITES = re.compile(r"(?:(?<!>)[&12]?>\|?\s*|\btee\s+(?!-)(?:[^\s;&|<>-]\S*\s+)*)[\"']?$")
PERHAPS = re.compile(r"&&|\|\||\b(?:if|then|elif|else|for|while|until|case|do)\b")  # what follows in this statement may not happen
OPENS, CLOSES = re.compile(r"(?:^|[;\n&|({]|\b(?:do|then|else)\b)[ \t]*(?:if|for|while|until|case|select)\b|[({]"), re.compile(r"(?:^|[;\n])[ \t]*(?:fi|done|esac)\b|[)}]")
STOPS = re.compile(r"(?:^|[;\n&|({])[ \t]*(?:exit|return|exec|break|continue|set[ \t]+-\w*[eCn]|set[ \t]+-o)\b")  # nothing after it is certain
HEREDOC = re.compile(r"<<-?[ \t]*([\"']?)(\w+)\1([^\n]*\n)(.*?)(?:^[ \t]*\2[ \t]*$|\Z)", re.S | re.M)


def when(o):
    try: return datetime.datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError, AttributeError): return None


def shape(command):
    """The command at the same length, with only the separators that divide its statements: not those in a here-document, in quotes or before a line
    that goes on."""
    blank = lambda s, what=r".": re.sub(what, " ", s, flags=re.S)
    command = HEREDOC.sub(lambda m: m[0][:m.start(4) - m.start() - 1] + blank(m[0][m.start(4) - m.start() - 1:]), command)
    command = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", lambda m: blank(m[0], r"[;\n(){}]"), command, flags=re.S)
    return re.sub(r"\\\n|(?<=[&|])[ \t]*\n", lambda m: blank(m[0]), command)


def touched(command):
    """What a command does with each path under /tmp: {(path, whether it stands for more than itself): kind}. `new`: it first writes or removes it, so it
    reads nothing foreign. `passed`: the same, if the whole command succeeded. `maybe`: a write or removal that may not have happened, and nothing read
    after it: `false && echo x > f` leaves the old file. `touch`: it makes a folder, or removes by a pattern. `read`: anything else, and whatever can't
    be told. A path that goes on with a pattern or a variable stands for everything that starts like it."""
    out, gone, wrote, plain = {}, [], [], shape(command)
    follows = lambda a, b: not re.search(r"[;\n]|\|\||(?<![&>])&(?![&>])", plain[a:b])  # reached only if what stands at `a` was done
    def certain(at):
        before = plain[:at]
        if STOPS.search(before) or len(re.findall(r"\bcase\b", before)) > len(re.findall(r"\besac\b", before)) or len(OPENS.findall(before)) > len(CLOSES.findall(before)): return "maybe"
        if not PERHAPS.search(re.split(r"[;\n]", before)[-1]): return "new"
        return "passed" if follows(at, len(plain.rstrip())) and not re.search(r"\|\||\b(?:if|then|elif|else|for|while|until|case|do)\b", re.split(r"[;\n]", before)[-1]) else "maybe"
    for m in PATH.finditer(command):
        x, tail, head = m[1], m[2] or "", command[:m.start()]; many = bool(tail.strip("/")); here = re.split(r"[;&|\n(]", head)[-1]
        if OWN.search(x) or x == ROOT_NAME and not READS.search(head): continue
        many |= x == ROOT_NAME; removes = bool(REMOVES.search(head)); had = out.get((x, many))
        if re.match(r"\s*mkdir\b", here) or removes and many: kind = "touch"
        elif not many and (removes or WRITES.search(head)): kind = certain(m.start())
        else: kind = next((k for y, k, at in [*gone, *wrote] if not many and (within(x, y) if (y, k, at) in gone else x == y) and (k == "new" or follows(at, m.start()))), "read")
        if removes and not many: gone.append((x, kind, m.start()))
        elif not many and WRITES.search(head): wrote.append((x, kind, m.start()))
        if had in (None, "touch") or had in ("maybe", "passed") and kind in ("new", "read"): out[x, many] = kind
    return out


def settled(kind, result=None, background=False):
    """What became of an attempted write, by its result. A command that was refused, or never came back, wrote nothing that is certain."""
    if kind not in ("new", "passed"): return kind
    said = result and result.get("content"); said = said if isinstance(said, str) else json.dumps(said)
    if not result or background or result.get("is_error") and not re.match(r'\W*(?:\{"type": "text", "text": ")?Exit code \d', said): return "maybe"
    return "maybe" if kind == "passed" and result.get("is_error") else "new"


def steps(rd):
    """Every use of a path under /tmp by one run, its workers included: (path, start, end, kind, whether it stands for more than itself). Only `new`
    makes a path the run's own."""
    out = []
    for p in glob.glob(glob.escape(rd) + "/turn-*.jsonl") + glob.glob(glob.escape(rd) + "/workers/**/*.jsonl", recursive=True):
        waiting = {}
        for l in open(p, errors="replace"):
            if "tool_use" not in l and "tool_result" not in l: continue
            try: o = json.loads(l)
            except ValueError: continue
            m = o.get("message") if isinstance(o, dict) else None  # a refused command is reported with a message of plain text
            t, content = when(o), m.get("content") if isinstance(m, dict) else None
            for b in content if isinstance(content, list) else []:
                if not isinstance(b, dict) or t is None: continue
                if b.get("type") == "tool_use":
                    i = b["input"]; found = touched(str(i.get("command") or ""))
                    for k in ("file_path", "path"):  # the tools that read, write or search by a path of their own
                        for m in [PATH.match(str(i.get(k) or ""))]:
                            if m and not OWN.search(m[1]): found[m[1], m[1] == ROOT_NAME] = "new" if b.get("name") == "Write" else "read"
                    if found: waiting[b["id"]] = t, found, bool(i.get("run_in_background"))
                    out += [(x, t, t, settled(kind), many) for (x, many), kind in found.items()]  # a command that never came back was still used
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in waiting:
                    a, found, apart = waiting.pop(b["tool_use_id"]); out += [(x, a, t, settled(kind, b, apart), many) for (x, many), kind in found.items()]
    return out


def uses(rd, did=None):
    """{path under /tmp: (first use, end of the last use)} of one run."""
    out = {}
    for x, a, z, *_ in steps(rd) if did is None else did:
        f, l = out.get(x, (a, z)); out[x] = (min(f, a), max(l, z))
    return out


def within(a, b): return a == b or a.startswith(b + "/")


def related(x, many, y, several): return within(x, y) or within(y, x) or many and y.startswith(x) or several and x.startswith(y)


def clashes(rds):
    """{run: why it can't be trusted}. Two runs whose uses of one path overlapped in time are both in doubt. One that may have read a path, a folder that
    holds it or something in it is in doubt alone when another run used it before, unless it had written or removed that path itself since then."""
    did, out = {rd: steps(rd) for rd in rds}, {}; span = {rd: uses(rd, [s for s in did[rd] if s[3] != "touch"]) for rd in rds}
    for a in rds:
        for b in rds:
            if a == b: continue
            for x in sorted(set(span[a]) & set(span[b]) - {ROOT_NAME}):
                if span[a][x][0] <= span[b][x][1] and span[b][x][0] <= span[a][x][1]: out.setdefault(a, f"it used {x} at the same time as {os.path.basename(b)}")
            for x, t, z, kind, many in did[a]:
                if kind != "read": continue
                own = max((s for y, s, _, k, _ in did[a] if k == "new" and s < t and not many and within(x, y)), default=None)
                for y, s, e, _, several in did[b]:
                    if s <= z and (own is None or e >= own) and related(x, many, y, several): out.setdefault(a, f"it used {x} after {os.path.basename(b)} had used {y}")
    return out


def alone(home, exp):
    """The lock of the only experiment that may run, or the name of the one that holds it. Two experiments don't know each other's waves: neither would
    see a path they share, and one would move away files the other still uses. The system releases the lock when the process ends, however it ends."""
    f = open(os.path.join(home, "running.lock"), "a+")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: f.seek(0); name = f.read().strip() or "of another terminal"; f.close(); return name
    f.truncate(0); f.write(exp); f.flush(); return f


def before(): return set(os.listdir(ROOT))


def settle(rds, there):
    """After a wave: mark the runs that may have read another's temporary files, and move what the wave left in /tmp into its runs.
    `there`: what /tmp held before the wave. Returns the marked runs."""
    rds = [rd for rd in rds if os.path.isdir(rd)]; bad = clashes(rds)  # a run that was cut short has no meta.json, and can have left a file too
    for rd in rds:
        for x in sorted(set(uses(rd)) - {ROOT_NAME}):
            top = x.split("/")[2]
            if top in there: bad.setdefault(rd, f"it used /tmp/{top}, which was there before the run")
            elif os.path.lexists(os.path.join(ROOT, top)):
                os.makedirs(os.path.join(rd, "left-in-tmp"), exist_ok=True); shutil.move(os.path.join(ROOT, top), os.path.join(rd, "left-in-tmp", top))
    for rd, why in bad.items():
        p = os.path.join(rd, "meta.json")
        if not os.path.exists(p): continue
        m = json.load(open(p)); m["shared_temp"] = why; json.dump(m, open(p, "w"), indent=2)
    return bad

"""Parallel runs share one /tmp. A run that used the same path there as another run at the same moment, or a path left by something earlier,
may have read what it did not write: it is kept as evidence and never scored. What a wave leaves in /tmp is moved into the run that made it."""
import datetime, glob, json, os, re, shutil

ROOT = "/tmp"
PATH = re.compile(r"(?<![\w.$}~-])(?:/private)?(/tmp/[\w.@%+-]+(?:/[\w.@%+-]+)*)")
OWN = re.compile(r"^/tmp/claude|X{3,}")  # the runtime's own folders, and mktemp templates, which are unique by construction


def when(o):
    try: return datetime.datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError, AttributeError): return None


def uses(rd):
    """{path under /tmp: (first use, end of the last use)} of one run, its workers included."""
    out = {}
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
                    i = b["input"]; found = {x for k in ("command", "file_path") for x in PATH.findall(str(i.get(k) or "")) if not OWN.search(x)}
                    if found: waiting[b["id"]] = found
                elif b.get("type") == "tool_result": found = waiting.pop(b.get("tool_use_id"), ())
                else: continue
                for x in found:
                    a, z = out.get(x, (t, t)); out[x] = (min(a, t), max(z, t))
    return out


def clashes(rds):
    """{run: why it can't be trusted}, for runs whose uses of one path overlapped in time."""
    used, out = {rd: uses(rd) for rd in rds}, {}
    for a in rds:
        for b in rds:
            for x in sorted(set(used[a]) & set(used[b])) if a != b else ():
                if used[a][x][0] <= used[b][x][1] and used[b][x][0] <= used[a][x][1]:
                    out.setdefault(a, f"it used {x} at the same time as {os.path.basename(b)}")
    return out


def before(): return set(os.listdir(ROOT))


def settle(rds, there):
    """After a wave: mark the runs that may have read another's temporary files, and move what the wave left in /tmp into its runs.
    `there`: what /tmp held before the wave. Returns the marked runs."""
    rds = [rd for rd in rds if os.path.exists(os.path.join(rd, "meta.json"))]; bad = clashes(rds)
    for rd in rds:
        for x in sorted(uses(rd)):
            top = x.split("/")[2]
            if top in there: bad.setdefault(rd, f"it used /tmp/{top}, which was there before the run")
            elif os.path.lexists(os.path.join(ROOT, top)):
                os.makedirs(os.path.join(rd, "left-in-tmp"), exist_ok=True); shutil.move(os.path.join(ROOT, top), os.path.join(rd, "left-in-tmp", top))
    for rd, why in bad.items():
        p = os.path.join(rd, "meta.json"); m = json.load(open(p)); m["shared_temp"] = why; json.dump(m, open(p, "w"), indent=2)
    return bad

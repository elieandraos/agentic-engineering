"""Reading what a finished run recorded: its transcripts, the skills it loaded, the rule files it read, its time and cost. No scenario is known here."""
import functools, glob, json, os, re, subprocess


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


@functools.lru_cache(None)
def recorded_in(rd):
    """The folder a run was recorded in, when that is not where it is now; else None."""
    p = os.path.join(rd, "turn-1.jsonl")
    for l in open(p, errors="replace") if os.path.exists(p) else []:
        if '"init"' in l:
            try: cwd = json.loads(l).get("cwd") or ""
            except ValueError: continue
            return cwd[:-5] if cwd.endswith("/repo") and cwd[:-5] != rd else None


def lines(rd, p, **kw):
    """The lines of one of a run's recorded files. The files name the run by its absolute path; for a run that was moved, they read as if it
    had been recorded where it is now."""
    was = recorded_in(rd)
    for l in open(p, **kw):
        yield l.replace(was, rd) if was else l


def origin(rd):
    """Git options for reaching a run's remote: its repository names it by absolute path too. None are needed where it was recorded."""
    was = recorded_in(rd)
    return ["-c", f"url.{rd}/.insteadOf={was}/"] if was else []


def events(rd):
    """Yield (turn, kind, payload) in order. kind: tool_use, tool_result, text, result."""
    for path in sorted(glob.glob(os.path.join(rd, "turn-*.jsonl")), key=lambda p: int(re.findall(r"(\d+)", os.path.basename(p))[0])):
        k = int(re.findall(r"(\d+)", os.path.basename(path))[0])
        for line in lines(rd, path):
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("type") == "assistant":
                for b in o["message"].get("content", []):
                    if b.get("type") == "tool_use":
                        b.setdefault("_agent", o.get("parent_tool_use_id"))  # None: the main session; else the subagent's Agent call
                        yield k, "tool_use", b
                    elif b.get("type") == "text":
                        yield k, "text", b["text"]
            elif o.get("type") == "user":
                c = o["message"].get("content")
                if isinstance(c, list):
                    for b in c:
                        if isinstance(b, dict) and b.get("type") == "tool_result":
                            cc = b.get("content")
                            s = cc if isinstance(cc, str) else "\n".join(x.get("text", "") for x in (cc or []) if isinstance(x, dict))
                            yield k, "tool_result", {"id": b.get("tool_use_id"), "text": s, "err": b.get("is_error")}
            elif o.get("type") == "result":
                yield k, "result", o


def skill_calls(ev):
    return [(k, b["input"].get("skill")) for k, kind, b in ev if kind == "tool_use" and b["name"] == "Skill"]


def _expand(cmd):
    def rep(m):
        pre, alts, post = m.group(1), m.group(2).split(","), m.group(3)
        return " ".join(pre + a + post for a in alts)
    return re.sub(r"([\w./-]*)\{([\w./,-]+)\}([\w./-]*)", rep, cmd)


def _loops(cmd):
    """`for v in a b; do BODY; done` becomes BODY once per value, so `rules/$v.md` names real files."""
    def rep(m):
        var, body = m.group(1), m.group(3)
        return "\n".join(re.sub(r"\$\{?" + var + r"\b\}?", v.strip("'\""), body) for v in m.group(2).split())
    return re.sub(r"\bfor\s+(\w+)\s+in\s+([^;\n]+?)\s*;\s*do\s+(.*?)\s*;?\s*done\b", rep, cmd, flags=re.S)


READERS = {"cat", "sed", "head", "tail", "awk", "less", "more", "grep", "nl", "bat"}
SILENT = {"echo", "printf", "ls", "wc", "stat", "test", "[", "mkdir", "rm", "cp", "mv", "touch", "chmod"}  # they name files without printing them
PARTIAL = re.compile(r"\b(head|tail|grep|awk)\b|sed -n")


def skill_key(path):
    """A path inside an installed skills directory, as skill/relative path."""
    p = path.rsplit(".claude/skills/", 1)[-1] if ".claude/skills/" in path else path.rsplit("skills/", 1)[-1]
    return os.path.normpath(p)


def bash_skill_reads(cmd, cwd, every=False):
    """Skill files one shell command reads, and the skills-relative directory it leaves the shell in (None: outside the skills).
    A `cd` into an installed skills directory carries to later segments, so relative names after it resolve against it. With `every`: whatever could
    have printed one, by any command, so also patterns with a `*` and the folders of a search."""
    out, env = [], {}
    for seg in re.split(r";|&&|\|\||\n", _loops(_expand(re.sub(r"\$\(git rev-parse --show-toplevel\)|`git rev-parse --show-toplevel`", "/REPOSITORY", cmd)))):
        for name, val in env.items():
            seg = re.sub(r"\$\{?" + name + r"\b\}?", val, seg)
        a = re.fullmatch(r"\s*(?:export\s+)?(\w+)=(['\"]?)([^\s'\"]*)\2\s*", seg)
        if a:
            env[a.group(1)] = a.group(3); continue
        toks = [t.strip("'\"") for t in re.findall(r"[^\s;&|<>()]+", seg)]
        while toks and (toks[0] in ("(", "{", "then", "do", "else") or re.match(r"^\w+=", toks[0])):
            toks = toks[1:]
        if not toks:
            continue
        if toks[0] == "cd":
            t = toks[1] if len(toks) > 1 else ""
            m = re.search(r"(?:^|/)skills(?:/(.*))?$", t.rstrip("/"))
            if m:
                cwd = os.path.normpath(m.group(1)) if m.group(1) else ""
            elif cwd is not None and t and not t.startswith(("/", "~", "$", "-")):
                n = os.path.normpath(os.path.join(cwd or ".", t))
                cwd = None if n.startswith("..") else ("" if n == "." else n)
            else:
                cwd = None
            continue
        if toks[0] in SILENT if every else toks[0] not in READERS:
            continue
        search = every and (toks[0] == "find" or re.match(r"\s*git\s+(-\S+\s+\S+\s+)*(show|diff|grep|log)\b", seg) or toks[0] in ("grep", "rg") and not re.search(r"\s-[a-zA-Z]*[lLcq]", seg.split("|")[0]))
        full = not PARTIAL.search(seg)
        for t in toks[1:]:
            if every and t.startswith(("-", ":!", ":^")):  # an option, or a folder that git leaves out
                continue
            if not (search or every and "*" in t) and (not t.endswith(".md") or "*" in t):
                continue
            if search and re.search(r"(^|/)skills/?$", t):
                out.append(("", full))
            elif "skills/" in t:
                out.append((skill_key(t), full))
            elif cwd is not None and not t.startswith(("/", "$")):
                n = os.path.normpath(os.path.join(cwd or ".", t))
                if not n.startswith("..") and ("/" in n or search):
                    out.append(("" if n == "." else n, full))
    return out, cwd


def rule_reads(ev, shown=None):
    """Skill rule-file reads, whether each asked for the whole file, and for one whose output was shortened (persisted), whether the agent then got
    the rest. With `shown`, exposure.shows() of the run's snapshot, the delivered text decides: a read that showed nothing of the file isn't one, and a
    shortened one is `persisted_then_read` once the preview and what was opened of the saved output hold every line of the file, however it was opened.
    For a file whose text isn't known, only opening all of the saved output counts."""
    out, pending = [], {}  # pending: the reads behind each saved output
    texts, whole_of = {}, getattr(shown, "whole", lambda f, t: None)  # texts: what was delivered for each shortened read
    ids, asked, opened, unseen = {}, {}, {}, set()  # opened: a call that opens a saved output, with its reads and whether it asks for all of it
    # the main session's shell directory relative to the skills, while inside them. A `cd` carries to later calls only in the main
    # session, and each turn is a new process; a subagent's shell starts every call at the project root
    cwd, turn = {}, None
    for k, kind, b in ev:
        if kind == "tool_use":
            if k != turn:
                cwd, turn = {}, k
            agent = b.get("_agent")  # None: the main session
            inp = b["input"]
            reads = []
            if b["name"] == "Read" and "/skills/" in inp.get("file_path", ""):
                reads = [(skill_key(inp["file_path"]), not (inp.get("limit") or inp.get("offset")))]
            elif b["name"] == "Bash":
                reads, after = bash_skill_reads(inp.get("command", ""), cwd.get(agent))
                if agent is None:
                    cwd[agent] = after
            path = inp.get("file_path", "") if b["name"] == "Read" else inp.get("command", "") if b["name"] == "Bash" else ""
            if behind := [r for n in re.findall(r"tool-results/([\w.-]+)", path) for r in pending.get(n, [])]:
                opened[b["id"]] = behind, b["name"] == "Read" and not (inp.get("limit") or inp.get("offset"))
            if reads:
                recs = [{"file": f, "full": full, "turn": k, **({"sub": True} if agent else {})} for f, full in reads]
                out += recs
                ids[b["id"]] = recs; asked[b["id"]] = inp.get("command", "")
        elif kind == "tool_result":
            i, short = p_id(b), "<persisted-output>" in b["text"]
            behind, whole = opened.get(i, ([], False)); own = ids.get(i, [])
            for r in own:
                if shown and not shown(r["file"], b["text"], asked[i], b["err"]):
                    unseen.add(id(r))
                if short:
                    texts[id(r)] = [b["text"]]; r["persisted_then_read"] = bool(whole_of(r["file"], texts[id(r)]))
            for r in behind:
                if not b["err"] and (not shown or shown(r["file"], b["text"])):
                    unseen.discard(id(r)); texts[id(r)].append(b["text"]); got = whole_of(r["file"], texts[id(r)])
                    r["persisted_then_read"] = r["persisted_then_read"] or (whole and not short if got is None else got)
            if short and (m := re.search(r"tool-results/([\w.-]+)", b["text"])):
                pending.setdefault(m.group(1), []).extend(own + behind)
    return [r for r in out if id(r) not in unseen]


def p_id(b):
    return b.get("id")


def cli_timing(rd):
    dur = retries = 0; api = {}  # duration_api_ms is cumulative within a conversation
    for f in glob.glob(os.path.join(rd, "turn-*.jsonl")):
        for l in open(f):
            if '"api_retry"' in l:
                retries += 1
            elif '"type":"result"' in l.replace(" ", ""):
                o = json.loads(l); dur += o.get("duration_ms") or 0; s = o.get("session_id"); api[s] = max(api.get(s, 0), o.get("duration_api_ms") or 0)
    return {"agent_s_cli": round(dur / 1000, 1), "api_s": round(sum(api.values()) / 1000, 1), "api_retries": retries}


def efficiency(meta):
    u = [t.get("usage") or {} for t in meta["turns"]]
    return {"wall_s": round(meta["end"] - meta["start"], 1), "agent_s": round(sum(t["secs"] for t in meta["turns"]), 1),
            "human_turns": len(meta["turns"]), "api_turns": sum(t.get("num_turns") or 0 for t in meta["turns"]),
            "output_tokens": sum(x.get("output_tokens", 0) for x in u),
            "cache_read": sum(x.get("cache_read_input_tokens", 0) for x in u),
            # total_cost_usd is cumulative across --resume turns of one session; usage is per turn
            "cost_usd": round(max([t.get("cost_usd") or 0 for t in meta["turns"]] or [0]), 3)}

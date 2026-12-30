"""Which skill files a finished run was shown, told from what its tools and loaded skills delivered. Text that only a person or an agent wrote is
no evidence, and neither is the full output a transcript keeps beside the shortened preview the agent received.
  complete   all of the file was delivered to one agent
  partial    some of it was
  failed     a read was attempted, and nothing of the file was delivered
  ambiguous  the transcript can't settle it: a read without a recorded result, or the file's text without a sure sign of where it came from
A file counts as surely shown only when the call, or the output itself, names it.

Known limits: output that a command changed in every line (`cat -e`, a mark put before each line) isn't recognized, nor is a whole rule that a search
through the project had in its own pattern, nor a piece of fewer than four words. When a command names a skill file or searches their folder, shows
nothing of it without saying so, and also prints a project's file that repeats its text, the skill file counts as shown. A file that a command first
reports missing and then reads through a path written another way is lost when only headings, code or parts of lines appear, or when the command also
names an identical copy.
"""
import collections, functools, glob, json, os, re

from transcripts import bash_skill_reads, skill_key

SHOWN = ("complete", "partial", "ambiguous")  # what a result may depend on, the most certain first
AGENTS = {"Agent", "Task", "SendMessage"}  # their results are another agent's words
LOADED, SUMMARY = "Base directory for this skill: ", "continued from a previous conversation"
SAVED = re.compile(r"tool-results/([\w.-]+)")
BEFORE = re.compile(r"\s*(?:\d+(?:\t|→|:|-|\s+)|[<>+-] ?)")  # before a line: its number, from the Read tool, `nl` or `grep -n`, or the sign of a diff
FOUND = re.compile(r"([^\s:]*?[\w-]\.\w+)(?::(?:\d+:)?|-\d+-)(.*)")  # a line that a search in several files found, after the name of its file
MISSING = re.compile(r"([^\s:]+): No such file or directory")
words = lambda l: len(re.findall(r"[^\W\d_]{2,}", l))
telling = lambda l: len(l) > 45 and words(l) > 4  # long enough to be recognized
plain = lambda t: re.sub(r"[\\\\'\"`]", "", t)  # without the marks a shell needs around a quotation


def missing(text, asked):
    """The paths an output says don't exist. One that the command names more often than that isn't among them: another try may have worked."""
    told = collections.Counter(MISSING.findall(text)); return [p for p, n in told.items() if asked.count(p) <= n]


class Library:
    """The lines of every skill file in a snapshot, and the files each line is in. `front` is the frontmatter, which Claude Code leaves out when it
    loads a skill. `prose` holds the lines that tell a file apart without knowing which one was read; code doesn't, since a project can contain the same."""
    def __init__(self, root):
        self.files, self.front, self.text, code = {}, {}, {}, set(); self.where, self.starts = collections.defaultdict(set), collections.defaultdict(set)
        cut = lambda t: {l.strip() for l in t.splitlines() if l.strip()}
        for p in glob.glob(os.path.join(root, "*", "**", "*.md"), recursive=True):
            if p.endswith("README.md"): continue
            f = os.path.relpath(p, root); t = self.text[f] = open(p, encoding="utf-8").read(); front = re.match(r"---\n.*?\n---\n", t, re.S)
            self.files[f], self.front[f] = cut(t), cut(front[0]) if front else set()
            for block in re.findall(r"^\s*```.*?^\s*```", t, re.S | re.M): code |= cut(block)
            for l in self.files[f]: self.where[l].add(f)
        self.prose = {l for l in self.where if telling(l)} - code
        for l in self.prose: self.starts[l[:45]].add(l)

    def line(self, raw):
        """The whole line of a skill file that this line of output is, or None."""
        return next((l for l in (raw.strip(), BEFORE.sub("", raw, count=1).strip()) if l in self.where), None)

    def piece(self, raw, files, least):
        """The files that hold this line of output as a part of their text, when it has at least `least` words."""
        for l in (raw.strip(), BEFORE.sub("", raw, count=1).strip()):
            if words(l) >= least and (hit := {f for f in files if l in self.text[f]}): return l, hit
        return None, set()

    def expand(self, names):
        """The files that paths, patterns with a `*` and folders stand for. The first part goes when a run read in the snapshot's own folder."""
        out = set()
        for n in names:
            for m in (n, n.split("/", 1)[-1]):
                rx = re.compile(re.escape(m).replace(r"\*\*", ".*").replace(r"\*", "[^/]*") + ("" if m.endswith(".md") else "(/.*)?") if m else ".*")
                if hit := {f for f in self.files if rx.fullmatch(f)}: out |= hit; break
        return out


library = functools.lru_cache(4)(Library)
Call = collections.namedtuple("Call", "name tried named near dirs alone asked")
# tried: files it set out to read. named: these and others it names. near: files in the folders it searched. dirs: where its shell was, inside the
# skills. alone: it did nothing else, so all it printed is from those files. asked: its own text


def said(content):
    return content if isinstance(content, str) else "\n".join(x.get("text") or "" for x in content or [] if isinstance(x, dict))


def messages(rd):
    """(agent, file, message) in order; agent is None for the main session. A subagent's messages can be in both kinds of file, which does no harm."""
    turns = sorted(glob.glob(os.path.join(rd, "turn-*.jsonl")), key=lambda p: int(re.search(r"turn-(\d+)", p)[1]))
    for p in turns + sorted(glob.glob(os.path.join(rd, "workers", "**", "*.jsonl"), recursive=True)):
        for l in open(p, encoding="utf-8", errors="replace"):
            try: o = json.loads(l)
            except ValueError: continue
            if isinstance(o, dict) and o.get("type") in ("assistant", "user") and isinstance(o.get("message"), dict):
                yield (o.get("parent_tool_use_id") if p in turns else p), p, o


class Reading:
    def __init__(self, root):
        self.lib = library(root); per = lambda: collections.defaultdict(lambda: collections.defaultdict(set))
        self.got, self.noted = per(), per()  # file, agent: the lines surely delivered; those a summary repeats
        self.tried, self.unsettled = collections.defaultdict(set), collections.defaultdict(set)
        self.calls, self.saved, self.launched, self.cwd, self.written = {}, {}, {}, None, ""

    def wrote(self, text): self.written += plain(text) + "\n"

    def call(self, agent, b):
        i, name = b.get("input") or {}, b.get("name"); asked = "\n".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in i.values())
        tried, named, near, dirs, alone = set(), set(), set(), [], name in ("Read", "Grep")
        if name == "Bash":
            cmd = i.get("command") or ""; before = self.cwd if agent is None else None; reads, after = bash_skill_reads(cmd, before)
            if agent is None: self.cwd = after
            tried = {f for f, _ in reads}; named = {f for f, _ in bash_skill_reads(cmd, before, True)[0]}; near = {f for f in named if "*" not in f and not f.endswith(".md")}; named -= near; dirs = [d for d in (before, after) if d is not None]
            named |= {f for f in self.lib.files if re.search(r"(?<![\w-])" + re.escape(f.split("/", 1)[1]) + r"(?!\w)", cmd) and "/" in f.split("/", 1)[1]} if not named and not re.match(r"\s*(ls|echo|wc)\b[^;&|\n]*$", cmd) else set()
            alone = len([s for s in re.split(r";|&&|\|\||\n", cmd) if not re.match(r"\s*(cd|echo|export|\w+=\S*\s*$|$)", s)]) == 1
        elif name in ("Read", "Grep") and (at := re.search(r"(^|/)skills(/|$)", p := i.get("file_path") or i.get("path") or "")):
            named = {skill_key(p) if at[2] and not p.endswith("skills/") else ""}; tried = named if name == "Read" else tried
        tried, named, near = self.lib.expand(tried), self.lib.expand(named | tried), self.lib.expand(near)
        for n in SAVED.findall(asked):  # a shortened output that is opened is read like the call it came from
            if n in self.saved: c = self.saved[n]; tried, named, near, dirs, alone = tried | c.tried, named | c.named, near | c.near, dirs + c.dirs, alone and c.alone
        self.calls[agent, b.get("id")] = Call(name, tried, named, near, dirs, alone, asked); self.wrote(asked)
        if name == "Skill": self.launched[agent, b.get("id")] = f"{str(i.get('skill')).split(':')[-1]}/SKILL.md"

    def result(self, agent, b):
        c = self.calls.pop((agent, b.get("tool_use_id")), Call(None, set(), set(), set(), [], False, "")); text = said(b.get("content"))
        if c.name == "Skill" and b.get("is_error"): self.launched.pop((agent, b.get("tool_use_id")), None)
        if c.name in AGENTS or c.name == "TaskOutput" and "local_agent" in text: self.wrote(text)
        elif c.name != "Skill":
            if "<persisted-output>" in text: self.saved.update({n: c for n in SAVED.findall(text)})
            self.deliver(agent, text, c)

    def at(self, path, c):
        """The skill file a path in an output stands for, or None."""
        for n in ([skill_key(path)] if "skills/" in path else []) + [os.path.normpath(os.path.join(d or ".", path)) for d in c.dirs]:
            if n in self.lib.files: return n
        tail = [f for f in c.named if f.endswith("/" + os.path.normpath(path))]; return tail[0] if len(tail) == 1 else None

    def deliver(self, agent, text, c):
        """Credit each recognized line of an output to the files it came from."""
        lib, sure, weak, maybe = self.lib, collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
        for f in c.tried: self.tried[f].add(agent)
        seen, pieces = collections.Counter(filter(None, map(lib.line, text.splitlines()))), []; gone = {self.at(p, c) for p in missing(text, c.asked)}
        named, near = c.named - gone, c.near  # a search may still find one that was missing elsewhere
        for raw in text.splitlines():
            if lib.line(raw): continue
            found = FOUND.match(raw.strip())
            if found and (f := self.at(found[1], c)):  # the output names the file
                if (l := lib.line(found[2])) and f in lib.where[l]: sure[f].add(l)
                elif lib.piece(found[2], {f}, 1)[1]: sure[f]
            else: pieces.append(raw)
        shared = []
        for l, n in seen.items():
            if l in lib.prose and lib.where[l] & named: [maybe[f].add(l) for f in lib.where[l] & near - named]  # the search may have printed it
            files = lib.where[l] & named or (lib.where[l] & near if l in lib.prose else set())
            if files and (len(files) == 1 or n >= len(files) and words(l) > 2):  # as many copies as files: each was printed. Short lines recur in one file
                for f in files: (sure if words(l) > 2 or c.alone else weak)[f].add(l)
            elif files: shared.append((l, files))
            elif l in lib.prose: self.unnamed(agent, l, lib.where[l], gone)
        for l, files in shared:
            for f in files:
                if f in sure: sure[f].add(l)
                elif words(l) > 2 and not files & set(sure): maybe[f].add(l)
        for f in set(sure) - named: sure[f] |= {l for l in seen if f in lib.where[l] and not lib.where[l] & named}  # found in a folder by its prose, so its short lines are there too
        for raw in pieces:  # a line that a command cut
            l, files = lib.piece(raw, named, 4)
            m, also = lib.piece(raw, near - files, 5); also = also if m and telling(m) else set()
            if not files: l, files = m, also
            else: [maybe[f] for f in also]
            if len(files) == 1: (sure if c.alone or telling(l) else weak)[next(iter(files))]
            elif files and telling(l): [maybe[f] for f in files]
            elif not files and len(cut := raw.strip()) >= 45:
                for l in lib.starts.get(cut[:45], ()):
                    if l.startswith(cut): self.unnamed(agent, l, lib.where[l], gone)
        for f in {*sure, *weak, *maybe}:
            if f in sure: self.got[f][agent] |= sure[f] | weak[f]
            else: self.unsettled[f].add(agent)

    def unnamed(self, agent, l, files, gone):
        """A skill file's line where nothing names the file. When a person or an agent wrote it before, it is a quotation, unless the same command
        looked for the file and missed it once: another try may have worked."""
        if plain(l) in self.written and not files & gone: return
        for f in files: self.unsettled[f].add(agent)

    def message(self, agent, o):
        for b in (lambda c: [{"type": "text", "text": c}] if isinstance(c, str) else c or [])(o["message"].get("content")):
            if not isinstance(b, dict): continue
            if b.get("type") == "tool_use": self.call(agent, b)
            elif b.get("type") == "tool_result": self.result(agent, b)
            elif b.get("type") == "text":
                t = b["text"]
                if o["type"] == "assistant" or not (o.get("isSynthetic") or o.get("isMeta")): self.wrote(t)  # by an agent or a person, not by Claude Code
                elif t.startswith(LOADED):
                    f = os.path.basename(t.split("\n", 1)[0].rstrip("/")) + "/SKILL.md"
                    self.launched = {k: v for k, v in self.launched.items() if (k[0], v) != (agent, f)}
                    if f in self.lib.files:
                        self.deliver(agent, t, Call("Skill", {f}, {f}, set(), [], True, ""))
                        if f in self.got: self.got[f][agent] |= self.lib.front[f]  # the agent has the description from the list of skills
                elif SUMMARY in t[:200]:
                    flat = " ".join(t.split())
                    for l in self.lib.prose:
                        if l in flat:
                            for f in self.lib.where[l]: self.noted[f][agent].add(l)

    def states(self):
        for (agent, _), c in self.calls.items():  # the run ended before a result was recorded
            for f in c.tried: self.unsettled[f].add(agent)
        for (agent, _), f in self.launched.items():
            if f in self.lib.files: self.unsettled[f].add(agent)
        known = {l for f in self.got for ls in self.got[f].values() for l in ls}; out = {}  # a summary repeats what was read before it
        for f in sorted({*self.got, *self.noted, *self.tried, *self.unsettled}):
            by = {a: "failed" for a in self.tried[f]}
            by.update({a: "ambiguous" for a in [*self.unsettled[f], *(a for a, ls in self.noted[f].items() if ls - known)]})
            by.update({a: "complete" if ls >= self.lib.files[f] else "partial" for a, ls in self.got[f].items()})
            if not by: continue
            rank = [*SHOWN, "failed"].index; best = min(by.values(), key=rank); readers = {}
            for a, s in sorted(by.items(), key=lambda x: -rank(x[1])):  # the most certain state of each kind of reader stays
                if s in SHOWN or best == "failed": readers["the main session" if a is None else "a subagent"] = s
            out[f] = {"state": best, "by": dict(sorted(readers.items()))}
        return out


def shows(root):
    """Whether a tool's output holds any of a skill file, for transcripts.rule_reads. Without the snapshot that can't be told, so a read counts. A file
    that the snapshot lacks counts too, since a run can create one, unless its read failed."""
    lib = library(root)
    def holds(f, text, asked="", err=False):
        if not lib.files: return True
        is_f = lambda p: skill_key(p) == f if "skills/" in p else ("/" + f).endswith("/" + os.path.normpath(p))
        if f not in lib.files: return not (any(map(is_f, missing(text, asked))) or err and (not asked or not os.path.exists(os.path.join(root, f))))
        if any(map(is_f, missing(text, asked))): return any(lib.where[l] == {f} for l in map(lib.line, text.splitlines()) if l in lib.prose)  # another try worked
        for raw in text.splitlines():
            if (l := lib.line(raw)) and f in lib.where[l] and (words(l) > 2 or l[0] == "#") or lib.piece(raw, {f}, 4)[1]: return True
            if (found := FOUND.match(raw.strip())) and is_f(found[1]) and lib.piece(found[2], {f}, 1)[1]: return True  # a search that names the file
        return False
    # whether these outputs together hold every line of the file; None when its text isn't known
    holds.whole = lambda f, texts: lib.files[f] <= {lib.line(raw) for t in texts for raw in t.splitlines()} if f in lib.files else None
    return holds


def exposure(rd, root):
    """{skill file: {"state": one of the four above, "by": {who it was shown to: how surely}}} for one run and the snapshot of the skills it used."""
    r = Reading(root); at = None
    for agent, p, o in messages(rd):
        if p != at: r.cwd, at = None, p  # each turn is a new process, at the project root
        r.message(agent, o)
    return r.states()

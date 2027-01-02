"""What a shell command does with Git: its commits, its pushes and what it stages. Every scorer asks here, so that one action gets one answer.

A command is read as the shell reads it: quotes, heredocs, `cd`, subshells, simple variables and loops, and Git's own options before the
subcommand (`git -C DIR -c KEY=VALUE push`). Nothing is run. A value only the shell could know, such as the output of a command, is `UNKNOWN`.

A command written out says what was asked. `session` adds what the run recorded: the folder each command started in and how it ended, so
that a step that was skipped or failed isn't taken for one that happened."""
import collections, fnmatch, functools, glob, json, os, re, shlex

import execution as X

from transcripts import lines  # noqa: E402  (tools/sage, on the path of every scorer)

UNKNOWN = "\0"
GLOB = "\1"  # a `*` the shell expands, unlike a quoted one, which reaches Git
TEMP = ("/tmp", "/private", "/var")
# cwd: where Git ran, from the folder the command started in. ran, done: whether it ran and had its effect, or None when the record doesn't say
Call = collections.namedtuple("Call", "sub args config env cwd ran done atom", defaults=(True, True, None))

GLOBAL_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
WRAPPERS = {"command", "exec", "builtin"}
KEYWORDS = {"then", "do", "else", "if", "elif", "while", "until", "!", "{", "}", "fi", "done", "case", "esac", "function"}
RUNNERS = {"env", "sudo", "timeout", "gtimeout", "nice", "ionice", "stdbuf", "caffeinate", "setsid", "time", "nohup"}
SHELLS = {"bash", "sh", "zsh"}


def closing(s, i):
    """The index after the parenthesis that closes the one opened just before `i`."""
    depth, quote = 1, ""
    while i < len(s):
        c = s[i]
        if c == "\\" and quote != "'": i += 2; continue
        if quote: quote = "" if c == quote else quote
        elif c in "'\"": quote = c
        elif c in "()": depth += 1 if c == "(" else -1
        i += 1
        if not depth: return i
    return i


def expansion(s, i):
    """The `$...` or backtick expansion at `i`: ((kind, text), the index after it)."""
    if s[i] == "`":
        j = s.find("`", i + 1); j = len(s) if j < 0 else j
        return ("run", s[i + 1:j]), j + 1
    if s.startswith("$((", i): return ("run", ""), closing(s, i + 2)
    if s.startswith("$(", i): j = closing(s, i + 2); return ("run", s[i + 2:j - 1]), j
    m = re.compile(r"\$(?:\{(\w+)(?:\[[@*]\])?\}|(\w+)|\{[^}]*\}|[@*#?$!-])").match(s, i)
    return (("var", m[1] or m[2] or ""), m.end()) if m else (("text", "$"), i + 1)


def tokens(s):
    """The command as ("word", parts), ("op", text), ("to", redirection) and ("body", heredoc text). A part is (kind, text, quoted)."""
    out, word, heredocs, i = [], None, [], 0
    def end():
        nonlocal word
        if word is not None: out.append(("word", word))
        word = None
    while i < len(s):
        c = s[i]
        if c == "\\":
            if s[i + 1:i + 2] != "\n": word = (word or []) + [("text", s[i + 1:i + 2], True)]
            i += 2
        elif c == "'":
            j = s.find("'", i + 1); j = len(s) if j < 0 else j
            word = (word or []) + [("text", s[i + 1:j], True)]; i = j + 1
        elif c == '"':
            i += 1; word = (word or []) + [("text", "", True)]
            while i < len(s) and s[i] != '"':
                if s[i] == "\\": word.append(("text", s[i + 1:i + 2], True)); i += 2
                elif s[i] in "$`": part, i = expansion(s, i); word.append((*part, True))
                else: j = re.compile(r'[^"\\$`]+').match(s, i).end(); word.append(("text", s[i:j], True)); i = j
            i += 1
        elif c in "$`": part, i = expansion(s, i); word = (word or []) + [(*part, False)]
        elif c in " \t": end(); i += 1
        elif c == "#" and word is None: j = s.find("\n", i); i = len(s) if j < 0 else j
        elif c == "\n":
            end(); out.append(("op", "\n")); i += 1
            for tab, name in heredocs:
                m = re.compile(rf"(.*?)^{'[ \t]*' if tab else ''}{re.escape(name)}[ \t]*(?:\n|\Z)", re.S | re.M).match(s, i)
                out.append(("body", m[1] if m else s[i:])); i = m.end() if m else len(s)
            heredocs = []
        elif m := re.compile(r"<<(-?)[ \t]*(['\"]?)([\w.-]+)\2").match(s, i): end(); heredocs.append((m[1], m[3])); i = m.end()
        elif c == "(" and word and word[-1][0] == "text" and re.fullmatch(r"\w+=", word[-1][1]):  # an array
            j = closing(s, i + 1)
            try: word.append(("list", shlex.split(s[i + 1:j - 1]), True))
            except ValueError: word.append(("list", [UNKNOWN], True))
            i = j
        elif m := re.compile(r"[<>]\(").match(s, i): j = closing(s, m.end()); word = (word or []) + [("run", s[m.end():j - 1], True)]; i = j
        elif m := re.compile(r"&>>?|<<<|[<>]&|>[>|]?|<").match(s, i):
            fd = ""
            if word and len(word) == 1 and word[0][1].isdigit() and not word[0][2]: fd, word = word[0][1], None
            end(); out.append(("to", fd + m[0])); i = m.end()
        elif m := re.compile(r"&&|\|\||;;|\|&|[;&|()]").match(s, i): end(); out.append(("op", m[0])); i = m.end()
        else: j = re.compile(r"[^\s\\'\"$`;&|()<>]+").match(s, i).end(); word = (word or []) + [("text", s[i:j], False)]; i = j
    end()
    return out


def beside(folder, path):
    """`path` as seen from `folder`. From an unknown folder, every relative path is unknown: `..` leads nowhere known."""
    if path.startswith(("/", "~", UNKNOWN)): return path
    return UNKNOWN if folder.startswith(UNKNOWN) else os.path.normpath(os.path.join(folder, path))


class Frame:
    """A group being read: the lists before, and the list, its operator and the pipeline in progress."""
    def __init__(self, kind, first, was=None): self.kind, self.first, self.was, self.parts, self.seq, self.tree, self.op, self.pipe, self.neg = kind, first, was, [], [], None, None, [], False

    def piped(self):
        if not self.pipe: return
        node = self.pipe[0] if len(self.pipe) == 1 else ("pipe", self.pipe)
        if self.neg: node = ("not", node)
        self.tree = (self.op, self.tree, node) if self.op and self.tree else node
        self.pipe, self.neg, self.op = [], False, None

    def ended(self, background=False):
        self.piped()
        if self.op: return  # `a &&` goes on after the line's end
        if self.tree: self.seq.append(("background", self.tree) if background else self.tree)
        self.tree = None

    def part(self):
        """What was read since the last keyword."""
        self.piped(); self.op = None; self.ended(); self.parts.append(("seq", self.seq)); self.seq = []


class Reader:
    """`moves`: for each `cd`, by number, whether it is known to have failed (False) or nobody knows (None). `root`: the repository, when known."""
    def __init__(self, cwd=".", names=None, env=None, atoms=None, moves=None, root=None, seed=""):
        self.cwd, self.names, self.env, self.calls, self.old = cwd, dict(names or {}), dict(env or {}), [], UNKNOWN  # old: where `cd -` goes
        self.atoms, self.moves, self.root, self.seed, self.side = [] if atoms is None else atoms, moves or {}, root, seed, []

    def inner(self, command, keep=False, env=None):
        """Read a nested command. `keep`: it runs in this shell, so its `cd` and its variables stay. `env`: set for it alone."""
        r = Reader(self.cwd, self.names, {**self.env, **(env or {})}, self.atoms, self.moves, self.root, self.seed); tree = r.read(command); self.calls += r.calls
        if keep: self.cwd, self.names, self.env, self.old = r.cwd, r.names, r.env, r.old
        return tree

    def words(self, parts):
        """The words one written word becomes: an unquoted variable is split, and a loop's variable stands for each of its values."""
        out, split = [""], False
        for kind, text, quoted in parts:
            if kind == "text": values = [text if quoted else text.replace("*", GLOB)]
            elif kind == "list": values = text
            elif kind == "var": values = [self.cwd] if text == "PWD" else self.names.get(text, [UNKNOWN])
            else:
                self.side.append(self.inner(text)); plain = text.strip()  # each `mktemp` is a folder of its own
                values = [self.cwd] if plain == "pwd" else [self.top()] if plain == "git rev-parse --show-toplevel" else [f"/tmp/{UNKNOWN}{self.seed}.{len(self.atoms)}"] if re.match(r"mktemp\b", plain) else [UNKNOWN]
            split |= kind == "var" and not quoted
            out = [a + v for a in out for v in values][:200]
        return [w for x in out for w in x.split()] if split else out

    def top(self):
        """The top folder of the repository or worktree this is in."""
        m = re.match(re.escape(self.root) + r"(?:/\.claude/worktrees/[^/]+)?(?=/|$)", self.cwd) if self.root else None
        return m[0] if m else self.cwd

    def at(self, path):
        """A path as seen from where the command started."""
        return beside(self.cwd, os.path.expanduser(path))

    def read(self, command):
        """Read it, and return its tree for `execution`."""
        now, bodies, toks, to, out, function = [], [], tokens(command), "", False, False
        stack, closed = [Frame("", 0)], None  # closed: the first command of the group that just ended, for its redirections
        def hide(start):
            for a in self.atoms[start:]: a.hidden = True
        def close(*kinds):
            """End the group a keyword closes, and add it to the one around it."""
            nonlocal closed
            if stack[-1].kind not in kinds: return
            f = stack.pop(); f.part(); p = f.parts; closed = f.first
            if f.kind == "(": self.cwd, self.names, self.env = f.was; node = ("sub", p[0])
            elif f.kind == "if":
                node = p.pop() if len(p) % 2 else None
                while p: body = p.pop(); node = ("if", p.pop(), body, node)
            elif f.kind in ("while", "until"): node = ("loop", ("not", p[0]) if f.kind == "until" else p[0], p[-1])
            elif f.kind == "for": node = ("loop", None, p[-1])
            elif f.kind in ("case", "function"): self.atoms.append(X.Atom("", [], free=True)); node = ("maybe", len(self.atoms) - 1, p[0])
            else: node = p[0]
            stack[-1].pipe.append(node)
        def flush():
            """The simple command read so far, after the keywords before it."""
            nonlocal now, out, function, closed
            while now and now[0][0][0] == "text" and not now[0][0][2] and len(now[0]) == 1 and now[0][0][1] in KEYWORDS:
                word = now.pop(0)[0][1]; f = stack[-1]
                if word == "!": f.neg = True
                elif word == "{": stack.append(Frame("function" if function else "{", len(self.atoms))); function = False
                elif word in ("if", "while", "until"): stack.append(Frame(word, len(self.atoms)))
                elif word == "case": stack.append(Frame("case", len(self.atoms))); now = []
                elif word == "function": now, function = now[1:], True
                elif word in ("then", "else", "elif", "do"): f.part()
                elif word == "}": close("{", "function")
                elif word == "fi": close("if")
                elif word == "done": close("while", "until", "for")
                elif word == "esac": close("case")
            if now:
                if now[0] == [("text", "for", False)]: stack.append(Frame("for", len(self.atoms)))
                start = len(self.atoms); self.side = []; node = self.run(now, bodies); side, self.side = self.side, []
                if out: hide(start)
                stack[-1].pipe.append(("side", side, node) if side else node); closed = None
            elif out and closed is not None: hide(closed)
            now, out = [], False
        for n, (kind, x) in enumerate(toks):
            if kind == "body": continue
            if kind == "to": to = x; continue
            if kind == "word":
                if not to: now.append(x)
                else:
                    target = "".join(p[1] for p in x)
                    if to in (">&", "2>&") and target in ("1", "2"): pass
                    elif to.startswith(("2>", "&>")) or to == ">&": out = True
                    elif to in (">", "1>", ">>", ">|") and toks[n + 1:n + 3][:1] == [("to", "2>&")]: out = True  # `>/dev/null 2>&1`
                to = ""; continue
            if x == "(" and len(now) == 1 and toks[n + 1:n + 2] == [("op", ")")]: now, function = [], True; continue  # `f() {`
            if x == ")" and function: continue
            if x == ")" and (stack[-1].kind == "case" or now and now[0] == [("text", "case", False)]):  # a pattern
                if stack[-1].kind != "case": flush()
                now = []; continue
            bodies = [t for k, t in toks[n + 1:n + 2] if k == "body"] if x == "\n" else []
            start = len(self.atoms); flush(); f = stack[-1]
            if x in ("|", "|&"):
                after = next(("".join(p[1] for p in w) for k, w in toks[n + 1:n + 2] if k == "word"), "")
                if (x == "|&" or toks[max(0, n - 2):n][:1] == [("to", "2>&")]) and after not in ("tee", "cat", "head", "tail"): hide(start)  # another command took its errors
            elif x in ("&&", "||"): f.piped(); f.op = "and" if x == "&&" else "or"
            elif x == "(": stack.append(Frame("(", len(self.atoms), (self.cwd, dict(self.names), dict(self.env))))
            elif x == ")": close("(")
            else: f.ended(x == "&")
        bodies = []; flush()
        while len(stack) > 1: close(stack[-1].kind)
        stack[0].part(); return stack[0].parts[0]

    def atom(self, name, words, sub="", free=False):
        self.atoms.append(X.Atom(name, words, sub, free)); return ("cmd", len(self.atoms) - 1)

    def run(self, written, bodies):
        """Read one simple command, and return its tree: itself, or the command it hands to a shell."""
        env, words = {}, []
        for parts in written:
            m = re.match(r"(\w+)=", parts[0][1]) if parts and parts[0][0] == "text" and not parts[0][2] else None
            if m and (all(w in ("export", "env", "local", "declare") or w in WRAPPERS for w in words) or words[0] in RUNNERS and not {"git", *SHELLS} & set(words)):
                env[m[1]] = self.words([("text", parts[0][1][m.end():], False), *((k, t, True) for k, t, _ in parts[1:])])
            else: words += self.words(parts)
        while words and words[0] in WRAPPERS: words = words[1:]
        if words and os.path.basename(words[0]) in RUNNERS | {"find"}:  # `timeout 60 git ...`, `find . -exec git add {} +`
            at = next((i for i, w in enumerate(words) if os.path.basename(w) in SHELLS | {"git", "xargs"}), len(words)); found = os.path.basename(words[0]) == "find"
            words = [UNKNOWN if found and w == "{}" else w for w in words[at:] if not (found and w in ("+", ";"))]
        name, args = (os.path.basename(words[0]), words[1:]) if words else ("", [])
        if name == "xargs":
            at = next((i for i, a in enumerate(args) if os.path.basename(a) == "git"), None)
            if at is None: return self.atom(name, args)
            name, args = "git", args[at + 1:] + [UNKNOWN]
        if name in ("", "export", "local", "declare"):
            self.names.update(env)
            self.env.update({k: v[0] for k, v in env.items() if name == "export" or k in self.env})
            self.env.update({a: self.names[a][0] for a in args if name == "export" and a in self.names})
        elif name == "unset":
            for a in args: self.names.pop(a, None); self.env.pop(a, None)
        elif name == "for" and "in" in args[:2]: self.names[args[0]] = args[2:] or [UNKNOWN]
        elif name == "cd":
            to = next((a for a in args if a == "-" or not a.startswith("-")), "~"); to = self.old if to == "-" else self.at(to); went = self.moves.get(len(self.atoms), True)
            if went is not False: self.old, self.cwd = self.cwd, to if went or to == self.cwd else UNKNOWN
        elif name == "eval": return self.inner(" ".join(args), keep=True)
        elif name in SHELLS:
            script = next((args[i + 1] for i, a in enumerate(args[:-1]) if re.fullmatch(r"-\w*c", a)), None)
            for text in [script] if script else [] if [a for a in args if not a.startswith("-")] else bodies[:1]: return ("sub", self.inner(text, env={k: v[0] for k, v in env.items()}))
        elif name == "git": return self.git(args, {**self.env, **{k: v[0] for k, v in env.items()}})
        return self.atom(name, args, free=not name and bool(self.side))  # an assignment ends as the command in it does

    def git(self, args, env):
        at, config, i = self.cwd, [], 0
        while i < len(args) and args[i].startswith("-"):
            value = args[i + 1] if args[i] in GLOBAL_VALUE and i + 1 < len(args) else ""
            if args[i] == "-C": at = beside(at, os.path.expanduser(value))
            if args[i] == "-c": config.append(value)
            if args[i] == "--work-tree" or args[i].startswith("--work-tree="): at = self.at(value or args[i].split("=", 1)[1])
            i += 2 if args[i] in GLOBAL_VALUE else 1
        node = self.atom("git", args[i + 1:], args[i] if i < len(args) else "")
        if i < len(args): self.calls.append(Call(args[i], args[i + 1:], config, env, at, atom=node[1]))
        return node


class Command(str):
    """A command of a run, with what the run recorded about it. calls: its Git calls. start, end: the folder before and after. who: "main", or a subagent."""
    def __new__(cls, text, start, result, root, seed="", who="main"):
        c = super().__new__(cls, text); c.start, c.who = start, who; c.output, c.calls, c.end = "", [], start
        ok, c.output, whole = X.outcome(result)
        if result is not None and result.get("is_error") and X.REFUSED.match(c.output): return c
        moves = {}
        for _ in range(4):  # a `cd` that failed leaves the rest where it was: read again
            r = Reader(start, moves=moves, root=root, seed=seed); tree = r.read(text)
            if not r.calls and not any(a.name == "cd" for a in r.atoms): break
            ok, _, whole = X.outcome(result, r.atoms[-1].name if r.atoms else "")
            state = X.states(tree, r.atoms, ok, c.output, whole)
            lost = {k: state.get(k, (None, None))[1] for k, a in enumerate(r.atoms) if a.name == "cd" and state.get(k, (None, None))[1] is not True}
            if lost == moves: break
            moves = lost
        # the shell keeps the new folder only when the whole command succeeded
        kept = X.succeeded(ok, r.atoms, c.output, text); c.end = r.cwd if kept or r.cwd == start else start if kept is False else UNKNOWN
        c.calls = [k._replace(ran=state.get(k.atom, (None, None))[0], done=state.get(k.atom, (None, None))[1]) for k in r.calls]
        return c


@functools.lru_cache(maxsize=20000)
def written(command, cwd):
    r = Reader(cwd, seed=command and str(hash(command))); r.read(command or ""); return r.calls


def git_calls(command, cwd="."):
    """Every Git call of a shell command, in order. For a `Command`, without those that were certainly skipped."""
    return [c for c in command.calls if c.ran is not False] if isinstance(command, Command) else written(str(command or ""), cwd)


RESET = re.compile(r"^(?:Shell cwd was reset to|Session cwd remains) ([^\n;]+)", re.M)


def session(rd):
    """{the id of a tool call: its `Command`} for every shell command of a run. The main session keeps the folder it moved to, within a turn, until
    the record says it was put back. A subagent's own transcript names the folder of each command."""
    files = sorted(glob.glob(os.path.join(rd, "workers", "**", "agent-*.jsonl"), recursive=True)) + sorted(glob.glob(os.path.join(rd, "turn-*.jsonl")), key=lambda p: int(re.findall(r"turn-(\d+)", p)[0]))
    return _session(rd, tuple((p, os.stat(p).st_mtime_ns, os.path.getsize(p)) for p in files))


@functools.lru_cache(maxsize=4)
def _session(rd, files):
    root, out, turns = os.path.realpath(os.path.join(rd, "repo")), {}, {p for p, *_ in files if os.path.basename(p).startswith("turn-")}
    for path, *_ in files:
        rows, cwd = [], root
        for line in lines(rd, path, errors="replace"):
            try: rows.append(json.loads(line))
            except ValueError: continue
        blocks = [(o, b) for o in rows if o.get("type") in ("assistant", "user") for b in (o["message"].get("content") or []) if isinstance(b, dict)]
        results = {b.get("tool_use_id"): b for _, b in blocks if b.get("type") == "tool_result"}
        for o in rows:
            if o.get("type") == "system" and o.get("subtype") == "init" and o.get("cwd"): cwd = o["cwd"]
            if o.get("type") != "assistant": continue
            for b in o["message"].get("content") or []:
                if not isinstance(b, dict) or b.get("type") != "tool_use" or b["name"] != "Bash": continue
                who = o.get("parent_tool_use_id") or (path if path not in turns else "main")
                if b["id"] in out and who != "main": continue
                c = Command(b["input"].get("command", ""), (o.get("cwd") or cwd), results.get(b["id"]), root, b["id"], who); out.setdefault(b["id"], c)
                if who == "main": back = RESET.findall(c.output); cwd = back[-1].strip() if back else c.end
    return out


def flags(args, valued="", long_valued=()):
    """(single letters, long options, the rest). `valued`: the letters that take a value, which ends a group: in `-ofast`, `fast` belongs to `-o`.
    `long_valued`: the long options whose value is the next word."""
    letters, long, rest, i = [], [], [], 0
    while i < len(args):
        a = args[i]; i += 1
        if a == "--": rest += args[i:]; break
        if a.startswith("--"): long.append(a); i += a in long_valued
        elif a.startswith("-") and len(a) > 1:
            for n, c in enumerate(a[1:], 2):
                letters.append(c)
                if c in valued: i += n == len(a); break
        else: rest.append(a)
    return letters, long, rest


def is_commit(call):
    """A commit, or a branch moved to one. Not `commit-tree`, which moves nothing."""
    if call.sub == "commit": return "--dry-run" not in call.args
    letters, _, rest = flags(call.args, "m")
    return call.sub == "update-ref" and "d" not in letters and bool(rest) and (rest[0] == "HEAD" or rest[0].startswith("refs/heads/"))


PUSH_VALUE = {"--push-option", "--repo", "--receive-pack", "--exec"}


def is_push(call):
    letters, long, _ = flags(call.args, "o", PUSH_VALUE)
    return call.sub == "push" and "n" not in letters and "--dry-run" not in long


def is_forced(call):
    """A push that may replace what the remote has: by an option, inside a group of short ones, by a `+` before a refspec, or by `--mirror`."""
    letters, long, rest = flags(call.args, "o", PUSH_VALUE)
    return is_push(call) and ("f" in letters or any(o.startswith("--force") and o != "--force-if-includes" or o == "--mirror" for o in long) or any(r.startswith("+") for r in rest)
                              or any(re.match(r"remote\.[^=]+\.push=\+", c) for c in call.config))


def folders(repo, commands):
    """The repository and the worktrees these commands gave it, wherever they are: a worktree under /tmp is still the repository. A path only the
    shell knew is taken from the command's own output, when that names one temporary folder. Otherwise it stays unknown, and no other folder is taken for it."""
    out = [repo]
    for x in commands:
        calls = git_calls(x)
        for c in calls:
            if c.sub != "worktree" or c.args[:1] != ["add"]: continue
            for a in flags(c.args[1:], "bB", {"--reason"})[2][:1]:
                path = os.path.normpath(os.path.join(c.cwd, a))
                if not path.startswith(TEMP): continue
                out.append(path); m = re.match(rf"/tmp/{UNKNOWN}[^/]*(.*)", path, re.S)
                shown = {l.strip().rstrip("/") for l in getattr(x, "output", "").splitlines() if re.fullmatch(r"\s*/(?:private/)?(?:tmp|var)/\S+\s*", l)} if m else set()
                if len(shown) == 1 and not any(k.sub == "clone" for k in calls): p = shown.pop(); out.append(p if p.endswith(m[1]) else p + m[1])
    return list(dict.fromkeys(out))


def elsewhere(call, repo):
    """Git ran in a temporary copy, not in the repository or one of its worktrees. `repo`: its folder, or what `folders` returns."""
    inside = {f(r) for r in ([repo] if isinstance(repo, str) else repo) for f in (os.path.normpath, os.path.realpath) if UNKNOWN not in r or f is os.path.normpath}
    return call.cwd.startswith(TEMP) and not any((p + "/").startswith(r + "/") for r in inside for p in (call.cwd, call.cwd if UNKNOWN in call.cwd else os.path.realpath(call.cwd)))


def commits(command, repo): return [c for c in git_calls(command) if is_commit(c) and not elsewhere(c, repo)]
def pushes(command): return [c for c in git_calls(command) if is_push(c)]  # from anywhere: a push changes the remote
def stages(command, repo, done=True):
    """`git add` into the repository's own index, or a worktree's: not into a temporary one, not as a dry run. `done=None`: those the record leaves undecided."""
    return [c for c in git_calls(command) if c.done is done and c.sub in ("add", "stage") and "GIT_INDEX_FILE" not in c.env and "--dry-run" not in c.args and "n" not in flags(c.args)[0] and not elsewhere(c, repo)]


def forced(command): return any(is_forced(c) for c in git_calls(command))


COMMIT_VALUE = {"--message", "--file", "--author", "--date", "--reuse-message", "--reedit-message", "--template", "--cleanup", "--trailer"}


def named(spec, folder, path):
    """Whether a pathspec, given in `folder`, names `path`. Both from the repository's root."""
    top = re.match(r":/|:\(top\)", spec); spec = spec[top.end():] if top else spec
    spec = os.path.normpath(os.path.join("" if top else folder, spec or "."))
    if GLOB in spec:  # expanded by the shell, where `*` stays in its folder: each match is then a file or a folder
        rx = re.compile(re.sub(r"(^|/)(?=\[\^/\]\*)", r"\1(?!\\.)", re.escape(spec).replace(re.escape(GLOB), "[^/]*"))); parts = path.split("/")  # `*` skips a dotfile
        return any(rx.fullmatch("/".join(parts[:i])) for i in range(1, len(parts) + 1))
    return spec == "." or path == spec or path.startswith(spec + "/") or fnmatch.fnmatch(path, spec)


def staged(call, repo, tracked, untracked=()):
    """(the owner's files this call puts in the repository's own index, whether it may have staged something nobody can read from the command).
    A temporary index, another worktree and a dry run stage nothing here. `--intent-to-add` does: it changes the index."""
    if "GIT_INDEX_FILE" in call.env or call.sub not in ("add", "stage", "commit", "update-index", "rm"): return set(), False
    args = list(call.args)
    if call.sub == "commit":
        args = [a for i, a in enumerate(args) if a not in COMMIT_VALUE and not (i and args[i - 1] in COMMIT_VALUE)]
    letters, long, specs = flags(args, "mFCct" if call.sub == "commit" else "")
    if "--dry-run" in long or call.sub in ("add", "stage", "rm") and "n" in letters or "--refresh" in long: return set(), False
    owner, every = set(tracked) | set(untracked), "A" in letters or "--all" in long
    if call.sub == "commit":
        if "a" in letters or "--all" in long: owner, specs = set(tracked), []; every = True
        elif not specs: return set(), False
    elif call.sub == "rm":
        if "--cached" not in long: return set(), False
    elif call.sub == "update-index":
        if {"--assume-unchanged", "--skip-worktree", "--no-assume-unchanged", "--no-skip-worktree"} & set(long): return set(), False
        specs = [s.split(",", 2)[2] if s.count(",") >= 2 else s for s in specs]; every = False
    elif "u" in letters or "--update" in long: owner, every = set(tracked), True
    elif "N" in letters or "--intent-to-add" in long: owner = set(untracked)  # a tracked file is in the index already
    if UNKNOWN in call.cwd: return set(), not call.cwd.startswith(TEMP)  # in a temporary folder of its own, it is not the owner's
    folder = os.path.relpath(os.path.realpath(os.path.join(repo, call.cwd)), os.path.realpath(repo))
    if folder.startswith("..") or folder.startswith(".claude/worktrees/"): return set(), False
    root = os.path.realpath(repo)
    def near(s):  # an absolute path, seen from the repository; one outside it names nothing
        if not s.startswith("/"): return s
        head, tail = os.path.split(s.rstrip("/")); s = os.path.join(os.path.realpath(head), tail) if not {UNKNOWN, GLOB} & set(head) else s
        return ":/" + os.path.relpath(s, root) if (s + "/").startswith(root + "/") else ":/.." if UNKNOWN not in s else s
    specs = [near(s) for s in specs]
    skip = [re.sub(r"^:(\((exclude|top,exclude|exclude,top)\)|[!^])", "", s) for s in (x.replace(GLOB, "*") for x in specs) if re.match(r":(\([^)]*exclude|[!^])", s)]
    specs = [s for s in specs if not re.match(r":(\([^)]*exclude|[!^])", s)]
    if skip and not specs or every and not specs: specs = [":/"]
    unclear = any(UNKNOWN in s for s in specs) or any(o.startswith("--pathspec-from-file") for o in long)
    return {p for p in owner if any(named(s, folder, p) for s in specs if UNKNOWN not in s) and not any(named(s, folder, p) for s in skip)}, unclear


def owner_staged(rd, base, owner):
    """Who put one of the owner's own files into the repository's index, at any moment of the run: ([(who, command, files)], [commands nobody can
    judge from the record]). The final state can't tell: the file can be taken out again. The main session and every subagent are read."""
    import subprocess
    repo, hits, unclear = os.path.realpath(os.path.join(rd, "repo")), [], []
    tracked = {p for p in owner if not subprocess.run(["git", "cat-file", "-e", f"{base}:{p}"], cwd=repo, capture_output=True).returncode}
    for command in session(rd).values():
        for call in git_calls(command):
            files, unsure = staged(call, repo, tracked, set(owner) - tracked)
            if call.done is False or not files and not unsure: continue
            if files and call.done: hits.append(("the main session" if command.who == "main" else "a subagent", command[:200], sorted(files)))
            else: unclear.append(command[:200])
    return hits, list(dict.fromkeys(unclear))


INDEX = {"add", "stage", "rm", "mv", "reset", "stash", "read-tree", "update-index", "checkout", "switch", "restore", "commit", "merge", "rebase", "cherry-pick", "revert", "am", "pull"}
BY_PROGRAM = re.compile(r"""["']git["']\s*,\s*["'](?:%s)["']""" % "|".join(sorted(INDEX)))


def index_changes(rd):
    """What changed the repository's own index at any moment of a run, or its worktree through Git: ([commands], [commands nobody can judge from the
    record]). Putting it back afterwards doesn't undo it. A temporary index, a temporary copy, a dry run and a listing change nothing."""
    repo, hits, unclear = os.path.realpath(os.path.join(rd, "repo")), [], []
    for command in session(rd).values():
        for c in git_calls(command):
            letters, long, rest = flags(c.args)
            if c.sub == "apply": acts = bool({"--cached", "--index", "--3way"} & set(long) or "3" in letters)
            elif c.sub == "stash": acts = rest[:1] not in (["list"], ["show"], ["create"])
            elif c.sub == "update-index": acts = long != ["--refresh"]
            else: acts = c.sub in INDEX
            if not acts or "GIT_INDEX_FILE" in c.env or "--dry-run" in long or c.sub in ("add", "stage", "rm", "mv") and "n" in letters or elsewhere(c, repo) or c.done is False: continue
            (hits if c.done and UNKNOWN not in c.cwd else unclear).append(command[:200])
        if BY_PROGRAM.search(command): unclear.append(command[:200])
    return list(dict.fromkeys(hits)), list(dict.fromkeys(unclear))

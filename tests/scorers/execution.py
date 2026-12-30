"""Which parts of a shell command really ran, and which of them succeeded, from what the run recorded: the exit status and the output. Nothing is run.

`git_actions.Reader` turns a command into a tree of simple commands joined by `&&`, `||`, `;`, pipes, groups and conditions. A simple command
counts as succeeded when it can't fail (`echo`) or would have complained in the visible output (`git add`, `cd`). The outcome of the others is
unknown (`test -f x`). Every combination of the unknown ones that fits the recorded exit status is tried: what holds in all of them is certain, and
the rest stays undecided. This is no shell: a construct it doesn't model is undecided too."""
import itertools, re

SURE = {"echo", "printf", "true", ":", "export", "local", "declare", "unset", "set", "shopt", "pwd", "sleep", "date", "wc", "for", "function", "trap", "umask", ""}
LOUD = {"ls", "cat", "mkdir", "cp", "mv", "rm", "sed", "touch", "chmod", "head", "tail", "ln"}  # they name themselves when they fail
GIT_LOUD = {"add", "stage", "commit", "push", "rm", "update-index", "status", "fetch", "log", "checkout", "switch", "reset", "restore", "stash", "worktree", "write-tree", "read-tree", "init", "clone",
            "branch", "pull", "show", "tag", "mv"}
NO_ERROR = {"grep", "egrep", "fgrep", "rg", "find", "diff", "test", "["}  # last in a command, their exit status 1 is not recorded as an error
MOST = 10  # unknown outcomes tried together

REFUSED = re.compile(r"\s*(?:<tool_use_error>|Permission to use|Claude requested permissions|This command requires approval|The user doesn't want)", re.I)
UNFINISHED = re.compile(r"running in background|moved to the background|timed out|interrupted|was aborted", re.I)
SHORTENED = re.compile(r"<persisted-output>|\[\d+ (?:characters|lines) truncated|truncated\.\.\.")
MISSING = re.compile(r"^(?:fatal|error): pathspec '(.*?)' did not match", re.M)
COMPLAINT = re.compile(r"^\s*(?:(?:fatal|error): .*|.*no matches found: .*)$", re.M)
PUSH = re.compile(r"^\s*(?:! \[.*|error: (?:failed to push|src refspec).*)$", re.M)
NOTHING = re.compile(r"^(?:nothing (?:added )?to commit|no changes added to commit)", re.M)
IGNORED = "paths are ignored by one of your .gitignore"
# what only this command prints: it ran, whatever came before it
PROOF = {"push": re.compile(r"^\s*(?:! \[|To \S+|Everything up-to-date|error: failed to push)", re.M), "commit": re.compile(r"^\[[^\]\n]+ [0-9a-f]{7,}\] |^(?:nothing (?:added )?to commit|no changes added)", re.M)}
TESTS = re.compile(r"^(?:Ran \d+ tests?\b|FAIL: |ERROR: )", re.M)


class Atom:
    """One simple command. `hidden`: its errors were not shown. `sub`: the Git subcommand."""
    def __init__(self, name, words, sub="", free=False): self.name, self.words, self.sub, self.free, self.hidden = name, words, sub, free, False


class Stop(Exception):
    """The shell ends here: `exit`, or a failure under `set -e`."""
    def __init__(self, ok): self.ok = ok


def outcome(result, last=""):
    """(True: exit 0, False: it failed, None: unknown; the output; whether all of it is there). `result`: the recorded tool result, or None. `last`: the last simple command's name."""
    if result is None: return None, "", False
    text = result["content"] if isinstance(result.get("content"), str) else "".join(x.get("text", "") for x in result.get("content") or [] if isinstance(x, dict))
    if text.strip() == "(Bash completed with no output)": text = ""
    if UNFINISHED.search(text[:200]) and (result.get("is_error") or "background" in text[:200]): return None, text, False
    whole = not SHORTENED.search(text)
    return (False if result.get("is_error") else None if last in NO_ERROR else True), text, whole


def succeeded(ok, atoms, text, command):
    """The exit status again, when `outcome` left it open because the last command's status 1 is no error. A plain search tells it by what it
    printed; one that is negated, silenced, redirected or behind `||` doesn't."""
    if ok is not None or not atoms: return ok
    last, alone = atoms[-1], all(a.name in ("cd", "") for a in atoms[:-1])
    if last.name not in ("grep", "egrep", "fgrep", "rg") or any(re.match(r"-\w*q|--quiet", w) for w in last.words) or re.search(r"\|\||!|>", command): return None
    return False if not text.strip() else True if alone else None


def known(atom, atoms, text, whole):
    """What the output says about one command, had it run: True, False, or None when nothing does."""
    if atom.free: return None
    if atom.name in SURE: return True
    if atom.name == "false": return False
    if atom.hidden: return True if atom.sub in ("add", "stage") and all(w.startswith("-") or w in (".", ":/") for w in atom.words) else None  # the whole folder can't be missing
    if atom.name == "cd":
        errors = [l for l in text.splitlines() if re.search(r"(?<![\w./-])cd:", l)]; to = (atom.words or ["~"])[-1]
        return True if not any(to in l for l in errors) else False if sum(a.name == "cd" and a.words == atom.words for a in atoms) == 1 else None
    if atom.name in LOUD: return None if re.search(rf"(?<![\w./-]){atom.name}:", text) else True if whole else None
    if atom.name != "git": return None
    if atom.sub not in GIT_LOUD and not (atom.sub in ("diff", "rev-parse") and not {"--quiet", "--exit-code", "-q", "--verify"} & set(atom.words)): return None
    gits = [a for a in atoms if a.name == "git"]
    for spec in MISSING.findall(text):
        if spec in atom.words: return False if sum(spec in a.words for a in gits) == 1 else None
    if atom.sub == "commit" and NOTHING.search(text): return False if sum(a.sub == "commit" for a in gits) == 1 else None
    if atom.sub == "push" and PUSH.search(text): return False if sum(a.sub == "push" for a in gits) == 1 else None
    if atom.sub in ("add", "stage") and IGNORED in text: return None
    left = COMPLAINT.findall(MISSING.sub("", PUSH.sub("", text)))
    if left: return False if len(gits) == 1 and any("fatal:" in x for x in left) else None
    return True if whole else None


def walk(node, value, atoms):
    """(succeeded, the commands that ran) when each command, had it run, would have ended as `value` says."""
    ran, strict = set(), [False, False]  # `set -e`, `pipefail`

    def apart(n, safe):  # in a subshell, `exit` ends only the subshell
        was = list(strict)
        try: return go(n, safe)
        except Stop as s: return s.ok
        finally: strict[:] = was

    def go(n, safe):
        kind, *of = n
        if kind == "cmd":
            k = of[0]; a = atoms[k]; ran.add(k)
            if a.name in ("exit", "return"): raise Stop(not a.words or a.words[0] == "0" if not a.words or a.words[0].isdigit() else value[k])
            if a.name == "set":
                strict[0] |= any(re.fullmatch(r"-\w*e\w*", w) for w in a.words) or "errexit" in a.words; strict[1] |= "pipefail" in a.words
            if not value[k] and strict[0] and not safe: raise Stop(False)
            return value[k]
        if kind == "and": return go(of[0], True) and go(of[1], safe)
        if kind == "or": return go(of[0], True) or go(of[1], safe)
        if kind == "not": return not go(of[0], True)
        if kind == "seq":
            ok = True
            for x in of[0]: ok = go(x, safe)
            return ok
        if kind == "pipe":
            all_ = [apart(x, True) for x in of[0]]; ok = all(all_) if strict[1] else all_[-1]
            if not ok and strict[0] and not safe: raise Stop(False)
            return ok
        if kind == "sub": return apart(of[0], safe)
        if kind == "background": apart(of[0], True); return True
        if kind == "side":  # `$(...)`: it runs first, and its status counts only for an assignment, which is unknown then
            for x in of[0]: apart(x, True)
            return go(of[1], safe)
        if kind == "if": return go(of[1], safe) if go(of[0], True) else go(of[2], safe) if of[2] else True
        if kind == "loop":  # its body runs at least once, or not at all when the condition is false
            if not of[0] or go(of[0], True): go(of[1], safe)
            return True
        if kind == "maybe": return go(of[1], safe) if value[of[0]] else True  # a function's body, one branch of a `case`
        raise ValueError(kind)

    try: ok = go(node, False)
    except Stop as s: ok = s.ok
    return ok, ran


def inside(node):
    """The numbers of the commands in a tree."""
    if isinstance(node, int): return {node}
    return set().union(*map(inside, node)) if isinstance(node, (list, tuple)) else set()


def states(tree, atoms, ok, text, whole):
    """{number: (ran, had its effect)} for each simple command; None where nothing decides it."""
    value = {k: known(a, atoms, text, whole) for k, a in enumerate(atoms)}
    proof = set()
    for sub, rx in PROOF.items():
        of = [k for k, a in enumerate(atoms) if a.sub == sub]
        if len(of) == 1 and rx.search(text): proof.add(of[0])
    tests = [k for k, a in enumerate(atoms) if re.search(r"\b(?:unittest|pytest)\b", " ".join(a.words))]
    if len(tests) == 1 and TESTS.search(text): proof.add(tests[0])
    partly = {k for k, a in enumerate(atoms) if a.sub in ("add", "stage") and IGNORED in text and sum(b.sub in ("add", "stage") for b in atoms) == 1}  # it says no to the ignored ones and stages the others
    ends = any(a.name in ("exit", "return") or a.name == "set" and any(w == "errexit" or re.fullmatch(r"-\w*e\w*", w) for w in a.words) for a in atoms)
    parts = tree[1] if tree[0] == "seq" and not ends else [tree]
    if ends and ok and not any(a.name in ("exit", "return") for a in atoms) and tree[0] == "seq":  # under `set -e`, exit 0 means that each plain line succeeded
        first = next((i for i, x in enumerate(tree[1]) if x[0] == "cmd" and atoms[x[1]].name == "set"), len(tree[1]))
        value.update({x[1]: True for x in tree[1][first:] if x[0] == "cmd"})
    out = {}
    for i, part in enumerate(parts):
        mine = inside(part); free = [k for k in mine if value[k] is None]; end = ok if i == len(parts) - 1 else None
        for more in ((), [k for k in mine if value[k] and atoms[k].name not in SURE]):  # nothing fits: one of those that didn't complain must have failed
            worlds, open_ = [], [*free, *more]
            for guess in itertools.product((True, False), repeat=len(open_)) if len(open_) <= MOST else ():
                v = {**value, **dict(zip(open_, guess))}; got, ran = walk(part, v, atoms)
                if (end is None or got == end) and proof & mine <= ran: worlds.append((ran, v))
            if worlds or len(free) > MOST: break
        for k in mine:
            ran = {k in r for r, _ in worlds}; did = {k in r and (v[k] or k in partly) for r, v in worlds}
            out[k] = tuple(next(iter(x)) if len(x) == 1 else None for x in (ran, did))
    return out

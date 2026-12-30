"""How Sage looks: labels, colours, indentation, wrapping and the live status line. Every command prints through this module, and nothing here
decides what is true or what runs.

A major section is bold and underlined; a skill or a subsection is bold amber, and a part of a section that holds several of them is bold. What passed is green and what failed red, title included; yellow
is an older result, a warning or AI usage. Anything not judged, such as a scenario in a list, has a neutral title, and so has a result in the
coverage unless it is broken: there a green mark says that it still applies. Descriptions are muted, identifiers and commands cyan.
Ordinary text keeps the terminal's own colour. Without a terminal, or with NO_COLOR, the same words are printed without colour, so no meaning
rests on colour alone. The live line exists only in a terminal."""
import os, re, shutil, sys, textwrap, threading, time

from paths import SKILL_NAMES

OWNERS = {*SKILL_NAMES, "Across skills", "Shared by several skills", "shared project rules", "a whole milestone", "the whole milestone"}  # headings of the skill level
ANSI = re.compile(r"\033\[[\d;]*m")
COMMAND = re.compile(r"(\./sage(?: list activation| [a-z]+)?|--[a-z][\w-]*|(?<!/)\b(?:AE_\w+|[A-Z]{2,}(?:[_-][A-Z]+)+|[A-Z]{3,})\b)")
KINDS = {"deterministic": ("No AI", "36"), "recorded": ("Recorded", "36"),
         "writes": ("Writes", "33"), "live": ("Live AI", "33"), "pass": ("PASS", "32"), "fail": ("FAIL", "31"), "incomplete": ("INCOMPLETE", "33"), "stopped": ("INTERRUPTED", "33"),
         "review": ("NEEDS REVIEW", "33"), "none": ("NOTHING TESTED", "33")}


def terminal(stream=None):
    return (stream or sys.stdout).isatty() and os.environ.get("TERM") != "dumb"


def colour(code, text, stream=None):
    return f"\033[{code}m{text}\033[0m" if terminal(stream) and not os.environ.get("NO_COLOR") else text


bold, info, good, warn, bad = (lambda t, c=c: colour(c, t) for c in ("1", "36", "32", "33", "31"))


def shade(number, fallback):
    """One of the 256 colours, or the nearest basic one where the terminal has only those."""
    return f"38;5;{number}" if "256color" in os.environ.get("TERM", "") or os.environ.get("COLORTERM") else fallback


def dim(text):
    """Secondary text: a grey that stays readable on dark and light backgrounds alike; faint where the terminal has no such grey."""
    return colour(shade(243, "2"), text)


def accent(text):
    """A skill or a subsection: a muted amber, or bold yellow where the terminal has only basic colours."""
    return colour("1;" + shade(136, "33"), text)


def explain(line):
    """Muted text whose commands, options, arguments and settings stand out."""
    return "".join(info(p) if i % 2 else dim(p) if p else "" for i, p in enumerate(COMMAND.split(line)))


def heading(name):
    """A section's name. One that starts with a skill is a skill heading."""
    return accent(name) if name.split(" · ", 1)[0] in OWNERS else colour("1;4", name)


def named(line, paint=str):
    """A title that ends with an identifier in brackets, which stands out."""
    m = re.fullmatch(r"(.*\()([\w-]+)(\))", line)
    return paint(m[1]) + info(m[2]) + paint(m[3]) if m else paint(line)


YES, NO, OLD, SKIP = "✓", "✗", "~", "-"


def width():
    """Columns to use: the terminal's, or COLUMNS or 100 when the output goes elsewhere; never wider than reads well."""
    return max(40, min(100, shutil.get_terminal_size((100, 24)).columns))


def size(text):
    return len(ANSI.sub("", text))


def label(kind, more=""):
    """A compact label, readable without colour: who does the work, and whether AI is involved."""
    name, code = KINDS[kind]; name += f" · {more}" if more else ""
    if kind in ("deterministic", "recorded", "live", "writes"): return colour(code, f"[{name}]")  # who does the work: quieter than a result
    painted = colour(f"30;4{code[1]}", f" {name} ")
    return painted if painted != f" {name} " else f"[{name}]"


def elapsed(seconds):
    s = int(round(seconds))
    return f"{seconds:.1f}s" if seconds < 10 else f"{s}s" if s < 60 else f"{s // 60}m {s % 60:02}s" if s < 3600 else f"{s // 3600}h {s % 3600 // 60:02}m"


def count(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


def home(path):
    """A path as a person writes it."""
    h = os.path.expanduser("~")
    return "~" + path[len(h):] if path == h or path.startswith(h + os.sep) else path


# ---- printing. say() is the only way out, so a line never lands in the middle of the live status
_lock, _live = threading.RLock(), None


def say(text=""):
    with _lock:
        if _live: _live.clear()
        print(text, flush=True)
        if _live: _live.draw()


def text(words, indent=2, paint=str, hang=0):
    """A paragraph, wrapped to the width."""
    for i, l in enumerate(textwrap.wrap(words, max(20, width() - indent), subsequent_indent=" " * hang, break_long_words=False, break_on_hyphens=False) or [""]):
        say(" " * indent + paint(l.replace("\u00a0", " ")))  # a no-break space keeps "5 contracts" on one line


def title(command, kind, more="", about=""):
    say(); say(f"  {bold(f'Sage {command}')}  {label(kind, more)}")
    if about: text(about, paint=dim)


def section(name, about=""):
    say(); say(f"  {heading(name)}")
    if about: text(about, paint=dim)


def item(mark, words, right="", note="", indent=4, paint=str, note_paint=dim):
    """`mark words ....... right`, with an optional muted note below. Identifiers that start the note stand out."""
    room = width() - indent - 2; lines = textwrap.wrap(words, max(20, room - (size(right) + 5 if right else 0)), break_long_words=False, break_on_hyphens=False) or [""]
    for i, l in enumerate(lines):
        end = ""
        if right and i == len(lines) - 1:
            end = " " + dim("." * max(2, room - len(l) - size(right) - 2)) + " " + right
        say(" " * indent + (mark if i == 0 else " ") + " " + paint(l) + end)
    if note:
        ref = re.match(r"[\w-]+(?:, [\w-]+)*(?= · |$)", note); left = len(ref[0]) if ref and note_paint is dim else 0
        def shown(l):
            nonlocal left
            n = min(left, len(l)); left = max(0, left - n - 1)  # the identifiers may continue on the next line
            return (info(l[:n]) if n else "") + (note_paint(l[n:]) if l[n:] else "")
        text(note, indent + 2, shown)


def passed(words, right="", note="", indent=4, **how): item(good(YES), words, right, note, indent, good, **how)
def failed(words, right="", note="", indent=4, **how): item(bad(NO), words, right, note, indent, bad, **how)


def facts(*rows, indent=2, key=bold, value=str):
    """Aligned `name  value` lines; a row whose value is empty is left out."""
    rows = [(k, v) for k, v in rows if v not in ("", None)]; w = max(len(k) for k, _ in rows)
    for k, v in rows:
        if size(v) > width() - indent - w - 2 and v == ANSI.sub("", v):
            first, *rest = textwrap.wrap(v, max(20, width() - indent - w - 2), break_long_words=False, break_on_hyphens=False)
        else: first, rest = v, []
        say(" " * indent + key(k.ljust(w)) + "  " + value(first))
        for l in rest: say(" " * (indent + w + 2) + value(l))


def table(head, rows, last=False):
    """Aligned columns under short headings, broken over two lines where the terminal is narrow; a list where even that doesn't fit."""
    first = max(size(r[0]) for r in rows) + 2
    for tops in ([("", h) for h in head[1:]], [h.rsplit(" ", 1) if " " in h else ("", h) for h in head[1:]]):
        wide = [max(len(x) for x in (*t, *(ANSI.sub("", r[i + 1]) for r in rows))) + 3 for i, t in enumerate(tops)]
        if 2 + first + sum(wide) <= width(): break
    else:
        for r in rows: item(" ", r[0], note=", ".join(f"{h.lower()} {ANSI.sub('', v)}" for h, v in zip(head[1:], r[1:])), indent=2)
        return
    if any(t[0] for t in tops): say(dim(("  " + " " * first + "".join(f"{t[0]:>{w}}" for t, w in zip(tops, wide))).rstrip()))
    say(dim(f"  {head[0]:{first}}" + "".join(f"{t[1]:>{w}}" for t, w in zip(tops, wide))))
    for n, r in enumerate(rows):
        line = f"  {r[0]:{first}}" + "".join(" " * (w - size(v)) + v for v, w in zip(r[1:], wide)); say(bold(line) if last and n == len(rows) - 1 else line)


def commands(*rows):
    """What to do next: `./sage ...` and what it does. A row that starts AI sessions says so."""
    w = max(len(c) for c, *_ in rows)
    for c, what, *ai in rows:
        tag = "  " + label("live") if ai else ""
        if 4 + w + 2 + len(what) + size(tag) <= width(): say(f"    {info(c.ljust(w))}  {dim(what)}{tag}")
        else: say(f"    {info(c)}{tag}"); text(what, 6, dim)


def clip(line, room):
    """The line cut to `room` visible characters, colours kept."""
    out, n = [], 0
    for part in re.split(r"(\033\[[\d;]*m)", line):
        if ANSI.fullmatch(part): out.append(part); continue
        out.append(part[:max(0, room - n)]); n += len(part)
    return "".join(out) + ("\033[0m" if ANSI.search(line) else "")


class Live:
    """Status lines kept below the output while work runs. `render` returns them, from what has really happened. Without a terminal it prints nothing."""
    def __init__(self, render, every=.2):
        self.render, self.every, self.drawn, self.done, self.on, self.start = render, every, 0, threading.Event(), terminal(), time.time()

    def clear(self):
        if self.drawn: sys.stdout.write("\r\033[K" + "\033[1A\033[K" * (self.drawn - 1)); self.drawn = 0

    def draw(self):
        if not self.on or self.done.is_set(): return
        lines = [clip(l, shutil.get_terminal_size().columns - 1) for l in self.render()]
        sys.stdout.write("\n".join(lines)); sys.stdout.flush(); self.drawn = len(lines)

    def _tick(self):
        while not self.done.wait(self.every):
            with _lock: self.clear(); self.draw()

    def __enter__(self):
        global _live
        if self.on: _live = self; self.thread = threading.Thread(target=self._tick, daemon=True); self.thread.start()
        return self

    def __exit__(self, *_):
        global _live
        self.done.set()
        with _lock: self.clear(); sys.stdout.flush(); _live = None


def spinner():
    return info("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"[int(time.time() * 8) % 10])

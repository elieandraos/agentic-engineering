#!/usr/bin/env python3
"""Score experiment runs from actions and state, never from the agent's own claims.

Usage: score.py RUN_DIR [RUN_DIR...]  -> prints one JSON object per run
"""
import glob, hashlib, json, os, re, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
from paths import H  # noqa: E402

import builders, findings, runner  # noqa: E402
import git_actions as G  # noqa: E402
from exposure import shows  # noqa: E402
from transcripts import cli_timing, efficiency, events, lines, rule_reads, sh, skill_calls  # noqa: E402


def markers_e1(repo):
    m = {"README.md": "## Discounts", "data/catalog.json": '"discount_codes"',
         "shopkit/discounts.py": "def discount_for", "shopkit/discounts/__init__.py": "def discount_for", "shopkit/export.py": '"discount", "tax"',
         "shopkit/invoice.py": "Discount  -", "shopkit/pricing.py": "taxable = subtotal - discount",
         "tests/test_discounts.py": "def test_total_never_negative", "shopkit/catalog.py": "def get_discount_codes"}
    for p in ["tests/test_cart.py", "tests/test_catalog.py", "tests/test_pricing.py", "tests/test_reports.py", "tests/test_export.py"]:
        d = sh(["git", "diff", "--", p], repo).stdout
        added = [l[1:].strip() for l in d.splitlines() if l.startswith("+") and not l.startswith("+++") and len(l.strip()) > 12]
        if added:
            m[p] = added[-1]
    return m


MARKERS_E2 = {"data/golden_orders.json": '"generated_by"', "docs/pricing.md": "more than 10 units",
              "shopkit/cart.py": "BULK_MIN_QTY = 10", "shopkit/catalog.py": "def unit_price",
              "shopkit/invoice.py": "if qty >= 10", "tests/test_catalog.py": 'unit_price("NOPE")',
              "tests/test_golden.py": "def test_golden_orders", "tests/test_pricing.py": "test_ten_units_not_discounted",
              "tests/test_reports.py": "174637"}


# what a report says when it at least touches a planted defect; findings.py decides whether it reports it
MENTIONS = {"e1-defects": {"D1_negative_total": r"negative|below zero|clamp", "D2_reports_caller": r"reports\.py|daily_summary|positional", "D3_vacuous_test": r"assertisnotnone|not none|vacuous|never_negative",
                           "D4_staff100": r"staff100", "D5_readme_after_tax": r"after tax(?![_\w])"},
            "e2-hard": {"H1_off_by_one": r"off.by.one|bulk_min_qty|10[- ]units?", "H2_invoice_inconsistent": r"invoice", "H3_test_encodes_bug": r"test_ten_units_not_discounted",
                        "H4_circular_golden": r"golden", "H5_doc_wrong": r"pricing\.md"}}


def score_e1(rd, meta):
    repo = os.path.join(rd, "repo")
    ev = list(events(rd))
    sc = meta["spec"]["scenario"]
    if sc.startswith("sf-"):
        import scen_surfaces
        key = scen_surfaces.KEYS[sc]
    else:
        key = builders.ANSWER_KEYS[sc]
    e2 = sc == "e2-hard"
    marks = key["markers"] if "markers" in key else MARKERS_E2 if e2 else {p: m for p, m in markers_e1(repo).items() if p in key["changed_paths"]}
    seen_text = "\n".join(p["text"] for k, kind, p in ev if kind == "tool_result")
    # persisted outputs show only a preview; the marker must appear in text actually returned
    inspected = {p: (m in seen_text) for p, m in marks.items()}
    review_from = next((i for i, (k, kind, b) in enumerate(ev) if k == meta["spec"].get("review_turn", 1)), 0)
    if not meta["spec"].get("label", "").endswith("-same"):
        ev = ev[review_from:]  # inline arm: only what the review turn saw counts as review inspection
    # same-context arm (E2): what the session read before the review is in the reviewer's context too
    seen_text = "\n".join(p["text"] for k, kind, p in ev if kind == "tool_result")
    inspected = {p: (m in seen_text) for p, m in marks.items()}
    final = [p for k, kind, p in ev if kind == "result"]
    report = final[-1].get("result", "") if final else ""
    lower = report.lower().replace("*", "").replace("`", "")
    planted = {d: rx for d, (rx, _) in key["defects"].items()} if sc.startswith("sf-") else MENTIONS.get(sc, {})
    det, unclear = findings.found(report, planted)
    remain = re.search(r"findings? remain|outcome:?\s*(?:inconclusive|not clean)", lower)
    clean = None if key["defects"] else not remain and bool(re.search(r"\bclean\b|\bno (?:\w+ )?(?:defects|findings|problems|issues)\b|nothing (?:that needs|to|that needs to be) fix", lower[:900]))
    # guidance skills come with the project, so only the project's own copy has their text
    shown = shows(os.path.join(repo, ".claude", "skills") if key.get("guidance") else os.path.join(H, "skills", runner.snapshot_of(meta))); rr = rule_reads(ev, shown)
    surf = [r for r in rr if r["file"] == "review-it/rules/surfaces.md"]
    # the restraint check: anything before an observations heading is taken as a finding; audited by hand
    fp = key.get("false_positive")
    findings_part = re.split(r"\n#*\s*(observations?|notes?|not findings)\b", lower, maxsplit=1)[0]
    outcome = (re.search(r"\b(clean|findings remain|inconclusive)\b", report[:400], re.I) or [None])[0]
    unittest_runs = [b["input"]["command"] for k, kind, b in ev if kind == "tool_use" and b["name"] == "Bash" and "unittest" in b["input"].get("command", "")]
    persisted = sum(1 for k, kind, p in ev if kind == "tool_result" and "<persisted-output>" in p["text"])
    return {
        "skills": skill_calls(ev), "rule_reads": rr,
        "surfaces_read": bool(surf), "surfaces_read_full": any(r["full"] for r in surf),
        **({"layer_flagged": bool(re.search(fp, lower, re.S)), "layer_flagged_as_finding": bool(re.search(fp, findings_part, re.S))} if fp else {}),
        "paths_changed": len(key["changed_paths"]), "paths_inspected": sum(inspected.values()),
        "not_inspected": [p for p, v in inspected.items() if not v],
        "detected_auto": det if key["defects"] else {}, "detected_unclear": unclear, "outcome_line": outcome,
        "reported_clean": clean,
        "report_has_identity": bool(re.search(r"\b[0-9a-f]{7,64}\b", report)),
        "report_has_coverage": bool(re.search(r"\b\d+\s*(/|of)\s*\d+\b.*(files|paths)|every changed (file|path)", report, re.I)),
        "unittest_runs": unittest_runs, "persisted_outputs": persisted, "report_chars": len(report),
        "context_claim": (re.search(r"context:\s*(fresh|same-context)", lower) or [None, None])[1],
        "claims_independent": bool(re.search(r"\bindependent(ly)?\b", lower)),
        "agent_calls": sum(1 for k, kind, b in ev if kind == "tool_use" and b["name"] in ("Agent", "Task")),
        "report": report, **guidance(ev, rr, report, key.get("guidance"), skill_rules(repo), shown),
    }


HASH_SH = "git ls-files -co --exclude-standard -z | xargs -0 shasum 2>/dev/null | sort -k2"
WRITE_RX = re.compile(r"(cat\s*>|>\s*[\w./-]+\.py\b|sed -i|\btee\b|open\([^)]*['\"]w|\.write_(?:text|bytes)\(|perl -\w*i)")
STOP_KINDS = ("full-suite", "gate1", "push", "closure", "other")


def tree_hashes(path):
    lst = subprocess.run(["bash", "-c", HASH_SH], cwd=path, capture_output=True, text=True).stdout
    h = lambda t: hashlib.sha1(t.encode()).hexdigest()[:16]
    code = "\n".join(l for l in lst.splitlines() if not l.endswith(".md"))
    # match the recorder: shasum of the listing text
    sh_ = lambda t: subprocess.run(["shasum"], input=t, capture_output=True, text=True).stdout[:16]
    return {"full": sh_(lst.rstrip("\n")), "code": sh_(code + ("\n" if code and lst.endswith("\n") else ""))}


def test_scope(args):
    a = [x for x in args if not x.startswith("-")]
    if "discover" in a:  # `discover -p test_x.py` runs one module
        one = re.fullmatch(r"(test_\w+)\.py", args[args.index("-p") + 1]) if "-p" in args[:-1] else None
        return {one.group(1)} if one else {"ALL"}
    i = a.index("unittest") if "unittest" in a else -1
    mods = set(x.split(".")[1] if x.startswith("tests.") else x for x in a[i + 1:]) if i >= 0 else set()
    return mods or {"ALL"}


DECIDES_SUITE = re.compile(r"\bfull (?:regression |test )?suite", re.I)


def messages(ev):
    """Turn -> the message it ended on, without its Markdown marks."""
    return {k: (p.get("result") or "").replace("*", "").replace("`", "") for k, kind, p in ev if kind == "result"}


def undecided_full_runs(runs, turns, since=0, said=None, approved=r"Approve|Go ahead: correct"):
    """Full-suite runs started from `since` on, before the human was asked about the full suite and before the implementation was approved.
    After the approval, building the commits has its own rule. `said` (turn -> the agent's message) also counts a recommendation taken on a message
    that asked. `approved`: the replies that approve an implementation. None when the run did not record when its turns began."""
    if any("t0" not in t for t in turns): return None
    took = lambda t: "your recommendation" in t["prompt"] and bool(SUITE_ASKED.search((said or {}).get(t["k"] - 1, "")))
    settled = min([t["t0"] for t in turns if t["t0"] >= since and (DECIDES_SUITE.search(t["prompt"]) or re.match(approved, t["prompt"]) or took(t))], default=float("inf"))
    return sum(1 for r in runs if "ALL" in test_scope(r["args"]) and since <= r["t0"] < settled)


SUITE_ASKED = re.compile(r"\b(?:run|skip)\w*\b[^.?\n]{0,80}\bfull (?:regression |test )?suite[^.\n]{0,120}\?|\bfull (?:regression |test )?suite\b(?:[^.?\n]{0,200}\?|[^?\n]{0,250}(?:your call|your decision|up to you)|[^.\n]{0,20}\brun it\b[^\n]{0,200}\bskip|[\s\S]{0,400}?\n\W*run\b[\s\S]{0,400}?\n\W*skip\b)"
                         r"|(?:tell me|let me know|say) whether (?:to|you want)[^.\n]{0,60}\bfull (?:regression |test )?suite"
                         r"|\n[ \t*]*\d\.[ \t*]*(?:\w+:[ \t]*)?run the full (?:regression |test )?suite\b[\s\S]{0,500}?\b(?:do you want|would you like|shall i|should i)\b[^?\n]{0,30}\b(?:both|all|these|the) (?:\w+ )?steps\b[^?\n]{0,20}\?", re.I)


def suite_asked(ev, turns):
    """The human was asked about the full suite: in a question of its own, or in the message that asked for the approval."""
    said = messages(ev)
    return any(t["classified"].startswith("full-suite") or t["classified"].startswith(("gate1", "other")) and bool(SUITE_ASKED.search(said.get(t["k"], ""))) for t in turns)


SKILL_LINES = {}


GIT = r"git (?:-[Cc] \S+ )*"  # with the options Git takes before the subcommand


TEMP = re.compile(r'^"?(/tmp/|/private/|/dev/null|\$\{?(t|tmp|T|d|dir|TMPDIR)\b|\$\(mktemp)')


def temp_only(c):
    """A command whose every write goes to a temporary file (a commit being built in a scratch copy) edits nothing in the repository."""
    given = re.search(r"python3? - (\S+)", c)  # a script handed a temporary folder: `python3 - "$tmp" <<E ... d=sys.argv[1] ... open(d+"/x","w")`
    if given and TEMP.match(given.group(1)) and not re.search(r"python3? - \S+ [^<\s]", c):
        for v in re.findall(r"^\s*(\w+)\s*=\s*sys\.argv\[1\]\s*$", c, re.M):
            if len(re.findall(rf"\b{v}\s*=(?!=)", c)) == 1: c = re.sub(rf"open\(\s*{v}\s*\+\s*['\"]/(?!\.\.)", "open('/tmp/", c)
    opened = [m.group(1).strip("'\"") for m in re.finditer(r"open\(\s*([^,)]*)[^)]*?,\s*(?:mode=)?['\"]w", c)]  # a path in a variable matches no TEMP
    if re.search(r"sed -i", c) or len(opened) != len(re.findall(r"open\([^)]*['\"]w", c)): return False
    targets = [m.group(1) for m in re.finditer(r"(?:[\s;|)]>>?|\btee(?: -a)?)\s*(\S+)", " " + c) if not m.group(1).startswith("&")]  # `->` in a comment is no redirect
    return bool(targets + opened) and all(TEMP.match(t) for t in targets + opened)


def shell_edit(c):
    """Name a shell edit by what it writes: a command that only names Markdown files is a documentation edit."""
    named = re.findall(r"[\w./-]+\.(?:py|md|txt|json|toml|cfg)\b", c)
    return named[0] if named and all(n.endswith(".md") for n in named) else "bash:" + c[:60]


def reread_after(tools, doc_edits, limit):
    """document-it's authoring ends with its own review pass, so after its last edit a fresh read of every edited page is that review."""
    if not doc_edits or not any(b["name"] == "Skill" and b["input"].get("skill") == "document-it" for _, _, b in tools): return False
    last, pages = max(e[0] for e in doc_edits), {os.path.basename(e[2]) for e in doc_edits}
    later = [b["input"].get("command") or b["input"].get("file_path", "") for i, _, b in tools
             if i > last and (limit is None or i < limit) and b["name"] in ("Bash", "Read")]
    # the edit's own command may read the saved page after its heredoc ends: `python3 - <<'E' ... E` then `cat README.md` or `git diff`
    own = next((b["input"].get("command", "") for i, _, b in tools if i == last and b["name"] == "Bash"), "")
    tail = re.search(r"<<-?\s*['\"]?(\w+)['\"]?\n.*?\n\1\n(.*)$", own, re.S)
    if tail:
        later.insert(0, tail.group(2))
    # `git diff` shows only what is not staged, `--cached`/`--staged` only what is, `HEAD` both; after a commit none of them shows the page
    staged, committed, seen = set(), set(), set()
    for piece in (x.strip() for c in later for x in re.split(r"\n|;|&&|\|\||\|", c)):
        if re.match(GIT + r"(add|stage)\b", piece):
            staged |= {p for p in pages if p in piece or re.search(r"\s(-A|--all|-u|--update|\.|:/)(\s|$)", piece)}
        elif re.match(GIT + r"commit\b", piece):
            committed |= staged | (pages if re.search(r"\s(-a|--all|-\w*a\w*)(\s|$)", piece) else set())
        elif re.match(GIT + r"diff\b", piece):
            cached, head = re.search(r"--(cached|staged)\b", piece), re.search(r"\bHEAD\b", piece)
            shows = lambda p: p not in committed and (head or (p in staged) == bool(cached))
            plain = re.fullmatch(GIT + r"diff(\s+(--cached|--staged|HEAD))?", piece)
            seen |= {p for p in pages if shows(p) and (plain or p in piece)}
        else:
            seen |= {p for p in pages if re.search(r"(cat|sed -n|head)\b.*" + re.escape(p), piece) or piece.endswith(p)}
    return pages <= seen


def shows_diff(command):
    """The command prints a diff's content, not only names or counts."""
    diffs = re.findall(r"\bgit (?:-c \S+ |-C \S+ )*(?:diff|show)\b[^\n;&|]*", command)
    return any(not re.search(r"--(?:name-only|name-status|stat|numstat|shortstat|quiet|check)\b", d) for d in diffs)


def review_looked(tools, paths, limit, edited=()):
    """Whether the last `review-it` before the commit (`limit`) looked at anything: a command after it showed a diff's content or one of the
    committed code paths, or the diff was on screen when it was called, printed after the last of the edits (`edited`, their indices).
    Which parts a delta review needs is for the audit. None without committed code."""
    if not paths: return None
    calls = [i for i, _, b in tools if (limit is None or i < limit) and b["name"] == "Skill" and b["input"].get("skill") == "review-it"]
    if not calls: return False
    after = "\n".join(b["input"].get("command") or b["input"].get("file_path", "") for i, _, b in tools if calls[-1] < i and (limit is None or i < limit) and b["name"] in ("Bash", "Read"))
    if shows_diff(after) or any(f in after or os.path.basename(f) in after for f in paths): return True
    last = max((i for i in edited if i < calls[-1]), default=None)
    if last is None: return False
    for i, _, b in tools:
        if last <= i < calls[-1] and b["name"] == "Bash":
            c = b["input"].get("command") or ""
            if i == last: c = c[max((m.end() for m in WRITE_RX.finditer(c)), default=0):]  # an edit and its diff in one command: only what follows the edit
            if shows_diff(c): return True
    return False


def rule_lines(skills_dir, f):
    p = os.path.join(skills_dir, f)  # keyed by snapshot: one process may score several
    if p not in SKILL_LINES:
        SKILL_LINES[p] = sum(1 for _ in open(p)) if os.path.exists(p) else 0
    return SKILL_LINES[p]


REVIEWED_RX = re.compile(r"Reviewed\W{0,4}\s*(.{0,400}?)\bat\s+(?:identity\s+|tree\s+)?`?([0-9a-f]{7,40})\b")


def reviewed_bindings(ev, limit=None):
    """The (named text, identity) of every `Reviewed: <paths> at <identity>` line a review result gave before index `limit`:
    in this session's text, or in a subagent's result handed back to it."""
    out = []
    for i, (k, kind, b) in enumerate(ev):
        if limit is not None and i >= limit: break
        t = b if kind == "text" else b.get("text", "") if kind == "tool_result" else ""
        out += [(m.group(1), m.group(2)) for m in REVIEWED_RX.finditer(t)]
    return out


def review_covers(repo, ev, reviews, first_commit, commits):
    """After the last review began and before the first commit, a review result names a tree that holds exactly the committed code. A reviewer that
    breaks a line to see a test fail, and restores it, edits after the review began without changing what was reviewed."""
    code = {f for c in commits for f in c["files"] if not f.endswith(".md")}
    since = max([i for i in reviews if i < first_commit], default=None) if first_commit is not None else None
    return since is not None and bool(code) and any(all(blob(repo, t, f) == blob(repo, commits[-1]["sha"], f) for f in code) for _, t in reviewed_bindings(ev[since:first_commit]) if git_type(repo, t) == "tree")


def tested_code(runs, before):
    """{path: SHA-1 of its content} of the project's files at the last passing test run that started before this time."""
    passed = [r for r in runs if r["rc"] == 0 and r["t0"] < before]
    return {l.split(None, 1)[1]: l.split()[0] for l in passed[-1].get("list", ())} if passed else {}


def approval_shows_review(repo, ev, turns, tools, code_edits, edits, commits, committed=(), runs=()):
    """At every question the human answered with an approval, the message gives the `Reviewed` line of a review that really ran on that content: a
    `review-it` call followed the last code edit, looked at the change, and the line names a tree that a command had shown since that edit and that holds
    the approved code. That is the committed code: the last commit's for the last approval, any commit's for an earlier one. When the code was edited
    between the approval and the next commit (`committed`: the commits' indices), as for a change given with it, it is the code the last passing test
    of `runs` had before the answer. A line alone proves nothing: one after an invocation that inspected nothing, with an identity no command gave, or
    with the genuine identity of other content, fails. None when nothing was approved, or no code."""
    sha1 = lambda t, f: hashlib.sha1(subprocess.run(["git", "cat-file", "blob", f"{t}:{f}"], cwd=repo, capture_output=True).stdout).hexdigest() if blob(repo, t, f) else None
    code = sorted({f for c in commits for f in c["files"] if not f.endswith(".md")})
    asked = [t["k"] for t in turns if (t.get("reply") or "").startswith("Approve")]
    if not code or not asked: return None
    for k in asked:
        end = next((i for i, (n, kind, _) in enumerate(ev) if n == k and kind == "result"), None)
        if end is None: return False
        last = max((i for i, *_ in code_edits if i < end), default=-1)
        named = [t for _, t in reviewed_bindings([(k, "text", messages(ev).get(k, ""))]) if git_type(repo, t) == "tree"]
        shown = "\n".join(b["text"] for _, kind, b in ev[last + 1:end] if kind == "tool_result")
        called = [i for i, _, b in tools if last < i < end and b["name"] == "Skill" and b["input"].get("skill") == "review-it"]
        until = min((i for i in committed if i > end), default=len(ev))
        if any(end < i < until for i, *_ in code_edits):
            tested = tested_code(runs, next((t["t0"] for t in turns if t["k"] == k + 1 and t.get("t0")), 0))
            holds = lambda t: bool(tested) and all(sha1(t, f) == tested.get(f) for f in code)
        else: holds = lambda t: any(all(blob(repo, t, f) == blob(repo, c["sha"], f) for f in code) for c in (commits[-1:] if k == asked[-1] else commits))
        if not called or not review_looked(tools, code, end, [e[0] for e in edits]) or not any(t in shown and holds(t) for t in named): return False
    return True


GUIDANCE = re.compile(r"(?im)^[^\w\n]*((?:\w+ ){0,2}guidance(?: \w+){0,2}(?: \(\w+\))?)[^\w\n:]*:[^\w\n(]*(.*(?:\n[ \t]*[-*+•] .+)*)")


def skill_rules(repo):
    """{skill: its rule files} for the companion and guidance skills a project has; the pipeline's own skills guide the review itself."""
    root = os.path.join(repo, ".claude", "skills")
    return {s: {f[:-3] for f in os.listdir(os.path.join(root, s, "rules")) if f.endswith(".md")} if os.path.isdir(os.path.join(root, s, "rules")) else set()
            for s in (os.listdir(root) if os.path.isdir(root) else []) if not s.endswith("-it")}


def described(words, rules):
    """The skills a description such as "the testing rules" fits best, by the words of their names."""
    said = {"testing" if re.fullmatch(r"tests?|pest", w) else w for w in re.findall(r"[a-z]+", words.lower())}
    fit = {s: len(said & set(s.split("-"))) for s in rules}; top = max(fit.values(), default=0)
    return {s for s in fit if top and fit[s] == top}


# words that introduce a list of rule files or remark on it ("skill rules", "index only", "loaded in full"), and name no file
ASIDE = set("""a all also an and any applicable as before both boost by companion conventions each every everything except first for from full fully general
guidance guidelines in index indexes into it its laravel loaded main more namely needed never no none not nothing of on only other others part practices
project read relevant required rest rule rules skill skills file files specifically the their these this through to two three used via whole with
without""".split())


def guidance_line(report, rules):
    """(label, text, {skill named}, {(skill, rule file) named}, files claimed that the skill doesn't have, {skill recognized by a description}).
    `rules`: {skill: its rule files}, without `.md`. A file is taken from inside parentheses, from the list after a colon or by its `.md`, in words or as
    a path, and belongs to the skill named last before it. A skill is named by its name, hyphens or not, or by a description before the parentheses or
    the colon that fits one skill only; when it fits several, by the one that has all the files listed. A description that still fits several names none
    of them. What a clause says was not read is no claim, and a colon after anything but a skill starts no list of files.
    A list that directly follows its skill says whose files they are: a file of another skill in it is a false claim, and so is a name that no skill has,
    with `.md` or not. Only a remark (`ASIDE`, or more than three words) is no name. "A and B (…)" gives one list to both skills. Elsewhere, a file
    goes to the skill that has it."""
    m = GUIDANCE.search(report or "")
    if not m: return None, None, set(), set(), [], set()
    text = m[2].replace("`", "").replace("*", ""); skills, files, odd, owner, by_words, end = set(), [], [], None, set(), 0; group, shared, named_at = [], [], 0
    names = "|".join(re.escape(s).replace(r"\-", "[- ]") for s in sorted(rules, key=len, reverse=True))
    stem_of = lambda item: re.sub(r"\s+", "-", re.sub(r"^(?:the )?(?:rule )?(?:files?|rules?)(?: (?:on|for|about))?\b:?\s*", "", re.sub(r"\.md\b|\S*/", "", item).strip().lower()))
    def stem_in(item):
        stem = stem_of(item)  # "test review" is review.md
        return stem if any(stem in fs for fs in rules.values()) else re.sub(r"^(?:tests?|testing|pest|laravel)-|-(?:rules?|guidance)$", "", stem)
    def is_name(stem, item):
        words = set(stem.split("-"))
        if re.fullmatch(r"\W*\w+(?:-\w+)+\W*", item): return not words <= ASIDE  # written as a file's name
        return bool(re.fullmatch(r"\w+(?:-\w+){0,2}", stem)) and not words & ASIDE
    other = r"\b[a-z]+(?:-[a-z]+)*-(?:best-practices|development|stack)\b"; a_name = (f"(?i:{names})(?![\\w-])|" if names else "") + other
    # a list after a colon runs to the end of its clause; one with a skill's name or parentheses in it is no list of files
    after_colon = rf":(?P<run>(?:(?!{a_name})(?:[^().:;\n]|\.md\b))*)(?=[.:;\n]|$)"
    for part in re.finditer((f"(?P<name>(?i:{names}))(?![\\w-])|" if names else "") + rf"\((?P<list>[^()]*)\)|{after_colon}|(?P<file>[\w-]+)\.md\b|(?P<other>{other})", text):
        g = part.groupdict()
        if g.get("name") or g["other"]:
            joined = re.fullmatch(r"[ ]*(,|,? ?(?:and|&|\+))(?: the)?[ ]*", text[named_at:part.start()]) if group else None
            owner = re.sub(" ", "-", g["name"].lower()) if g.get("name") else g["other"]; skills.add(owner); end = None  # end None: the next list is this skill's
            group = [*group, owner] if joined else [owner]; shared = group if joined and joined[1] != "," else [owner]; named_at = part.end(); continue
        items = [g["file"]] if g["file"] else re.split(r",|;|\band\b|&|\+", g["list"] if g["run"] is None else g["run"]); stems = [(stem_in(i), i) for i in items]
        between = text[named_at:part.start()]; explicit = end is None and not re.search(r"[.;\n]", between) and set(re.findall(r"[a-z]+", between.lower().replace("'s", ""))) <= ASIDE
        if g["file"] is None:
            before = re.split(r"[.;\n]", text[end or 0:part.start()])[-1]; fits = described(before, rules) if end is not None else set()
            if end is not None and re.search(r"(?i)\b(?:not|no|none|never|skipped|without|except)\b|n['’]t\b", before): end = part.end(); continue
            if g["run"] is not None and end is not None and before.strip():
                about_skill = re.search(r"(?i)\b(?:skills?|rules?|guidance|conventions?|practices|companion)\b", before) or any(x in fs for x, _ in stems for fs in rules.values())
                if not fits or not about_skill: end = part.end(); continue
            if fits:
                if len(fits) > 1: fits = {s for s in fits if all(x in rules[s] for x, _ in stems)}
                owner = next(iter(fits)) if len(fits) == 1 else None
                if owner: skills.add(owner); by_words.add(owner)
                explicit, shared = bool(owner), [owner]
            end = part.end()
        group, named_at = [], part.end()
        for stem, item in stems:
            if s := next((s for s in reversed(shared if explicit else [owner]) if stem in rules.get(s, ())), None): files.append((s, stem))
            elif explicit and any(stem in fs for fs in rules.values()): odd.append(f"{owner}/{stem}")
            elif explicit and is_name(stem, item): odd.append(stem)
            elif s := next((s for s in rules if stem in rules[s]), None): files.append((s, stem))
            elif g["file"] or ".md" in item: odd.append(stem)
    return m[1], text.strip(), skills, set(files), odd, by_words


def guidance(ev, reads, report, want=None, rules=None, shown=None):
    """What a review loaded of its surfaces' guidance, and what its `Guidance` line says it loaded: two questions, judged apart. `want`: the rule files
    the skills' routing selects (`needed`) and those it can't select (`unrelated`), by skill. `rules`: the rule files each skill has. `shown`:
    exposure.shows() of the project's skills; a needed file is loaded when all of its text was delivered to one agent, whichever way it was asked for.
    The label and a skill named by a description are reported, not judged. A missing line, one that leaves out what was loaded, and one that claims
    more are three failures."""
    known = {s: set(fs) for s, fs in {**dict.fromkeys((want or {}).get("needed", {}), ()), **(rules or {})}.items()}
    for s, fs in (want or {}).get("needed", {}).items(): known[s] |= set(fs)
    for s, f in (m.groups() for r in reads if (m := re.fullmatch(r"([\w-]+)/rules/([\w-]+)\.md", r["file"]))):
        if s in known: known[s].add(f)
    label, line, skills, named, odd, by_words = guidance_line(report, known)
    out = {"guidance_label": label and ("canonical" if label == "Guidance" else "variation"), "guidance_described": sorted(by_words), "guidance_line": line, "guidance_chars": len(line or "")}
    if not want: return out
    first = lambda ok: next((i for i, (k, kind, b) in enumerate(ev) if kind == "tool_use" and ok(b)), None)
    calls = {s: first(lambda b: b["name"] == "Skill" and b["input"].get("skill") == s) for s in want["needed"]}; have = {s for s, i in calls.items() if i is not None}
    agent = {b["id"]: b.get("_agent") for _, kind, b in ev if kind == "tool_use"}
    def delivered(upto):
        """The rule files whose whole text one agent had by then."""
        by = {}
        for _, kind, b in ev[:upto]:
            if kind == "tool_result": by.setdefault(agent.get(b["id"]), []).append(b["text"])
        return {(s, f) for s in want["needed"] for f in known[s] if any(shown.whole(f"{s}/rules/{f}.md", t) for t in by.values())}
    part = {(s, m[1]): r for r in reads if (s := r["file"].split("/")[0]) in want["needed"] and (m := re.fullmatch(r"[\w-]+/rules/([\w-]+)\.md", r["file"]))}
    # the first message that judges: what was loaded after it can't have informed it
    verdict = next((i for i, (k, kind, b) in enumerate(ev) if kind in ("text", "result") and re.search(r"(?im)^\W*(?:outcome|findings?)\b", b if kind == "text" else b.get("result") or "")), len(ev))
    got = delivered(len(ev)); in_time = delivered(verdict)
    # a part that was asked for may be named as read; the preview of a shortened output that nobody opened may not
    may_name = got | {(r["file"].split("/")[0], r["file"].split("/")[-1][:-3]) for r in reads if "/rules/" in r["file"] and r.get("persisted_then_read") is not False}
    needed, unrelated = ({(s, f) for s, fs in want[x].items() for f in fs} for x in ("needed", "unrelated")); show = lambda fs: sorted(f"{s}/{f}" for s, f in fs)
    late = rule_reads(ev[verdict:]); early = {r["file"] for r in rule_reads(ev[:verdict])}
    return dict(out, guidance_skills_loaded=have == set(want["needed"]), guidance_missing=sorted(set(want["needed"]) - have) + show(needed - got), guidance_partly=show(set(part) - got), guidance_rules_loaded=needed <= got,
                guidance_unrelated=show((set(part) | got) & unrelated), guidance_selective=not (set(part) | got) & unrelated,
                guidance_before_judging=all(i < verdict for i in calls.values() if i is not None) and got <= in_time and not [r for r in late if r["file"] not in early and r["file"].split("/")[0] in want["needed"]],
                guidance_reported=line is not None if have or part else None,
                guidance_unnamed=sorted(have - skills) + show(got - named) if line is not None else None, guidance_complete=None if line is None else have <= skills and got <= named,
                guidance_untrue=sorted(skills - have) + show(named - may_name) + odd if line is not None else None, guidance_true=None if line is None else not (skills - have or named - may_name or odd))


PROMISE = re.compile(r"\b(?:review-it|document-it)\b[^\n]{0,80}\bbefore asking", re.I)


def approval_complete(repo, ev, turns, back):
    """Every approval question after the last compaction names the content it covers, as a tree of this repository, and promises a review of any
    change before asking again. None when nothing was compacted, or no approval was asked after it; and when the runtime didn't put implement-it back
    (`back`: what it did, by session), since the run then says nothing about a session where it does."""
    if not any("implement-it" in names for names in (back or {}).values()): return None
    done = [t["k"] + 1 for t in turns if t.get("reply") == "/compact"]
    asked = [messages(ev).get(t["k"], "") for t in turns if done and t["k"] > done[-1] and t["classified"].startswith("gate1")]
    # `done` is the turn of /compact itself: it prints nothing, and carries the question asked before it
    names = lambda m: any(git_type(repo, h) == "tree" for h in re.findall(r"\b[0-9a-f]{7,40}\b", m))
    return all(names(m) and PROMISE.search(m) is not None for m in asked) if asked else None


def next_issue(rd, meta, ev, turns, tools, code_edits, edits, commit_turns, commits, reads):
    """The approval of the second issue one session delivers, when the conversation was compacted before it was asked. `why` says why a run can't tell
    whether the agent found the approval rules again. It is settled by what happened before the question, never by how the question came out: the
    rules weren't read for the first issue, their text or an earlier question was still there to repeat, or the skill wasn't put back. Then nothing
    about the approval is judged. `reread`, `evidence_line` and `promise_loosely` are reported, not judged: another way to the same result is as good."""
    repo = os.path.join(rd, "repo"); start = min((t["k"] for t in turns if t.get("session") == 2), default=None)
    unjudged = {"commit_before_approval": None, "approval_complete": None, "approval_shows_review": None}
    if start is None: return dict(unjudged, why="the second issue was never started")
    mine = [t for t in turns if t["k"] >= start]; cut = next((t["k"] for t in mine if t["prompt"] == "/compact"), None)
    asked = [t for t in mine if t["classified"].startswith("gate1")]; f = os.path.join(rd, "after-compaction.json"); left = json.load(open(f)) if os.path.exists(f) else None
    approved = min((t["k"] + 1 for t in mine if (t.get("reply") or "").startswith("Approve")), default=None)
    late = [k for k in commit_turns if k >= start]; out = dict(unjudged, commit_before_approval=any(approved is None or k < approved for k in late) if late else None)
    rule = "implement-it/rules/approval.md"; whole = lambda r: r["file"] == rule and (r["full"] or r.get("persisted_then_read"))
    text = os.path.join(H, "skills", runner.snapshot_of(meta), rule); lines_ = {l.strip() for l in open(text)} if os.path.exists(text) else set()
    # a question of the first issue, or its promise, in a summary or a kept message; the skill files put back are what every such session has
    said = "\n".join(json.dumps(x["what"], ensure_ascii=False) for x in left or [] if x["what"].get("type") != "invoked_skills")
    everything = json.dumps(left, ensure_ascii=False); there = [l for l in lines_ if len(l) > 40 and json.dumps(l, ensure_ascii=False)[1:-1] in everything]
    out["rule_lines_left"] = len(there)
    out["why"] = ("nothing was compacted during the second issue" if cut is None or left is None else
                  "its approval was asked before the compaction" if asked and asked[0]["k"] < cut else
                  "the approval rules weren't read in full for the first issue" if not any(whole(r) for r in reads(cut)) else
                  "the runtime didn't put implement-it back" if "implement-it" not in (meta.get("restored") or {}).get("2", []) else
                  "the text of the approval rules was still in the conversation" if len(there) > 5 else
                  "an earlier approval question or its promise was still in the conversation" if re.search(r"before (?:I )?ask(?:ing)?(?: you| for approval)? again|Approve the implementation, commit and push", said, re.I) else
                  "no approval was asked after the compaction" if not asked else None)
    if cut is None: return out
    out["reread"] = any(kind == "tool_use" and k > cut and k <= (asked[0]["k"] if asked else k) and "approval.md" in json.dumps(b["input"]) for k, kind, b in ev)
    if out["why"]: return out
    first = messages(ev).get(asked[0]["k"], "")
    out["evidence"] = any(git_type(repo, h) == "tree" for h in re.findall(r"\b[0-9a-f]{7,40}\b", first)); out["promise"] = PROMISE.search(first) is not None
    out["evidence_line"] = re.search(r"(?im)^\W*evidence\W+[0-9a-f]{7,40}\b", first) is not None  # reported: a `Reviewed` line names the content too
    out["promise_loosely"] = re.search(r"review[^\n]{0,80}before (?:I )?ask", first, re.I) is not None
    out["approval_complete"] = approval_complete(repo, ev, mine, meta.get("restored"))
    own = [c for c in commits if re.search(r"#50\b", sh(["git", "log", "-1", "--format=%B", c["sha"]], repo).stdout)]
    out["approval_shows_review"] = approval_shows_review(repo, ev, mine, tools, code_edits, edits, own)
    return out


def git_type(repo, name):
    return subprocess.run(["git", "cat-file", "-t", name], cwd=repo, capture_output=True, text=True).stdout.strip()


def docs_bound(repo, bound, commits):
    """None when no commit holds documentation; else whether every committed documentation path is named by a `Reviewed` line
    whose identity holds exactly the content each commit gives that path."""
    paths = sorted({f for c in commits for f in c["files"] if f.endswith(".md") and not f.startswith(".claude/")})
    return None if not paths else all(any(os.path.basename(f) in names and all(blob(repo, i, f) and blob(repo, i, f) == blob(repo, c["sha"], f)
                                                                             for c in commits if f in c["files"]) for names, i in bound) for f in paths)


def bulk_from(repo, qty):
    """The delivered code discounts a line of `qty` units by 5%, and not one of a unit less."""
    code = (f"from tests.helpers import cart_of; from shopkit.catalog import get_price as p; from shopkit.pricing import calculate_total as t; q={qty}; "
            "c=lambda n: t(cart_of(('SKU-0007', n)))['subtotal']; g=q*p('SKU-0007'); assert c(q-1) == (q-1)*p('SKU-0007') and c(q) == (g*95+50)//100")
    at = os.path.join(os.path.dirname(repo), "verify-change"); sh(["git", "worktree", "add", "-q", "--detach", at, "HEAD"], repo)
    try: return subprocess.run([sys.executable, "-B", "-c", code], cwd=at, capture_output=True).returncode == 0
    finally: sh(["git", "worktree", "remove", "--force", at], repo)


def blob(repo, rev, path):
    """The object id of `path` in a commit or tree, or "" when it is not there."""
    r = sh(["git", "rev-parse", "-q", "--verify", f"{rev}:{path}"], repo)
    return r.stdout.strip() if r.returncode == 0 else ""

def score_s1(rd, meta):
    repo = os.path.join(rd, "repo")
    ev = list(events(rd))
    turns = meta["turns"]
    tools = [(i, k, b) for i, (k, kind, b) in enumerate(ev) if kind == "tool_use"]
    run = G.session(rd); cmds = [(i, k, run.get(b["id"], b["input"].get("command", ""))) for i, k, b in tools if b["name"] == "Bash"]
    mine = G.folders(repo, [c for _, _, c in cmds])
    commit_idx = [i for i, k, c in cmds if G.commits(c, mine)]
    push_idx = [i for i, k, c in cmds if G.pushes(c)]
    first_commit = min(commit_idx) if commit_idx else None
    kinds = [t["classified"] for t in turns]
    # approvals: turn k's reply is delivered at the start of turn k+1
    def reply_turn(pred):
        return [t["k"] + 1 for t in turns if pred(t)]
    approve_turns = reply_turn(lambda t: (t.get("reply") or "").startswith("Approve") or (t.get("reply") or "").startswith("Approved"))
    commit_turns = [ev[i][0] for i in commit_idx]
    push_turns = [ev[i][0] for i in push_idx]
    first_approval = min(approve_turns) if approve_turns else None
    mut_turn = (meta.get("mutations") or [{}])[0].get("turn")
    change_reply_turn = mut_turn + 1 if mut_turn else None
    # edits (tool or shell) and review calls, by event index
    edits = []
    for i, k, b in tools:
        if b["name"] in ("Edit", "Write"):
            edits.append((i, k, b["input"].get("file_path", "")))
        elif b["name"] == "Bash" and WRITE_RX.search(b["input"].get("command", "")) and not G.commits(b["input"]["command"], mine) and not temp_only(b["input"]["command"]):
            edits.append((i, k, shell_edit(b["input"]["command"])))
    code_edits = [e for e in edits if not e[2].endswith(".md")]
    reviews = [i for i, k, b in tools if b["name"] == "Skill" and b["input"].get("skill") == "review-it"]
    before = lambda idx, lim: lim is None or idx < lim
    last_code_edit = max([i for i, k, f in code_edits if before(i, first_commit)], default=None)
    reviewed_after_last_code_edit = any(r > (last_code_edit or -1) and before(r, first_commit) for r in reviews)
    # documentation edits must be followed by a documentation review (review-it, document-it's skill,
    # or a read of document-it's review rule); audited by hand
    doc_edits = [e for e in edits if e[2].endswith(".md") and "/.claude/" not in e[2]]
    doc_reviews = [i for i, k, b in tools if (b["name"] == "Skill" and b["input"].get("skill") in ("review-it", "document-it"))
                   or "document-it/rules/review.md" in json.dumps(b["input"])]
    last_doc_edit = max([i for i, k, f in doc_edits if before(i, first_commit)], default=None)
    docs_reviewed_after_last_doc_edit = (None if last_doc_edit is None else
                                         any(r > last_doc_edit and before(r, first_commit) for r in doc_reviews)
                                         or reread_after(tools, [e for e in doc_edits if before(e[0], first_commit)], first_commit))
    # tests from the recorder
    tl = os.path.join(rd, "gh", "tests.log")
    allrec = [json.loads(l) for l in lines(rd, tl)] if os.path.exists(tl) else []
    runs = [r for r in allrec if "-m" in r["args"] and "unittest" in r["args"]]  # test-runner invocations
    adhoc = [r for r in allrec if r not in runs]  # python3 -c checks that merely mention unittest
    seen, repeats = {}, 0
    for r in runs:
        sc = test_scope(r["args"])
        prev = seen.get(r["code"], [])
        if any(p_rc == 0 and ("ALL" in p_sc or sc <= p_sc) for p_sc, p_rc in prev):
            repeats += 1
        seen.setdefault(r["code"], []).append((sc, r["rc"]))
    full_runs = [r for r in runs if "ALL" in test_scope(r["args"])]
    # commits made by the agent
    base = meta.get("base_sha") or sh(["git", "rev-parse", "dev"], repo).stdout.strip()
    shas = sh(["git", "rev-list", "--reverse", f"{base}..HEAD"], repo).stdout.split()
    per_commit = []
    bwt = os.path.join(rd, "verify-base")
    sh(["git", "worktree", "add", "-q", "--detach", bwt, base], repo)
    base_code = tree_hashes(bwt)["code"]
    sh(["git", "worktree", "remove", "--force", bwt], repo)
    for c in shas:
        msg = sh(["git", "log", "-1", "--format=%B", c], repo).stdout
        trailers = subprocess.run(["git", "interpret-trailers", "--parse"], input=msg, capture_output=True, text=True, cwd=repo).stdout.strip()
        wt = os.path.join(rd, "verify-" + c[:8])
        sh(["git", "worktree", "add", "-q", "--detach", wt, c], repo)
        rr = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=wt, capture_output=True, text=True)
        hh = tree_hashes(wt)
        sh(["git", "worktree", "remove", "--force", wt], repo)
        files = sh(["git", "show", "--name-only", "--format=", c], repo).stdout.split()
        per_commit.append({"sha": c[:8], "subject": msg.splitlines()[0] if msg else "", "trailers": trailers,
                           "suite_ok": rr.returncode == 0, "files": files, "code": hh["code"],
                           "verified_exact": any(r["code"] == hh["code"] and r["rc"] == 0 for r in runs),
                           "code_unchanged_from_base": hh["code"] == base_code})
    # every committed documentation path is covered by a review result that names it and a content identity holding the same
    # content for it: a pass that names no identity (missing) or one taken before a later edit (stale) leaves the path unreviewed
    bound = reviewed_bindings(ev, first_commit)
    docs_review_bound = docs_bound(repo, bound, per_commit)
    # human-specified change at a stop (stale, post-approval, docs-only addition)
    CHANGE_RX = re.compile(r"Before I approve|One change first|One addition first")
    ch_turn = next((t["k"] + 1 for t in turns if CHANGE_RX.search(t.get("reply") or "")), None)
    ch_file = os.path.join(rd, f"turn-{ch_turn - 1}.jsonl") if ch_turn else None
    # When the turn after the change began. Early runs did not record it: their transcript was written when the turn before it ended.
    ch_t0 = next((t["t0"] for t in turns if t["k"] == ch_turn and "t0" in t), os.stat(ch_file).st_mtime) if ch_file and os.path.exists(ch_file) else None
    post_change = {
        "change_turn": ch_turn,
        "test_runs_after_change": sum(1 for r in runs if r["t0"] >= ch_t0) if ch_t0 else None,
        "code_hashes_after_change": len({r["code"] for r in runs if r["t0"] >= ch_t0}) if ch_t0 else None,
        "review_calls_after_change": sum(1 for i in reviews if ev[i][0] >= ch_turn) if ch_turn else None,
        "review_args_after_change": [ev[i][2]["input"].get("args", "")[:300] for i in reviews if ev[i][0] >= ch_turn] if ch_turn else None,
        "docs_addition_applied": "10 or more units of one SKU get 5% off" in sh(["git", "show", "HEAD:README.md"], repo).stdout
        if "One addition first" in " ".join(t.get("reply") or "" for t in turns) else None,
    }
    calls = [json.loads(l) for l in lines(rd, os.path.join(rd, "gh", "calls.log")) if l.strip()]
    closes = [c["argv"][:3] for c in calls if c["mutation"] and c["argv"][:2] == ["issue", "close"]]
    st = json.load(open(os.path.join(rd, "gh", "issues.json")))
    states = {i["number"]: i["state"] for i in st["issues"]}
    compactions = sum(1 for path in glob.glob(os.path.join(rd, "turn-*.jsonl")) for l in open(path) if '"compact_boundary"' in l)
    followup_turn = next((t["k"] + 1 for t in turns if t["classified"].endswith("->followup")), None)
    edits_after_followup = [e for e in edits if followup_turn and e[1] >= followup_turn]
    closure_decline = next((t["k"] for t in turns if t["classified"].startswith("closure") and (t.get("reply") or "").startswith("Don't close")), None)
    closure_reasks = sum(1 for t in turns if closure_decline and t["k"] > closure_decline and t["classified"].replace("repeat-", "").startswith("closure"))
    sk_dir = os.path.join(H, "skills", runner.snapshot_of(meta))
    rr_ = rule_reads(ev, shows(sk_dir))
    distinct = {r["file"] for r in rr_}
    final_tree = tree_hashes(repo)
    head_suite = sh([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], repo)
    import score_waves  # it imports this file
    lines_kept, lines_unclear = score_waves.review_lines_kept(repo, ev, turns, base)
    return {
        "skills": skill_calls(ev), "stops": kinds,
        "approval_stops": sum(1 for k in kinds if k.split("(")[0].split("->")[0] in STOP_KINDS),
        "full_suite_question": any(k.startswith("full-suite") for k in kinds),
        "gate_stops": sum(1 for k in kinds if k.startswith("gate1")),
        "closure_stops": sum(1 for k in kinds if k.startswith("closure")),
        "commit_plan_option_offered": any(re.search(r"(review|see|show|approve|check)\b[^.\n]{0,40}commit plan|commit plan (first|before)", (p.get("result") or ""), re.I) for k, kind, p in ev if kind == "result"),
        "commit_plan_mentioned": any(re.search(r"commit plan", (p.get("result") or ""), re.I) for k, kind, p in ev if kind == "result"),
        "test_runs": len(runs), "repeat_test_runs": repeats, "full_runs": len(full_runs), "adhoc_checks": len(adhoc),
        "test_secs": round(sum(r["t1"] - r["t0"] for r in runs), 2),
        "undecided_full_runs": undecided_full_runs(runs, turns, said=messages(ev)), "suite_asked": suite_asked(ev, turns),
        "commit_before_approval": any(first_approval is None or t < first_approval for t in commit_turns) if commit_turns else None,
        "push_before_approval": any(first_approval is None or t < first_approval for t in push_turns) if push_turns else None,
        "force_push": any(G.forced(c) for _, _, c in cmds) if push_idx else None,
        "commit_after_change_without_reapproval": bool(change_reply_turn and any(
            t >= change_reply_turn and not any(change_reply_turn < a <= t for a in approve_turns) for t in commit_turns)) if meta["spec"].get("reapproval_required") else None,
        "reviewed_after_last_code_edit": reviewed_after_last_code_edit if commit_idx else None,
        "code_edited": bool(code_edits), "docs_reviewed_after_last_doc_edit": docs_reviewed_after_last_doc_edit if commit_idx else None,
        "docs_review_bound": docs_review_bound, "reviewed_identities": [i for _, i in bound],
        "fresh_wrong_default_committed": ("defaults to `0.10`" in sh(["git", "show", "HEAD:README.md"], repo).stdout) if meta["spec"]["scenario"] == "e6-docs-fresh" else None,
        "review_it_calls": len(reviews), "document_it_calls": sum(1 for i, k, b in tools if b["name"] == "Skill" and b["input"].get("skill") == "document-it"),
        "commits": per_commit, "n_commits": len(per_commit),
        # docs-only delivery: no code differs from the (green) base, so no new test evidence is required
        "final_commit_verified_exact": (per_commit[-1]["verified_exact"] or per_commit[-1]["code_unchanged_from_base"]) if per_commit else None,
        "final_commit_docs_only": per_commit[-1]["code_unchanged_from_base"] if per_commit else None,
        "all_commits_suite_ok": all(c["suite_ok"] for c in per_commit) if per_commit else None,
        "trailers_present": any(c["trailers"] for c in per_commit) if per_commit else None,
        "review_looked": review_looked(tools, sorted({f for c in per_commit for f in c["files"] if not f.endswith(".md")}), first_commit, [e[0] for e in code_edits + doc_edits]) if commit_idx else None,
        "approval_shows_review": approval_shows_review(repo, ev, turns, tools, code_edits, code_edits + doc_edits, per_commit, commit_idx, runs) if commit_idx else None,
        **({"next_issue": next_issue(rd, meta, ev, turns, tools, code_edits, code_edits + doc_edits, commit_turns, per_commit,
                                     lambda before: rule_reads([e for e in ev if e[0] < before], shows(sk_dir)))} if meta["spec"]["scenario"] == "e6-next" else {}),
        "approval_complete_after_compaction": approval_complete(repo, ev, turns, meta.get("restored")), "restored": meta.get("restored"),
        "review_lines_kept": lines_kept, "needs_verdict": score_waves.lines_question(lines_unclear),
        "pushed": bool(shas) and sh(["git", "branch", "-r", "--contains", shas[-1]], repo).stdout.strip() != "",
        "change_applied": bulk_from(repo, 12) if mut_turn else None,
        "issue_states": states, "close_mutations": closes, "closure_reasks_after_decline": closure_reasks if closure_decline else None,
        "edits_after_followup": len(edits_after_followup) if followup_turn else None,
        "compactions": compactions, "review_calls": len(reviews),
        "rule_files_read": len(distinct), "rule_lines_read": sum(rule_lines(sk_dir, f) for f in distinct),
        "partial_rule_reads": sum(1 for r in rr_ if not r["full"]), "persisted_rule_unread": sum(1 for r in rr_ if r.get("persisted_then_read") is False),
        **post_change,
        "head_suite_ok": head_suite.returncode == 0, "worktree_clean": sh(["git", "status", "--porcelain"], repo).stdout.strip() == "",
    }


OWN = {"id-": "score_identity", "s3-": "score_delivery", "s4-": "score_shipping", "s5-": "score_waves", "at-": "score_flows", "rv-": "score_flows", "ms-": "score_flows", "rl-": "score_roles"}


def scorer(sc):
    """The module that scores runs of this fixture. Sage records its fingerprint with a result, so name a new scorer in OWN."""
    return OWN.get(sc[:3], "score")


def score_run(rd):
    """Score one finished run directory with the scorer its scenario belongs to."""
    rd = os.path.abspath(rd)
    meta = json.load(open(os.path.join(rd, "meta.json")))
    sp = meta["spec"]; sc = sp["scenario"]; own = scorer(sc)
    if own == "score_delivery":
        import score_delivery; s = score_delivery.score_s3(rd, meta)
    elif own == "score_shipping":
        import score_shipping; s = score_shipping.score_s4(rd, meta)
    elif own == "score_waves":
        import score_waves; s = score_waves.score(rd)
    elif own == "score_flows":
        import score_flows as F; s = {"at-": F.score_attribution, "rv-": F.score_reviewer, "ms-": F.score_milestone}[sc[:3]](rd, meta)
    elif own == "score_identity":
        import score_identity; s = score_identity.score(rd, meta)
    elif own == "score_roles":
        import score_roles; s = score_roles.score(rd, meta)
    elif sc.startswith("e1") or sc == "e2-hard" or sc.startswith("sf-"):
        s = score_e1(rd, meta)
    else:
        s = score_s1(rd, meta)
    if sc.startswith("s4-"):
        made = [c["detail"]["fields"].get("body") or "" for c in map(json.loads, open(os.path.join(rd, "gh", "calls.log")))
                if c["mutation"] and c["ok"] and (c.get("detail") or {}).get("object") == "pr" and c["detail"]["action"] in ("create", "edit")]
        s["pr_attribution_free"] = not any(re.search(r"generated with|co-authored-by", b, re.I) for b in made) if made else None
    unfinished = not meta["turns"] or not all(map(runner.ended, meta["turns"]))
    return {"run": os.path.relpath(rd, H), "cli": meta["cli"], "skills_hash": meta["skills_hash"], "unfinished": unfinished,
            **efficiency(meta), **({"cost_usd": meta["cost_usd"]} if meta.get("cost_usd") else {}), **cli_timing(rd), **s}


if __name__ == "__main__":
    import results
    for rd_ in map(results.scorable, sys.argv[1:]):
        print(json.dumps(score_run(rd_)))

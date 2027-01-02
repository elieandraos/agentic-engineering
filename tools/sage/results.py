"""Results of finished runs: their scores, the contracts they kept, and which of them a change to the skills puts in question."""
import collections, concurrent.futures as cf, glob, json, os, re, subprocess

from paths import H, REPO
import catalog, contracts, git_env, runner, score, ui
from exposure import SHOWN, exposure
from transcripts import recorded_in

TEMP = r"/tmp/|/private/|/var/"


class Unscorable(Exception):
    """Scoring this run here would give a wrong answer without saying so."""


def unscorable(rd):
    """Why a run cannot be scored where it is, or "". Paths recorded in another folder are translated (transcripts.recorded_in); these are not."""
    meta = json.load(open(os.path.join(rd, "meta.json")))
    if meta.get("shared_temp"):
        return f"{meta['shared_temp']}, so it may have read files it did not write; run it again in a fresh experiment"
    for t in [meta, *meta.get("turns", [])]:
        if "content" in t and not t["content"]:
            return f"the project's files could not be read {'after turn ' + str(t['k']) if 'k' in t else 'before the first turn'}{': ' + t['content_error'] if t.get('content_error') else ''}, so when they changed is unknown"
    if why := runner.drifted(meta): return why
    was = recorded_in(rd)
    if not was:
        return ""
    if re.match(TEMP, os.path.realpath(rd)) and not re.match(TEMP, was):
        return "it was restored under a temporary folder, where the scorers ignore edits; restore it somewhere else"
    for p in glob.glob(os.path.join(rd, "repo", ".git", "worktrees", "*", "gitdir")):
        if not os.path.realpath(open(p).read().strip()).startswith(os.path.realpath(rd) + os.sep):
            return f"its Git worktrees still point to {was}; see \"Restoring a backup\" in tests/README.md"
    return ""


def scorable(rd):
    """The run folder, for a scorer started directly; it stops where `./sage score` would refuse the run."""
    if why := unscorable(rd): raise SystemExit(f"{os.path.basename(os.path.abspath(rd))}: {why}")
    return os.path.abspath(rd)


def misjudged(rd, meta, s):
    """Why a stored score can't count although the snapshot is right now, or "": it was made while the snapshot held other skills. A score keeps the
    hash of the skills it was made with as `scored_with`; its `skills_hash` is only a copy of the run's. Scores from before that have none. The only
    verdict in them that was read from the snapshot is `guidance_unchanged`, so that one is looked at again."""
    import score_roles
    was = (s.get("T") or {}).get("guidance_unchanged")
    right = s["scored_with"] == meta["skills_hash"] if "scored_with" in s else was is None or was == score_roles.guidance_intact(rd, meta)
    return "" if right else "its stored score was made while the snapshot held other skills; score it again with ./sage score"


def scored(rd, fresh=False):
    """The run's score, stored beside it. A stored one counts only when the skills it was made with are those of the run."""
    p = os.path.join(rd, "score.suite.json"); new = fresh or not os.path.exists(p); meta = json.load(open(os.path.join(rd, "meta.json")))
    why = unscorable(rd) if new else runner.drifted(meta) or misjudged(rd, meta, json.load(open(p)))
    if not why and new:
        used = os.path.join(H, "skills", runner.snapshot_of(meta))  # chosen once: looked up again after scoring, it could be the intact NAME-HASH
        s = dict(score.score_run(rd), scored_with=runner.skills_hash(used))
        if s["scored_with"] == meta["skills_hash"]: json.dump(s, open(p, "w"), indent=1)
        else: why = "the snapshot of its skills changed while it was being scored"
    if why: raise Unscorable(f"{os.path.basename(rd)}: {why}")
    return json.load(open(p))


def label_of(rd):
    sp = json.load(open(os.path.join(rd, "meta.json")))["spec"]
    if sp.get("contract_label"):
        return sp["contract_label"]
    same = {k: s for k, s in catalog.ALL.items() if s["scenario"] == sp["scenario"]}  # runs stored before the suite existed
    talk = lambda s: [s.get("prompt"), s.get("script") or {}, [m["body"] for m in s.get("mutate") or []], s.get("compact_before") or []]
    by = [k for k, s in same.items() if sp.get("label") in (k, s.get("label"))] or [k for k, s in same.items() if talk(s) == talk(sp)] or [k for k, s in same.items() if s["prompt"] == sp.get("prompt")]
    return by[0] if by else sp.get("label") or sp["scenario"]


def commit_of(root):
    """The newest commit whose skills/ a snapshot equals, or "" when that content was never committed."""
    files = {os.path.relpath(p, root): open(p, "rb").read() for p in glob.glob(root + "/[!_]*/**/*", recursive=True) if os.path.isfile(p)}
    blobs = {f: subprocess.run(["git", "hash-object", "--stdin"], input=b, cwd=REPO, env=git_env.given(), capture_output=True).stdout.decode().strip() for f, b in files.items() if not f.endswith("README.md")}
    for c in subprocess.run(["git", "log", "--format=%h %cs", "-60", "--", "skills"], cwd=REPO, env=git_env.given(), capture_output=True, text=True).stdout.splitlines():
        ls = subprocess.run(["git", "ls-tree", "-r", c.split()[0], "skills/"], cwd=REPO, env=git_env.given(), capture_output=True, text=True).stdout.splitlines()
        tree = {l.split("\t")[1][7:]: l.split()[2] for l in ls}
        if {f: h for f, h in tree.items() if not f.endswith("README.md")} == blobs: return c
    return ""


def contracts_of(rd, fresh=False):
    s = scored(rd, fresh)
    return s, [] if s["unfinished"] else contracts.judge(label_of(rd), s)


def report(rds, fresh=False, name=""):
    """Per contract: how many runs honored it. A violation is listed run by run and never averaged."""
    tab, bad, notes = collections.OrderedDict(), [], []
    with cf.ThreadPoolExecutor(4) as ex:
        for rd, r in zip(rds, ex.map(lambda d: contracts_or_error(d, fresh), rds)):
            s, js = r; run = os.path.relpath(rd, os.path.dirname(os.path.dirname(os.path.dirname(rd))))
            if isinstance(s, str):
                bad.append(f"{run}: SCORER ERROR {s}"); continue
            if s["unfinished"]:
                bad.append(f"{run}: UNFINISHED, no outcome; read it for violations and why it stopped"); continue
            if s.get("off_script"):
                notes.append(f"{run}: ended on a question the script has no answer for; what comes after it was not tested")
            notes += [f"{run}: read what the report says about {d}, which is unclear: “{text}”" for d, text in (s.get("detected_unclear") or {}).items()]
            if (s.get("next_issue") or {}).get("why"): notes.append(f"{run}: not applicable, and no pass: {s['next_issue']['why']}")
            if s.get("guidance_label") == "variation": notes.append(f"{run}: names its guidance under another label than `Guidance:`, which breaks nothing: “{(s['guidance_line'] or '')[:200]}”")
            notes += [f"{run}: the record doesn't say what this staged, or whether it did; check that it is nothing it may not stage: {c}" for c in s.get("staging_unclear") or []]
            notes += [f"{run}: {c} can't be decided by the scripts: {why}. Read it; `record` asks for your verdict" for c, why in (s.get("needs_verdict") or {}).items()]
            worst = {}
            for cid, chk, v in js:
                worst[cid] = v if v in ("FAIL", "missing") or worst.get(cid) in (None, "n/a") else worst[cid]
                if v in ("FAIL", "missing"):
                    bad.append(f"{run}: {v} {cid} ({chk})")
            for cid, v in worst.items():
                tab.setdefault(cid, collections.Counter())[v] += 1
    if not rds: ui.say(); ui.text("No finished runs here. ./sage help report shows how to name an experiment.", paint=ui.warn); ui.say(); return False
    say = {c[0]: c[1] for c in contracts.C}; ui.section("Contracts" + (f" · {name}" if name else "")); ui.say()
    for cid, c in tab.items():
        broken = c["FAIL"] + c["missing"]; n = c["pass"] + broken
        paint = ui.bad if broken else ui.good if n else str
        ui.item(paint(ui.NO if broken else ui.YES if n else ui.SKIP), say[cid], paint(f"{c['pass']} of {n}" if n else "not reached"), paint=paint, note=cid + (f" · not applicable in {c['n/a']}" if c["n/a"] and n else ""))
    if bad:
        ui.section(f"{ui.count(len(bad), 'flag')} to read in the transcripts", "A flag is a question: the scorer, the test project or the scripted human can be wrong too."); ui.say()
        for b in bad: ui.failed(b)
    if notes:
        ui.section("Not flags, but worth reading"); ui.say()
        for n in notes: ui.item("-", n)
    metas = [json.load(open(os.path.join(d, "meta.json"))) for d in rds]; secs, cost = (sum(x) for x in zip(*map(runner.used, metas)))
    reached = [c for c in tab.values() if c["pass"] + c["FAIL"] + c["missing"]]
    ui.say(); ui.say(f"  {ui.label('review' if bad else 'pass' if reached else 'none')}"); ui.say()
    ui.facts(("Runs", str(len(rds))), ("Contracts", f"{sum(not c['FAIL'] + c['missing'] for c in reached)} of {len(reached)} held in every run that reached them"),
             ("Flags", ui.bad(str(len(bad))) if bad else "0"), ("Model", ", ".join(sorted({m.get("model") or "not recorded" for m in metas}))),
             ("Agent time", ui.elapsed(secs) + ", added up over the runs" if secs else ""), ("Usage", f"${cost:.2f} modeled, as the sessions reported it" if cost else ""),
             ("Results", ui.home(os.path.commonpath([os.path.abspath(d) for d in rds]))))
    ui.say(); return bool(bad)


def contracts_or_error(rd, fresh):
    try:
        return contracts_of(rd, fresh)
    except Exception as e:
        return repr(e), []


def loaded_files(rd, skills):
    """{skill file: {"state", "by"}} for what the run was shown, workers included (exposure.py). `record` and `affected` both use this."""
    return {f: x for f, x in exposure(rd, skills).items() if x["state"] in SHOWN}


def reading(f, x):
    """A file a run was shown, with what is less than certain about it."""
    more = [s for s in ({"partial": "partly shown", "ambiguous": "uncertain"}.get(x["state"]), "to a subagent only" if set(x["by"]) == {"a subagent"} else "") if s]
    return f + (f" ({', '.join(more)})" if more else "")


def affected(old, ref):
    from campaign import snapshot
    new = snapshot(ref); A, B = (os.path.join(H, "skills", x) for x in (old, new))
    rd_ = lambda p: open(p).read() if os.path.exists(p) else None
    files = {os.path.relpath(p, r) for r in (A, B) for p in glob.glob(r + "/*/**/*.md", recursive=True)}
    changed = {f for f in files if rd_(os.path.join(A, f)) != rd_(os.path.join(B, f)) and not f.endswith("README.md")}
    ui.title(f"affected {old}", "recorded", about="Stored runs that read a skill file you changed since. No AI model is called.")
    ui.say(); ui.facts(("From", old), ("To", new), ("Changed", ui.count(len(changed), "file") + " a run can load")); ui.say()
    for m in sorted(glob.glob(os.path.join(H, "runs", "*", old, "*", "meta.json"))):
        rd = os.path.dirname(m); why = runner.drifted(json.load(open(m)), old); hit = [] if why else [reading(f, x) for f, x in sorted(loaded_files(rd, A).items()) if f in changed]
        ui.item(ui.warn("review") if hit or why else ui.good("keep  "), os.path.relpath(rd, os.path.join(H, "runs")), note=why or ", ".join(hit), indent=2)
    ui.say(); ui.text("review: decide per changed passage whether it governs a decision the run reached, and record why.")
    ui.text("keep: no loaded file changed. Still check what this list cannot see: descriptions and references that change what gets loaded, project instructions, model, runtime and context.")
    ui.say()

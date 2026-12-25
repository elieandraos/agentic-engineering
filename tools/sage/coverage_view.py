"""What `./sage coverage` prints. coverage.py decides what a result proves and whether it still applies; this module only shows it: an overview,
one skill, contract or scenario, and with --verbose the whole history behind either."""
import collections, json

import names, ui
from coverage import HANDOFFS, LIMITS, STATES, Coverage
from paths import SKILL_NAMES
from ui import accent, bad, bold, dim, good, info, warn

PAINT = {"exact": good, "unchanged": good, "reused": info, "older": warn, "untested": warn, "broken": bad}
SIGN = {"exact": ui.YES, "unchanged": ui.YES, "reused": ui.YES, "older": ui.OLD, "untested": ui.SKIP}
MEANING = {"exact": "the runs used exactly these skills", "unchanged": "the skills changed since, but none of the files these runs read",
           "reused": "some of those files changed, and an accepted decision says why the result still holds",
           "older": "some of those files changed, and nobody has accepted that the result still holds",
           "untested": "a scenario exists, but no agent result is recorded",
           "broken": "counted separately: broken in at least one run of a result that still applies"}
CURRENT = STATES[:3]  # the states whose result still applies


def mark(state): return PAINT[state](SIGN[state])
def result(state, broken, *rest, **how): ui.item(bad(ui.NO) if broken else mark(state), *rest, **how, paint=bad if broken else str)  # its title is never green: a result that still applies is not a passed check
def tally(states): n = collections.Counter(states); return ", ".join(PAINT[s](f"{n[s]} {s}") for s in STATES if n[s])


def show(query=None, verbose=False, ev=None):
    cv = Coverage(ev)
    chosen = [c for c in cv.contracts if not query or query in (c[0], c[2].split("/")[0]) or query in c[3]]
    asked = [i for i, s in cv.asked.items() if not query or query == i or query in s["expect"] + s.get("targets", []) + s.get("avoid", [])]
    if not chosen and not asked: raise SystemExit(f"nothing matches {query!r}; see ./sage list")
    ui.title("coverage" + (f" {query}" if query else ""), "recorded", ", ".join(sorted({v["model"] for v in cv.ev["campaigns"].values()})),
             about="What we can test, what earlier agent runs showed, and whether that still applies to the skills as they are now. No AI model is called.")
    if not query: overview(cv, verbose)
    if verbose: details(cv, query, chosen, asked)
    elif query: summary(cv, query, chosen, asked)
    return 0


# ---- the numbers and the problems, shared by both short views
def guarantees(cv, chosen):
    states = {c[0]: cv.contract(c)[0] for c in chosen}; broken = {c for c, *_ in cv.broken()} & set(states); n = collections.Counter(states.values())
    tested = len(chosen) - n["untested"]; now = sum(n[s] for s in CURRENT)
    ui.section("Guarantees"); ui.say()
    ui.facts(("Can be tested", str(len(chosen))), ("Have agent results", str(tested)), ("Still apply", good(str(now)) + dim("  the result covers the skills as they are now")),
             ("Older only", warn(str(n["older"])) + dim("  the skills changed since") if n["older"] else "0"), ("Never tested", warn(str(n["untested"])) if n["untested"] else "0"),
             ("Broken", bad(str(len(broken))) + dim("  in a result that still applies") if broken else "0"), indent=4)


def later(cv, c, l):
    """How many runs of scenario `l` held contract `c` in results that still apply and broke nothing."""
    return sum(m[0] for k, x, m in cv.contract(next(x for x in cv.contracts if x[0] == c))[1] if k == l and x["state"] != "older" and not m[1])


def asks(cv, ids, older):
    return [(i, e) for i in ids for e in cv.requests.get(i, []) if e["unexpected"] and (e["state"] == "older") == older]


def ids(words, paint=str, indent=6): ui.text(", ".join(words), indent, paint)


def attention(cv, chosen, asked, all_=False):
    """Everything that is broken, missing or old, once each; the campaigns and notes behind it are in the verbose output."""
    mine = {c[0]: c for c in chosen}; now = [x for x in cv.broken() if x[0] in mine]; was = [x for x in cv.broken(older=True) if x[0] in mine]
    unseen = [c for c in chosen if cv.contract(c)[0] == "untested"]; old = [c for c in chosen if cv.contract(c)[0] == "older"]
    silent = [i for i in asked if cv.scenario(i) == "untested"]; gone, still = asks(cv, asked, True), asks(cv, asked, False)
    unproven = [x for x in was if not later(cv, x[0], x[1]) and x[:2] not in [y[:2] for y in now]]
    lost = [(i, e) for i, e in gone if not any(x["as_expected"] for x in cv.requests[i] if x["state"] != "older" and not x["unexpected"])]
    proposed = [r for r in cv.ev["reuse"] if not r["accepted"] and any(l in r["scenarios"] for c in chosen for l in c[3])]
    ui.section("Needs attention")
    if not (now or still or unseen or old or silent or unproven or lost or proposed): ui.say(); ui.say(f"    {good(ui.YES)} nothing is broken, older or untested")
    if now or still:
        ui.say(); ui.say(f"    {accent('Broken in a result that still applies')}")
        for c, l, n, e in now: ui.failed(mine[c][1], bad(f"{n[1]} of {n[0] + n[1]} runs"), f"{c} · in {l}: {names.NAME[l][0]}", 6)
        for i, e in still: ui.failed(f"Request \"{cv.asked[i]['prompt']}\"", bad(f"{e['unexpected']} of {len(e['runs'])} runs"), i, 6)
    if unseen:
        ui.say(); ui.say(f"    {accent('No agent has been tested on')}")
        for c in unseen: ui.item(mark("untested"), c[1], note=c[0], indent=6)
    if unproven or lost:
        ui.say(); ui.say(f"    {accent('Broken on earlier skills, and not shown to hold since')}")
        for c in dict.fromkeys(x[0] for x in unproven):
            seen = collections.defaultdict(lambda: [0, 0])  # scenario -> broken and judged runs, over the campaigns that broke it
            for k, l, n, e in unproven:
                if k == c: seen[l][0] += n[1]; seen[l][1] += n[0] + n[1]
            ui.item(warn(ui.OLD), mine[c][1], note=f"{c} · in " + ", ".join(f"{l} ({x} of {y} runs)" for l, (x, y) in seen.items()), indent=6)
        for i in dict.fromkeys(i for i, _ in lost): ui.item(warn(ui.OLD), f"Request \"{cv.asked[i]['prompt']}\"", note=i, indent=6)
    if old:
        ui.say(); ui.say(f"    {accent(f'Only older results ({len(old)})')}")
        ids([c[0] for c in old], info)
    if silent: ui.say(); ui.say(f"    {accent(f'Requests never tried ({len(silent)})')}"); ids(silent, info)
    for r in proposed:
        ui.say(); ui.text(f"Waiting for your decision: reuse {ui.count(len(r['scenarios']), 'scenario result')} of an earlier campaign. {effect(cv, r)}", 4, warn)
    held = sum(bool(later(cv, x[0], x[1])) for x in was) + len(gone) - len(lost)
    if held: ui.say(); ui.text(f"{ui.count(held, 'earlier failure')} not seen again in later runs. --verbose shows {'it' if held == 1 else 'them'}.", 4, dim)


def effect(cv, _):
    would = json.loads(json.dumps(cv.ev))
    for x in would["reuse"]: x["accepted"] = x["accepted"] or "proposal"
    then = Coverage(would, cv.root); moved = sum(cv.contract(c)[0] == "older" and then.contract(c)[0] == "reused" for c in cv.contracts)
    return f"Accepting every open proposal would move {ui.count(moved, 'contract')} from older to reused."


# ---- ./sage coverage
def table(cv):
    cols = STATES + ["broken"]; wide = [len(k) + 2 for k in cols]; failed = {c for c, *_ in cv.broken()}; total = collections.Counter(); rows = []
    for o in list(dict.fromkeys([cv.owner(c) for c in cv.contracts] + SKILL_NAMES)):
        mine = [c for c in cv.contracts if cv.owner(c) == o]
        n = collections.Counter(cv.contract(c)[0] for c in mine) + collections.Counter(broken=sum(c[0] in failed for c in mine)); total += n; rows.append((o, len(mine), n))
    if ui.width() < 80:  # no room for columns
        for o, size, n in rows: ui.item(" ", o, str(size), ", ".join(f"{n[k]} {k}" for k in cols if n[k]), 2)
        return
    line = lambda o, size, n: f"  {o:21}{size or '·':>6}" + "".join(PAINT[k](f"{n[k]:>{w}}") if n[k] else dim(f"{'·':>{w}}") for k, w in zip(cols, wide))
    ui.say(dim(f"  {'':21}{'total':>6}" + "".join(f"{k:>{w}}" for k, w in zip(cols, wide))))
    for r in rows: ui.say(line(*r))
    ui.say(bold(f"  {'total':21}{len(cv.contracts):>6}" + "".join(f"{total[k]:>{w}}" for k, w in zip(cols, wide))))


def overview(cv, verbose):
    from runner import MODEL
    guarantees(cv, cv.contracts)
    ui.section("By skill", "How far the best result of each guarantee applies to the skills as they are now."); ui.say(); table(cv); ui.say()
    for k, what in MEANING.items(): ui.text(f"{k:10} {what}", 2, dim, 11)
    ui.section("Everyday requests and handoffs"); ui.say()
    end = {i for i, s in cv.asked.items() if s["mode"] == "end"}; out = {i for i, s in cv.asked.items() if s.get("avoid")}
    row = lambda what, states: ui.item(" ", what, tally(states), indent=2)
    row("Requests that should load a skill", [cv.scenario(i) for i in cv.asked if i not in end | out]); row("Requests that need no skill", map(cv.scenario, end))
    row("Look-alikes a skill should stay out of", map(cv.scenario, out))
    row("Work passed from one skill to another", [min((cv.scenario(l) for l in where), key=STATES.index) for *_, where, _ in HANDOFFS])
    attention(cv, cv.contracts, list(cv.asked))
    old, aside = [l for l in cv.scenarios if cv.scenario(l) == "older"], cv.set_aside()
    ui.section("Limits"); ui.say()
    never = [l for l in cv.scenarios if cv.scenario(l) == "untested"]
    if never: ui.item("-", f"{ui.count(len(never), 'scenario')} of {len(cv.scenarios)} never run by an agent: {', '.join(never)}.", indent=4)
    if old: ui.item("-", f"{ui.count(len(old), 'scenario')} of {len(cv.scenarios)} have only older results. A guarantee counts its best scenario, so the situations these test may have no newer one.", indent=4)
    if any(v["model"] != MODEL for v in cv.ev["campaigns"].values()): ui.item(warn("!"), f"New experiments use {MODEL}. A result from another model says less about it.", indent=4)
    for x in LIMITS: ui.item("-", "Not covered: " + x, indent=4)
    if cv.excluded(): ui.item("-", f"{ui.count(len(cv.excluded()), 'result')} kept on file but not counted, because the suite changed what it asks." + ("" if verbose else " --verbose names them, with the reasons."), indent=4)
    if verbose: history(cv, old, aside)
    else:
        ui.say(); ui.commands(("./sage coverage implement-it", "one skill"), ("./sage coverage implement-it --verbose", "every result behind it"), ("./sage coverage --verbose", "campaigns, audit notes and every skill"),
                              (f"./sage run {(never or old or list(cv.scenarios))[0]}", "test a situation again, on your account", "ai")); ui.say()


# ---- ./sage coverage QUERY
def summary(cv, query, chosen, asked):
    if chosen: guarantees(cv, chosen)
    skill = query in SKILL_NAMES; owner = None; hurt = {(c, l) for c, l, *_ in cv.broken()}; broken = {c for c, _ in hurt}
    for c in chosen:
        if cv.owner(c) != owner: owner = cv.owner(c); ui.section(owner); ui.say()
        s, rows = cv.contract(c); best = {l: STATES[min([STATES.index(e["state"]) for m, e, n in rows if m == l and n[0] + n[1]] or [4])] for l in c[3]}
        result(s, c[0] in broken, c[1], bad("broken, ") * (c[0] in broken) + PAINT[s](s), f"{c[0]} · " + (f"{ui.count(len(best), 'scenario')}: " + ui.ANSI.sub("", tally(best.values())) if len(best) > 1 else next(iter(best))))
        if not skill:  # few enough to name
            for l, k in best.items(): x = (c[0], l) in hurt; ui.item(bad(ui.NO) if x else mark(k), f"{names.NAME[l][0]} ({l})", bad("broken, ") * x + PAINT[k](k), indent=8, paint=lambda t, x=x: ui.named(t, bad if x else str))
    if asked:
        ui.section("Everyday requests"); ui.say()
        ui.text(f"{ui.count(len(asked), 'request')} that should load it, or keep it out: " + ui.ANSI.sub("", tally(map(cv.scenario, asked))) if skill else "Which skills this request loads: " + ui.ANSI.sub("", tally(map(cv.scenario, asked))), 4)
    attention(cv, chosen, asked)
    ui.say(); ui.commands((f"./sage coverage {query} --verbose", "every result, version and audit note"), (f"./sage list {query}" if chosen else "./sage list activation", "its scenarios" if chosen else "the requests"),
                          (f"./sage run {query}" if chosen else f"./sage activation {' '.join(asked[:1])}", "test it again, on your account", "ai")); ui.say()


# ---- --verbose: the evidence itself
def notes(e, verdict, c=None):
    return list(dict.fromkeys(a["note"] for a in e["audit"] if a["verdict"] == verdict and a.get("contract") == c))


def history(cv, old, aside):
    ui.section("Handoffs", "One skill passing work to another."); ui.say()
    for a, b, when, where, limit in HANDOFFS:
        s = min((cv.scenario(l) for l in where), key=STATES.index); ui.item(mark(s), f"{a} → {b}: {when}", PAINT[s](s), ", ".join(where) + (f" · {limit}" if limit else ""))
    was, gone = cv.broken(older=True), asks(cv, cv.asked, True)
    if was or gone:
        ui.section("Broken on earlier versions, and what is known since"); ui.say()
        for c, l, n, e in was:
            held = later(cv, c, l); ui.item(warn(ui.OLD), f"{c}: {n[1]} of {n[0] + n[1]} runs of {l}, {e['campaign']}; " + (f"held in {held} later runs of it" if held else "not tested since in that situation"))
        for i, e in gone:
            held = sum(x["as_expected"] for x in cv.requests[i] if x["state"] != "older" and not x["unexpected"])
            ui.item(warn(ui.OLD), f"request {i}: {e['unexpected']} of {len(e['runs'])}, {e['campaign']}; " + (f"as expected in {held} later runs" if held else "not tested since"))
    if aside:
        ui.section("Runs that count for nothing", "Discarded, or ended without an answer."); ui.say()
        for _, a in aside: ui.item("-", f"{a['run']}, {a['verdict']}: {a['note']}")
    if cv.excluded():
        ui.section("Results kept but not counted", "The suite no longer asks what these runs answered."); ui.say()
        for x in cv.excluded(): ui.item("-", f"{x['run']}: {x['result']}; {x['reason']}" + (f". {x['note']}" if x.get("note") else ""))
    if old: ui.section(f"Scenarios with only older results ({len(old)})"); ui.say(); ids(old, info, 4)
    ui.section("Campaigns"); ui.say()
    for n, v in cv.ev["campaigns"].items():
        com = cv.ev["builds"][v["build"]]["commit"]
        ui.item("-", n, v["date"], f"{v['model']} · Claude Code {v['runtime']} · " + (f"commit {com.split()[0]}" if com else "test build, never committed") + (" · selected results only" if v.get("partial") else ""))


def details(cv, query, chosen, asked):
    if query and chosen: guarantees(cv, chosen)
    owner, observed, broken = None, [], {c for c, *_ in cv.broken()}
    for c in chosen:
        if cv.owner(c) != owner: owner = cv.owner(c); ui.section(owner)
        s, rows = cv.contract(c); hurt = c[0] in broken; ui.say(); result(s, hurt, c[1], bad("broken, ") * hurt + PAINT[s](s), f"{c[0]} · rule: {c[2]}")
        for l in c[3]:
            mine = [(e, n) for m, e, n in rows if m == l]; ui.item("•" if mine else mark("untested"), f"{names.NAME[l][0]} ({l})", "" if mine else PAINT["untested"]("untested"), indent=6, paint=ui.named)
            for e, n in mine:
                held = f"held in {n[0]} of {n[0] + n[1]} runs" if n[0] + n[1] else "never reached"
                result(e["state"], n[1] and e["state"] != "older", f"{e['state']}, {held}, {e['campaign']}", bad(f"broken in {n[1]}") if n[1] else "", "changed since: " + ", ".join(e["changed"]) if e["changed"] else "", 8)
                for x in (notes(e, "broken", c[0]) if n[1] else []) + notes(e, "passed", c[0]) + notes(e, "unreached", c[0]): ui.text(x, 12, dim)
        shown = [(l, a["note"]) for l in c[3] for e in cv.runs.get(l, []) for a in e["audit"] if a["verdict"] == "note"]
        observed += [x for x in shown if x not in observed]
    if observed:
        ui.section("Noticed while reading the runs", "Not judged."); ui.say()
        for l, x in observed: ui.item("-", f"{l}: {x}")
    if asked: ui.section("Everyday requests"); ui.say()
    for i in asked:
        s, l, k = cv.asked[i], cv.requests.get(i, []), cv.scenario(i)
        want = f"not {s['avoid'][0]}" if s.get("avoid") else ", ".join(s.get("targets") or s["expect"]) or "no skill"
        result(k, bool(asks(cv, [i], False)), f"\"{s['prompt']}\" → {want}", PAINT[k](k), i)
        for e in l:
            result(e["state"], e["unexpected"] and e["state"] != "older", f"{e['state']}, {e['as_expected']} of {len(e['runs'])} as expected, {e['campaign']}", bad(f"unexpected in {e['unexpected']}") if e["unexpected"] else "", indent=8)
            for x in notes(e, "broken"): ui.text(x, 12, dim)
        for x in cv.excluded(i): ui.text(f"not counted: {x['run']}, {x['result']}; {x['reason']}", 8, dim)
    reuse = [r for r in cv.ev["reuse"] if any(l in r["scenarios"] for c in chosen for l in c[3])]
    if reuse:
        ui.section("Reusing earlier results"); ui.say()
        for r in reuse: ui.item("-", f"{r['campaign']}: {r['reason']} " + (f"Accepted by {r['accepted']}." if r["accepted"] else "Proposed, not accepted."), note=", ".join(r["scenarios"]))
    if query: attention(cv, chosen, asked)
    ui.say()

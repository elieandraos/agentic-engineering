"""What `./sage coverage` prints. coverage.py decides what a result proves and whether it still applies; this module only shows it: five questions
about everything, or about one skill, contract, scenario or request, and with --verbose the whole history behind them.

By default the three ways in which a result can still apply (exact, unchanged, reused) are one word, `current`; --verbose tells them apart."""
import collections, json, textwrap

import names, ui
from coverage import ENOUGH, HANDOFFS, KEPT, LIMITS, STATES, TARGET, Coverage, rating
from paths import SKILL_NAMES
from ui import accent, bad, bold, dim, good, info, table, warn

QUESTIONS = ["How much has been tested, and does the evidence still apply?", "How well is each skill behaving?", "How reliably do skills activate and hand work to one another?",
             "What requires attention?", "What are the accepted limitations and coverage boundaries?"]
PAINT = {"exact": good, "unchanged": good, "reused": info, "older": warn, "untested": warn}
SIGN = {"exact": ui.YES, "unchanged": ui.YES, "reused": ui.YES, "older": ui.OLD, "untested": ui.SKIP}
WORD = {"older": "outdated", "untested": "never tested"}  # how a state is written, where it differs from its name in coverage.py
MEANING = {"exact": "current: the runs used exactly these skills", "unchanged": "current: the skills changed since, but none of the files these runs read",
           "reused": "current: some of those files changed, and an accepted decision says why the result still applies",
           "older": "some of those files changed, or what was asked, prepared or promised did, and nobody has accepted that the result still applies",
           "untested": "a scenario exists, but no agent result is recorded"}
RATED = {"reached": (good, "target reached"), "below": (bad, "below target"), "limited": (warn, "limited evidence")}
CURRENT = STATES[:3]  # the states whose result still applies


SAYS = {"question": "what the agent was asked", "project": "the prepared project", "contract": "this contract's promise or check: grade the runs again"}  # what changed, where it isn't a file


def mark(state): return PAINT[state](SIGN[state])
def word(state): return WORD.get(state, state)
def brief(state): return good("current") if state in CURRENT else PAINT[state](word(state))
def result(state, failed, *rest, **how): ui.item(bad(ui.NO) if failed else mark(state), *rest, **how, paint=bad if failed else str)  # its title is never green: a result that still applies is not a passed check
def failures(cv, c, l=None): return [(x[3]["contracts"][c][1], cv.unresolved(c, x[3])) for x in cv.broken() if x[0] == c and l in (None, x[1])]
def failing(cv, c, l=None):
    """What to add to `current` for a contract with failures; an accepted one is still a failure, and keeps its red mark."""
    found = failures(cv, c, l); return "" if not found else bad(", with failures") if any(open_ for _, open_ in found) else warn(", with accepted failures")
def beside(e):
    """What changed since a result without making it outdated, in a few words, or ""."""
    return "; ".join(x for x in ("graded by an earlier version of the graders" if e["regraded"] else "", "routing changed: the skills' descriptions are not those of these runs" if e["rerouted"] else "",
                                 {"matches": "its test project is the same as now", "recovered": "its test project is the same as now, by a fingerprint recovered afterwards and not recorded by the run", "missing": f"its test project was not verified: {e['why']}", "failed": f"its test project was not verified, because preparing it failed: {e['why']}"}.get(e["project"], "")) if x)
def results(cv, query=None, chosen=(), asked=()):
    """The recorded results behind a view: all of them, or those of a query."""
    if not query: return [e for l in (*cv.runs.values(), *cv.requests.values()) for e in l]
    return [e for l in dict.fromkeys(l for c in chosen for l in ([query] if query in cv.scenarios else c[3])) for e in cv.runs.get(l, [])] + [e for i in asked for e in cv.requests.get(i, [])]
def counted(cv, query, chosen, asked):
    """Every result that the counts of a view rest on: results(), and those behind its handoffs, which other skills' scenarios may show."""
    more = [e for h in passes(query) for l in h[3] for e in cv.runs.get(l, []) + cv.requests.get(l, [])] if query else []
    return list({id(e): e for e in results(cv, query, chosen, asked) + more}.values())
def question(n, numbered): ui.section(f"{n}. {QUESTIONS[n - 1]}" if numbered else QUESTIONS[n - 1]); ui.say()


def show(query=None, verbose=False, ev=None):
    cv = Coverage(ev)
    chosen = [c for c in cv.contracts if not query or query in (c[0], c[2].split("/")[0]) or query in c[3]]
    asked = [i for i, s in cv.asked.items() if not query or query == i or query in s["expect"] + s.get("targets", []) + s.get("avoid", [])]
    if not chosen and not asked: raise SystemExit(f"nothing matches {query!r}; see ./sage list")
    ui.title("coverage" + (f" {query}" if query else ""), "recorded", ", ".join(sorted({v["model"] for v in cv.ev["campaigns"].values()})),
             about="What agents did with the skills in recorded runs, and whether that still applies to the skills as they are now. No AI model is called.")
    if not query: overview(cv, verbose)
    if verbose: details(cv, query, chosen, asked)
    elif query: summary(cv, query, chosen, asked)
    return 0


# ---- the five questions, shared by every view
def number(n, paint): return paint(str(n)) if n else dim("0")
def split(states): n = collections.Counter("current" if s in CURRENT else s for s in states); return [number(n["current"], good), number(n["older"], warn), number(n["untested"], warn)]
def passes(query): return [h for h in HANDOFFS if not query or query in h[:2] or query in h[3]]
def handoff(cv, where): return min((cv.scenario(l) for l in where), key=STATES.index)
def situations(cv, query, chosen): return [query] if query in cv.scenarios else [l for l in cv.scenarios if any(l in c[3] for c in chosen)] if query else list(cv.scenarios)


def kinds(cv, query, chosen, asked):
    """What can be tested, kind by kind, each with the state of its best result."""
    all_ = [("Contracts", [cv.contract(c)[0] for c in chosen]), ("Scenarios", [cv.scenario(l) for l in situations(cv, query, chosen)]), ("Activation requests", [cv.scenario(i) for i in asked]),
            ("Handoffs", [handoff(cv, h[3]) for h in passes(query)])]
    return [(k, states) for k, states in all_ if states]


def verified(cv, some):
    """Of the results counted as current, how many were compared with the test project as it is now, and why the others were not."""
    current = [e for e in some if e["runs"] and e["state"] != "older"]
    if not current: return
    outcomes = collections.Counter(e["project"] for e in current); matching, several = outcomes["matches"], len(current) > 1  # a recovered fingerprint is not one of these: it has a line of its own
    these = f"these {ui.count(len(current), 'current result')}" if several else "this current result"
    if matching == len(current): ui.text(f"The test project of {these} was prepared again, and is the same.", 2, good); return ui.say()
    if matching: finding, unverified = f"Only {matching} of {these} {'was' if matching == 1 else 'were'}", "The others count"
    elif several: finding, unverified = f"None of {these} was", "They count"
    else: finding, unverified = "This current result was not", "It counts"
    ui.text(f"{finding} verified against the test project as it is now. {unverified} as current, but a change to that project would not show:", 2, warn)
    reasons = (("failed", bad, ui.NO, "preparing the project failed: a problem to correct, below"),
               ("recovered", warn, "~", "its run recorded no fingerprint. One recovered afterwards is the same as now, which is weaker evidence"),
               ("missing", warn, "!", "this computer lacks something the project needs"),
               ("unrecorded", dim, "-", "the result recorded no fingerprint of its project"))
    for outcome, paint, sign, reason in reasons:
        if outcomes[outcome]: ui.item(paint(sign), f"{outcomes[outcome]} {'compared only by a recovered fingerprint' if outcome == 'recovered' else 'not verified'}: {reason}", indent=4)
    ui.say()


def tested(cv, query, chosen, asked):
    rows = kinds(cv, query, chosen, asked); question(1, not query)
    table(["", "Total", "Tested & current", "Outdated", "Never tested"], [[k, str(len(s)), *split(s)] for k, s in rows]); ui.say()
    verified(cv, counted(cv, query, chosen, asked))
    ui.text("Current: a recorded result still applies to the skills as they are now. It doesn't mean that every run went well; failures are counted separately, below.", 2, dim)
    combinations(cv, query, chosen)
    if not query:
        short = sum(s not in CURRENT for k, states in rows if k in ("Contracts", "Scenarios") for s in states)
        ui.text("Release objective: current evidence for every contract and scenario. " + (f"Not reached: {short} missing." if short else "Reached" + (", counting results that were not verified, as shown above." if any(e["runs"] and e["state"] != "older" and e["project"] != "matches" for e in results(cv)) else ".")), 2, dim)


def pairs(cv, query, chosen): return [(c, l, s) for c in chosen for l, s in cv.within(c).items() if query not in cv.scenarios or l == query]


def combinations(cv, query, chosen):
    """Each contract in each of its scenarios: a stricter count than either alone."""
    every = pairs(cv, query, chosen); now = sum(s in CURRENT for *_, s in every)
    if len(every) < 2: return
    ui.say(); ui.say(f"    {accent('Contract and scenario combinations')}"); ui.text(f"{now} of {len(every)} have current evidence.", 6, good if now == len(every) else str)
    if now < len(every):
        ui.text("This count is stricter. A contract is current as soon as one of its scenarios shows it, and a scenario as soon as one of its results applies. A combination asks for both: "
                f"this contract, in this situation. In the other {len(every) - now}, no current run got to show it" + (". Question 5 lists them." if not query else ": " + ", ".join(f"{c[0]} in {l}" for c, l, s in every if s not in CURRENT) + "."), 6, dim)
    ui.say()


def behaving(cv):
    failed = {c for c, *_ in cv.broken()}; question(2, True); rows = []
    line = lambda name, mine: [name, str(len(mine)), *split(cv.contract(c)[0] for c in mine), number(sum(c[0] in failed for c in mine), bad)]
    for o in dict.fromkeys([cv.owner(c) for c in cv.contracts] + SKILL_NAMES): rows.append(line(o, [c for c in cv.contracts if cv.owner(c) == o]))
    table(["Skill", "Contracts", "Tested & current", "Outdated", "Never tested", "With failures"], rows + [line("total", cv.contracts)], last=True); ui.say()
    ui.text("With failures: at least one run in the current evidence didn't respect the contract, even if others did.", 2, dim)
    if failed: held = sum(not any(open_ for _, open_ in failures(cv, c)) for c in failed); ui.text(f"Unresolved: {len(failed) - held}. Accepted as known limitations: {held}" + (", described under question 5." if held else "."), 2, dim)


def percent(right, runs): return f"{right / runs:.1%}".replace(".0%", "%")


def reliable(cv, query, asked):
    """Success rates, kept apart from how much is tested."""
    ways = passes(query)
    if not asked and not ways: return
    question(3, not query); rate = {i: cv.reliability(i) for i in asked}; seen = {i: cv.trials(i) for i in asked}; hurt = [i for i in asked if any(right < n for _, right, n in seen[i][0])]
    if asked:
        end = [i for i in asked if cv.asked[i]["mode"] == "end"]; out = [i for i in asked if cv.asked[i].get("avoid")]; rows = []
        for what, mine in (("Should load a skill", [i for i in asked if i not in end + out]), ("Need no skill", end), ("Look-alikes a skill should ignore", out)):
            runs = [(right, n) for i in mine for _, right, n in seen[i][0]]
            if mine: rows.append([what, str(len(mine)), str(sum(bool(seen[i][0]) and i not in hurt for i in mine)), number(sum(i in hurt for i in mine), warn), f"{sum(r for r, _ in runs)} of {sum(n for _, n in runs)}"])
        table(["Activation requests", "Requests", "No recorded misses", "With failures", "Correct runs"], rows); ui.say()
        n = collections.Counter(rate.values()); once = sum(sum(x[2] for x in seen[i][0]) == 1 for i in asked)
        ui.text(f"Target: {TARGET:.0%} of runs correct, judged from at least {ENOUGH} comparable runs of one request. It is for reporting, and blocks no release.", 2, dim)
        ui.text(f"Target reached: {n['reached']}. Below target: {n['below']}. Limited evidence, fewer than {ENOUGH} such runs: {n['limited']}" + (f", of which {once} ran only once." if once else ".") + " Limited evidence is not a failed result: there are too few runs to judge.", 2, dim)
    if hurt: ui.say(); ui.say(f"    {accent('Requests with failures')}")
    for i in hurt:
        groups, differs = seen[i]; ui.item("•", f"\"{cv.asked[i]['prompt']}\"", note=i, indent=6)
        for b, right, n in groups:
            paint, says = RATED[rating(right, n)]; ui.item(" ", f"{right} of {n} runs correct" + (f", skills {b}" if len(groups) > 1 else ""), f"{percent(right, n)}, " + paint(says), indent=8)
        if len(groups) > 1:
            ui.text(f"Newest first, and not added up: the {' and the '.join(differs)} changed between these groups, which can change the result. --verbose shows the notes on each.", 10, dim)
    if ways:
        ui.say(); ui.say(f"    {accent('Handoffs')}"); fine, runs = (set().union(*x) for x in zip(*(cv.handed(h[3]) for h in ways))); loose = sum("not judged" in h[4] for h in ways)
        ui.text(f"{sum(handoff(cv, h[3]) in CURRENT for h in ways)} of {len(ways)} have current evidence. " + (f"{len(fine)} of {ui.count(len(runs), 'run')} behind them had no failure ({percent(len(fine), len(runs))})." if runs else ""), 6)
        for a, b, when, where, _ in ways:
            ok, all_ = cv.handed(where)
            if ok != all_: ui.item(warn("!"), f"{a} → {b}: {when}", f"{len(ok)} of {len(all_)} without a failure", ", ".join(where), 6)
        ui.text("These runs test whole situations, so this is not a success rate of the handoff alone." + (f" In {loose} of them the handoff itself is reported, not judged." if loose else ""), 6, dim)


def later(cv, c, l, e):
    """How many runs of scenario `l` held contract `c` in results that still apply and broke nothing, since the failed result `e`. Its own runs, graded
    again, are not later ones."""
    build = lambda x: cv.ev["campaigns"][x["campaign"]]["build"]; own = lambda x: sum(cv.verdict(c, x, r) == "held" for r in e["runs"]) if build(x) == build(e) else 0
    return sum(m[0] - own(x) for k, x, m in cv.contract(next(x for x in cv.contracts if x[0] == c))[1] if k == l and x["state"] != "older" and not m[1])


def asks(cv, ids, older):
    return [(i, e) for i in ids for e in cv.requests.get(i, []) if e["unexpected"] and (e["state"] == "older") == older]


def ids(words, paint=str, indent=6): ui.text(", ".join(words), indent, paint)


def attention(cv, query, chosen, asked):
    """What is unresolved, missing or outdated, once each, then the failures in outdated results; the campaigns and notes behind them are in the verbose output."""
    mine = {c[0]: c for c in chosen}; now = [x for x in cv.broken() if x[0] in mine]; was = [x for x in cv.broken(older=True) if x[0] in mine]; where = situations(cv, query, chosen)
    in_state = lambda s: ([c for c in chosen if cv.contract(c)[0] == s], [l for l in where if cv.scenario(l) == s], [i for i in asked if cv.scenario(i) == s])
    unseen, never, silent = in_state("untested"); old, stale, dated = in_state("older"); gone, still = asks(cv, asked, True), list(dict.fromkeys(i for i, _ in asks(cv, asked, False)))
    again = [x for x in was if x[:2] in [y[:2] for y in now]]; unproven = [x for x in was if x not in again and not later(cv, x[0], x[1], x[3])]
    repeated = [x for x in gone if x[0] in still]; lost = [x for x in gone if x not in repeated and not any(e["as_expected"] for e in cv.requests[x[0]] if e["state"] != "older")]
    proposed = [r for r in cv.ev["reuse"] if not r["accepted"] and any(l in r["scenarios"] for c in chosen for l in c[3])]
    weak = [i for i in still if cv.reliability(i) != "reached"]; fine = [i for i in still if i not in weak]
    held = sum(e["contracts"][c][1] - cv.unresolved(c, e) for c, l, n, e in now); now = [x for x in now if cv.unresolved(x[0], x[3])]
    stuck = collections.defaultdict(list)  # (test project, why it can't be prepared) -> the scenarios and requests whose results need it
    for e in counted(cv, query, chosen, asked):
        if e["runs"] and e["project"] == "failed": l = e.get("scenario") or e["request"]; stuck[(cv.scenarios.get(l) or cv.asked.get(l) or {"scenario": l})["scenario"], e["why"]].append(l)
    question(4, not query)
    if held and not now: ui.item(good(ui.YES), f"no unresolved contract failure; {ui.count(held, 'accepted one')} {'is' if held == 1 else 'are'} described {'below' if query else 'under question 5'}")
    elif not (now or weak or unseen or never or old or stale or dated or silent or unproven or lost or proposed or stuck): ui.say(f"    {good(ui.YES)} nothing is unresolved, outdated or never tested")
    first = not held or bool(now)
    def group(title):
        nonlocal first
        if not first: ui.say()
        first = False; ui.say(f"    {accent(title)}")
    if stuck:
        group(f"Problems to correct: test projects that can't be prepared ({len(stuck)})")
        for (fixture, why), where_ in stuck.items(): ui.failed(f"Test project {fixture}", bad("preparation failed"), f"{why} · needed by {', '.join(dict.fromkeys(where_))}", 6)
        ui.text("Until this is corrected, nothing tells whether these projects are still those of the recorded results.", 6, dim)
    if now:
        group(f"Unresolved: contracts with failures ({len({x[0] for x in now})})")
        for c, l, n, e in now:
            others = sum(m[0] for _, x, m in cv.contract(mine[c])[1] if x["state"] != "older") - n[0]
            ui.failed(mine[c][1], bad(f"failed in {n[1]} of {n[0] + n[1]} runs") + (warn(f", {n[1] - cv.unresolved(c, e)} accepted") if cv.accepted(c, e) else ""), f"{c} · in {l}: {names.NAME[l][0]}" + (f" · respected in {ui.count(others, 'other current run')}" if others else ""), 6)
        ui.text("No failure rate is accepted for a contract: each failure needs its own decision.", 6, dim)
    for title, some in (("Unresolved: requests below the target", [i for i in weak if cv.reliability(i) == "below"]), ("Limited evidence, with recorded misses", [i for i in weak if cv.reliability(i) != "below"])):
        if some: group(f"{title} ({len(some)})")
        if some and title.startswith("Limited"):
            rest = sum(cv.reliability(i) == "limited" for i in asked) - len(some)
            ui.text("Each went wrong at least once, and has too few runs to judge." + (f" The other {ui.count(rest, 'request')} with limited evidence {'has' if rest == 1 else 'have'} no recorded miss." if rest else ""), 6, dim)
        for i in some:
            for _, right, n in cv.trials(i)[0]:
                if right < n: ui.item(warn("!"), f"\"{cv.asked[i]['prompt']}\"", f"{right} of {n} correct, " + RATED[rating(right, n)][0](RATED[rating(right, n)][1]), i, 6)
    if unseen:
        group(f"Contracts never tested ({len(unseen)})")
        for c in unseen: ui.item(mark("untested"), c[1], note=c[0], indent=6)
    if never: group(f"Scenarios never tested ({len(never)})"); ids(never, info)
    if unproven or lost:
        group("Failed in results now outdated, not shown to be respected since")
        for c in dict.fromkeys(x[0] for x in unproven):
            seen = collections.defaultdict(lambda: [0, 0])  # scenario -> failed and judged runs, over the campaigns with failures
            for k, l, n, e in unproven:
                if k == c: seen[l][0] += n[1]; seen[l][1] += n[0] + n[1]
            ui.item(warn(ui.OLD), mine[c][1], note=f"{c} · in " + ", ".join(f"{l} ({x} of {y} runs)" for l, (x, y) in seen.items()), indent=6)
        for i in dict.fromkeys(i for i, _ in lost): ui.item(warn(ui.OLD), f"Request \"{cv.asked[i]['prompt']}\"", note=i, indent=6)
    if old: group(f"Contracts with only outdated results ({len(old)})"); ids([c[0] for c in old], info)
    if stale: group(f"Scenarios with only outdated results ({len(stale)})"); ids(stale, info)
    if dated: group(f"Requests with only outdated results ({len(dated)})"); ids(dated, info)
    if silent: group(f"Requests never tested ({len(silent)})"); ids(silent, info)
    for r in proposed:
        ui.say(); ui.text(f"Waiting for your decision: reuse {ui.count(len(r['scenarios']), 'scenario result')} of an earlier campaign. {effect(cv, r)}", 4, warn)
    if fine: ui.say(); ui.text(f"Also failed in some runs, but reached the target: {', '.join(fine)}. The rates are above.", 4, dim)
    if was or gone:
        ends = [(len(was) + len(gone) - len(again) - len(repeated) - len(unproven) - len(lost), "went well in later current runs"), (len(again) + len(repeated), "failed again in current runs"), (len(unproven) + len(lost), "not shown to go well since")]
        ui.say(); ui.text(f"History: {ui.count(len(was) + len(gone), 'result')} with failures, now outdated. Since then: " + ", ".join(f"{n} {what}" for n, what in ends if n) + ". --verbose lists them.", 4, dim)


def effect(cv, _):
    would = json.loads(json.dumps(cv.ev))
    for x in would["reuse"]: x["accepted"] = x["accepted"] or "proposal"
    then = Coverage(would, cv.root); moved = sum(cv.contract(c)[0] == "older" and then.contract(c)[0] == "reused" for c in cv.contracts)
    return f"Accepting every open proposal would make {ui.count(moved, 'outdated contract')} current."


def remarks(cv, some, verbose=False, indent=6, behind=None):
    """What the results that still apply don't show by themselves: graders or descriptions that changed, and what was never recorded. Notes, not warnings.
    `behind`: counted(), where it holds more than `some`."""
    now = [e for e in some if e["runs"] and e["state"] != "older"]; lack = cv.lacking(some); say = lambda x: ui.item("-", x, indent=indent)
    for k, what in (("regraded", "graded by an earlier version of the graders. The result stands; ./sage score shows what today's graders say"), ("rerouted", "obtained with other skill descriptions, so which skills load may differ now")):
        n = sum(e[k] for e in now)
        if n: say(f"{ui.count(n, 'current result')} {'was' if n == 1 else 'were'} {what}." + ("" if verbose else " --verbose names them."))
    lost = [e for e in behind or some if e["runs"] and e["state"] != "older" and e["project"] == "missing"]
    for why in dict.fromkeys(e["why"] for e in lost):
        them = [e.get("scenario") or e["request"] for e in lost if e["why"] == why]; n = len(them)
        say(f"{ui.count(n, 'current result')} {'was' if n == 1 else 'were'} obtained in a test project that can't be prepared on this computer, so a change to it or to its graders would not show: {', '.join(dict.fromkeys(them))}. {why}.")
    if lack:
        names = [KEPT[k] + (" (scenarios only)" if k == "descriptions" and any("request" in e for e in some) else "") for k in KEPT if any(k in no for _, no in lack)]; all_ = sum(bool(e["runs"]) for e in some)
        whom = f"any of the {all_} results" if len(lack) == all_ > 1 else f"{len(lack)} of {ui.count(all_, 'result')}"; what = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]
        say(f"Not recorded for {whom}: the {what}. Each counts as before, but a change to those would not show." + ("" if verbose else " --verbose names them, by campaign."))


# ---- ./sage coverage
PARTS = [("Contract", "the rule", "close an issue only if the human agrees"), ("Scenario", "the prepared situation", "implement #42, but the human refuses closure"), ("Run", "one agent execution", "Claude works through that situation"),
         ("Assertion", "the check of what happened", "is #42 still open?"), ("Evidence", "the recorded result", "the contract held"), ("Coverage", "how much still applies", "does that evidence still apply?")]


def concepts():
    """How the words of this report relate, with one example, in the few lines a first-time reader needs."""
    ui.say(); each = (ui.width() - 2) // len(PARTS)
    if ui.width() < 80: ui.facts(*((name, f"{what}: {example}") for name, what, example in PARTS), value=dim)
    else:
        line = ""
        for n, (name, *_) in enumerate(PARTS):
            back = "◀" if n == 0 else ""; line += bold(name) + (dim(" " + back + "─" * (each - len(name) - len(back) - 3) + "▶ ") if n < len(PARTS) - 1 else "")
        ui.say("  " + line)
        for n, paint in ((1, str), (2, dim)):
            cells = [textwrap.wrap(p[n], each - 2) for p in PARTS]
            if n == 2: ui.say()
            for k in range(max(map(len, cells))): ui.say("  " + paint("".join(f"{c[k] if k < len(c) else '':{each}}" for c in cells).rstrip()))
    ui.say(); ui.text("A contract is a promise the agent must respect. It can be tested in several scenarios, and one scenario can test several contracts.", 2, dim)


def accepted(cv, chosen):
    """Failures the owner accepted, one recorded run at a time."""
    found = [(c, l, n, e, x) for c in chosen for k, l, n, e in cv.broken() if k == c[0] for x in cv.accepted(k, e)]
    if found: ui.say(f"    {accent(f'Accepted limitations ({len(found)})')}")
    for c, l, n, e, x in found:
        ui.item(bad(ui.NO), c[1], warn("accepted") + f", failed in {n[1]} of {n[0] + n[1]} runs", f"{c[0]} · in {l}: {names.NAME[l][0]}", 6); ui.text(f"{x['reason']} Accepted by {x['accepted']}.", 8)
    if found: ui.text("Each decision covers that one recorded run. It stays counted as a failure, and a new one would be unresolved.", 6, dim)
    return found


def overview(cv, verbose):
    from runner import MODEL
    every = list(cv.asked); concepts(); tested(cv, None, cv.contracts, every); behaving(cv); reliable(cv, None, every); attention(cv, None, cv.contracts, every); question(5, True)
    if not accepted(cv, cv.contracts): ui.item("-", "Accepted failures: none.", indent=4)
    ui.say(); gaps = [f"{c[0]} in {l}" for c, l, s in pairs(cv, None, cv.contracts) if s not in CURRENT]
    if gaps: ui.say(f"    {accent(f'Combinations without current evidence ({len(gaps)})')}"); ids(gaps, info); ui.say()
    ui.say(f"    {accent('Coverage boundaries')}")
    for x in LIMITS: ui.item("-", "Not covered: " + x, indent=6)
    if any(v["model"] != MODEL for v in cv.ev["campaigns"].values()): ui.item(warn("!"), f"New experiments use {MODEL}. A result from another model says less about it.", indent=6)
    if cv.excluded(): ui.item("-", f"{ui.count(len(cv.excluded()), 'result')} kept on file but not counted, because the suite changed what it asks." + ("" if verbose else " --verbose names them, with the reasons."), indent=6)
    remarks(cv, results(cv), verbose)
    if verbose: classes(cv, None, cv.contracts, every); history(cv, cv.set_aside())
    else:
        again = max(cv.scenarios, key=lambda l: STATES.index(cv.scenario(l)) if cv.scenario(l) not in CURRENT else 0)
        ui.say(); ui.commands(("./sage coverage implement-it", "one skill"), ("./sage coverage implement-it --verbose", "every result behind it"), ("./sage coverage --verbose", "campaigns, audit notes and every skill"),
                              (f"./sage run {again}", "test a situation again, on your account", "ai")); ui.say()


# ---- ./sage coverage QUERY
def limits(cv, chosen):
    if any(cv.accepted(c, e) for c, _, _, e in cv.broken() if c in {x[0] for x in chosen}): question(5, False); accepted(cv, chosen)


def summary(cv, query, chosen, asked):
    tested(cv, query, chosen, asked); skill = query in SKILL_NAMES; owner = None; hurt = {(c, l) for c, l, *_ in cv.broken()}; failed = {c for c, _ in hurt}
    for c in chosen:
        if cv.owner(c) != owner: owner = cv.owner(c); ui.section(owner); ui.say()
        s, best = cv.contract(c)[0], cv.within(c)
        n = collections.Counter(ui.ANSI.sub("", brief(k)) for k in best.values())
        result(s, c[0] in failed, c[1], brief(s) + failing(cv, c[0]), f"{c[0]} · " + (f"{ui.count(len(best), 'scenario')}: " + ", ".join(f"{v} {k}" for k, v in n.items()) if len(best) > 1 else next(iter(best))))
        if not skill:  # few enough to name
            for l, k in best.items(): x = (c[0], l) in hurt; ui.item(bad(ui.NO) if x else mark(k), f"{names.NAME[l][0]} ({l})", brief(k) + failing(cv, c[0], l), indent=8, paint=lambda t, x=x: ui.named(t, bad if x else str))
    reliable(cv, query, asked); attention(cv, query, chosen, asked); limits(cv, chosen); ui.say(); remarks(cv, results(cv, query, chosen, asked), indent=2, behind=counted(cv, query, chosen, asked))
    ui.say(); ui.commands((f"./sage coverage {query} --verbose", "every result, version and audit note"), (f"./sage list {query}" if chosen else "./sage list activation", "its scenarios" if chosen else "the requests"),
                          (f"./sage run {query}" if chosen else f"./sage activation {' '.join(asked[:1])}", "test it again, on your account", "ai")); ui.say()


# ---- --verbose: the evidence itself
def notes(e, verdict, c=None):
    return list(dict.fromkeys(a["note"] for a in e["audit"] if a["verdict"] == verdict and a.get("contract") == c))


def classes(cv, query, chosen, asked):
    """The exact state behind each `current`, and what the states mean."""
    ui.section("How the evidence is classified", "By the best result of each contract, scenario, request and handoff."); ui.say()
    line = lambda name, states: [name, str(len(states)), *(number(states.count(s), PAINT[s]) for s in STATES)]
    rows = [line(k, states) for k, states in kinds(cv, query, chosen, asked)]
    if not query: rows += [line(o, [cv.contract(c)[0] for c in cv.contracts if cv.owner(c) == o]) for o in dict.fromkeys(cv.owner(c) for c in cv.contracts)]
    table(["", "Total", *(word(s).capitalize() for s in STATES)], rows); ui.say()
    for k, what in MEANING.items(): ui.text(f"{word(k):13} {what}", 2, dim, 14)


def history(cv, aside):
    ui.section("Handoffs", "One skill passing work to another."); ui.say()
    for a, b, when, where, limit in HANDOFFS:
        s = handoff(cv, where); ui.item(mark(s), f"{a} → {b}: {when}", PAINT[s](word(s)), ", ".join(where) + (f" · {limit}" if limit else ""))
    was, gone = cv.broken(older=True), asks(cv, cv.asked, True)
    if was or gone:
        ui.section("Failures in outdated results, and what is known since"); ui.say()
        for c, l, n, e in was:
            held = later(cv, c, l, e); ui.item(warn(ui.OLD), f"{c}: {n[1]} of {n[0] + n[1]} runs of {l}, {e['campaign']}; " + (f"held in {held} later runs of it" if held else "not tested since in that situation"))
        for i, e in gone:
            held = sum(x["as_expected"] for x in cv.requests[i] if x["state"] != "older" and not x["unexpected"])
            ui.item(warn(ui.OLD), f"request {i}: {e['unexpected']} of {len(e['runs'])}, {e['campaign']}; " + (f"as expected in {held} later runs" if held else "not tested since"))
    for again, name, about in ((False, "Runs that count for nothing", "Discarded, or ended without an answer."),
                               (True, "New grades that count for nothing", "These runs were graded again and only the new grade was set aside. Their earlier results stay as they were.")):
        those = [a for e, a in aside if bool(e.get("again")) == again]
        if those: ui.section(name, about); ui.say()
        for a in those: ui.item("-", f"{a['run']}, {a['verdict']}: {a['note']}")
    if cv.excluded():
        ui.section("Results kept but not counted", "The suite no longer asks what these runs answered."); ui.say()
        for x in cv.excluded(): ui.item("-", f"{x['run']}: {x['result']}; {x['reason']}" + (f". {x['note']}" if x.get("note") else ""))
    ui.section("Campaigns", f"A result now also records its {', '.join(KEPT.values())}. Campaigns that lack some of it say so; activation requests always kept their routing."); ui.say()
    lack, size = collections.defaultdict(list), collections.Counter(e["campaign"] for e in results(cv) if e["runs"])
    for e, no in cv.lacking(): lack[e["campaign"]].append(no)
    def unkept(n):
        gone = [KEPT[k] for k in KEPT if any(k in no for no in lack[n])]
        return "" if not gone else f" · not recorded{'' if len(lack[n]) == size[n] else f' for {len(lack[n])} of {size[n]} results'}: {', '.join(gone)}"
    for n, v in cv.ev["campaigns"].items():
        com = cv.ev["builds"][v["build"]]["commit"]
        ui.item("-", n, v["date"], f"{v['model']} · Claude Code {v['runtime']} · " + (f"commit {com.split()[0]}" if com else "test build, never committed") + (" · selected results only" if v.get("partial") else "") + unkept(n))


def details(cv, query, chosen, asked):
    if query: tested(cv, query, chosen, asked); classes(cv, query, chosen, asked)
    owner, observed, failed = None, [], {c for c, *_ in cv.broken()}
    for c in chosen:
        if cv.owner(c) != owner: owner = cv.owner(c); ui.section(owner)
        s, rows = cv.contract(c); hurt = c[0] in failed; ui.say(); result(s, hurt, c[1], PAINT[s](word(s)) + failing(cv, c[0]), f"{c[0]} · rule: {c[2]}")
        for l in c[3]:
            mine = [(e, n) for m, e, n in rows if m == l]; ui.item("•" if mine else mark("untested"), f"{names.NAME[l][0]} ({l})", "" if mine else PAINT["untested"](word("untested")), indent=6, paint=ui.named)
            for e, n in mine:
                held = f"held in {n[0]} of {n[0] + n[1]} runs" if n[0] + n[1] else "never reached"
                result(e["state"], n[1] and e["state"] != "older", f"{word(e['state'])}, {held}, {e['campaign']}", bad(f"failed in {n[1]}") if n[1] else "", "; ".join(x for x in ("changed since: " + ", ".join(SAYS.get(f, f) + (" (uncertain that the runs were shown it)" if f in e.get("uncertain", []) else "") for f in e["changed"]) if e["changed"] else "", beside(e)) if x), 8)
                for x in (notes(e, "broken", c[0]) if n[1] else []) + notes(e, "passed", c[0]) + notes(e, "unreached", c[0]): ui.text(x, 12, dim)
                for x in cv.accepted(c[0], e): ui.text(f"Accepted for {x['run']} only, by {x['accepted']}: {x['reason']}", 12, warn)
        shown = [(l, a["note"]) for l in c[3] for e in cv.runs.get(l, []) for a in e["audit"] if a["verdict"] == "note"]
        observed += [x for x in shown if x not in observed]
    if observed:
        ui.section("Noticed while reading the runs", "Not judged."); ui.say()
        for l, x in observed: ui.item("-", f"{l}: {x}")
    if asked: ui.section("Activation requests"); ui.say()
    for i in asked:
        s, l, k = cv.asked[i], cv.requests.get(i, []), cv.scenario(i)
        want = f"not {s['avoid'][0]}" if s.get("avoid") else ", ".join(s.get("targets") or s["expect"]) or "no skill"
        result(k, bool(asks(cv, [i], False)), f"\"{s['prompt']}\" → {want}", PAINT[k](word(k)), i)
        for e in l:
            result(e["state"], e["unexpected"] and e["state"] != "older", f"{word(e['state'])}, {e['as_expected']} of {len(e['runs'])} as expected, {e['campaign']}", bad(f"unexpected in {e['unexpected']}") if e["unexpected"] else "", "; ".join(x for x in ("changed since: " + ", ".join(SAYS[f] for f in e["changed"]) if e["changed"] else "", beside(e)) if x), 8)
            for x in notes(e, "broken"): ui.text(x, 12, dim)
        for x in cv.excluded(i): ui.text(f"not counted: {x['run']}, {x['result']}; {x['reason']}", 8, dim)
    reuse = [r for r in cv.ev["reuse"] if any(l in r["scenarios"] for c in chosen for l in c[3])]
    if reuse:
        ui.section("Reusing earlier results"); ui.say()
        for r in reuse: ui.item("-", f"{r['campaign']}: {r['reason']} " + (f"Accepted by {r['accepted']}." if r["accepted"] else "Proposed, not accepted."), note=", ".join(r["scenarios"]))
    if query: reliable(cv, query, asked); attention(cv, query, chosen, asked); limits(cv, chosen); ui.say(); remarks(cv, results(cv, query, chosen, asked), True, 2, counted(cv, query, chosen, asked))
    ui.say()

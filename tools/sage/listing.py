"""What `./sage list` prints: the scenarios by the skill whose work they are, and the everyday requests of `./sage activation`."""
import activation, catalog, contracts, names, ui
from paths import SKILL_NAMES
from runner import MODEL


def tested(l):
    """The contracts a scenario tests, by the skill that owns each."""
    out = {}
    for c in contracts.C:
        if l in c[3]: out.setdefault({"shared": "shared project rules", "all": "the whole milestone"}.get(c[2].split("/")[0], c[2].split("/")[0]), []).append(c)
    return out


def scenarios(labels, queries, verbose=False):
    ui.title("list" + "".join(f" {q}" for q in queries), "deterministic", about="Situations we can put an AI agent in, to see whether the skills keep their promises. Listing them calls no AI model.")
    for (skill, topic), group in names.NAMES.items():
        mine = [l for l in group if l in labels]
        if not mine: continue
        ui.section(f"{skill} · {topic}"); ui.say()
        for l in mine:
            name, what = group[l]; by = tested(l); n = sum(map(len, by.values())); others = [s for s in by if s != skill and s in SKILL_NAMES]
            ui.item("•", name, ui.info(l), what + ("" if verbose else f" · {ui.count(n, 'contract')}".replace(" ", "\u00a0").replace("\u00a0", " ", 1) + (f", shared with {', '.join(others)}" if others else "")), 2)
            if verbose: detail(l, by)
    if not verbose: ui.say()
    ui.text(f"{ui.count(len(labels), 'scenario')}. The name on the right selects one; a skill, a contract or a group selects several.")
    ui.text("Groups: " + ", ".join(catalog.GROUPS) + ".", paint=ui.dim); ui.say()
    first = next(l for g in names.NAMES.values() for l in g if l in labels); q = queries[0] if queries else first
    ui.commands(*([] if verbose else [(f"./sage list {' '.join(queries) or first} --verbose", "the contracts each one tests")]), ("./sage list activation", "everyday requests, and the skills they load"),
                (f"./sage run {q} --preflight", "build its test projects, no AI"), (f"./sage run {first}", f"run one with {MODEL}, on your account", "ai")); ui.say()
    return 0


def detail(l, by):
    s = catalog.ALL[l]; first = " ".join(s["prompt"].split())
    ui.say(); ui.facts(("Request", first if len(first) < 200 else first[:200] + "…"), ("Project", s["scenario"]), ("Sessions", str(len(s["sessions"])) if s.get("sessions") else ""),
                       ("Human", "says nothing more" if s.get("human") == "none" or s.get("followups") == [] else "answers from a script"),
                       ("Planning", f"modeled at ${s['cost_est']}, an estimate used to stay under the usage limits"), indent=6)
    for owner, cs in by.items():
        ui.say(); ui.say(f"      {ui.bold(owner)}")
        for c in cs: ui.item("-", c[1], note=f"{c[0]} · {c[2]}", indent=6)
    ui.say()


def requests(verbose=False):
    ui.title("list activation", "deterministic", about="Everyday requests, and the skills each should load. Listing them calls no AI model.")
    groups = {}
    for i, s in activation.ALL.items():
        groups.setdefault("No skill needed" if s["mode"] == "end" else "Look-alikes: a skill that should stay out" if s.get("avoid") else (s.get("targets") or s["expect"])[0], []).append((i, s))
    for g, rows in groups.items():
        ui.section(g); ui.say()
        for i, s in rows:
            also = s.get("targets", [])[1:]; note = [f"not {s['avoid'][0]}"] if s.get("avoid") else [f"with {', '.join(also)}"] if also else []
            if s.get("before"): note.append(f"after \"{s['before'][0]}\"")
            if verbose: note.append(f"project {s['scenario']}, judged by: {s['mode']}, modeled at ${s['est']}")
            ui.item("•", f"\"{s['prompt']}\"", ui.info(i), " · ".join(note), 2)
    ui.say(); ui.commands(("./sage activation --preflight", "build their test projects, no AI"), ("./sage activation start c-typo", f"try some with {MODEL}, on your account", "ai")); ui.say()
    return 0

"""`./sage help` and `./sage help COMMAND`. Printing help never starts anything."""
import ui
from runner import LIMITS, MODEL

FIVE, SEVEN = (f"{LIMITS[k]:.0%}" for k in ("five_hour", "seven_day"))
QUERY = ("QUERY", "a scenario (multi), a contract (closure-decided), a skill (plan-it) or a group (waves); several can be combined")
SKILLS = ("--skills NAME", "the skills to test: a stored snapshot or a Git ref (default: the working tree). Sage says first whether they are those of the working tree")
N = ("--n A B", "repetitions A to B (default 1 1); running 1 3 after 1 1 adds two")
DRY = ("--preflight", "only build and check the test projects; no AI model is called")
# command: (what it does, usage, options, examples, what else to know)
COMMANDS = {
    "check": ("the health of the skills, Sage and the scenarios", "./sage check [engine|suite] [--quick] [--verbose]",
              [("engine", "only the tests of Sage itself"), ("suite", "only the skills, contracts, recorded evidence, scenarios, test projects and scorers"),
               ("--quick", "only the suite's checks on the skills, contracts and recorded evidence: seconds, not minutes"), ("--verbose, -v", "every case")],
              [("./sage check", "on the final content, before an issue is delivered"), ("./sage check engine", "while you change Sage"), ("./sage check suite", "while you change the skills or their tests"),
               ("./sage check --verbose", "every case, and what a pass means")],
              "Exit status: 0 when every check you asked for ran and passed, also for one part or --quick; 1 when a check failed, or the command was refused; 2 when none failed but one could not run, for example without PHP; 130 when you stop it. "
              "One part never stands for the complete check. A result is reused while the content it checked is unchanged. It tests the skills' files, the tool, the test projects and the scorers. Where an agent is needed, a script plays it. It cannot show how an AI agent behaves."),
    "list": ("find a scenario, contract by contract if you like", "./sage list [QUERY...|activation] [--verbose]",
             [QUERY, ("activation", "the everyday requests of ./sage activation instead"), ("--verbose, -v", "every contract, the request and the test project of each scenario")],
             [("./sage list", "all of them"), ("./sage list implement-it", "one skill, with the scenarios it shares"), ("./sage list closure-decided", "the scenarios that test one contract"), ("./sage list activation", "everyday requests")], ""),
    "coverage": ("what agents were tested on, and whether it still applies", "./sage coverage [SKILL|CONTRACT|SCENARIO|REQUEST] [--verbose]",
                 [("--verbose, -v", "every result, version, campaign and audit note")],
                 [("./sage coverage", "everything, in short"), ("./sage coverage implement-it", "one skill"), ("./sage coverage closure-decided", "one contract"), ("./sage coverage implement-it --verbose", "the evidence itself")],
                 "It reads tests/evidence.json. Whether a result still applies and whether the agent respected the contract are two separate answers."),
    "run": ("put an agent in one or more scenarios", "./sage run QUERY... [options]",
            [QUERY, N, SKILLS, ("--exp NAME", "name of the experiment, and of its folder (default: targeted)"), ("--parallel N", "runs at the same time (default 3)"), DRY],
            [("./sage run trailer-convention", "a contract: all its scenarios"), ("./sage run closure-declined", "one scenario"), ("./sage run plan-it --n 1 3", "a skill, three times"), ("./sage run milestone --preflight", "no AI: only check the test projects")],
            f"It uses {MODEL} on your account, waits at {FIVE} of the 5-hour and {SEVEN} of the weekly usage limit, and skips runs that already exist."),
    "activation": ("see which skills everyday requests load", "./sage activation [REQUEST...] [options]",
                   [("REQUEST", "names from ./sage list activation (default: all)"), N, SKILLS, ("--exp NAME", "name of the experiment (default: activation)"), DRY],
                   [("./sage activation start c-typo", "two requests"), ("./sage activation --preflight", "no AI: only build the test projects")],
                   "A session stops as soon as its question is settled. Requests on the Laravel project need LARAVEL_BOOST_SKILLS."),
    "compare": ("the same scenarios on two versions of the skills", "./sage compare BASE CANDIDATE QUERY... [options]",
                [("BASE, CANDIDATE", "stored snapshots or Git refs"), QUERY, N, ("--exp NAME", "name of the experiment (default: targeted)"), ("--parallel N", "runs at the same time (default 3)"), DRY],
                [("./sage compare v2.6.6 HEAD multi --n 1 5", "five runs of each version")], "Agents don't act the same way each time, so repeat the runs before you conclude."),
    "resume": ("continue an interrupted experiment", "./sage resume [EXPERIMENT]", [("EXPERIMENT", "its name (default: targeted)")], [("./sage resume targeted", "")],
               "It skips every run whose folder exists. A run that was cut short has a folder and no result, so it is skipped too. Keep that folder, which may be the only copy, and run the scenario again in a fresh experiment: ./sage run QUERY --skills SNAPSHOT --exp NEW-NAME."),
    "score": ("score finished runs again", "./sage score RUN_FOLDER...", [], [("./sage score ~/.agentic-engineering-tests/runs/targeted/SNAPSHOT/multi-1", "")], "Use it after a scorer changed. The stored score is replaced; the run is not."),
    "report": ("contract results of an experiment", "./sage report EXPERIMENT [SKILLS]", [("SKILLS", "one version only")], [("./sage report targeted", "")],
               "A flag is a question, not a verdict: read the run's transcript before you call it a defect."),
    "affected": ("stored runs a change to the skills puts in question", "./sage affected SNAPSHOT [REF]", [("REF", "the version to compare with (default: the working tree)")], [("./sage affected SNAPSHOT", "")], ""),
    "record": ("add audited results to tests/evidence.json", "./sage record EXPERIMENT... --skills SNAPSHOT --name NAME [options]",
               [("--skills SNAPSHOT", "the version the runs used"), ("--name NAME", "a new name for these results"), ("--audit FILE", "your verdict on each flag and unfinished run"), ("--only ID,ID", "only these scenarios or requests")],
               [("./sage record handoff --skills SNAPSHOT --name \"Plan handoff\" --audit audit.json", "")], "It refuses while a flag has no verdict, and a session that is already recorded under another name. It never replaces an earlier result. See \"Recording a result\" in tests/README.md."),
}
GROUPS = [("Inspect & Validate", "deterministic", "", ["check", "list", "coverage"]), ("Experiment", "live", f"Real {MODEL} sessions on your account. With --preflight, no AI.", ["run", "activation", "compare", "resume"]),
          ("Analyze Results", "deterministic", "They read runs that already finished.", ["score", "report", "affected"]), ("Preserve Evidence", "writes", "No AI. It changes tests/evidence.json.", ["record"])]
KIND = {c: k for _, k, _, cs in GROUPS for c in cs}


def main():
    ui.say(); ui.say(f"  {ui.bold('Sage')}"); ui.text("Tests the Agentic Engineering skills: whether they fit together, and what AI agents do with them.", paint=ui.dim)
    ui.say(); ui.say(f"  {ui.bold('Usage')}  {ui.info('./sage COMMAND [options]')}")
    for name, kind, about, cs in GROUPS:
        ui.say(); ui.say(f"  {ui.heading(name)}  {ui.label(kind)}"); ui.text(about, paint=ui.explain) if about else None; ui.say()
        for c in cs: ui.text(f"{c:11} {COMMANDS[c][0]}", 4, lambda l: ui.info(l[:11]) + ui.dim(l[11:]) if l[:1].strip() else ui.dim(l), 12)
    ui.section("Start here"); ui.say()
    ui.commands(("./sage check", "is everything in order?"), ("./sage check --verbose", "every case"), ("./sage list implement-it", "a skill's scenarios"), ("./sage list closure-decided", "a contract's scenarios"),
                ("./sage coverage", "what agents were tested on"), ("./sage coverage implement-it", "the same for one skill"), ("./sage run closure-declined --preflight", "check a scenario's test project"),
                ("./sage run closure-declined", "one scenario", "ai"), ("./sage run closure-decided", "a contract", "ai"), ("./sage run implement-it", "a whole skill", "ai"))
    ui.section("Good to know"); ui.say()
    ui.item("-", "--preflight builds and checks the test projects without calling an AI model, also on run, compare and activation.", paint=ui.explain)
    ui.item("-", "./sage help COMMAND, or ./sage COMMAND --help, explains one command. Help never starts anything.", paint=ui.explain)
    ui.item("-", "Environment: AE_TEST_HOME (where runs, snapshots and logs go), AE_LIMIT_5H and AE_LIMIT_7D (usage limits, 0 to 1), NO_COLOR.", paint=ui.explain)
    ui.say(); return 0


def command(c):
    what, usage, options, examples, more = COMMANDS[c]; dry = any(o == DRY for o in options)
    ui.title(c, KIND[c], MODEL if KIND[c] == "live" else "", what[0].upper() + what[1:] + ".")
    ui.say(); ui.text(usage, 2, ui.info, 4)
    if options:
        ui.section("Options"); ui.say(); ui.facts(*options, indent=4, key=ui.info, value=ui.explain)
    ui.section("Examples"); ui.say(); ui.commands(*[(e, w, *(["ai"] if KIND[c] == "live" and "--preflight" not in e else [])) for e, w in examples])
    if more or dry: ui.say()
    if more: ui.text(more, paint=ui.explain)
    if dry: ui.text("--preflight builds and checks the test projects without calling an AI model.", paint=ui.explain)
    ui.say(); return 0

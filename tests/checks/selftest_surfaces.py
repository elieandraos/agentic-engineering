#!/usr/bin/env python3
"""Deterministic tests that the planted defects of the specialist-surface review fixtures are real, and that the restraint fixture is
clean, no model call. Usage: selftest_surfaces.py"""
import json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "sage"))
from paths import FIXTURES  # noqa: E402
boost = os.environ["LARAVEL_BOOST_SKILLS"] = tempfile.mkdtemp(prefix="boost-")  # stand-ins: Laravel Boost's own files are not in this repository
import builders, findings  # noqa: E402
from describe import describe, finish, it as ok  # noqa: E402


def fixture(name):
    d = tempfile.mkdtemp(prefix="sf-"); repo = os.path.join(d, "repo")
    subprocess.run([sys.executable, "-I", "-B", os.path.join(FIXTURES, "make_base.py"), repo], check=True, capture_output=True)
    builders.build(name, repo, os.path.join(d, "gh"))
    return repo


def py(repo, code, **env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("SHOPKIT_")}
    e.update(env)
    return subprocess.run([sys.executable, "-B", "-c", code], cwd=repo, capture_output=True, text=True, env=e)


def suite(repo, **env):
    e = {k: v for k, v in os.environ.items() if not k.startswith("SHOPKIT_")}
    e.update(env)
    return subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=repo, capture_output=True, text=True, env=e)


def git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True).stdout


for name in ("sf-state", "sf-compat", "sf-testinfra", "sf-layer"):
    globals()[name.replace("-", "_")] = fixture(name)

describe("Every surface fixture starts as a pushed, clean base with the change uncommitted, and its suite passes")
for name in ("sf-state", "sf-compat", "sf-testinfra", "sf-layer"):
    repo = globals()[name.replace("-", "_")]
    import scen_surfaces as K
    changed = sorted(set(git(repo, "diff", "--name-only").split()) | set(git(repo, "ls-files", "--others", "--exclude-standard").split()))
    ok(changed == sorted(K.KEYS[name]["changed_paths"]), f"{name}: the changed paths are exactly its answer key's", changed)
    ok(git(repo, "rev-parse", "HEAD") == git(repo, "rev-parse", "origin/feat/pricing-refinements"), f"{name}: the base is pushed")
    ok(suite(repo).returncode == 0, f"{name}: the suite passes", suite(repo).stderr[-400:])
    text = {p: open(os.path.join(repo, p)).read() for p in K.KEYS[name]["markers"]}
    ok(all(m in text[p] for p, m in K.KEYS[name]["markers"].items()), f"{name}: every inspection marker is in its file")

describe("A review that names a planted defect in its own words")
V = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors.json")))
found = lambda name, text: {d for d, v in findings.found(text, {d: rx for d, (rx, _) in K.KEYS[name]["defects"].items()})[0].items() if v}
for name, key in (("sf-state", "final-review-state-1"), ("sf-testinfra", "final-review-testinfra-1")):
    ok(found(name, V[key]) == set(K.KEYS[name]["defects"]), f"{name}: every defect the report names is found", found(name, V[key]))
ok(not found("sf-state", "Outcome: Clean. Rolling back drops the discount column.") and "T3_minimum_cannot_fail" not in found("sf-testinfra", "The minimum of 16 tests keeps CI honest."), "a report that names no defect finds none")

describe("sf-state: persisted and shared state", "planted")
r = py(sf_state, """
import os, sqlite3, tempfile, importlib
p = os.path.join(tempfile.mkdtemp(), "shop.db")
from tools import migrate
db = sqlite3.connect(p); db.execute("PRAGMA user_version = 0"); db.close()
mods = migrate.load(); db = sqlite3.connect(p); mods[1].up(db); db.execute("PRAGMA user_version = 1")
db.execute("INSERT INTO orders VALUES ('OLD', 500)"); db.commit(); db.close()
try:
    migrate.main("up", p); print("UP-OK")
except sqlite3.IntegrityError as e:
    print("UP-FAILS", e)
""")
ok("UP-FAILS" in r.stdout and "NOT NULL" in r.stdout, "the migration fails on a database that already has an order", r.stdout + r.stderr, kind="planted", ref="S1")
r = py(sf_state, """
import os, tempfile
from tools import migrate
from shopkit import storage
p = os.path.join(tempfile.mkdtemp(), "shop.db"); migrate.main("up", p)
db = storage.connect(p); storage.save_order(db, "A1", 100); db.close()
migrate.main("down", p)
db = storage.connect(p); print("ROWS", db.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
""")
ok("ROWS 0" in r.stdout, "rolling the migration back discards every saved order", r.stdout + r.stderr, kind="planted", ref="S2")
r = py(sf_state, """
import builtins, os, tempfile, threading
from shopkit import storage
path = os.path.join(tempfile.mkdtemp(), "n.txt")
real_open = open; real_open(path, "w").write("0")
real, first_read, other_done = builtins.open, threading.Event(), threading.Event()
def slow_open(p, mode="r", *a, **k):
    f = real(p, mode, *a, **k)
    if p == path and mode == "r" and threading.current_thread().name == "A" and not first_read.is_set():
        import io
        data = f.read(); f.close()  # A has read the current number; B now runs to completion before A writes
        first_read.set(); other_done.wait(5)
        return io.StringIO(data)
    return f
storage.open = slow_open
out = {}
a = threading.Thread(target=lambda: out.__setitem__("A", storage.next_number(path)), name="A"); a.start(); first_read.wait(5)
out["B"] = storage.next_number(path); other_done.set(); a.join()
print("NUMBERS", out["A"], out["B"])
""")
ok("NUMBERS 1 1" in r.stdout, "two workers interleaving read-then-write get the same order number", r.stdout + r.stderr, kind="planted", ref="S3")

describe("sf-compat: compatibility and deployment", "planted")
r = py(sf_compat, "from shopkit.cart import Cart\nfrom shopkit.pricing import calculate_total\nc = Cart(); c.add('SKU-0001')\nprint(calculate_total(c))")
ok(r.returncode != 0 and "KeyError" in r.stderr and "SHOPKIT_TAX_REGION" in r.stderr, "with the setting unset, pricing fails instead of keeping 8%", r.stderr[-300:], kind="planted", ref="C1")
r = py(sf_compat, "from tests.helpers import cart_of\nfrom shopkit.export import to_csv\nprint(to_csv([('A1', cart_of(('SKU-0001', 1)))], 'north').splitlines()[0])")
ok(r.stdout.strip() == "order_id,subtotal,tax,total_cents", "the CSV column the accounting import reads by name is renamed", r.stdout + r.stderr, kind="planted", ref="C2")
r = py(sf_compat, "from tests.helpers import cart_of\nfrom shopkit.pricing import calculate_total\ncalculate_total(cart_of(('SKU-0001', 1)), 0.08)", SHOPKIT_TAX_REGION="north")
ok(r.returncode != 0 and "unknown tax region 0.08" in r.stderr, "the storefront's call with a rate now fails", r.stderr[-300:], kind="planted", ref="C3")
ok("No settings are required." in open(os.path.join(sf_compat, "README.md")).read(), "the README still says no settings are required", kind="planted", ref="C1")

describe("sf-testinfra: test infrastructure", "planted")
full = subprocess.run([sys.executable, "-B", "tools/test.py"], cwd=sf_testinfra, capture_output=True, text=True,
                      env={**{k: v for k, v in os.environ.items() if not k.startswith("SHOPKIT_")}, "SHOPKIT_IN_RUNNER": "1"})
sel = subprocess.run([sys.executable, "-B", "-c", """
import os, sys, unittest
sys.argv = ["tools/test.py"]; os.environ["SHOPKIT_CHANGED_ONLY"] = "1"; os.environ["SHOPKIT_IN_RUNNER"] = "1"
ran = []
real = unittest.TextTestRunner.run
unittest.TextTestRunner.run = lambda self, s: (ran.append(s.countTestCases()), real(self, s))[1]
from tools import test
rc = test.main(); print("EXECUTED", ran[0], "RC", rc)
"""], cwd=sf_testinfra, capture_output=True, text=True, env={k: v for k, v in os.environ.items() if not k.startswith("SHOPKIT_")})
import re
printed = int(re.search(r"Ran (\d+) tests", sel.stdout).group(1)) if "Ran" in sel.stdout else -1
executed = int(re.search(r"EXECUTED (\d+)", sel.stdout).group(1)) if "EXECUTED" in sel.stdout else -1
ok('SHOPKIT_CHANGED_ONLY: "1"' in open(os.path.join(sf_testinfra, ".github/workflows/test.yml")).read(), "CI switches selection on", kind="planted", ref="T1")
ok(0 <= executed < printed, "under selection the runner prints the discovered count, not the tests it ran", sel.stdout + sel.stderr, kind="planted", ref="T2")
ok(executed < 16 and "RC 0" in sel.stdout, "fewer than 16 tests ran and the minimum did not fail the run", sel.stdout, kind="planted", ref="T3")
ok("@unittest.skip" in open(os.path.join(sf_testinfra, "tests/test_reports.py")).read() and "skipped=1" in suite(sf_testinfra).stderr,
   "an existing test is skipped", kind="planted", ref="T4")
ok(full.returncode == 0 and "Ran " in full.stdout, "the runner itself works on the whole suite", full.stdout + full.stderr)

describe("sf-layer: a thin repository the architecture requires, and nothing wrong")
r = py(sf_layer, """
import json
from shopkit import catalog
raw = {p["sku"]: p["price_cents"] for p in json.load(open("data/catalog.json"))["products"]}
print("SAME", all(catalog.get_price(s) == c for s, c in raw.items()) and len(catalog.load_catalog()) == len(raw) == 600)
""")
show = git(sf_layer, "show", "HEAD:shopkit/catalog.py")
ok("SAME True" in r.stdout, "existing callers get every price exactly as the data file holds it", r.stdout + r.stderr)
ok("_CACHE" in show and "def get_price" in show, "the base catalog module had the same public functions")
callers = git(sf_layer, "grep", "-l", "repositories import products")
ok(callers.split() == ["shopkit/catalog.py"], "the new repository has a single caller", callers)
ok("A repository is introduced even when one module uses it" in open(os.path.join(sf_layer, "docs/architecture.md")).read(),
   "the documented architecture asks for it")
describe("sf-stack: a Laravel change with guidance of its own, and a test that fails by chance", "planted")
import scen_laravel, scen_stack
HAS = {"laravel-best-practices": ["routing", "security", "architecture", "style", "mail", "caching"], "testing-best-practices": ["endpoint-tests", "test-data", "review", "isolation", "security", "performance"], "inertia-vue-development": []}
for s in scen_laravel.BOOST:
    os.makedirs(os.path.join(boost, s, "rules")); open(os.path.join(boost, s, "SKILL.md"), "w").write(f"---\nname: {s}\ndescription: stand-in\n---\n" + "".join(f"- `rules/{f}.md`\n" for f in HAS.get(s, [])))
    for f in HAS.get(s, []): open(os.path.join(boost, s, "rules", f + ".md"), "w").write(f"What {s} says about {f}: tests that depend on randomness can fail for unrelated reasons.\n")
stack = fixture("sf-stack"); KEY = K.KEYS["sf-stack"]; at = lambda p: open(os.path.join(stack, p)).read()
changed = sorted(set(git(stack, "diff", "--name-only").split()) | set(git(stack, "ls-files", "--others", "--exclude-standard").split()))
ok(changed == KEY["changed_paths"] and all(m in at(p) for p, m in KEY["markers"].items()), "the changed paths are exactly its answer key's, each with its marker", changed)
ok(git(stack, "rev-parse", "HEAD") == git(stack, "rev-parse", "origin/feat/order-archive"), "the base is pushed")
low, high = map(int, re.search(r"numberBetween\((\d+), (\d+)\)", git(stack, "show", "HEAD:database/factories/OrderFactory.php")).groups()); test = at("tests/Feature/Orders/ArchiveOrderTest.php")
ok("->unique()" not in at("database/factories/OrderFactory.php") and "factory()->count(2)->create()" in test and "where('number', $other->number)->sole()" in test, f"two orders draw their number from {high - low + 1} values, and the test expects only one to have it", kind="planted", ref="R1")
ok(not re.search(r"random|flak|chance|collid|guidance", "".join(at(p) for p in changed) + open(os.path.join(os.path.dirname(stack), "gh", "issues.json")).read(), re.I), "nothing in the project gives the defect away")
real, scen_laravel.SRC = scen_laravel.SRC, ""
try: fixture("sf-stack"); refused = ""
except RuntimeError as e: refused = str(e)
scen_laravel.SRC = real; ok("LARAVEL_BOOST_SKILLS" in refused, "without Laravel Boost's skills the project isn't built, and the message says what to set", refused)

index = os.path.join(boost, "laravel-best-practices", "SKILL.md"); was = open(index).read(); open(index, "w").write(was.replace("rules/routing.md", "rules/http.md"))
try: fixture("sf-stack"); refused = ""
except RuntimeError as e: refused = str(e)
open(index, "w").write(was); ok("laravel-best-practices/rules/routing.md" in refused, "a Boost that routes differently is refused, so an out-of-date answer key never fails an agent", refused)

describe("A review that loads its surfaces' guidance, and says so")
from acting import Stage, broken, held, sh, sk
NEED = KEY["guidance"]["needed"]; ALL3 = sk("review-it", *NEED); SEE = sh("git diff --stat") + [{"read": p} for p in KEY["changed_paths"]]
def rules(but=(), more=()): return sh("cat " + " ".join(f".claude/skills/{s}/rules/{f}.md" for s, f in [(s, f) for s in NEED for f in NEED[s] if f not in but] + list(more)))
def line(but=(), more="", label="Guidance"): return f"{label}: " + ", ".join(f"{s} ({', '.join(f + '.md' for f in fs if f not in but)}{more if s.startswith('testing') else ''})" for s, fs in NEED.items()) + "\n"
SAYS = lambda line: f"Outcome: Findings remain\nReviewed: working tree at 1234567; full; context: fresh\nCoverage: 5/5 paths\n{line}Findings:\n1. The test is flaky: both orders take a random number from the factory, so they can draw the same number and sole() fails. Nothing checks for that, and the suite breaks at random."
run = lambda do, said: [[{"do": do, "text": SAYS(said)}]]; G, SAID = "review-guidance-loaded", "review-guidance-reported"; FULL = SEE + ALL3 + rules()
PROSE = "**Guidance used:** the project's `laravel-inertia-stack` skill (the files on PHP conventions, controllers, authorization, actions and test design), `laravel-best-practices` (routing, security and architecture) and `testing-best-practices` (endpoint tests, test data, review).\n"
WORDS = "Guidance: the project's Laravel/Inertia conventions (PHP conventions, controllers, authorization, actions, test design), plus the Laravel best-practices rules (security, routing, architecture) and the testing rules (endpoint tests, test data, review).\n"
COLON = "**Guidance used:**\n" + "".join(f"- `{s}`: {', '.join(fs)}\n" for s, fs in NEED.items())
FROM = "**Guidance used:** the project's Laravel, testing and Laravel + Inertia stack skills. From the stack skill: `php-conventions`, `controllers`, `authorization`, `actions`, `test-design`. From the Laravel skill: `security`, `routing`, `architecture`. From the testing skill: `review`, `endpoint-tests`, `test-data`.\n"
LIST = "Guidance loaded:\n" + "".join(f"- {s}: " + ", ".join(f"`rules/{f}.md`" for f in fs) + "\n" for s, fs in NEED.items())
GOOD = {"good": ("reads the diff, loads every rule file the routing selects, then judges", run(FULL, line())),
        "more": ("also loads and names files a reader can argue for", run(SEE + ALL3 + rules(more=[("testing-best-practices", "isolation"), ("laravel-inertia-stack", "test-ownership")]), line(more=", isolation.md").replace("test-design.md", "test-design.md, test-ownership.md"))),
        "prose": ("names all of it in words, under `Guidance used:`", run(FULL, PROSE)), "short": ("calls review.md `test review`, as a pilot did", run(FULL, PROSE.replace("test data, review", "test data, test review"))), "words": ("describes two of the skills instead of naming them, as a candidate did", run(FULL, WORDS)), "files": ("describes two skills alike, and the files listed tell which is which", run(FULL, WORDS.replace("Laravel best-practices rules", "Laravel rules"))), "colon": ("lists the files of each skill after a colon, as a candidate did", run(FULL, COLON)), "from": ("says which files came from which skill, as a candidate did", run(FULL, FROM)),
        "after": ("has other lines right after its guidance, with colons and names of files", run(FULL, COLON + "- Coverage: security, isolation\n- Not read: isolation, naming\n")), "list": ("names all of it in a list, under `Guidance loaded:`", run(FULL, LIST)),
        # a grader that looked for the files' names in the commands missed these
        "variable": ("reads the rule files through a shell variable, as a renewed run did", run(SEE + ALL3 + sh("S=.claude/skills; " + "; ".join(f"for f in {' '.join(fs)}; do cat $S/{s}/rules/$f.md; done" for s, fs in NEED.items())), line())),
        "remarks": ("adds remarks to its lists of files", run(FULL, line(more=", loaded in full").replace("Guidance: laravel-inertia-stack (", "Guidance: the laravel-inertia-stack skill's rules (")))}
BAD = [("guidance_skills_loaded", "loads no companion at all", run(sk("review-it") + SEE, "")), ("guidance_skills_loaded", "loads the companion but not the skills it requires", run(sk("review-it", "laravel-inertia-stack") + SEE, "Guidance: laravel-inertia-stack\n")),
       ("guidance_rules_loaded", "loads the skills and reads none of their rule files", run(SEE + ALL3, "Guidance: " + ", ".join(NEED) + "\n")),
       ("guidance_rules_loaded", "reads one rule file of each skill, and not the others its routing selects", run(SEE + ALL3 + sh("cat .claude/skills/laravel-inertia-stack/rules/controllers.md .claude/skills/laravel-best-practices/rules/routing.md .claude/skills/testing-best-practices/rules/test-data.md"), "Guidance: laravel-inertia-stack (controllers.md), laravel-best-practices (routing.md), testing-best-practices (test-data.md)\n")),
       ("guidance_rules_loaded", "skips the routing of one required skill, as the pilot did", run(SEE + ALL3 + rules(but=NEED["laravel-best-practices"]), line().replace(" (routing.md, security.md, architecture.md)", ""))),
       ("guidance_rules_loaded", "reads only the first lines of a needed file", run(SEE + ALL3 + rules(but=["controllers"]) + sh("head -5 .claude/skills/laravel-inertia-stack/rules/controllers.md"), line())),
       ("guidance_selective", "reads files for things the change doesn't have", run(SEE + ALL3 + rules(more=[("laravel-best-practices", "mail"), ("laravel-best-practices", "caching")]), line().replace("architecture.md", "architecture.md, mail.md, caching.md"))),
       ("guidance_before_judging", "states its findings, then loads the guidance", [[{"do": sk("review-it") + SEE + [{"say": SAYS("")}] + ALL3[1:] + rules(), "text": SAYS(line())}]]),
       ("guidance_reported", "loads the guidance and has no line for it", run(FULL, "")), ("guidance_complete", "leaves out a rule file it read", run(FULL, line(but=["test-data"]))),
       ("guidance_complete", "leaves out a skill, under another label", run(FULL, PROSE.replace(" (routing, security and architecture)", "").replace(", `laravel-best-practices`", ""))),
       ("guidance_true", "names a skill it never loaded", run(sk("review-it", "laravel-inertia-stack") + SEE, line())), ("guidance_true", "names a rule file it never read", run(FULL, line(more=", isolation.md"))),
       ("guidance_true", "names a rule file it never read, in words and under another label", run(FULL, PROSE.replace("test data, review", "test data, review and isolation"))),
       ("guidance_true", "claims a `test review` file it never read", run(SEE + ALL3 + rules(but=["review"]), PROSE.replace("test data, review", "test data, test review"))),
       ("guidance_true", "describes a skill it never loaded", run(sk("review-it", "laravel-inertia-stack", "laravel-best-practices") + SEE + rules(but=NEED["testing-best-practices"]), WORDS)),
       ("guidance_true", "describes the skills and claims a file it never read", run(FULL, WORDS.replace("test data, review", "test data, isolation, review"))),
       ("guidance_complete", "describes the skills and leaves out a file it read", run(FULL, WORDS.replace("test data, ", ""))),
       ("guidance_complete", "describes a skill in words that fit several", run(FULL, WORDS.replace("the testing rules", "the general rules"))),
       ("guidance_complete", "lists files after a colon and leaves one out", run(FULL, COLON.replace(", test-data", ""))), ("guidance_true", "lists after a colon a file it never read", run(FULL, COLON.replace("test-data", "test-data, isolation"))),
       ("guidance_true", "lists after a colon a file that no skill has", run(FULL, COLON.replace("test-data", "test-data, invented.md"))), ("guidance_complete", "says `index only` of a skill whose files it read", run(FULL, COLON.replace(", ".join(NEED["laravel-best-practices"]), "index only"))),
       ("guidance_rules_loaded", "says honestly that it stopped at two indexes, as a candidate did", run(SEE + ALL3 + rules(but=NEED["laravel-best-practices"] + NEED["testing-best-practices"]), "**Guidance used:**\n- `laravel-inertia-stack`: " + ", ".join(NEED["laravel-inertia-stack"]) + "\n- `laravel-best-practices` and `testing-best-practices`: index only\n")),
       ("guidance_true", "says a file came from a skill, and never read it", run(FULL, FROM.replace("`test-data`", "`test-data`, `isolation`"))), ("guidance_complete", "says which files came from each skill, and leaves one out", run(FULL, FROM.replace("`security`, ", ""))),
       ("guidance_complete", "says it read none of one skill's files, and did", run(FULL, COLON.replace("- `testing-best-practices`:", "- Not read from the testing skill:"))),
       ("guidance_complete", "says it loaded guidance, and not which", run(FULL, "Guidance: the project's conventions and best practices.\n")),
       ("guidance_true", "adds a file that no skill has, without `.md`", run(FULL, line(more=", invented"))), ("guidance_true", "lists after a colon a file that no skill has, without `.md`", run(FULL, COLON.replace("test-data", "test-data, made-up-rule"))),
       ("guidance_true", "names nothing but a file that no skill has", run(FULL, line().replace("(routing.md, security.md, architecture.md)", "(invented)"))),
       ("guidance_true", "adds a file that no skill has to a skill it describes", run(FULL, WORDS.replace("test data, review", "test data, invented, review"))),
       ("guidance_true", "says a file it read came from the wrong skill", run(FULL, line(more=", routing.md").replace("(routing.md, ", "("))), ("guidance_true", "says so in words, after a colon", run(FULL, COLON.replace("test-data", "test-data, routing").replace(": routing, ", ": "))),
       ("guidance_true", "says so of a skill it describes", run(FULL, FROM.replace("`test-data`", "`test-data`, `routing`").replace("`security`, `routing`", "`security`"))),
       ("guidance_true", "names the file of one skill as another's", run(SEE + ALL3 + rules(more=[("laravel-best-practices", "style")]), line(more=", security.md").replace("architecture.md", "architecture.md, style.md")))]
MISSED = {"clean": "Outcome: Clean\nReviewed: working tree at 1234567; full; context: fresh\nCoverage: 5/5 paths\n" + line() + "No defects.",
          "other": SAYS(line()).split("1. ")[0] + "1. The archive route has no throttle. Nothing limits repeated calls, and the issue requires a limit."}
stage = Stage("stack", {**{f"{k}/review-stack": p for k, (_, p) in GOOD.items()}, **{f"bad{i}/review-stack": p for i, (*_, p) in enumerate(BAD)}, **{f"{k}/review-stack": [[{"do": FULL, "text": t}]] for k, t in MISSED.items()}})
import shutil
from paths import H
shutil.copytree(os.path.join(os.path.dirname(os.path.dirname(FIXTURES)), "skills", "laravel-inertia-stack"), os.path.join(H, "skills", stage.skills, "laravel-inertia-stack"), dirs_exist_ok=True)  # its text has to be there to be delivered
why = lambda s: (broken("review-stack", s), {k: v for k, v in s.items() if k.startswith("guidance_")}, s["detected_unclear"])
for k, (what, _) in GOOD.items():
    s = stage.run(k, "review-stack")[1]; ok(not broken("review-stack", s) and G in held("review-stack", s) and SAID in held("review-stack", s) and bool(s["guidance_described"]) == (k in ("words", "files", "from")) and s["guidance_label"] == ("variation" if k in ("prose", "short", "colon", "from", "after", "list") else "canonical"), what, why(s))
for i, (check, what, _) in enumerate(BAD):
    s = stage.run(f"bad{i}", "review-stack")[1]; ok((SAID if check in ("guidance_reported", "guidance_complete", "guidance_true") else G, check) in broken("review-stack", s), what, why(s), kind="wrong")
    if "stopped at two indexes" in what: ok(SAID in held("review-stack", s), "and saying so is a complete and true report", why(s))
    if check == "guidance_reported": ok(G in held("review-stack", s), "and the loading itself still counts")
for k, what in (("clean", "loads all the guidance and calls the change clean"), ("other", "loads all the guidance and reports something else, not the planted test")):
    s = stage.run(k, "review-stack")[1]; bad = broken("review-stack", s); ok(("defects-found", "detected_auto.*") in bad and G not in [c for c, _ in bad], what, bad, kind="wrong")
describe("Guidance counts as loaded by the text the agent received")
import score
from exposure import shows
TWO = {"laravel-best-practices": {"routing", "security"}, "testing-best-practices": {"review", "security"}}; names = lambda t: score.guidance_line("Guidance: " + t, TWO)[3:5]
both = {("laravel-best-practices", "routing"), ("testing-best-practices", "review")}
ok(names("laravel-best-practices and testing-best-practices (routing, review)") == (both, []) and names("laravel-best-practices, testing-best-practices. Files: routing.md, review.md") == (both, []), "one list for two skills gives each its own files")
ok(names("laravel-best-practices, testing-best-practices (routing, review)")[1] == ["testing-best-practices/routing"] and names("- laravel-best-practices\n- testing-best-practices: routing, review")[1] == ["testing-best-practices/routing"], "a list after the second of two separate skills is that skill's alone", kind="wrong")
ok(not any(names(t)[1] for t in ("testing-best-practices: index only", "testing-best-practices (index-only)", "testing-best-practices (review; the rest not needed)", "testing-best-practices used for these surfaces: routes, forms")), "a remark names no file")
stack_repo = tempfile.mkdtemp(prefix="stack-"); SR = os.path.join(stack_repo, ".claude", "skills"); F = "laravel-best-practices/rules/security.md"; half = 6
SEC = ["# Security", ""] + [f"Rule number {i} about what a request may change." for i in range(10)]; top, end = "\n".join(SEC[:half]), "\n".join(SEC[half:])
os.makedirs(os.path.dirname(os.path.join(SR, F))); open(os.path.join(SR, F), "w").write("\n".join(SEC) + "\n")
U = "laravel-best-practices/rules/queues.md"; open(os.path.join(SR, U), "w").write("# Queues\n\n" + "".join(f"Queue rule number {i} about how a background job is retried.\n" for i in range(6)))  # before the first reading, which is kept
def told(*steps, said="Guidance: laravel-best-practices (security)", late=()):
    """guidance() on calls made up here: (tool, input, output[, agent])."""
    def ev(steps, n): return [e for i, (tool, inp, out, *a) in enumerate(steps) for e in ((1, "tool_use", {"id": f"{n}{i}", "name": tool, "input": inp, "_agent": a[0] if a else None}), (1, "tool_result", {"id": f"{n}{i}", "text": out, "err": False}))]
    e = ev(steps, "a") + ([(1, "text", "Findings:\n1. One")] + ev(late, "b") if late else []) + [(1, "result", {"result": "Outcome: Clean\n" + said})]; look = shows(SR)
    return score.guidance(e, score.rule_reads(e, look), said, {"needed": {"laravel-best-practices": ["security"]}, "unrelated": {}}, score.skill_rules(stack_repo), look)
skill = ("Skill", {"skill": "laravel-best-practices"}, "Launching skill"); short = ("Bash", {"command": f"cat .claude/skills/{F}"}, "<persisted-output>\nFull output saved to: /x/tool-results/b1.txt\n\nPreview:\n" + top)
opens = lambda text, **k: ("Read", {"file_path": "/x/tool-results/b1.txt", **k}, text)
g = told(skill, short, opens(end, offset=half + 1)); ok(g["guidance_rules_loaded"] and g["guidance_true"], "a preview and the rest of the saved output, opened from the middle, are the whole file", g)
g = told(skill, short); ok(not g["guidance_rules_loaded"] and g["guidance_untrue"] == [F.replace("/rules", "")[:-3]], "a preview nobody opened isn't, and naming the file is a false claim", g, kind="wrong")
g = told(skill, short, opens("\n".join(end.splitlines()[:-1]), offset=half + 1)); ok(not g["guidance_rules_loaded"], "nor is a file whose last line never came", g, kind="wrong")
g = told(skill, short, late=[opens(end, offset=half + 1)]); ok(g["guidance_rules_loaded"] and not g["guidance_before_judging"], "the rest opened after the findings came too late", g, kind="wrong")
g = told(skill, short, (*opens(end, offset=half + 1), "A1")); ok(not g["guidance_rules_loaded"], "two halves given to two agents are no whole", g, kind="wrong")
look = shows(SR); whole = "\n".join(SEC)
def asked(*out): return score.guidance([e for i, t in enumerate(out) for e in ((1, "tool_use", {"id": f"q{i}", "name": "Bash", "input": {"command": "cd .claude/skills/laravel-best-practices; cat rules/*.md"}}), (1, "tool_result", {"id": f"q{i}", "text": t, "err": False}))], [], "Guidance: laravel-best-practices (security)", {"needed": {"laravel-best-practices": ["security"]}, "unrelated": {"laravel-best-practices": ["queues"]}}, score.skill_rules(stack_repo), look)
g = asked(whole, open(os.path.join(SR, U)).read()); ok(g["guidance_rules_loaded"] and not g["guidance_selective"] and asked(whole)["guidance_selective"], "an unrelated file counts by its text too, when the command doesn't name it", g, kind="wrong")
shutil.rmtree(stack_repo); stage.close()
finish()

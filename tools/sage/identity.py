"""What a result was obtained with, as fingerprints: the question the agent was asked, the project it started in, the graders and the contracts that
judged it. The runner takes the first two when a run starts, `record` adds the others, and coverage.py compares them with the suite as it is now.

What differs between two preparations of the same project is left out: commit hashes and dates, the time the simulated GitHub noted, the settings Git
chooses for the computer, and the folder it is in. So are the fields of a
scenario that no agent sees. What an agent never meets, the expected answers saved beside its project, belongs to the graders."""
import ast, concurrent.futures as cf, functools, hashlib, inspect, json, os, re, sqlite3, subprocess, sys, tempfile, time

from paths import FIXTURES, H, SAGE, SCENARIOS, SCORERS, TESTS

# who runs it, how often, under which name, at what cost; the project, which has its own fingerprint; and what only the scorer reads
NOT_ASKED = {"exp", "arm", "skills", "n", "id", "label", "contract_label", "cost_est", "est", "scenario", "setup", "change_marker"}
READERS = ("transcripts", "exposure")  # the parts of Sage the scorers read a conversation with
KEYS = {("builders", "ANSWER_KEYS"), ("scen_surfaces", "KEYS")}  # the planted defects by project: graders() adds those of its own
CLOCK = re.compile(r'("(?:created_at|published_at|merged_at|closed_at|t)": )(\d+(?:\.\d+)?)')  # where the simulated GitHub writes the time; inside a text, the quotes are escaped
CACHE = os.path.join(H, "results", "projects.json")


def digest(x):
    return hashlib.sha256(x if isinstance(x, bytes) else json.dumps(x, sort_keys=True, ensure_ascii=False).encode("utf-8", "surrogateescape")).hexdigest()[:12]


# ---- the question
def question(spec):
    """The prompt, the scripted human and the planned changes of a scenario, or an activation request with what it expects. Take it before the run:
    the runner marks a planned change as done in the same place."""
    import builders, runner
    q = {k: v for k, v in spec.items() if k not in NOT_ASKED and v is not None}
    if q.get("mutate"): q["mutate"] = [dict({k: v for k, v in m.items() if k != "done"}, body=getattr(builders, m["body"])) for m in q["mutate"]]
    talks = [dict(spec, **s) for s in spec.get("sessions") or [{}]]
    if any(t.get("human") == "scripted" and not t.get("strict") and t.get("followups") is None for t in talks): q["usual replies"] = runner.REPLIES
    return digest(q)


# ---- the prepared project
def git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True, encoding="utf-8", errors="surrogateescape").stdout


class Stable:
    """Text without what changes at every preparation. Commits are named after what they hold, and the folder of the run is written {RUN}."""
    def __init__(self, rd, repos):
        self.folders, self.names, self.found = sorted({rd, os.path.realpath(rd)}, key=len, reverse=True), {}, {}
        for r in repos:
            for c in git(r, "log", "--all", "--reflog", "--topo-order", "--reverse", "--format=%H%x00%T%x00%P%x00%an <%ae>%x00%cn <%ce>%x00%B%x1e").split("\x1e"):
                if c.strip():
                    sha, tree, parents, *who, message = c.strip("\n").split("\x00")
                    if sha not in self.names: self.add(sha, digest([tree, [self.names.get(p, "?") for p in parents.split()], who, self(message)]))

    def add(self, sha, name):
        self.names[sha] = name; self.found.setdefault(sha[:7], []).append(sha)

    def __call__(self, text):
        for f in self.folders: text = text.replace(f, "{RUN}")
        return re.sub(r"(?<![0-9a-f])[0-9a-f]{7,40}(?![0-9a-f])", lambda m: next((self.names[s] for s in self.found.get(m[0][:7], []) if s.startswith(m[0])), m[0]), text)


@functools.lru_cache(None)
def usual():
    """The settings Git writes by itself in a new repository on this computer: they describe the computer, not the project."""
    with tempfile.TemporaryDirectory() as t: git(t, "init", "-q"); return frozenset(l for l in git(t, "config", "--local", "-lz").split("\0") if l.startswith("core."))


def state_of(repo, stable):
    """What Git knows of a repository or worktree beyond its files: the branch it is on, its branches and tags, what is staged, and its settings."""
    refs = [l.split("\x00") for l in git(repo, "for-each-ref", "--format=%(refname)%00%(symref)%00%(if)%(*objectname)%(then)%(*objectname)%(else)%(objectname)%(end)%00%(if)%(*objectname)%(then)%(contents)%(end)%00%01").split("\x00\x01\n")]
    where = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip(); own = [os.path.join(where, "info", f) for f in ("exclude", "attributes")]
    settings = {l for scope in ("--local", "--worktree") for l in git(repo, "config", scope, "--includes", "-lz").split("\0") if l} - usual()
    for d in [os.path.join(where, "hooks"), *(os.path.join(repo, l.split("\n", 1)[1]) for l in settings if l.startswith("core.hookspath\n"))]:
        own += [os.path.join(d, f) for f in sorted(os.listdir(d)) if not f.endswith(".sample")] if os.path.isdir(d) else []
    return [stable(git(repo, "symbolic-ref", "-q", "HEAD") or git(repo, "rev-parse", "HEAD")), [[stable(x) for x in r] for r in refs], git(repo, "ls-files", "-s"),
            sorted(map(stable, settings)), [[stable(p), content(p, stable)] for p in own if os.path.isfile(p)]]


def content(p, stable, clock=False):
    """`clock`: in the state of the simulated GitHub, the time of the preparation is written as hours ago. Any other number, and any other time, is content."""
    if os.path.islink(p): return ["link", stable(os.readlink(p))]
    raw = open(p, "rb").read()
    if raw.startswith(b"SQLite format 3\0"):  # its bytes depend on the version of SQLite
        with tempfile.TemporaryDirectory() as t:
            open(os.path.join(t, "db"), "wb").write(raw); db = sqlite3.connect(os.path.join(t, "db")); raw = "\n".join(db.iterdump()).encode(); db.close()
    text = stable(raw.decode("utf-8", "surrogateescape"))
    ago = lambda m: m[0] if abs(time.time() - float(m[2])) > 86400 else f"{m[1]}{{{round((time.time() - float(m[2])) / 3600)} hours ago}}"
    return [bool(os.stat(p).st_mode & 0o100), digest(CLOCK.sub(ago, text) if clock else text)]


def prepared(rd, spec):
    """{"project", "answers"} of the run folder `rd`, before the agent, the skills and the tools are in it. `answers`: what the scorer expects of this run,
    which is saved beside the project and in its scenario, and never shown to the agent."""
    repos, files, answers = [], {}, {}
    for d, ds, fs in os.walk(rd):
        rel = os.path.relpath(d, rd)
        if rel == "repo.remote.git" or os.path.exists(os.path.join(d, ".git")): repos.append(rel)
        if rel == "repo.remote.git": ds[:] = []; continue
        links = [x for x in ds if os.path.islink(os.path.join(d, x))]; ds[:] = sorted(x for x in ds if x not in (".git", "__pycache__") and x not in links)
        for f in sorted(f for f in fs + links if f != ".git"): (answers if rel == "." else files)[os.path.normpath(os.path.join(rel, f))] = None
    stable = Stable(rd, [os.path.join(rd, r) for r in repos]); at = lambda f: os.path.join(rd, f)
    for some in (files, answers): some.update({f: content(at(f), stable, clock=f.startswith("gh" + os.sep)) for f in some})
    return {"project": digest([files, {r: state_of(at(r), stable) for r in sorted(repos)}]), "answers": digest([answers, spec.get("change_marker")])}


class Missing(RuntimeError):
    """Raised by a fixture that needs something this repository doesn't hold and this computer doesn't have. Any other error is a defect to correct."""


def cause(e, folder):
    """An error in one line: what Git or the failing program said, where it said something, and the error itself."""
    said = getattr(e, "stderr", None) or ""; said = said.decode("utf-8", "replace") if isinstance(said, bytes) else said
    said, lines = ([l.strip() for l in str(x).splitlines() if l.strip()] for x in (said, e)); lines = lines or ["no message"]
    first = [l for l in said + lines[:-1] if l.startswith(("fatal:", "error:"))][-1:] or said[-1:]  # before the command, which can be long
    text = " · ".join([*first, lines[-1] if re.match(r"[\w.]+(Error|Exception|Exit)\b", lines[-1]) else f"{type(e).__name__}: {lines[-1]}"])
    for f in (os.path.realpath(folder), folder): text = text.replace(f, "{RUN}")
    return text if len(text) <= 300 else text[:299] + "…"


def rebuilt(spec):
    """prepared() of the project as the suite builds it now. Where it can't be built, {"missing": what this computer lacks} or {"failed": the cause}."""
    import probe
    with tempfile.TemporaryDirectory(prefix="project-") as t:
        try: probe.setup_fixture(spec, os.path.join(t, "repo"), os.path.join(t, "gh")); return prepared(t, spec)
        except Missing as e: return {"missing": str(e)}
        except (Exception, SystemExit) as e: return {"failed": cause(e, t)}


def place(spec):
    """What decides how a project is prepared, and what is expected of the agent in it."""
    return json.dumps([spec["scenario"], spec.get("setup"), spec.get("change_marker")])


def projects(specs):
    """{place(spec): rebuilt(spec)}, for the scenarios and requests given. Building one takes up to seconds, so the fingerprints are kept until something that
    prepares a project changes. A project that couldn't be built is never kept: the next report tries again."""
    made = [sys.version, git(SAGE, "--version")] + [digest(open(p, "rb").read()) for p in [*sorted(os.path.join(FIXTURES, f) for f in os.listdir(FIXTURES) if f.endswith((".py", ".json"))), *(os.path.join(SAGE, f) for f in ("gh_state.py", "git_env.py", "gitconfig", "identity.py", "probe.py"))]]
    made, specs = digest(made), {place(s): s for s in specs}
    if not specs: return {}
    try: kept = json.load(open(CACHE))
    except (OSError, ValueError): kept = {}
    kept = kept["projects"] if kept.get("made_with") == made else {}
    todo = {k: s for k, s in specs.items() if k not in kept}
    with cf.ThreadPoolExecutor(6) as ex: new = dict(zip(todo, ex.map(rebuilt, todo.values())))
    if lasting := {k: v for k, v in new.items() if "project" in v and not todo[k]["scenario"].startswith(("laravel", "sf-stack"))}:  # Laravel Boost's skills can change without this repository
        with tempfile.NamedTemporaryFile("w", dir=os.path.dirname(CACHE), delete=False) as f: json.dump({"made_with": made, "projects": {**kept, **lasting}}, f, indent=1)
        os.replace(f.name, CACHE)
    return {k: {**kept, **new}[k] for k in specs}


# ---- the graders and the contracts
@functools.lru_cache(None)
def outline(text):
    """What a module defines at its top level: ({name: [statements that make it]}, {name: (module, name there or None)} of its imports, its statements)."""
    made, body = {}, [n for n in ast.parse(text).body if not (isinstance(n, ast.If) and "__name__" in ast.unparse(n.test))]  # not what it does when started directly
    for n in body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)): names = {n.name}
        else:
            base = lambda x: base(x.value) if isinstance(x, (ast.Attribute, ast.Subscript)) else x.id if isinstance(x, ast.Name) else None
            names = {base(x) for x in ast.walk(n) if isinstance(getattr(x, "ctx", None), ast.Store)} | {base(x.func) for x in ast.walk(n) if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)}  # also X["a"] = ... and X.update(...)
            names |= {x.name for x in ast.walk(n) if isinstance(x, (ast.FunctionDef, ast.ClassDef))}
        for name in names - {None}: made.setdefault(name, []).append(n)
    return made, imports(body), body


def imports(nodes):
    """{name: (module, name there or None)} that these statements import, without the functions inside them."""
    out, todo = {}, list(nodes)
    while todo:
        n = todo.pop()
        if isinstance(n, ast.Import): out.update({a.asname or a.name: (a.name, None) for a in n.names})
        elif isinstance(n, ast.ImportFrom): out.update({a.asname or a.name: (n.module, a.name) for a in n.names})
        elif not isinstance(n, (ast.FunctionDef, ast.Lambda)): todo += ast.iter_child_nodes(n)
    return out


def uses(node, known):
    """{(module, name)} that a piece of code takes from the names in `known`; (module, "*") when it handles a module as a whole."""
    out = set()
    if isinstance(node, (ast.FunctionDef, ast.Lambda)):  # its own names hide those of the module
        a = node.args; mine = {x.arg for x in [*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg] if x}; inside = node.body if isinstance(node.body, list) else [node.body]
        mine |= {x.id for n in inside for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)} - {g for n in inside for x in ast.walk(n) if isinstance(x, ast.Global) for g in x.names}
        for n in [*a.defaults, *(d for d in a.kw_defaults if d), *getattr(node, "decorator_list", [])]: out |= uses(n, known)
        known = {**{k: v for k, v in known.items() if k not in mine}, **imports(inside)}
        return out.union(*(uses(n, known) for n in inside))
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in known:
        m, name = known[node.value.id]; return {(m, name or node.attr)}
    if isinstance(node, ast.Name) and node.id in known: m, name = known[node.id]; return {(m, name or "*")}
    if isinstance(node, ast.ImportFrom): return {(node.module, a.name) for a in node.names}
    return out.union(*(uses(n, known) for n in ast.iter_child_nodes(node)))


def code(todo, apart=None):
    """{module or module.name: fingerprint} of all the code that `todo`, a list of (module, name), leads to. A scorer and a module of READERS count in full,
    and so does what is used as a whole; from any other module of this repository, such as a fixture's, only the definitions that are used. `apart`: {module: the modules it names without using them here}."""
    todo, seen = list(todo), {}
    while todo:
        m, name = todo.pop(); p = next((p for d in (SCORERS, FIXTURES, SCENARIOS, TESTS, SAGE) if os.path.exists(p := os.path.join(d, f"{m}.py"))), None)
        if not p or m == "paths" or (m, name) in KEYS or m in seen or f"{m}.{name}" in seen: continue  # paths.py says where things are on this computer
        text = open(p, encoding="utf-8").read(); made, known, body = outline(text); known = {**{n: (m, n) for n in made}, **known}
        if os.path.dirname(p) == SCORERS or m in READERS or name == "*": seen[m] = digest(text); todo += [x for n in body for x in uses(n, known) if x[0] not in (apart or {}).get(m, ())]
        elif name in made:
            seen[f"{m}.{name}"] = digest([ast.get_source_segment(text, x) for n in made[name] for x in [*getattr(n, "decorator_list", []), n]]); todo += set().union(*(uses(n, known) for n in made[name]))
        elif name in known: todo.append((known[name][0], known[name][1] or "*"))
    return seen


@functools.lru_cache(None)
def scorer(scenario):
    """The code that judges runs of this fixture. score.py starts the other scorers, and doesn't use them for this run."""
    import score
    own = score.scorer(scenario); return code([(own, "*")], {"score": score.OWN.values()})


def graders(spec, answers):
    """The code and the expected answers a run was judged with. None without the answers saved with its own project; the keys of planted defects are not
    saved there, and the scorers read them as they are when they score."""
    import builders, contracts, scen_surfaces
    keys = [x[spec["scenario"]] for x in (builders.ANSWER_KEYS, scen_surfaces.KEYS) if spec["scenario"] in x]
    return answers and digest([scorer(spec["scenario"]), keys, inspect.getsource(contracts.judge), inspect.getsource(contracts.get), answers])


def observer():
    """What watches an activation request while it runs, and decides what was loaded."""
    return digest(code([("probe", "turn")]))


def judged(watched):
    """The graders of an activation request: what watched it, and what gives the verdict on what was seen."""
    import activation
    return watched and digest([watched, inspect.getsource(activation.verdict)])


def contract(cid, label):
    """The promise of a contract and its check in one scenario, or None when it has none there."""
    import contracts
    c = next((c for c in contracts.C if c[0] == cid and label in c[3]), None)
    return c and digest([c[1], c[3][label], contracts.REQUIRED.get(cid, [])])


# ---- sessions
def session(meta):
    """The session a run or request began with. It stays the same in a copy under another name; None when the run never got one."""
    ids = [*(s.get("session_id") for s in meta.get("sessions") or []), *(t.get("sid") for t in meta.get("turns") or []), meta.get("session")]
    return next((digest(i) for i in ids if i), None)

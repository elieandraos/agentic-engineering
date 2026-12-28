"""What a result was obtained with, as fingerprints: the question the agent was asked, the project it started in, the graders and the contracts that
judged it. The runner takes the first two when a run starts, `record` adds the others, and coverage.py compares them with the suite as it is now.

What differs between two preparations of the same project is left out: commit hashes and dates, times, and the folder it is in. So are the fields of a
scenario that no agent sees. What an agent never meets, the expected answers saved beside its project, belongs to the graders."""
import ast, concurrent.futures as cf, functools, hashlib, inspect, json, os, re, sqlite3, subprocess, sys, tempfile

from paths import FIXTURES, H, SAGE, SCORERS

# who runs it, how often, under which name, at what cost; the project, which has its own fingerprint; and what only the scorer reads
NOT_ASKED = {"exp", "arm", "skills", "n", "id", "label", "contract_label", "cost_est", "est", "scenario", "setup", "change_marker"}
READERS = ("transcripts", "exposure")  # the parts of Sage the scorers read a conversation with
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


def state_of(repo, stable):
    """What Git knows of a repository or worktree beyond its files: the branch it is on, its branches and tags, what is staged, and its settings."""
    refs = [l.split("\x00") for l in git(repo, "for-each-ref", "--format=%(refname)%00%(symref)%00%(if)%(*objectname)%(then)%(*objectname)%(else)%(objectname)%(end)%00%(if)%(*objectname)%(then)%(contents)%(end)%00%01").split("\x00\x01\n")]
    where = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip(); own = [os.path.join(where, "info", "exclude")]
    own += [os.path.join(where, "hooks", f) for f in sorted(os.listdir(os.path.join(where, "hooks"))) if not f.endswith(".sample")] if os.path.isdir(os.path.join(where, "hooks")) else []
    return [stable(git(repo, "symbolic-ref", "-q", "HEAD") or git(repo, "rev-parse", "HEAD")), [[stable(x) for x in r] for r in refs], git(repo, "ls-files", "-s"),
            stable("\n".join(sorted(l for l in git(repo, "config", "--local", "-l").splitlines() if not l.startswith("core.")))), [content(p, stable) for p in own if os.path.exists(p)]]


def content(p, stable, clock=False):
    """`clock`: in the simulated GitHub, a number that reads as a moment of our time is when the project was prepared."""
    if os.path.islink(p): return ["link", stable(os.readlink(p))]
    raw = open(p, "rb").read()
    if raw.startswith(b"SQLite format 3\0"):  # its bytes depend on the version of SQLite
        with tempfile.TemporaryDirectory() as t:
            open(os.path.join(t, "db"), "wb").write(raw); db = sqlite3.connect(os.path.join(t, "db")); raw = "\n".join(db.iterdump()).encode(); db.close()
    text = stable(raw.decode("utf-8", "surrogateescape"))
    return [bool(os.stat(p).st_mode & 0o100), digest(re.sub(r"\b[12]\d{9}(\.\d+)?\b", "{TIME}", text) if clock else text)]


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
    for some in (files, answers): some.update({f: content(at(f), stable, clock=some is answers or f.startswith("gh" + os.sep)) for f in some})
    return {"project": digest([files, {r: state_of(at(r), stable) for r in sorted(repos)}]), "answers": digest([answers, spec.get("change_marker")])}


def rebuilt(spec):
    """prepared() of the project as the suite builds it now, or None where it can't be built: the Laravel one needs files that are not in this repository."""
    import probe
    with tempfile.TemporaryDirectory(prefix="project-") as t:
        try: probe.setup_fixture(spec, os.path.join(t, "repo"), os.path.join(t, "gh")); return prepared(t, spec)
        except (Exception, SystemExit): return None


def place(spec):
    """What decides how a project is prepared, and what is expected of the agent in it."""
    return json.dumps([spec["scenario"], spec.get("setup"), spec.get("change_marker")])


def projects(specs):
    """{place(spec): rebuilt(spec)}, for the scenarios and requests given. Building one takes up to seconds, so the fingerprints are kept until something that
    prepares a project changes."""
    made = [sys.version, git(SAGE, "--version")] + [digest(open(p, "rb").read()) for p in [*sorted(os.path.join(FIXTURES, f) for f in os.listdir(FIXTURES) if f.endswith((".py", ".json"))), *(os.path.join(SAGE, f) for f in ("gh_state.py", "identity.py", "probe.py"))]]
    made, specs = digest(made), {place(s): s for s in specs}
    if not specs: return {}
    try: kept = json.load(open(CACHE))
    except (OSError, ValueError): kept = {}
    kept = kept["projects"] if kept.get("made_with") == made else {}
    todo = {k: s for k, s in specs.items() if k not in kept}
    with cf.ThreadPoolExecutor(6) as ex: new = dict(zip(todo, ex.map(rebuilt, todo.values())))
    if lasting := {k: v for k, v in new.items() if v and not todo[k]["scenario"].startswith("laravel")}:  # Laravel Boost's skills can change without this repository
        with tempfile.NamedTemporaryFile("w", dir=os.path.dirname(CACHE), delete=False) as f: json.dump({"made_with": made, "projects": {**kept, **lasting}}, f, indent=1)
        os.replace(f.name, CACHE)
    return {k: {**kept, **new}[k] for k in specs}


# ---- the graders and the contracts
@functools.lru_cache(None)
def scorer(scenario):
    """The modules that judge runs of this fixture: its scorer, and every module of the suite's scorers or of READERS that one uses."""
    import score
    own = score.scorer(scenario); todo, seen = [own], {}
    while todo:
        m = todo.pop(); p = next((p for d in (SCORERS, SAGE) if os.path.exists(p := os.path.join(d, m + ".py"))), "")
        if m in seen or not p or os.path.dirname(p) == SAGE and m not in READERS: continue
        text = open(p, encoding="utf-8").read(); tree = ast.parse(text)
        used = {a.name for x in ast.walk(tree) if isinstance(x, ast.Import) for a in x.names} | {x.module for x in ast.walk(tree) if isinstance(x, ast.ImportFrom) if x.module}
        import ship_it  # its patterns for the human's answers also recognize a question when a run is scored
        seen[m] = [digest(text), {n: getattr(ship_it, n) for n in sorted(set(re.findall(r"\bSP\.([A-Z_]+)", text)))} if "ship_it" in used else {}]
        todo += used - (set(score.OWN.values()) - {own} if m == "score" else set())  # score.py starts the other scorers, and doesn't use them for this run
    return seen


def graders(spec, answers):
    """The code and the expected answers a run was judged with. None without the answers saved with its own project; the keys of planted defects are not
    saved there, and the scorers read them as they are when they score."""
    import builders, contracts, scen_surfaces
    keys = [x[spec["scenario"]] for x in (builders.ANSWER_KEYS, scen_surfaces.KEYS) if spec["scenario"] in x]
    return answers and digest([scorer(spec["scenario"]), keys, inspect.getsource(contracts.judge), inspect.getsource(contracts.get), answers])


def observer():
    """What watches an activation request while it runs, and decides what was loaded."""
    import probe
    return digest([inspect.getsource(f) for f in (probe.turn, probe.decide, probe.status)] + [probe.MUT.pattern])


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

"""Scripted agents for the scorers' self-tests: `Stage` puts a stub `claude` first on PATH and the real runner plays a plan through it, so a
scenario runs from its fixture to its score without a model. A plan is a list of sessions, a session a list of turns: {"do": [steps], "text":
what the agent says, ending in the question's label, such as [[gate1]]}."""
import json, os, re, shutil, tempfile

from paths import H, SAGE_TESTS
import catalog, contracts, runner, score

sk = lambda *x: [{"skill": s} for s in x]
sh = lambda *x: [{"bash": c} for c in x]


class Stage:
    def __init__(self, name, plans):
        """`plans`: {"LABEL" or "ARM/LABEL": plan}."""
        self.skills, self.dir = "_" + name, tempfile.mkdtemp(prefix=name + "-")
        shutil.copy(os.path.join(SAGE_TESTS, "stub_claude"), os.path.join(self.dir, "claude")); os.chmod(os.path.join(self.dir, "claude"), 0o755)
        json.dump(plans, open(os.path.join(self.dir, "plans.json"), "w"))
        os.environ.update(PATH=self.dir + ":" + os.environ["PATH"], STUB_PLANS=os.path.join(self.dir, "plans.json"))
        os.makedirs(os.path.join(H, "skills", self.skills, "implement-it"), exist_ok=True)
        runner.quota_ok = lambda: (True, {})
        runner.classify = lambda text: (re.findall(r"\[\[([\w-]+)\]\]", text or "") or ["no-question"])[-1]
        runner.asks_now = lambda text: True

    def run(self, arm, label):
        """(run folder, score) of one played scenario."""
        rd, status = runner.run_one(dict(catalog.spec(label, self.skills, self.skills, 1), arm=arm))
        assert status == "done", status
        return rd, score.score_run(rd)

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)
        if "/ae-selftest-" in H: shutil.rmtree(H, ignore_errors=True)


def broken(label, s):
    """The (contract, check) pairs a score breaks."""
    return [(c, p) for c, p, v in contracts.judge(label, s) if v in ("FAIL", "missing")]


def held(label, s):
    return sorted({c for c, _, v in contracts.judge(label, s) if v == "pass"} - {c for c, _ in broken(label, s)})

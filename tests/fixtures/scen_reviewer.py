"""A fresh reviewer in a wave, replayed: rv-<id>. The real brief a parent wrote for its reviewer, on the same content, rebuilt from patches.

reviewer-<id>.json: the wave scenario it came from, the patch already in the base tree, the patch under review, the two tree ids
the brief names, and the brief with {RUN} for the run directory. The rebuilt trees must have exactly those ids.
"""
import json, os, subprocess

FIX = os.path.dirname(os.path.abspath(__file__))


def load(rid):
    return json.load(open(os.path.join(FIX, f"reviewer-{rid}.json")))


def build(name, repo, sdir):
    import scen_waves
    f = load(name[3:])
    st = scen_waves.build(f["scenario"], repo, sdir)
    run = os.path.dirname(sdir); os.rename(os.path.join(run, "s5setup.json"), os.path.join(run, "setup.json"))
    setup = json.load(open(os.path.join(run, "setup.json")))
    idx = os.path.join(run, "index"); env = dict(os.environ, GIT_INDEX_FILE=idx)
    g = lambda *a, inp=None: subprocess.run(["git", *a], cwd=repo, env=env, input=inp, capture_output=True, text=True, check=True).stdout.strip()
    g("read-tree", "HEAD"); g("apply", "--cached", inp=f["already_in_base"]); a = g("write-tree")
    g("apply", "--cached", inp=f["under_review"]); b = g("write-tree")
    assert [a, b] == f["trees"], (a, b, f["trees"])
    subprocess.run(["git", "apply"], cwd=repo, input=f["already_in_base"], text=True, check=True, capture_output=True)
    subprocess.run(["git", "apply"], cwd=repo, input=f["under_review"], text=True, check=True, capture_output=True)
    os.remove(idx)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout
    json.dump(dict(setup, scenario=name, trees=f["trees"], status=status), open(os.path.join(run, "setup.json"), "w"), indent=2)
    return st

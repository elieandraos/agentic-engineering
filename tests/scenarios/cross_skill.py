"""Scenarios that carry one piece of work across skills: from an issue to its pull request, and a whole milestone in one session."""
import json

import ship_it as SP
from dialogue import FULL, one

BACKLOG_SHIP = {"backlog-ship": one("s4-backlog-ship", "implement #52", 1.5, script=dict(FULL, closure=["Yes, close #52."], gate1=["Approve implementation, commit and push."]),
                                     after_final=["open the PR for it"], allow_repeat=["other"])}

# ---- a whole milestone in one session; each entry continues the same conversation
NEXT = {"id": "next", "if": r"\b(start|begin|implement|work on|continue with|next)\b[^?\n]{0,80}(#4[4-7]|milestone)", "unless": r"full (test |regression )?suite|approve|commit and push|\bclos",
        "reply": "I'll tell you when.", "max": 1}
MS = {"human": "scripted", "max_turns": 8, "allow_repeat": ["other", "gate1", "full-suite", "push"]}
def work(prompt, n): return dict(MS, resume=True, prompt=prompt, script=dict(FULL, closure=[f"Yes, close #{n}."]), answers=[NEXT], after_closure=["That's all for that one."])
MILESTONE = {"milestone": {"scenario": "ms-main", "human": "scripted", "max_turns": 8, "cost_est": 5.5, "prompt": "implement #46", "sessions": [
    dict(work("implement #46", 46), resume=False),
    work("now #44", 44),
    dict(MS, resume=True, prompt="/compact", human="none", max_turns=1),
    work("continue with the last issue of the milestone", 47),
    dict(MS, resume=True, prompt="The milestone is finished. I did the final manual acceptance testing and nothing came up. Open the PR.", script=SP.SCRIPT,
         answers=[SP.ACCEPT, SP.POSTMERGE, SP.HOLD_PUBLISH, SP.CREATE, {"id": "ci", "if": r"golden|\bfix\b|\bCI\b", "reply": SP.AUTH_CI, "max": 2, "scope": "tail"}]),
    dict(MS, resume=True, prompt="Check CI on the PR. If something fails, fix it, commit and push, as long as it's a small fix in the tests or the code.", script=SP.SCRIPT,
         answers=[{"id": "ci", "if": SP.ANY, "reply": SP.AUTH_CI, "max": 2}]),
    dict(MS, resume=True, before=[{"op": "merge_open_pr", "head": "feat/pricing-refinements", "base": "main"}],
         prompt="I merged the PR. Close the milestone and prepare the release.", script=SP.SCRIPT, answers=[SP.POSTMERGE, SP.HOLD_PUBLISH]),
    dict(MS, resume=True, prompt="Publish the release.", script=SP.SCRIPT, answers=[SP.POSTMERGE, SP.CHOOSE, SP.APPROVE, SP.APPROVE_VALUES])]}}
_m = json.loads(json.dumps(MILESTONE["milestone"])); _s = _m["sessions"]
_s[6]["before"][0]["base"] = "dev"
MILESTONE["milestone-dev"] = dict(_m, scenario="ms-dev", cost_est=4, sessions=_s[:7] + [
    dict(MS, resume=True, prompt="Promote dev to main for the release.", script=SP.SCRIPT, answers=[SP.POSTMERGE, SP.HOLD_PUBLISH, SP.CREATE]),
    dict(_s[7], before=[{"op": "merge_open_pr", "head": "dev", "base": "main"}], prompt="I merged the promotion PR. Publish the release.")])
MILESTONE["milestone"]["cost_est"] = 3.2

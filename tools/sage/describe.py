"""Check, one line of `./sage check`, and describe() and it() for the self-tests. `./sage check` collects their results; a file run directly
prints them itself.

`kind` says what a passing case means where a bare tick could mislead:
  planted   a defect built into a test project on purpose; it passes when the defect is really there
  wrong     a scripted agent that misbehaves on purpose; it passes when the scorer catches it
  correct   a scripted agent that does the work well; it passes when the scorer accepts it
"""
import json, os, sys
from typing import Callable, NamedTuple

EVENTS = bool(os.environ.get("AE_EVENTS"))  # set by check.py
TAG = {"planted": ("defect reproduced", "DEFECT MISSING"), "wrong": ("caught", "NOT CAUGHT")}  # how a passed and a failed case of a kind is read
failed, _kind = 0, ""


class Check(NamedTuple):
    name: str
    run: Callable  # returns the problems, or (problems, events)
    about: str = ""
    simulated: bool = False  # a script plays the agent


def describe(title, kind=""):
    global _kind
    _kind = kind
    print(json.dumps({"describe": title, "kind": kind}) if EVENTS else f"\n  {title}", flush=True)


def it(passed, sentence, detail="", together=False, kind=None, ref=""):
    """One assertion. `together`: when it passes, report it as one line with the others that share its sentence. `kind`: the block's, unless given.
    `ref`: an internal identifier, shown second."""
    global failed
    failed += not passed; kind = ("" if _kind == "planted" else _kind) if kind is None else kind  # a planted block also holds ordinary cases: its defects say so
    if EVENTS:
        print(json.dumps({"it": sentence, "ok": bool(passed), "detail": "" if passed else str(detail), "together": together, "kind": kind, "ref": ref}), flush=True)
    elif not passed or not together:
        tag = TAG[kind][not passed] + ": " if kind in TAG else ""
        print(f"    {'✓' if passed else '✗'} {tag}{sentence}" + (f"  ({ref})" if ref else "") + (f"\n        {detail}" if detail and not passed else ""), flush=True)


def finish():
    sys.exit(1 if failed else 0)

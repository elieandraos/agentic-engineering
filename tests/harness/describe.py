"""describe() and it() for the suite's self-tests. `tests/run check` collects the results; a file run directly prints them itself."""
import json, os, sys

EVENTS = bool(os.environ.get("AE_EVENTS"))  # set by check.py
failed = 0


def describe(title):
    print(json.dumps({"describe": title}) if EVENTS else f"\n  {title}", flush=True)


def it(passed, sentence, detail="", together=False):
    """One assertion. `together`: when it passes, report it as one line with the others that share its sentence."""
    global failed
    failed += not passed
    if EVENTS:
        print(json.dumps({"it": sentence, "ok": bool(passed), "detail": "" if passed else str(detail), "together": together}), flush=True)
    elif not passed or not together:
        print(f"    {'✓' if passed else '✗'} {sentence}" + (f"\n        {detail}" if detail and not passed else ""), flush=True)


def finish():
    sys.exit(1 if failed else 0)

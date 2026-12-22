#!/usr/bin/env python3
"""Sage: Agentic Engineering's testing and experimentation command. `./sage help` lists what it does; see also tests/README.md."""
import glob, json, os, sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "sage"))
import paths  # noqa: E402,F401  (makes every part of tests/ importable)
import ui  # noqa: E402


def main(a):
    import helptext
    # help comes before everything else, so asking for it can never start a run or take a snapshot
    if not a or a[0] in ("-h", "--help", "help") or "-h" in a or "--help" in a or a[1:2] == ["help"]:
        named = [x for x in a if x not in ("-h", "--help", "help")][:1]
        if named and named[0] not in helptext.COMMANDS:
            raise SystemExit(f"{named[0]}: no such command. All commands: ./sage help")
        return helptext.command(named[0]) if named else helptext.main()
    cmd = a.pop(0); verbose = "--verbose" in a or "-v" in a
    if cmd == "check":
        import check
        return check.main(quick="--quick" in a, verbose=verbose)
    import campaign, catalog, results
    from campaign import select, snapshot, take
    from paths import H
    usage = lambda: SystemExit(f"usage: {helptext.COMMANDS[cmd][1]}. More: ./sage help {cmd}")
    if cmd == "activation":
        return campaign.activation(a)
    if cmd == "list":
        import listing
        a = [x for x in a if x not in ("--verbose", "-v")]
        return listing.requests(verbose) if a == ["activation"] else listing.scenarios(select(a) if a else list(catalog.ALL), a, verbose)
    if cmd == "coverage":
        import coverage_view
        q = [x for x in a if x not in ("--verbose", "-v")]
        return coverage_view.show(q[0] if q else None, verbose)
    if cmd == "record":
        import coverage
        arm, name, audit, only = take(a, "--skills"), take(a, "--name"), take(a, "--audit"), take(a, "--only")
        if not (a and arm and name): raise usage()
        ui.title("record", "writes", about=f"Scoring the runs of {', '.join(a)} on {arm} again, then adding their audited results to tests/evidence.json. No AI model is called.")
        try:
            return coverage.record(results, a, arm, name, json.load(open(audit)) if audit else {}, only and only.split(","))
        except results.Unscorable as e:
            raise SystemExit(f"Nothing recorded. {e}")
    if cmd in ("score", "report", "affected") and not a:
        raise usage()
    if cmd == "score":
        ui.title("score", "deterministic", about="Scoring finished runs again, from what happened in them. No AI model is called.")
        return results.report([os.path.abspath(x) for x in a], fresh=True)
    if cmd == "report":
        ui.title(f"report {a[0]}", "recorded", about="What the finished runs of this experiment showed. No AI model is called.")
        return results.report([os.path.dirname(m) for m in sorted(glob.glob(os.path.join(H, "runs", a[0], a[1] if len(a) > 1 else "*", "*", "meta.json")))])
    if cmd == "affected":
        return results.affected(a[0], a[1] if len(a) > 1 else None)
    if cmd == "resume":
        exp = a[0] if a else "targeted"; p = os.path.join(H, "results", f"schedule-{exp}.json")
        if not os.path.exists(p): raise SystemExit(f"no experiment named {exp} to resume in {ui.home(H)}/results")
        return campaign.campaign(json.load(open(p)), title=f"resume {exp}")
    if cmd not in ("run", "compare"):
        raise SystemExit(f"{cmd}: no such command. To start agent runs: ./sage run {cmd}. All commands: ./sage help")
    lo, hi = map(int, take(a, "--n", 2, ["1", "1"])); exp = take(a, "--exp", 1, "targeted"); par = take(a, "--parallel"); pre = bool(take(a, "--preflight", 0))
    if cmd == "compare":
        if len(a) < 3: raise usage()
        asked = a[:2]; arms = [snapshot(a.pop(0)), snapshot(a.pop(0))]
    else:
        asked = [take(a, "--skills") or "the working tree"]; arms = [snapshot(None if asked[0] == "the working tree" else asked[0])] if a else []
    if not a:
        raise SystemExit(f"{cmd}: name at least one scenario, group, contract or skill; see ./sage list")
    versions = [arm if arm == was else f"{arm} ({was})" for was, arm in zip(asked, arms)]
    specs = [catalog.spec(l, exp, arm, n) for n in range(lo, hi + 1) for l in select(a) for arm in arms]
    failed = campaign.campaign(specs, pre, par, title=" ".join([cmd, *a]), versions=versions)
    if failed or pre:
        return 1 if failed else 0
    done = [d for d in (os.path.join(H, "runs", s["exp"], s["arm"], f"{s['label']}-{s['n']}") for s in specs) if os.path.exists(d + "/meta.json")]
    return max(results.report([d for d in done if f"/{arm}/" in d], name=v if len(arms) > 1 else "") for arm, v in zip(arms, versions))


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print(f"\n  {ui.label('stopped')}  You stopped this command.\n"); sys.exit(130)
    except BrokenPipeError:  # `./sage list | head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno()); sys.exit(141)
    except SystemExit as e:
        if not isinstance(e.code, str): raise
        print(f"\n  {ui.colour('31', ui.NO, sys.stderr)} {e.code}\n", file=sys.stderr); sys.exit(1)

#!/usr/bin/env python3
"""Sage: Agentic Engineering's testing and experimentation command. See tests/README.md.

No AI model:
  ./sage check [--quick] [--verbose]  deterministic checks (--quick: without the suite's self-tests; --verbose or -v: every case)
  ./sage list [QUERY]                scenarios and the contracts they prove
  ./sage coverage [QUERY|--verbose]  what the suite can test, what agents were tested on and what is missing; QUERY: a skill, contract or scenario

Agent-behaviour experiments, with real Claude sessions on your account:
  ./sage run QUERY... [options]       agent runs; QUERY is a scenario, a group, a contract or a skill
      --n A B       repetitions A to B (default 1 1)      --skills NAME   a stored snapshot (default: the working tree)
      --exp NAME    experiment name (default: targeted)   --preflight     build and check every fixture, no model
      --parallel N  concurrent runs (default 3)
  ./sage activation [ID...] [--n A B --skills NAME --exp NAME --preflight]    which skills natural requests load; "list activation" shows them
  ./sage compare BASE CANDIDATE QUERY... [--n A B]     the same scenarios on two versions (snapshots or Git refs)
  ./sage resume [EXP]                continue a campaign: finished runs are skipped

Results of those experiments, no AI model:
  ./sage score RUN_DIR...            score finished runs again and print their contracts
  ./sage report EXP [SKILLS]         contract results of an experiment
  ./sage record EXP... --skills SNAPSHOT --name NAME [--audit FILE] [--only ID,ID]     add audited results to evidence.json, for coverage
  ./sage affected SNAPSHOT [REF]     stored runs whose loaded skill files differ between a snapshot and REF (default: the working tree)

Environment: AE_TEST_HOME (runs, snapshots, logs), AE_LIMIT_5H and AE_LIMIT_7D (usage ceilings, 0 to 1).
"""
import glob, json, os, sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tests", "engine"))
import paths  # noqa: E402,F401  (makes every part of tests/ importable)


def main(a):
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__); return 0
    cmd = a.pop(0)
    if cmd == "check":
        import check
        return 1 if check.main(quick="--quick" in a, verbose="--verbose" in a or "-v" in a) else 0
    import campaign, catalog, contracts, results
    from campaign import select, snapshot, take
    from paths import H
    if cmd == "activation":
        return campaign.activation(a)
    if cmd == "list" and a == ["activation"]:
        import activation as A
        for i, s in A.ALL.items():
            print(f"{i:16} ${s['est']:<5} {', '.join(s.get('targets') or s['expect']) or ('not ' + s['avoid'][0] if s.get('avoid') else 'no skill'):62} {s['prompt']}")
        return 0
    if cmd == "list":
        for l in select(a) if a else catalog.ALL:
            print(f"{l:24} ${catalog.ALL[l]['cost_est']:<5} {', '.join(c[0] for c in contracts.C if l in c[3])}")
        return 0
    if cmd == "coverage":
        import coverage
        v = [x for x in a if x in ("--verbose", "-v")]; q = [x for x in a if x not in v]
        return coverage.show(q[0] if q else None, bool(v))
    if cmd == "record":
        import coverage
        arm, name, audit, only = take(a, "--skills"), take(a, "--name"), take(a, "--audit"), take(a, "--only")
        if not (a and arm and name): raise SystemExit("usage: ./sage record EXP... --skills SNAPSHOT --name NAME [--audit FILE] [--only ID,ID]")
        try:
            return coverage.record(results, a, arm, name, json.load(open(audit)) if audit else {}, only and only.split(","))
        except results.Unscorable as e:
            raise SystemExit(f"Nothing recorded. {e}")
    if cmd == "score":
        return results.report([os.path.abspath(x) for x in a], fresh=True)
    if cmd == "report":
        return results.report([os.path.dirname(m) for m in sorted(glob.glob(os.path.join(H, "runs", a[0], a[1] if len(a) > 1 else "*", "*", "meta.json")))])
    if cmd == "affected":
        return results.affected(a[0], a[1] if len(a) > 1 else None)
    if cmd == "resume":
        return campaign.campaign(json.load(open(os.path.join(H, "results", f"schedule-{a[0] if a else 'targeted'}.json"))))
    if cmd not in ("run", "compare"):
        raise SystemExit(f"{cmd}: no such command. To start agent runs: ./sage run {cmd}. All commands: ./sage help")
    lo, hi = map(int, take(a, "--n", 2, ["1", "1"])); exp = take(a, "--exp", 1, "targeted"); par = take(a, "--parallel"); pre = bool(take(a, "--preflight", 0))
    if cmd == "compare":
        arms = [snapshot(a.pop(0)), snapshot(a.pop(0))]
    else:
        arms = [snapshot(take(a, "--skills"))] if a else []
    if not a:
        raise SystemExit(f"{cmd}: name at least one scenario, group, contract or skill; see ./sage list")
    specs = [catalog.spec(l, exp, arm, n) for n in range(lo, hi + 1) for l in select(a) for arm in arms]
    failed = campaign.campaign(specs, pre, par)
    if failed or pre:
        return 1 if failed else 0
    done = [d for d in (os.path.join(H, "runs", s["exp"], s["arm"], f"{s['label']}-{s['n']}") for s in specs) if os.path.exists(d + "/meta.json")]
    return max(results.report([d for d in done if f"/{arm}/" in d]) for arm in arms)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

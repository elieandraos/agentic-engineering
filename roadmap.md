# Agentic Engineering Roadmap

## Purpose

Agentic Engineering develops evidence-driven agent skills for understanding systems, planning work, implementing and reviewing changes with appropriate stack knowledge, and shipping verified releases.

The portable methodology stays independent of language and framework. Stack companions carry technology-specific knowledge, while consuming projects remain authoritative for their domain, repository conventions, and delivery environment.

This roadmap records practical next steps and longer-term possibilities, not completed work — Git history and the release log already record what shipped. Further changes should follow personal review and observed behavior in real projects.

## Skill testing

The regression suite lives in [`tests/`](tests/README.md): deterministic checks, targeted agent runs on disposable fixtures with a scripted human and a GitHub double, and comparative runs for redesigns. [`docs/developing-skills/development-methodology.md`](docs/developing-skills/development-methodology.md) describes when each is used. It replaces the earlier Promptfoo direction.

Still open: running the deterministic checks in CI; a fixture for a second stack; waves of more than three issues; and comparing models per kind of task against the same contracts.

## Skill activation

Version 3.0.0 reworked skill descriptions so that natural requests activate the right skill, measured with activation probes. Still open: whether a loaded stack companion leads to the right rule files being read in real projects. A baseline exists: in one consuming project's transcripts from 3–30 November 2026, before the v2.6.0 restructure, 54 sessions activated `laravel-inertia-stack` or read its files and 32 of them loaded only `SKILL.md`.

## Consumer-side Agent

Investigate a consumer-side Agentic Engineering agent that lives with a project using the skills and maintains the relationship between that project and the canonical ecosystem.

The agent should help notice and investigate reusable findings from normal engineering work, classify whether they belong to project knowledge, stack knowledge, portable methodology, framework knowledge, runtime behavior, or nowhere canonical, and compare candidates with current guidance before recommending a change.

When a canonical change is approved, the agent may eventually manage the cross-repository mechanics around that decision: preserve compact evidence, prepare an Agentic Engineering branch and patch, validate the authoring, open the repository's normal PR, and later support an approved release and consumer refresh. It should understand the skill-authoring methodology, skill ownership boundaries, skill-consumption guidance, canonical repository conventions, and the consuming project's installed skill state without duplicating those sources.

Human approval remains the publication boundary. The agent does not silently promote findings, merge its own changes, publish releases, or refresh a consumer unexpectedly. It is not a lifecycle skill, worker orchestrator, replacement for `steward-it`, or generic project manager.

The exact artifact, runtime integration, installation mechanism, persistence model, and eventual name remain research questions. Start from [`docs/research/consumer-agent.md`](docs/research/consumer-agent.md) and validate the smallest useful consumer-side responsibility before implementation.

## Historical execution-layer research

`implement-it` supports several issues in parallel on request (`skills/implement-it/rules/parallel.md`). An orchestrator, model router or worker-provisioning layer is not planned, and neither document below is a commitment to one.

[`docs/research/parallel-final-reconciliation.md`](docs/research/parallel-final-reconciliation.md) is the historical record of the v2 parallel methodology; the earlier smoke tests, dry runs, and orchestration analyses it reconciled remain available at tag `v2.2.2`. [`docs/research/model-routing.md`](docs/research/model-routing.md) retains the dormant runtime-model investigation.

## Future directions

These are possibilities, not commitments or a prescribed order:

- develop lightweight consumption and refresh tooling for projects that are not ready to adopt a repository-managed `npx skills` setup, building on the consumption modes documented in [`docs/using-skills/skill-consumption.md`](docs/using-skills/skill-consumption.md);
- compare behavior across multiple consuming projects to refine the portable / stack / project knowledge boundary;
- add stack or platform companions only when repeated real needs justify them; until another companion shows they hold there too, the engineering judgment and the portable parts of the testing guidance stay in `laravel-inertia-stack`, where their evidence comes from;
- use Project B as another cross-stack proving ground when a concrete candidate appears;
- explore a public landing page that tells the ecosystem's story through concise copy, interactive examples, and visual progression.

## Deferred questions

- Whether project maintenance needs its own capability: project rules and instructions, installed skills and their versions, dependency maintenance, obsolete workarounds and configuration, documentation currency, and memory and retained-context reconciliation. A `maintain-it` skill, distinct from `steward-it`, has been discussed but not approved. Gather evidence from practical maintenance sessions and establish whether existing skills can own these responsibilities before considering an eleventh skill.
- Who undoes issue closure when a milestone PR is rejected or materially revised after its issues have closed. Issues close before the milestone PR merges by design; neither `ship-it` nor `implement-it` owns reversing that.
- Whether `implement-it`'s mechanical companion-activation and commit-message checks stay proportionate. Revisit them if they prove unreliable or impose disproportionate overhead; their behavior across distinct consuming projects has not been analyzed.
- Revisit durable storage for canonical issue definitions if real interrupted-work recovery shows the current GitHub-query approach is insufficient.

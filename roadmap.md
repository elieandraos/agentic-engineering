# Agentic Engineering Roadmap

## Purpose

Agentic Engineering develops evidence-driven agent skills for understanding systems, planning work, implementing and reviewing changes with appropriate stack knowledge, and shipping verified releases.

The portable methodology stays independent of language and framework. Stack companions carry technology-specific knowledge, while consuming projects remain authoritative for their domain, repository conventions, and delivery environment.

This roadmap records practical next steps and longer-term possibilities, not completed work — Git history and the release log already record what shipped. Further changes should follow personal review and observed behavior in real projects.

## Skill testing

Explore repeatable testing using [`test-contracts.md`](docs/research/test-contracts.md) for expected behavior and [`scenarios.md`](docs/research/scenarios.md) for the case inventory and recorded evidence. Begin with a small selection of executable fixtures and explicit success criteria, preserving the distinction between source walkthroughs and observed runtime results.

- **Deterministic checks:** validate skill metadata and test shipped code, templates, and Git recipes against concrete expected outputs and state-preservation assertions.
- **Agent behavior evaluations:** exercise skill selection, review accuracy, scope boundaries, and approval handling in controlled project fixtures. Inspect actual actions and results, and repeat runs to assess consistency.
- **Framework choice:** an initial [Promptfoo](https://www.promptfoo.dev/docs/guides/test-agent-skills/) feasibility spike on `review-it` was reported successful; its record is not yet in this repository. [Anthropic's Skill Creator](https://claude.com/plugins/skill-creator) and the experimental [NVIDIA SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) remain alternatives to consider.

The direction the spike established: isolated temporary Git fixtures; real installed skills from a pinned repository version; Claude Agent SDK sessions; assertions against skill contracts, findings, tool usage and repository state; explicit trust boundaries and mutation restrictions; cost and execution measurements; and repeatable fixture setup and cleanup. Expansion beyond `review-it` — individual skill contracts, discovery and activation, routing, and cross-skill workflows — is its own initiative, not part of a guidance-refinement release. CI integration remains a future decision.

## Skill discovery, activation and routing

A dedicated investigation, separate from guidance refinements, into whether an agent:

- **discovers** that a relevant skill exists;
- **activates** it, loading it at the right time;
- **complies** with the loaded instructions;
- **routes** responsibility to the appropriate skill;
- reaches a correct engineering outcome.

The aim is to tell guidance deficiencies apart from discovery, activation and execution deficiencies. A loading baseline exists for `laravel-inertia-stack`: in one consuming project's transcripts from 3–30 November 2026, before the v2.6.0 restructure, 54 sessions activated the companion or read its files and 32 of them loaded only `SKILL.md`. That observation placed the responsibility map in `SKILL.md`; whether the v2.6.0 routing changes those loading counts is unmeasured. Earlier practical evidence showed that explicit routing to `review-it` improved its activation, and v2.6.2 addressed companion activation before PHP work. Scope and method remain to be decided.

## Consumer-side Agent

Investigate a consumer-side Agentic Engineering agent that lives with a project using the skills and maintains the relationship between that project and the canonical ecosystem.

The agent should help notice and investigate reusable findings from normal engineering work, classify whether they belong to project knowledge, stack knowledge, portable methodology, framework knowledge, runtime behavior, or nowhere canonical, and compare candidates with current guidance before recommending a change.

When a canonical change is approved, the agent may eventually manage the cross-repository mechanics around that decision: preserve compact evidence, prepare an Agentic Engineering branch and patch, validate the authoring, open the repository's normal PR, and later support an approved release and consumer refresh. It should understand the skill-authoring methodology, skill ownership boundaries, skill-consumption guidance, canonical repository conventions, and the consuming project's installed skill state without duplicating those sources.

Human approval remains the publication boundary. The agent does not silently promote findings, merge its own changes, publish releases, or refresh a consumer unexpectedly. It is not a lifecycle skill, worker orchestrator, replacement for `steward-it`, or generic project manager.

The exact artifact, runtime integration, installation mechanism, persistence model, and eventual name remain research questions. Start from [`docs/research/consumer-agent.md`](docs/research/consumer-agent.md) and validate the smallest useful consumer-side responsibility before implementation.

## Historical execution-layer research

Parallel implementation and orchestration work is no longer an active roadmap direction. The implemented worker-level conclusions are already reflected in the released methodology, and the research behind them has been consolidated. Neither document below is a commitment to an orchestrator, model router, worker-provisioning layer, or other execution architecture.

[`docs/research/parallel-final-reconciliation.md`](docs/research/parallel-final-reconciliation.md) is the single historical record of the released parallel methodology; the earlier smoke tests, dry runs, and orchestration analyses it reconciled remain available at tag `v2.2.2`. [`docs/research/model-routing.md`](docs/research/model-routing.md) retains the dormant runtime-model investigation.

## Future directions

These are possibilities, not commitments or a prescribed order:

- develop lightweight consumption and refresh tooling for projects that are not ready to adopt a repository-managed `npx skills` setup, building on the consumption modes documented in [`docs/skill-consumption.md`](docs/skill-consumption.md);
- compare behavior across multiple consuming projects to refine the portable / stack / project knowledge boundary;
- add stack or platform companions only when repeated real needs justify them; until another companion shows they hold there too, the engineering judgment and the portable parts of the testing guidance stay in `laravel-inertia-stack`, where their evidence comes from;
- use Project B as another cross-stack proving ground when a concrete candidate appears;
- explore a public landing page that tells the ecosystem's story through concise copy, interactive examples, and visual progression.

## Deferred questions

- Whether project maintenance needs its own capability: project rules and instructions, installed skills and their versions, dependency maintenance, obsolete workarounds and configuration, documentation currency, and memory and retained-context reconciliation. A `maintain-it` skill, distinct from `steward-it`, has been discussed but not approved. Gather evidence from practical maintenance sessions and establish whether existing skills can own these responsibilities before considering an eleventh skill.
- Who undoes issue closure when a milestone PR is rejected or materially revised after its issues have closed. Issues close before the milestone PR merges by design; neither `ship-it` nor `implement-it` owns reversing that.
- Whether `implement-it`'s mechanical companion-activation and commit-message checks stay proportionate. Revisit them if they prove unreliable or impose disproportionate overhead; their behavior across distinct consuming projects has not been analyzed.
- Revisit durable storage for canonical issue definitions if real interrupted-work recovery shows the current GitHub-query approach is insufficient.

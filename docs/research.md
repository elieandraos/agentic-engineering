# Research

**What do we still not know?** This page keeps the ideas, observations and open questions that a future investigation can start from.

Nothing here is guidance. The skills, the guides and the test suite hold what was accepted. The [roadmap](../roadmap.md) says why
the two larger directions matter; this page holds what is known about them so far.

| Label | What it means |
|---|---|
| **Evidence** | It was observed. The text says where, and how often |
| **Hypothesis** | It sounds right, and nobody has tested it |
| **Open** | A question without an answer |

Before you use an entry, check that the skills still say what it describes. An entry leaves this page when it is answered, adopted or no
longer matters.

## Consumer-side Agent

**The idea.** An agent that lives beside a project using the skills, and helps a lesson learned there reach this repository.

**Evidence**

- This has been done by hand many times. Findings from real projects shaped releases 2.2.2, 2.2.3 and 2.6.3 to 2.6.6. Each time
  somebody noticed the finding, compared it with the existing guidance, wrote a record and prepared the change.
- By hand, things get lost. One Laravel finding was understood in October and noted as a candidate. It then waited through seven
  releases.
- Most findings didn't deserve a new rule. Many were already covered, belonged to the framework, or concerned one project only.
- One observation can have several owners: a bug in the project, a gap in the Laravel skill and a question about the method.

**Hypotheses**

- The agent classifies before it proposes: project, stack, method, framework, runtime, a mistake in execution, or nothing reusable.
- It prefers sharpening an existing rule to adding one.
- It keeps a small record of each candidate, so that work can stop and resume. A record is evidence to weigh, not an instruction.
- Its definition stays portable. The repository, the installed version and the refresh command come from the project's
  configuration.
- A person approves every promotion, merge, release and refresh. The project's own delivery always comes first.

**Open**

- What is the smallest useful version? Perhaps it only answers *“could this be reusable?”*
- What form does it take, how is it installed, and where does it keep its records? Skills and agents are different things to a
  runtime.
- Should it notice findings by itself, or only when asked?

[The full study](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/consumer-agent.md) has the responsibilities, the boundaries and the example conversations.

## Model routing

**The idea.** Describe what a piece of work needs, and let the runtime choose the model and the reasoning effort.

**Evidence**, from Claude Code 2.1.281, in September 2026. Check it again before relying on it:

- A model can be chosen for the session, for a single subagent, or in an agent's definition. Effort could be set in a definition,
  but not for a single subagent.
- Session logs hold the model, effort, tokens and duration. They don't say whether a person had to correct the result.
- A small model answered two questions about Claude Code wrongly, and the larger model that had asked found the mistakes. That is one
  observation. It says nothing general about small models, but it shows that the price of a call isn't the price of a result.

**Hypotheses**

- The portable part is the need, not the model's name: depth of judgment, how open the task is, how costly a mistake would be, tools,
  isolation and context size.
- The unit is a piece of work, not a skill. One skill invocation can hold both kinds.
- The useful measure is cost including checking, correction and interruptions, for a correct result.

**Open**

- Do recurring kinds of work appear by themselves, or would we be inventing them?
- Can the model and the effort be connected reliably to the outcome?

[The full study](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/model-routing.md) has the details of the runtime.

## Unresolved findings

These were compared with the current skills in December 2026. What the skills had already settled was left out.

### Planning and investigation

These come from one planning session in one project. Whether they need a new rule, or only better use of existing ones, is open.

- **A relation has two directions.** “No renewal, so no tag” was right for the outgoing link, and wrong for a record that was itself a
  renewal.
- **Reused code brings its assumptions.** Validation written for an update can wrongly exempt a record when it is reused to create one.
- **“Exactly when” is a strong promise.** A criterion used it and left out a restriction stated in the issue's own context.
- **A record made from another needs a rule between them.** May a renewal overlap the term it renews? That is a product decision, and easy
  to miss.
- **Do approved issues need durable storage?** After an interruption, `plan-it` reads GitHub and asks for what it can't recover.

### Delivery

- **A review finding with no issue.** You ask for a review of a branch, it finds a defect, and you want it fixed. `implement-it` accepts
  an approved issue, or a CI correction from `ship-it`. This case has no stated way in.
- **Who undoes a closure?** Issues close before the milestone's pull request merges. If that pull request is rejected, no skill owns
  reopening them.
- **Are `implement-it`'s checks proportionate?** The question concerns loading companion skills and validating commit messages, across
  different projects.
- **More than three issues at once** has not been tested in a controlled run, including the cost of preparing that many worktrees.

### Laravel companion

- **Do agents open the right rule files?** In one project's sessions of November 2026, before the 2.6 reorganization, 32 of 54 loaded
  only the skill's main file. Nobody has measured it in a real project since.
- **Do the comment and PHPDoc rules work?** In one small comparison, a review found 4 of the 6 comments it should have. A plain request
  to tidy comments loaded no skill. The rules and the skill's description have changed since, and neither has been measured again.
- **`for()` guesses the relationship's name** from the related model. When they differ, it must be given. The factory guidance doesn't
  say so.
- **Seen once, not verified:** a flash message lost when a redirect passes authentication before Inertia's middleware. Also whether
  `Exceptions::fake()` stops Inertia's exception callback; the framework's source suggests that it doesn't.
- **Waiting for a second project:** when to share validation rules, form options or page options between similar requests, and when a
  repeated controller check should become middleware.

### Performance

`lab-it` has rules for conclusions based on measurements, and no scenario tests them yet. These ideas come from one project:

- A condition that changes nothing in the result can still guide the database's query planner. Removing one made it read six times as
  many rows.
- Compare what doesn't depend on the machine first: plans, pages read, number of queries.
- To know which locks a write takes, run it in an open transaction and read the database's lock tables.

### Documentation

- **Simple English in `document-it`.** Its README describes it as part of the approach, and its rules never ask for it explicitly.
  A candidate for a future change.
- **Changing what a document is for.** The rule exists since 2.6.5, and no scenario covers it.

### The ecosystem

- **Does maintaining a project need its own skill?** That means its instructions, installed skills, dependencies, old workarounds and
  retained notes. A `maintain-it` was discussed, not approved. First see whether existing skills can own the work.
- **Where is the line between method, stack and project?** Only more projects, and a second stack, can answer. Until then, some
  testing guidance that may be portable stays in the Laravel skill, where its evidence comes from.
- **Claude Code's `attributionSkill` keeps the last skill loaded.** In one session, 175 later records kept the name of a skill that wasn't
  doing the work. It was reported to Anthropic in September 2026 (receipt `79a76f51-15d8-4316-b980-08a1dccdec6b`), with no known
  answer. `steward-it` already treats the field with caution. To check again: load one skill, work without loading another,
  and read the label in the session log.

## Where are the older documents?

They were retired in December 2026, once what remained useful had a home. These links open them as they were in version 2.6.6:

| Document | Where its lasting value is now |
|---|---|
| [Test contracts](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/test-contracts.md) and [audit scenarios](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/scenarios.md) | The [test suite](../tests/README.md) and the guides on [testing architecture](developing-skills/testing-architecture.md) and [methodology](developing-skills/development-methodology.md) |
| [Parallel implementation](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/parallel-final-reconciliation.md) | `implement-it`'s [parallel rules](../skills/implement-it/rules/parallel.md), redesigned in version 3 |
| Laravel findings: [Phase 26](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/phase26-laravel-stack-findings.md), [backlog 407](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/backlog-407-laravel-stack-findings.md), [comments](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/php-comment-conventions-findings.md), [craftsmanship](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/implementation-craftsmanship-findings.md) | The [Laravel skill](../skills/laravel-inertia-stack/README.md), and the open points above |
| Findings across skills: [policies rebuild](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/policies-engine-rebuild-findings.md), [exception handling](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/exception-handling-findings.md), [design documentation](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/design-documentation-findings.md), [investigations](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/empirical-investigation-findings.md) | The skills they changed, and the open points above |
| [Policy lifecycle planning](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/policy-lifecycle-planning-findings.md) | “Planning and investigation”, above |
| [Telemetry feedback](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/feedback/claude-code-sticky-attribution.md) | `steward-it`'s [telemetry rule](../skills/steward-it/rules/telemetry.md), and “The ecosystem”, above |

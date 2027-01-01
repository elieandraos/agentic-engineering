# Agentic Engineering

**A framework for engineering reliable software and the agents that build it.**

Agentic Engineering turns human intent into well-defined engineering work, and gives coding agents a disciplined way to carry it
out, from the first architectural question to the published release. Agents can work in parallel, each within clear boundaries.
Verification and review gates stand between their work and its delivery, and the decisions that matter stay with you.

It is a **set of skills** your coding agent loads when the work needs them, and an **evaluation harness** that tests whether real agents
follow them. That harness is [Sage](tools/sage/README.md), a command-line tool. What it shows is used to improve the skills.

## Two dimensions, one discipline

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 250, "nodeSpacing": 26, "rankSpacing": 40}}}%%
flowchart TB
    subgraph A["ENGINEERING SOFTWARE WITH AI"]
        direction LR
        L["<b>Understand</b><br/>What exists, and what should change?"]
        B["<b>Build</b><br/>Code, tests and review"]
        S["<b>Deliver</b><br/>Pull request, CI, release"]
        L --> B --> S
    end
    subgraph Z["ENGINEERING HOW AI WORKS"]
        direction LR
        P["<b>Promise</b><br/>What must an agent always respect?"]
        T["<b>Experiment</b><br/>What does a real agent do?"]
        E["<b>Evidence</b><br/>What held, and what broke?"]
        P --> T --> E
    end
    A <-->|"real work shows problems, experiments bring better skills"| Z

    classDef software fill:#dbe7f5,stroke:#5b7fa8,color:#1b2a3a
    classDef agents fill:#f7e6c8,stroke:#b5853a,color:#3a2a10
    classDef frame fill:none,stroke:#8b949e,stroke-dasharray:4 4
    class L,B,S software
    class P,T,E agents
    class A,Z frame
```

## Engineering software with AI

These composable skills guide your coding agent from understanding a problem to delivering a solution.

### From idea to release

**Lab → Plan → Implement → Review → Ship**

| Skill | The question it answers |
|---|---|
| [`lab-it`](skills/lab-it/) | What exists, and what should change? |
| [`plan-it`](skills/plan-it/) | What work is needed? |
| [`implement-it`](skills/implement-it/) | How do we build it, and deliver it correctly? |
| [`review-it`](skills/review-it/) | Is the change sound? |
| [`ship-it`](skills/ship-it/) | How does finished work reach its destination? |

Four more help when you need them, at any moment:

| Skill | The question it answers | Try |
|---|---|---|
| [`pair-it`](skills/pair-it/) | How do we build it together? | *“Implement issue #42 and pair-program with me.”* |
| [`audit-it`](skills/audit-it/) | Is the existing system sound? | *“Audit the billing module for security and data-integrity risks.”* |
| [`document-it`](skills/document-it/) | How do we keep what we understand? | *“Is the authentication guide still accurate?”* |
| [`steward-it`](skills/steward-it/) | Why did that session go badly? | *“Why did this take so long?”* |

> **Independently callable, naturally composable, internally encapsulated.**

The lifecycle isn't a mandatory path. Ask for a review of a branch somebody else wrote, or start from an issue you wrote by hand.
Each skill reads the current state of your project, so none needs another to have run first. Together they form a complete
workflow, and none depends on how another works inside.

### Getting started

You need a GitHub repository and the GitHub CLI, signed in. In your project's folder:

```shell
npx skills add elieandraos/agentic-engineering
```

Choose the skills you need and the coding agent that should use them. Only the skills are installed in your project; Sage and the test
suite remain in this repository.

### Boring prompts. Serious engineering.

Say what you want, not how to do it. The method is already in the skills.

| You say | What happens | ◆ You decide |
|---|---|---|
| *“Plan how invoice exports should fit into the system.”* | The agent reads the real code, then asks only what the code can't answer | What the system should become |
| *“Turn the approved plan into GitHub issues.”* | It drafts issues that make sense on their own | Their content, then their creation |
| *“Implement issue #42.”* | It writes the code and its tests, checks what depends on them, and gets the change reviewed | Whether to commit and push, then whether to close the issue |
| *“Create the milestone PR.”* | It checks that the work is ready, and writes the pull request | Whether to merge |

The [workflow guide](docs/using-skills/workflow-guide.md) follows this feature from idea to release.

### Engineering principles

- **Evidence before assumptions.** The agent reads the real system before proposing a change, and claims only what it verified.
- **Human judgment.** The agent does the work, and you make the decisions that matter. A question isn't permission, and neither is a clean review.
- **Proportionate verification.** Checks match what a change can affect. A result is reused while the content it covers stays the same, and what
  changed is checked again.
- **Separation of knowledge.** The method is portable, stack knowledge lives in its own skill, and your project's rules stay in your project, where
  they win.

### Shared guidance across the skills

**Your project's decisions come first.** Before planning or delivering, the skills look in your project's own instructions, such as `CLAUDE.md`, for
its branches, commit conventions and release process. If a decision that matters is missing, the agent asks once and offers to write
the answer down.

**Everything they write follows the same principles.** Start with what the reader needs, claim only what was verified, and keep each text to its
own purpose, whether it is an issue, a commit, a pull request or a document. [More on shared guidance](shared/README.md)

### Used in real projects, across stacks

I've used Agentic Engineering in my own SaaS product, built with Laravel, Inertia and Vue; with my engineering team at work, using React
and Nuxt; and on Sage's own Python codebase without a Python stack companion.

The methodology is portable. Stack-specific knowledge stays separate.

### Laravel, my stack of choice

Laravel, Inertia, Vue and Pest are the stack I prefer to build with. Laravel Boost already gives agents good general advice for it. I made
[`laravel-inertia-stack`](skills/laravel-inertia-stack/) to work alongside Boost and add my own conventions: where Boost is silent, where I want
something more specific, and where I deliberately do it differently. The other skills load it when your project uses this stack, and your
project's own conventions still win.

The other nine skills don't depend on any stack.

## Engineering how AI works

### Why Sage exists

An instruction can be clear, and an agent may still skip it. The only way to know is to watch a real agent work.

### What it does

**[Sage](tools/sage/README.md)** is a command-line tool that puts real agents in prepared situations and checks what they do. It helps develop new
skills, maintain existing ones, investigate unexpected agent behavior, evaluate refinements and detect regressions.

Sage is the harness: it runs the evaluations. What they test is defined in Agentic Engineering's own [behavioral test suite](tests/README.md):
the contracts the skills must respect, the scenarios that test them, and the graders that check what happened.

**Real work → Observed problem → Controlled evaluation → Evidence-backed refinement → Regression validation → Better workflow**

### The evidence behind the skills

| 3,025 | 1,948 | 2,182 | 81 / 81 | 93 / 93 |
|:---:|:---:|:---:|:---:|:---:|
| real agent executions | recorded results | deterministic test cases, all passing | contracts with applicable evidence | scenarios with applicable evidence |

All contracts and scenarios have applicable behavioral evidence. **That doesn't mean every run went well: five of the 81 contracts have failures that are
still unresolved.** One scenario has results, but none yet about [the question it was made for](docs/research.md#delivery): are the approval rules found
again after a long conversation is shortened? [How to read these figures](docs/sage/guide.md#what-does-coverage-tell-me)

> **The most important one: a review can be claimed without having run.** When a long conversation is shortened and you then ask for a change, an agent can
> report a clean review that never happened. In the scenario that tests this in a session that stays open, 5 of 11 agents did, and one committed and pushed on
> that claim. After asking for a late change in a long session, you can say: *“run `review-it` on this change, then ask me again.”* This advice comes from what
> was observed; it wasn't tested as a procedure. [What is known, and what isn't](docs/research.md#a-review-that-is-claimed-but-never-ran)

**Applicable doesn't mean that the test project was verified.** With Laravel Boost's files, every contract and scenario has at least one run on a
project Sage could verify. About half of the results can't be verified, because they never recorded what their project was. [How many were
verified](docs/sage/guide.md#was-the-test-project-verified-too)

Two kinds of testing support the skills, and neither replaces the other:

- **Deterministic verification** shows, without AI, that the files fit together and that the tests catch planted mistakes. It
  can't show how an agent behaves.
- **Controlled behavioral evaluations** show what real agents did in small, prepared projects. They can't show how the skills hold up in every
  real project.

## Documentation

**Using the skills**

| To | Read |
|---|---|
| Follow a feature from idea to release | [Workflow guide](docs/using-skills/workflow-guide.md) |
| Install, share and update the skills | [Skill consumption](docs/using-skills/skill-consumption.md) |

**Developing the skills**

The development methodology guides you and your coding agent in developing, refining and maintaining skills. The agent follows it and uses Sage to
evaluate behavior; you decide, based on the evidence.

| To | Read |
|---|---|
| Develop, refine or maintain a skill | [Development methodology](docs/developing-skills/development-methodology.md) |
| Write a rule, and decide where it belongs | [Skill authoring](docs/developing-skills/skill-authoring-methodology.md) |
| Make a skill cheaper to use | [Skill optimization](docs/developing-skills/skill-optimization-methodology.md) |
| Edit guidance that several skills share | [Shared guidance](shared/README.md) |

**Sage and evaluations**

| To | Read |
|---|---|
| Discover what Sage is | [Sage](tools/sage/README.md) |
| Follow a first example, from a problem to recorded evidence | [Sage basics](docs/sage/basics.md) |
| Run experiments and understand the results | [Sage guide](docs/sage/guide.md) |
| Add or maintain tests and evidence | [Test suite](tests/README.md) |
| Understand how evaluations work inside | [Evaluation architecture](docs/sage/architecture.md) |

**The project itself**: [History](docs/history.md) · [Roadmap](roadmap.md) · [License](LICENSE)

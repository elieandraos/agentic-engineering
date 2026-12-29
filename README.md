# Agentic Engineering

**A framework for engineering reliable software and the agents that build it.**

Agentic Engineering turns human intent into well-defined engineering work, and gives coding agents a disciplined way to carry it
out, from the first architectural question to the published release. Agents can work in parallel, each within clear boundaries.
Verification and review gates stand between their work and its delivery, and the decisions that matter stay with you.

It is a set of skills your coding agent loads when the work needs them, and an evaluation harness that tests whether real agents
follow them. That harness is [Sage](tools/sage/README.md), a command-line tool. What it shows is used to improve the skills.

**What stands behind the skills**

| 2,599 | 1,537 | 1,771 | 80 / 80 | 88 / 88 |
|:---:|:---:|:---:|:---:|:---:|
| real agent executions | recorded results | deterministic test cases, all passing | contracts with applicable evidence | scenarios with applicable evidence |

All contracts and scenarios have applicable behavioral evidence. Four known failures remain in the record. [How to read these
figures](tools/sage/README.md#what-does-coverage-tell-me)

`./sage check` and `./sage coverage` print the state of your own copy.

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

- **[Engineering software with AI](#engineering-software-with-ai)** is what you install: ten skills for investigating, planning,
  building, reviewing and shipping software.
- **[Engineering how AI works](#engineering-how-ai-works)** is how those skills are made. Their promises are tested on real agents,
  and the failures are kept.

## Engineering software with AI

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

Choose the skills you need and the coding agent that should use them. Take `laravel-inertia-stack` only for a project on that
stack. Then open a new agent session and try something small: *“Review my current changes.”*

Your project receives the skills only. Sage and the tests stay here.

### Boring prompts. Serious engineering.

Say what you want, not how to do it. The method is already in the skills.

| You say | What happens | ◆ You decide |
|---|---|---|
| *“Plan how invoice exports should fit into the system.”* | The agent reads the real code, then asks only what the code can't answer | What the system should become |
| *“Turn the approved plan into GitHub issues.”* | It drafts issues that make sense on their own | Their content, then their creation |
| *“Implement issue #42.”* | It writes the code and its tests, checks what depends on them, and gets the change reviewed | Whether to commit and push, then whether to close the issue |
| *“Create the milestone PR.”* | It checks that the work is ready, and writes the pull request | Whether to merge |

The [workflow guide](docs/using-skills/workflow-guide.md) follows this feature from idea to release.

### What stays the same in every skill

- **Evidence before assumptions.** The agent reads the real system before proposing a change.
- **You decide, the agent does the work.** A question isn't permission, and neither is a clean review. The agent never merges.
- **Checks belong to exact content.** A test result or a review counts for the files it was obtained on. If they haven't changed, it
  isn't repeated. If they have, the affected part is checked again.
- **Parallel work, one conversation.** Several agents can build separate issues at once, each in its own worktree. They leave commits,
  pushes and GitHub to the main session, which combines their work, tests and reviews it, and brings it to you.
- **Your project's rules win.** The method is portable; branches, test commands and conventions come from your project.

### Shared guidance across the skills

Two things should feel the same whichever skill is working: how it respects your project, and how it writes.

**Your project's decisions are found once, then followed.** Branches, attribution lines in commits, when the full test suite runs, how a
release is made: the skills that plan and deliver look for these in your project's own instructions, such as `CLAUDE.md`. If a decision
that matters is missing, the agent asks once and offers to write the answer down for next time.

**Everything the skills write follows the same idea.** Start with what the reader needs, claim only what was verified, and keep each text
to its own purpose:

| Text | What it is for | Its writing rules |
|---|---|---|
| Issue | The problem, the scope and what must be true at the end | `plan-it`'s own |
| Commit | Why this change was made | Shared |
| Closing comment | What was delivered, and how it was verified | Shared |
| Pull request | What merges as a whole, and why it is ready | Shared |
| Release notes | What shipped, and why it matters to the people who use it | Shared |
| Technical document | How the system works now, or a design you approved | `document-it`'s own |

Behind this are two shared files, and each skill carries only what it uses:

- **How to find your project's decisions**: `plan-it`, `implement-it` and `ship-it`.
- **How to write what a delivery leaves behind**: `implement-it` and `ship-it`.

`plan-it` and `document-it` don't use the shared writing file. Issues and documents have different readers and a longer life, so each
keeps its own editorial rules, in the same spirit. More in [shared guidance](shared/README.md).

### Laravel engineering, with a point of view

The tenth skill, [`laravel-inertia-stack`](skills/laravel-inertia-stack/), brings conventions, blueprints and testing practices for
Laravel, Inertia, Vue 3 and Pest. It works alongside Laravel Boost: it **extends** Boost where Boost is silent, **specializes** its
general advice, and **overrides** it where the two deliberately differ. You don't call it. The other skills load it when your
project uses this stack.

The nine others assume no language or framework.

### Used in real projects, across stacks

I've used Agentic Engineering in my own SaaS product, built with Laravel, Inertia and Vue; with my engineering team at work, using React
and Nuxt; and on Sage's own Python codebase without a Python stack companion. [What that last one showed, and its
limits](docs/history.md#the-method-on-its-own-python-code)

The methodology is portable. Stack-specific knowledge stays separate.

## Engineering how AI works

An instruction can be clear, and an agent may still skip it. **[Sage](tools/sage/README.md)** is the command-line tool that shows what real
agents do with the skills. Use it to develop new skills, maintain existing ones, investigate unexpected agent behavior, evaluate refinements
and detect regressions.

**Real work → Observed problem → Controlled evaluation → Evidence-backed refinement → Regression validation → Better workflow**

> **New to Sage? Start here: [Improving a skill with Sage](docs/refining-skills-from-real-use.md).** One real example, from the sentence you
> type to the evidence that is kept. Your agent runs the steps; you make the decisions.

| Command | What it does | Uses AI? |
|---|---|---|
| `./sage check` | Tests Sage, the skills' files and the graders | No |
| `./sage run` | Puts a real agent in a prepared situation | Yes |
| `./sage compare` | Does the same with two versions of the skills | Yes |
| `./sage report` | Shows which promises held | No |
| `./sage record` | Keeps the audited results, failures included | No |
| `./sage coverage` | Tells which recorded results still apply | No |

Three kinds of evidence support the skills, and none replaces another:

| Evidence | What it shows | What it doesn't |
|---|---|---|
| **Deterministic verification** | The files fit together, and the tests catch planted mistakes | How an agent behaves |
| **Controlled behavioral evaluations** | What real agents did in small projects, with a simulated GitHub and one model | How the skills hold up in a real project, over weeks |
| **Demonstrated real-world use** | The method has been used in [real projects, on several stacks](#used-in-real-projects-across-stacks) | How the latest refinements behave there, until they have been used |

## Documentation

**Using the skills**

| To | Read |
|---|---|
| Follow a feature from idea to release | [Workflow guide](docs/using-skills/workflow-guide.md) |
| Install, share and update the skills | [Skill consumption](docs/using-skills/skill-consumption.md) |

**Developing the skills**

| To | Read |
|---|---|
| Follow a first example, from a problem to recorded evidence | [Improving a skill with Sage](docs/refining-skills-from-real-use.md) |
| Change a skill and show that it works | [Development methodology](docs/developing-skills/development-methodology.md) |
| Write a rule, and decide where it belongs | [Skill authoring](docs/developing-skills/skill-authoring-methodology.md) |
| Make a skill cheaper to use | [Skill optimization](docs/developing-skills/skill-optimization-methodology.md) |
| Run experiments | [Sage](tools/sage/README.md) · [Test suite](tests/README.md) |
| Understand how the tests know what an agent did | [Testing architecture](docs/developing-skills/testing-architecture.md) |
| Edit guidance that several skills share | [Shared guidance](shared/README.md) |

**The project itself**: [History](docs/history.md) · [Roadmap](roadmap.md) · [License](LICENSE)

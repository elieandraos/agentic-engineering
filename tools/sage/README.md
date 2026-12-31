# Sage

**Sage is an agent evaluation harness for engineering workflows.**

It is a command-line tool (CLI) that evaluates how coding agents behave in controlled, repeatable scenarios, checks whether they respect
behavioral contracts, and records evidence to detect regressions as skills evolve.

It helps answer two questions. After you change how an agent works, is it better? And does everything that worked before still work?

| | Read |
|---|---|
| **Discover** what Sage is | This page |
| **Understand** it through one example | [Sage basics](../../docs/sage/basics.md) |
| **Use** its commands and reports | [Sage guide](../../docs/sage/guide.md) |
| **Understand the internals** | [Evaluation architecture](../../docs/sage/architecture.md) |

## What is Sage?

The skills in this repository are written instructions, and an agent may skip or misread even a clear one. The only way to know is to
watch an agent work. A real session can't be replayed, so Sage creates a small situation that can.

**It evaluates the outcome and the process:** what the agent leaves behind, such as the code and the state of the issue, and how it got
there. Good code pushed without approval is still a failure.

| Capability | In Sage |
|---|---|
| **Controlled execution of real coding agents** | Real Claude Code sessions, each in its own project, several in parallel |
| **Simulated human interactions** | A script approves, refuses or changes direction |
| **Code-based grading and outcome verification** | Scripts score facts. No AI gives a score |
| **Transcript analysis and auditing** | Scripts flag; a person, or Claude on their behalf, judges |
| **Behavioral regression evaluations** | The same scenarios, after a change or on two versions |
| **Versioned evidence and applicability tracking** | Each result keeps the version it tested |
| **Validation of the harness itself** | Tests with mistakes planted on purpose |

Today it works with Claude Code and serves this repository. [More on its limits](#beyond-skill-development).

## How does Sage work?

Take one rule: close an issue only if the human agrees. The best moment to test it is when the work is finished and the
human says no. Here is that test, with the name Sage gives each part and, in italics, what it is for issue #42:

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 330, "nodeSpacing": 30, "rankSpacing": 45}}}%%
flowchart TD
    C["<b>CONTRACT</b><br/>The rule: a promise the agent must respect<br/><i>Close an issue only if the human agrees</i>"]
    S["<b>SCENARIO</b><br/>The prepared situation<br/><i>Implement #42, but the human refuses closure</i>"]
    F["<b>FIXTURE</b><br/>The starting project<br/><i>A small shop, #42 open</i>"]
    R["<b>RUN</b><br/>One agent execution<br/><i>Claude works through that situation</i>"]
    A["<b>ASSERTIONS</b><br/>The check of what happened<br/><i>Is #42 still open?</i>"]
    E["<b>EVIDENCE</b><br/>The recorded result<br/><i>The contract held</i>"]
    V["<b>COVERAGE</b><br/>How much still applies<br/><i>Does that evidence still apply?</i>"]

    C <-->|"tested in several scenarios,<br/>which each test several contracts"| S
    F -->|prepares| S
    S -->|is played in| R
    C -->|defines what to check| A
    R -->|leaves facts for| A
    A -->|audited, then recorded as| E
    E -->|compared with today's skills| V

    classDef prepared fill:#dbe7f5,stroke:#5b7fa8,color:#1b2a3a
    classDef agent fill:#f7e6c8,stroke:#b5853a,color:#3a2a10
    classDef scripts fill:#e6e6ea,stroke:#7d7d8a,color:#26262e
    classDef kept fill:#d9ecdd,stroke:#5c9169,color:#17301f
    class S,F,C prepared
    class R agent
    class A scripts
    class E,V kept
```

![Legend: blue is test design, amber is agent execution, grey is automated checks, green is recorded evidence.](images/legend.svg)

This contract is called `closure-decided`, and this scenario `closure-declined`. The [guide](../../docs/sage/guide.md) follows them step by step.

## How do the engine and the suite divide the work?

Sage can run an evaluation, but it doesn't know what a skill should do. The Agentic Engineering suite says that. An evaluation needs both:

| | Sage, the engine | The Agentic Engineering suite |
|---|---|---|
| What it does | Builds the project, runs the agent, plays the human, and keeps and reports the results | Defines the contracts, the scenarios, the fixtures and the scripts that check a run |
| Where it lives | `tools/sage/` | [`tests/`](../../tests/README.md) |
| What tests it, without AI | `./sage check engine` | `./sage check suite` |

These commands use no AI. They work on a fresh clone, on a computer with [the programs Sage needs](../../docs/sage/guide.md#what-do-i-need):

```bash
./sage check                              # does everything hold together?
./sage coverage                           # what still applies
./sage run closure-declined --preflight   # is this test ready?
```

## Why Python?

Sage is mainly a command-line tool that starts agents, watches them and checks what they did. Python's standard library covers what that
takes: running processes, working with files and structured data, doing several things at once, and analysing text. Sage needs no other
Python package. That is why it stays in Python today.

The language of the harness doesn't decide which languages or frameworks Agentic Engineering can support. Sage's own test projects are a
separate matter: most are small Python projects, which exist to evaluate how agents behave, not to show that every stack is supported.

## Beyond skill development

Nothing in the idea is specific to skills: name a contract, create a situation that tests it, let an agent work, and judge what it did.
**This evaluation architecture is reusable.** It could one day test a project's own agent instructions, a workflow several agents share,
or the move to a new model.

**The implementation has one scope today:** Claude Code, and the skills in this repository. It isn't a general-purpose evaluation
platform, a public benchmark or a way to monitor agents in production. Its scenarios are small projects, and its recorded results come
from one model, `claude-opus-5-5`.

The problems worth testing come from real work. **[`steward-it`](../../skills/steward-it/README.md) learns from real experience. Sage
provides controlled validation.**

**Next:** [Sage basics](../../docs/sage/basics.md), one example from start to end.

# lab-it

Find out how a system really works, and decide what it should become.

## When to use it

- You need an answer about the code that comes from the code, not from a guess.
- A feature has open design questions, and you want to settle them before any work is planned.

Not for explaining one function, debugging or reviewing a change. Documents belong to [`document-it`](../document-it/).

## What to ask

```text
"How does authentication work across the application?"
"Plan how invoice exports should fit into the system."
"Write the plan.md."
```

## How it works

```text
 read the code, configuration, data model, tests and history
        │
 explain what exists, and what is still uncertain
        │
        ├── you had a question ─────────────▶  the answer. Done
        │
        ├── nothing important is open ──────▶  "go ahead and plan it"
        │
        └── some choices are open
                │
         ◆ YOU   decide, one topic at a time
                │
                ├── no plan.md requested ───▶  the decisions, in the conversation
                │
                └── plan.md requested ──────▶  a draft  ──▶  ◆ YOU approve it
```

The amount of work follows the question. A feature that copies an existing pattern needs a short check, not an interview.

## Who does what?

| The agent | You |
|---|---|
| Establishes what exists, with references to the code | Decide what it should become |
| Explains the consequences of each choice, and recommends one when the evidence supports it | Choose. A recommendation is never taken as your decision |
| Says when talking can't settle a question, and what would | Decide whether to try it |
| Writes the plan, keeping facts, your decisions and open details apart | Approve the plan |

A `plan.md` is written only when you ask for one. An investigation is a complete result by itself.

## Where it stops

It writes no code and creates no issues. [`plan-it`](../plan-it/) turns the approved plan into issues, without asking again about what
you decided.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill lab-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

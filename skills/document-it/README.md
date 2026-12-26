# document-it

Write, update and check technical documents, based on what is true.

## When to use it

- Something needs a document: a system, a procedure, an integration, a cost, a design you approved, a product rule.
- A document no longer matches the code, or you want it changed.
- You want to know whether a document can still be trusted.

Not for typos, debugging or reviewing code. An approved `plan.md` stays with [`lab-it`](../lab-it/).

## What to ask

```text
"Document the billing architecture."
"Update the architecture guide to match the code."
"Is the authentication guide still accurate?"
"Write a deployment and recovery handbook."
```

## How it works

```text
 what do we already know, and is it still true?
        │
        ├── not enough ──▶  lab-it investigates  ──┐
        │                                          │
        ◀──────────────────────────────────────────┘
        │
        ├── a new document ─────▶  ◆ YOU  confirm the facts, unless you already have
        │                               │
        │                             write it ──┐
        │                                        ├──▶  review it, fix what is wrong. Done
        ├── an existing one ────▶  update it ────┘
        │
        └── a check ────────────▶  a list of findings. Nothing is changed
```

An update follows every statement the change affects, and leaves the rest alone. The document keeps its place.

## Who does what?

| The agent | You |
|---|---|
| Checks each important statement against the system | Confirm the facts before a new document is written |
| Chooses a structure that fits the reader | Ask for another purpose, audience or style |
| Marks plans as plans and estimates as estimates | Settle the questions that are still open |
| Reviews its own document before calling it finished | Decide what to do with the findings of a check |

It writes Markdown, in `docs/` or where you say.

## Where it stops

It doesn't decide open questions, and it doesn't generate API specifications. It doesn't commit either.

**Who reviews the documents in a code change?** Always one review, never two:

| The document was | Its review is |
|---|---|
| Written or updated with this skill, and not touched since | The one this skill did before finishing. It names the files and the exact content |
| Changed without this skill, or edited afterwards | This skill's review of that change, when the change contains only documents |
| Changed together with code, and not reviewed yet | [`review-it`](../review-it/), which applies this skill's review to the documents |

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill document-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

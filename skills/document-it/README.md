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
"Write down the refund rules we agreed on."
```

## What can it document?

Much more than code. What changes from one subject to the next is what the reader must be able to do afterwards:

| Subject | For example | The reader can |
|---|---|---|
| Software architecture | How billing works, and why | Understand it and change it safely |
| An approved design | The export feature you agreed on, not built yet | Know what was decided, and that it doesn't exist yet |
| Infrastructure and its costs | Where the system runs, and what it costs | Judge a change or an expense |
| Operations | Deployment, backup and recovery | Carry out the procedure safely |
| Product and business rules | Who may refund an order, and until when | Apply the exact rule, limits included |
| Business intelligence | What “active customer” means in a report | Trust a number, and know where it comes from |
| Integrations | How payments reach the provider and come back | Connect to it, or find the fault |

These are examples, not types to choose from. One document can serve several needs.

## How does it write?

- **In simple English.** The idea comes before its technical name. Verified facts are stated plainly, and what is uncertain is called
  uncertain.
- **At the depth the reader needs.** There is no template and no fixed list of sections. A recovery procedure and an architecture guide
  don't look alike.
- **With visuals that earn their place.** A diagram shows movement or relationships, and a table compares. Neither repeats the
  paragraph beside it.
- **With practical examples**: a real command, a real case, a rule applied to a date.
- **One explanation, one home.** Each idea is explained in one document, and the others link to it.
- **As the system is now.** The story of how it got there stays in commits and pull requests. The reasons that still matter are kept.

These rules are the skill's own, in [`doc-style.md`](rules/doc-style.md). Your project's documentation conventions decide where
documents live, and its accepted documents set the tone.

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

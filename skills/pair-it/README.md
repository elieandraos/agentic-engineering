# pair-it

Build the code together with the agent, one step at a time.

## When to use it

When you want to take part in the work and understand the code while it is written. It works alone or with
[`implement-it`](../implement-it/), and starts only when you ask for it.

## What to ask

```text
"Pair-program with me on this feature."
"Implement issue #42 and pair-program with me."
```

## How it works

```text
 a short list of steps, which you can change
        │
        ▼   for each step
 explain what will change, and why
        │
 ◆ YOU   approve this step
        │
 write it, and test it
        │
 walk through the real code
        │
 ◆ YOU   ask, disagree, or edit it yourself
        │
 ◆ YOU   say when to continue  ──▶  next step
        │
        ▼   at the end
 recall what was explored, and suggest what is worth documenting
```

## Who does what?

| The agent | You |
|---|---|
| Proposes small steps | Change their order or size |
| Explains the reason before the mechanics | Ask as much as you want. A question never means "continue" |
| Gives its opinion, and compares alternatives | Prefer another trade-off, if you do |
| Checks your edits and keeps them | Edit the code |

## A step isn't a commit

A step is a piece small enough to discuss. A commit is a piece of finished work that makes sense in the history. They sometimes match.

One clear answer can close a step and approve the next, once the agent has explained it. Even so, approving a step approves only that
step. When the last one is done, the normal review, approval and delivery still
follow. With `implement-it`, that is its usual lifecycle.

## Where it stops

It changes how you work together, not what gets built or how it is delivered.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill pair-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

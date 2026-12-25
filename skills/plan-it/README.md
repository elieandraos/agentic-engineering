# plan-it

Turn a feature request, or an approved plan, into GitHub issues that are ready to implement.

## When to use it

- You want to build something and need the work laid out.
- [`lab-it`](../lab-it/) produced a plan, in a `plan.md` or in the conversation, and you approved it.
- Someone found a problem, and you want to know whether it deserves an issue.

## What to ask

```text
"Plan invoice exports into GitHub issues."
"Turn the approved plan.md into GitHub issues."
"Investigate whether this bug belongs in the backlog."
```

## How it works

```text
 a feature request      an approved plan      an unexpected finding
        │                      │                       │
 ask about the scope           │                check that it is real
        │                      │                       │
        └──────────────────────┴───────────────────────┘
                               │
              draft the issues, in the order they depend on each other
                               │
              review them
                               │
        ◆ YOU   approve the content          the full text of each issue
                               │
        ◆ YOU   approve the creation         the final list, milestone, labels, assignees
                               │
              create the issues, then read each one back from GitHub
```

An approved plan has already settled the scope, so those questions are skipped.

## Who does what?

| The agent | You |
|---|---|
| Asks what the scope still leaves open | Answer |
| Checks facts about the system before stating them in an issue | – |
| Drafts, orders and reviews the issues | Approve the content |
| Proposes the milestone, labels and assignees | Approve the creation |
| Creates the issues and validates them | – |

**The two approvals are always separate questions.** Agreeing with the text doesn't create anything, and an unsure answer
approves nothing. If the text changes, you see the complete issue again.

If creation is interrupted, ask to continue: it checks what already exists and creates only what is missing. In a new session it
also needs to know what you approved. If nothing shows that, it asks you again.

## What a good issue looks like

It makes sense on its own. Someone who never saw the plan or the conversation can read it, build it and know when it is done.

## Where it stops

It writes no code. [`implement-it`](../implement-it/) builds the issues. It works with GitHub milestones, labels and issues, and with
no other tracker.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill plan-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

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

| Part | What it tells the reader | For *“Billing: add invoice export”* |
|---|---|---|
| **Context** | The problem, the result wanted, what is in scope and what isn't, and what it depends on | Accountants retype invoices by hand. CSV only; PDF is out of scope |
| **Tasks** | The work to deliver, as checkboxes | Add the export, add it to the invoice page, tests |
| **Acceptance criteria** | What must be true at the end, whatever the code looks like | An accountant never receives another company's invoices |
| **Tests** | The behavior that needs proof, when the rest doesn't make it obvious | One case inside the company, one across companies |

The last two are optional: a small issue often doesn't need them.

**It says what must be true, not how to code it.** An issue may name an existing part of the system when that makes the scope clear. It
doesn't list the classes to write or explain the test code. Those choices belong to whoever builds it, with the real code in
front of them.

**It explains decisions instead of pointing at them.** “Implements decision 7” helps nobody who hasn't read the plan, so the issue gives
the reason itself. A title says what changes, in words you can scan in a long list. An issue asks only for proof that can exist when
it is closed, so it never waits for the CI run of a later pull request.

These writing rules are `plan-it`'s own, in [`issue-conventions.md`](rules/issue-conventions.md).

## What does it take from your project?

- **The delivery policy**, before it places an issue in a milestone, in a backlog or in neither. That choice decides which branch the
  work lands on, and how it ships.
- **Your conventions** for milestones, labels and assignees. It reuses what exists, and never presents a habit it noticed as your rule.

Where your project says nothing, it proposes and you decide.

## Where it stops

It writes no code. [`implement-it`](../implement-it/) builds the issues. It works with GitHub milestones, labels and issues, and with
no other tracker.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill plan-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

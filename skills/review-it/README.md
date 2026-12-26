# review-it

Check a change before you rely on it. It reports what it finds, and fixes nothing.

## When to use it

- Before you open or merge a pull request.
- To check your own uncommitted work.
- On a branch someone else wrote. It needs no issue and no earlier session.

[`implement-it`](../implement-it/) also calls it before asking for your approval.

## What to ask

```text
"Review my current changes."
"Review this branch before I open a PR."
"Review PR #42."
```

## How it works

```text
 what is being reviewed, against what, and what was it meant to do?
        │
 list every changed file, and how each will be checked
        │
        ├── code, tests, configuration ──▶  the checklist
        │                                     └─ stored data, public interfaces or test tools?
        │                                        deeper checks for those
        └── documents ───────────────────▶  document-it's review, unless it was already done
        │
 prove each finding in the code, or drop it
        │
 Clean   ·   Findings remain   ·   Inconclusive
```

The checklist covers what the issue asked for, correctness, security, data, regressions, architecture, maintainability,
conventions, tests, and changes nobody asked for.

After a fix, it reviews only the fix and what it can affect, not everything again.

## Reading the result

| Result | Meaning |
|---|---|
| **Clean** | Everything was inspected, and nothing needs fixing |
| **Findings remain** | Each problem is listed, the most serious first, with its proof |
| **Inconclusive** | Something prevented a real answer, and the report says what |

The report also says:

- **What was inspected**: the files, and the exact content they had. If that content changes, the review no longer covers the change.
- **Who was looking**: a **fresh** session, or the **same session** that wrote the code. For an independent opinion, open a new session.

A problem that was already there before the change is mentioned briefly. It isn't counted against the change.

## Who does what?

| The agent | You |
|---|---|
| Inspects and reports | Decide what to do with the findings |
| Asks only when a doubt would change the review | Answer |

**A clean review isn't an approval.** It informs your decision.

## Where it stops

It never edits, commits, approves or merges, even when the fix is obvious. `implement-it` makes corrections. To check a system as it
runs today, use [`audit-it`](../audit-it/).

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill review-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

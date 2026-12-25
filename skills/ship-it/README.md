# ship-it

Deliver finished work: pull requests, CI, milestones and releases.

## When to use it

- To know whether work is ready for a pull request, or to open one.
- To find out why CI fails.
- To close a milestone.
- To prepare or publish a release.

Each works on its own. It starts from what GitHub shows now, not from an earlier session.

## What to ask

```text
"Is this milestone ready for its pull request?"
"Create the milestone PR."
"Why is CI failing on this PR?"
"Close the milestone."
"Prepare the release."
```

## How it works

This is a common order. Your project's rules decide which steps exist and in what order.

```text
 check that the work is ready
        │
 ◆ YOU   ask for the pull request  ──▶  it is created and checked
        │
 watch CI
        ├── red ──▶ find the cause, propose a fix ──▶ ◆ YOU authorize it ──▶ implement-it fixes it ──┐
        │        ◀────────────────────────────────────────────────────────────────────────────────────┘
        └── green
        │
 ◆ YOU   review and merge
        │
 ◆ YOU   ask to close the milestone
        │
 prepare the release
        │
 ◆ YOU   approve the version, the commit and the notes  ──▶  published and checked
```

## Who does what?

| The agent | You |
|---|---|
| Says whether the work is ready | Ask for the pull request |
| Writes the description | Ask to see it first, if you want to |
| Finds the cause of a CI failure | Authorize the fix |
| – | Review and merge |
| Checks that the milestone is complete | Ask to close it |
| Prepares the release notes | Approve exactly what is published |

**A question changes nothing.** "Is it ready?" gets a report. "Create the PR" is a decision, so it isn't asked again.

**A release needs its own approval.** Asking to publish doesn't approve notes you haven't seen. If the version, the commit or the
text changes, you are asked again.

## Where it stops

It never merges and never deploys. It writes no code: [`implement-it`](../implement-it/) does, and it also closes the issues, before
the pull request is merged.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill ship-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

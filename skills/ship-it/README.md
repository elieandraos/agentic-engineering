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
| Says whether the work is ready | Confirm that you tried the finished milestone yourself |
| Creates the pull request, unless one is already open | Ask for it |
| Writes the description | Ask to see it first, if you want to |
| Finds the cause of a CI failure | Authorize the fix |
| – | Review and merge |
| Checks that the milestone is complete | Ask to close it |
| Prepares the release notes | Approve exactly what is published |

**A question changes nothing.** "Is it ready?" gets a report. "Create the PR" is a decision, so it isn't asked again.

**A pull request is no reason to run the tests again.** The agent looks for proof that already exists, in this order:

1. A result recorded for this content, such as an issue's closing comment or a CI run. It names it, and reuses it.
2. What your project's rules require at this step. It does that without asking, and leaves to CI what they leave to CI.
3. If neither gives an answer, it says what is missing and ◆ asks before running the full test suite.

**A release needs its own approval.** Asking to publish doesn't approve notes you haven't seen. If the version, the commit or the
text changes, you are asked again.

## What does it take from your project?

Your project's instructions shape the whole delivery:

- where a pull request goes, and what must pass before it;
- whether there is a `dev` branch to promote, or only `main`;
- how versions are numbered, and how a release is published;
- when a milestone closes, compared with its release.

If a decision that matters is missing, it asks once and offers to write your answer down. For example, when nothing says where a pull
request goes, it looks at the branches and at earlier pull requests. If they don't all point to one branch, it asks you.

## What does it write?

| Text | What it tells the reader |
|---|---|
| Pull request | What merges as a whole, and the tests, review and acceptance behind it |
| Release notes | What shipped and why it matters, for the people who use or run the system |

They follow the same [writing rules](shared/writing.md) as `implement-it`'s commits and closing comments. Each text summarizes the one
below it and never copies it: release notes aren't a list of commits, and technical detail appears only when someone must act on
it.

## Where it stops

It never merges and never deploys. It writes no code: [`implement-it`](../implement-it/) does, and it also closes the issues, before
the pull request is merged. Not every project needs every step: a small fix can go through a pull request without a milestone, and a
milestone can close without a release.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill ship-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

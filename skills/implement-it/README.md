# implement-it

Take an approved GitHub issue from code to pushed commits and a closed issue.

## When to use it

- To implement an issue, or several at once.
- To commit, push or close work that already exists, also in a new session.
- To see what comes next in a milestone.
- To make a fix that [`ship-it`](../ship-it/) found in CI and you authorized.

## What to ask

```text
"Implement issue #42."
"Implement issues #42 and #43 in parallel."
"Commit and push the work for issue #42."
"Close issue #42."
"What's next in this milestone?"
"Configure Agentic Engineering for this project."
```

## How it works

```text
 check the branch, the issue's dependencies and any work already there
        │
 load the skills this work needs, such as a stack skill
        │
 write the code and its tests
        │
 run the tests of the change, and of the code that depends on it
        │
 ◆ YOU   run the full test suite?         only if nothing has settled it
        │
 review:  code ──▶ review-it      documents ──▶ document-it
        │
 fix what the review finds, then review the fixes
        │
 ◆ YOU   approve, commit and push?        one answer covers all three
        │
 build the commits, push them, check the remote
        │
 ◆ YOU   close the issue?
        │
 say what this changes for other issues, and what is next
```

## Who does what?

| The agent | You |
|---|---|
| Finds the right branch in your project's rules | Answer, if the rules don't say |
| Writes and tests the code | Decide on the full test suite, unless the issue or your project already does |
| Gets the change reviewed and fixes the findings | Approve the implementation |
| Splits the work into commits that each make sense alone | Ask to see that plan, if you want to |
| Pushes, and confirms that the remote has the commits | Decide whether the issue is closed |
| Recommends the next issue | Choose it |

Work that was already in your checkout stays untouched, and is never committed with the issue.

**An approval covers the content you saw.** What happens next depends on what you say:

| You say | The agent |
|---|---|
| "Approved." | Commits and pushes that exact content. It doesn't close the issue: that is the next question |
| "Approved, but rename that button first." | Makes the change, tests and reviews it, then delivers |
| "Rename that button first." | Makes the change, tests and reviews it, then asks again |
| "Yes, close it." | Commits and pushes nothing, and asks for the approval again. Closing is a separate decision |

If the content changes for any other reason, it asks again. Before committing, it also confirms that a real review covers that content. If its
report had claimed one that never ran, it says so, runs it and asks again.

**The review names what it inspected.** A test result or a review counts only for the exact files it was obtained on. While they stay the
same, neither is repeated. The report also says whether the review ran in the same session or in a fresh one.

## What does it take from your project?

It reads your project's instructions, such as `CLAUDE.md`, before the decisions they govern:

- which branch the work belongs on;
- whether commits carry attribution lines, such as `Co-Authored-By`;
- when the full test suite must run;
- what comes after the last issue of a milestone.

If something that matters is missing, it asks once and offers to write your answer down. Your project can add steps, but it can't remove
your approval, the tests or the review.

## What does it write?

| Text | What it tells the reader |
|---|---|
| Commit | Why this change was made: one decision, stated as its result |
| Closing comment | What was delivered, how it was verified, and what wasn't |
| Note on another issue | Only what that issue needs to know |

They follow [writing rules](shared/writing.md) shared with `ship-it`: verified results first, no list of files, and nothing that another
text already says.

## Several issues in parallel

```text
 agent for #42 ──┐
 agent for #43 ──┼──▶  main session: combine, test, review  ──▶  ◆ YOU  ──▶  commits issue by issue
 agent for #44 ──┘                                                            one push
```

| Each issue's agent | The main session |
|---|---|
| Works on one issue, in its own Git worktree | Creates the worktrees and gives out the issues |
| Tests that issue, and the code that depends on it | Combines the finished issues. Only it tests that they work together |
| Hands over its work, or the question that blocks it | Gets each issue reviewed, and talks to you |
| Makes the corrections to its issue | Commits, pushes and asks about closing |

You approve once, and can accept, change or reject each issue on its own. A change you ask for goes back to that issue's agent, and is
reviewed before you are asked again. A blocked issue doesn't hold up the others, and its worktree is kept.

## Starting in the middle

It reads the state of Git and GitHub, and never assumes that existing work was tested or approved.

| You ask | It first checks | Then |
|---|---|---|
| Commit and push | Tests and review, where there is no proof. It may ask about the full test suite | Delivers. Asks for approval if the content had to change |
| Push | The commits that aren't on the remote yet | Pushes without running tests, and says what was never verified |
| Close | That the commits are on the remote | Closes. Your request is the decision |
| What's next | The milestone on GitHub | Reports only |

## Where it stops

One issue is one request: finishing it doesn't start the next. Pull requests, CI, milestones and releases belong to
[`ship-it`](../ship-it/). Deciding what to build belongs to [`plan-it`](../plan-it/).

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill implement-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

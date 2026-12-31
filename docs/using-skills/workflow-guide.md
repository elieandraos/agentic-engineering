# Workflow Guide

**How do you build software with these skills?** This guide shows what to ask for, what the agent does, and where you decide (◆).

**What this document owns.** It explains how the skills work together. What one skill does is in its own README.
Installing and updating skills is in [skill consumption](skill-consumption.md). Changing a skill is in the
[development methodology](../developing-skills/development-methodology.md).

## What is the idea?

You say what you want. The agent investigates, writes, tests and checks. You make the decisions that matter, and the agent
stops to ask for them.

```text
            lab-it    ──▶   plan-it   ──▶   implement-it  ──▶      ship-it
                                               │      ▲
                                               ▼      │
                                              review-it

 Question   What exists?    What work       How do we build it?    Is it ready
            What should     is needed?      Is it correct?         to deliver?
            change?

 Result     an answer, or   GitHub          commits, and a         a pull request,
            a plan.md       issues          closed issue           a release
```

You can start anywhere. A small fix may need only one issue and `implement-it`. A question about the code may need only `lab-it`.
No skill requires that another one ran before it: `implement-it` needs an issue, whoever wrote it. In short, the skills are
**independently callable, naturally composable, internally encapsulated.**

Five more skills help when you need them:

| Skill | Ask for it when |
|---|---|
| `pair-it` | You want to build together, step by step, and understand the code as it is written |
| `audit-it` | You want to know whether the existing system is safe and sound |
| `document-it` | You want a document written, updated or checked |
| `steward-it` | A session went badly and you want to know why |
| `laravel-inertia-stack` | Your project uses Laravel, Inertia and Vue. It loads with the others; you don't call it |

## Who does what?

| The agent | You |
|---|---|
| Reads the code before proposing anything | Say what the system should become |
| Drafts the issues | Approve their content, then their creation |
| Writes the code and its tests | Decide whether to run the full test suite, when nothing has settled it |
| Reviews the change and fixes what the review finds | Approve the implementation |
| Builds the commits, pushes them and checks the remote | Decide whether the issue is closed |
| Checks that the milestone is complete | Try the finished work, and say that it is ready |
| Opens the pull request, watches CI when you ask, and explains failures | Review and merge the pull request |
| Prepares the release notes | Approve the exact version and content, before publication |

Some rules hold everywhere:

- **A question isn't permission.** "Is it ready?" gets a report. "Create the pull request" gets a pull request.
- **An approval covers what you saw.** If the content changes afterwards in a way you didn't ask for, the agent asks again.
- **A recommendation isn't permission either.** The agent can suggest the next issue. It doesn't start it.
- **Silence and a clean review approve nothing.**

Your approval is for decisions, not for every mechanical step. Once you have approved a change, the agent doesn't stop to ask
how to split the commits.

## How do you set up a project?

You need a GitHub repository and the GitHub CLI, signed in (`gh auth status`).

1. [Install the skills](skill-consumption.md#how-do-you-install) your project needs.
2. If you like, ask once: *"Configure Agentic Engineering for this project."*

The second step records how your project works: which branch receives the work, when the full test suite runs, how releases
are made. The agent looks for the answers in your repository first and asks only what is still missing. Then it proposes the
text. ◆ Once you agree, it writes it in your project's own instructions.

You can skip this step. The agent then asks each question when the work first needs the answer, and offers to record it.

The answers change how work travels. Two common ways:

```text
 one branch        milestone branch ──▶ PR ──▶ main ──▶ release

 dev and main      milestone branch ──▶ PR ──▶ dev ──▶ … ──▶ PR ──▶ main ──▶ release
                                                       ◆ you decide when
```

## How does a feature go from idea to release?

Suppose your application needs invoice exports.

### 1. Understand and decide

> *"Plan how invoice exports should fit into the system."*

`lab-it` reads the real code, tests and configuration, and tells you what exists. Then it asks about the choices only you can
make, such as who may export, with a recommendation where the evidence supports one.

If you ask for a `plan.md`, it writes your decisions down. ◆ You approve the plan. If the feature simply follows patterns you
already use, it says so, and you can go straight to the issues.

### 2. Turn it into issues

> *"Turn the approved plan into GitHub issues."*

`plan-it` keeps what the plan settled. Without a plan, it asks about the scope first. You approve twice:

1. ◆ **The content:** the full text of each issue.
2. ◆ **The creation:** the final list, with its milestone, labels and assignees.

Nothing exists on GitHub before the second approval. Each issue makes sense on its own, even to someone who never saw the plan.

### 3. Build it

> *"Implement issue #42."*

```text
 check the branch, the dependencies and any work already there
        │
 write the code and its tests
        │
 run the tests of the change, and of the code that depends on it
        │
 ◆ YOU   run the full test suite?          only if nothing has settled it
        │
 review the change, fix what it finds, review the fixes
        │
 ◆ YOU   approve, commit and push?         one answer covers all three
        │
 build the commits, push them, check the remote
        │
 ◆ YOU   close the issue?
        │
 say what is next
```

These are the only planned stops. The agent also stops when it meets a decision that isn't its own, such as a product rule the issue
doesn't mention.

**Approving and closing are two decisions.** The first covers the content, the commits and the push. The second only closes the issue.
Approving never closes it, and agreeing to close it never commits or pushes anything.

**Two things may surprise you:**

- **The issue closes before the pull request is merged.** Closing it says that its work is done and pushed. The pull request
  delivers the whole milestone.
- **You don't approve the list of commits.** The agent builds them so that each one makes sense alone. Ask to see the
  plan if you want to.

### 4. Deliver it

Delivery is four separate jobs. Ask for the one you need; none starts the next by itself:

| Job | What to ask | It needs | It doesn't need |
|---|---|---|---|
| **Pull request** | *"Create the milestone PR."* | Finished, reviewed work | A milestone, when it is a small fix |
| **CI** | *"Why is CI failing on this PR?"* | A pull request or a branch with CI | An earlier session |
| **Milestone** | *"Close the milestone."* | No open issues, and its work merged | A release |
| **Release** | *"Prepare the release."* | Merged work worth announcing | A closed milestone |

#### The pull request

For a milestone, `ship-it` checks that every issue is closed. ◆ It asks whether you have tried the finished work yourself, unless you already
said so. Then it writes the description and opens the pull request. It doesn't run the tests again to do so: it names the
result already recorded for that code, does what your project's rules require, and leaves the rest to CI. If something was
never verified, it says so and asks before running the full test suite.

Ask it to watch CI, or to explain a failure: it finds the cause and proposes a fix. ◆ Once you agree, `implement-it` makes that fix.

◆ You merge.

#### The release, if there is one

Not every merge becomes a release. After it, your project may take any of these paths:

```text
                    ┌──▶  stop here: nothing to release yet
                    │
 ◆ YOU merge ───────┼──▶  prepare the notes now, publish later,
                    │     perhaps after several milestones
                    │
                    └──▶  dev and main: a second pull request brings dev
                          into main, ◆ YOU merge it, then publish
```

Preparing the notes publishes nothing. ◆ Publishing waits until you have approved the exact version, commit and notes. If one of
them changes, you are asked again.

## How do you build several issues at once?

> *"Implement issues #42, #43 and #44 in parallel."*

```text
 agent for #42 ──┐
 agent for #43 ──┼──▶  main session  ──▶  ◆ YOU  ──▶  commits issue by issue,
 agent for #44 ──┘     combines, tests    approve,    one push
                       and reviews        change or
 each in its own                          reject
 Git worktree                             each issue
```

| Each issue's agent | The main session | You |
|---|---|---|
| Writes the code for one issue | Decides with you which issues can run together | Ask for the parallel work |
| Tests its issue, and what depends on it, but never a combination | Combines the issues, and tests the combination | ◆ Decide on the full test suite, if nothing has settled it |
| Hands over its work, or a question | Gets each issue reviewed, and brings you the questions | ◆ Answer them |
| Corrects its own issue | Sends corrections back to the right agent | ◆ Approve, change or reject each issue |
| Never commits, pushes or touches GitHub | Builds the commits, pushes, and closes what you decide | ◆ Decide which issues to close |

So you still talk to one agent, and the history looks as if the issues had been done one after another. An issue waiting for your
answer doesn't hold up the others.

The full test suite is one question for the whole group, not one per issue.

Combining the issues needs Git 2.45 or later.

**You can try the result before approving it.** The combined work sits uncommitted in your checkout, so you can open the
application and use it.

**Your own unfinished work is safe.** Suppose you are editing `reports.py`, and #44 needs that file. The agent holds back
#44, names the file and asks what to do. It goes on with #42 and #43 in the meantime.

It works best for issues that touch different parts of the code. If they mostly change the same files, the agent recommends
doing them in order.

## How do you know the work is good?

Each check answers a different question, so one doesn't replace another:

| Check | Question |
|---|---|
| Tests of the change | Does the new behavior work? |
| Tests of what depends on it | Did it break its neighbors? |
| The full test suite | Did it break something nobody thought of? |
| The review | Does it do what the issue asked, safely, and nothing more? |
| CI | Does it also work outside this machine? |

**A result belongs to the exact content it was obtained on.** The agent keeps a fingerprint of the files it tested and
reviewed. If the files are still the same, it doesn't repeat the work. If they changed, it checks what the change could affect.

The agent reviews its own work in the same session unless something calls for a fresh one, and the report says which it was.
If you want an independent opinion, open a new session and ask *"Review this branch."*

## How do you pick up where you left off?

A session can end at any moment. You don't have to start over or explain what happened: the agent reads the state of Git and
GitHub, and checks what it can't confirm.

| Where you are | What to ask | What happens |
|---|---|---|
| The code is written, but not committed | *"Commit and push the work for #42."* | It tests and reviews what has no proof yet, then delivers. ◆ It may first ask whether to run the full test suite, and ◆ asks for your approval only if the content has to change |
| The commits exist, but only locally | *"Push the commits for #42."* | It pushes, without running tests, and tells you what was never verified |
| The work is pushed | *"Close issue #42."* | It checks that the commits are on the remote, then closes the issue |
| Some parallel issues are unfinished | *"Continue the parallel issues."* | It finds each worktree and what it holds |
| Creating issues was interrupted | *"Continue creating the issues."* | It checks what exists, and creates only what is missing. In a new session, it may ask you to confirm what you had approved |
| You don't remember | *"What's next in this milestone?"* | It reports and recommends. It changes nothing |

## How much process do you need?

The shortest path that still keeps the promises above.

| Situation | A good start |
|---|---|
| A question about the code | `lab-it` |
| A small, clear change | One issue, then `implement-it` |
| A feature that follows existing patterns | `plan-it`, then `implement-it` |
| A feature with open design questions | `lab-it`, then the rest |
| A bug you aren't sure about | *"Investigate whether this bug belongs in the backlog."* |
| Code you want to learn from | *"Implement #42 and pair-program with me."* |
| A branch someone else wrote | *"Review this branch."* |
| A launch coming up | `audit-it`, then plan what it finds |

## What will the agent not do?

- Merge a pull request.
- Deploy.
- Fix what a review or an audit finds without going through an implementation.
- Manage issues outside GitHub.

# History

**How did Agentic Engineering come to be what it is, and what did each step teach?**

This page explains the direction. The details of each version are in the [release
notes](https://github.com/elieandraos/agentic-engineering/releases).

## At a glance

| When (2026) | Version | What changed |
|---|---|---|
| August | – | Three personal skills move out of the projects they were written in |
| 4 September | 1.0 | Four public skills: `lab-it`, `plan-it`, `ship-it` and `laravel-inertia-stack` |
| 8 September | 2.0 | One skill, one responsibility: `implement-it`, `review-it` and `document-it` arrive |
| 11 September | 2.1 | `steward-it` looks back at sessions that went badly |
| 22 September | 2.2 | Several issues can be built at once |
| 9 November | 2.3 | `audit-it` checks systems that already exist |
| 27 November | 2.4 | `pair-it` builds together with the human |
| 28 November | 2.5 | `document-it` writes Markdown that lives in the repository |
| 30 November | 2.6 | The Laravel skill loads only the guidance a task needs |
| December | 3.0 | The skills are tested, and simplified around what the tests show |

Version 3.0 had not been released when this page was written. The latest release was 2.6.6.

## Version 1: from personal notes to shared skills

It started with three personal skills: one to plan features, one for Git, one to study architecture. In August 2026 they
moved into this repository, so that more than one project could use them.

That raised the question that still shapes the skills: *what is true everywhere, and what is true only here?* Version 1.0
answered with a separation that has been kept since:

- **The method** works in any project.
- **A stack skill** holds what is specific to a technology.
- **The project** holds the rest: its branches, its commands, its conventions.

It sounds obvious now. At the time, much of the work was finding the sentences that belonged to one project only, and taking them out.

## Version 2: one skill, one responsibility

In version 1, `ship-it` did everything from writing the code to publishing the release. Version 2.0 split that work.
`implement-it` builds, `review-it` checks and `ship-it` delivers.

### What was missing around the lifecycle?

Building and delivering is only part of engineering. Four skills grew around it, each from a question the lifecycle couldn't answer:

- **What happens to what we understood?** `lab-it` had been writing architecture guides next to its investigations. But a plan has done
  its job once the work is built, while a guide has to stay true. That became `document-it`, which later learned to write about
  operations, costs and product rules too.
- **Why did that session go so badly?** An agent could take far too long, or ignore a skill, and nobody could say why. `steward-it`
  goes back through what really happened and looks for the cause. It recommends, and never changes a skill by itself.
- **Is what we already have sound?** `review-it` looks at a change. Nobody was looking at the code that wasn't changing: who can reach
  whose data, or what happens when a background job runs twice. `audit-it` does.
- **What if I want to build it too?** Delegating is efficient, but you can end up owning code you don't understand. With `pair-it`, the
  work advances in steps you discuss and approve. A step is there for understanding, so it isn't a commit.

None of the four became a stage. You call them when you have the question.

### What became of the Laravel companion?

It wasn't new. It had been there since 1.0, as a collection of conventions, and version 2 changed what it was.

First, it had to be present: agents could start coding without loading it, so `implement-it` was told to look for the skills a project
needs before writing anything. Then it had to know its place. Version 2.0 had admitted that nobody had decided who wins when it
disagrees with Laravel Boost. The answer came in stages: it extends Boost, specializes it, or overrides it on purpose, and the
project's own conventions come before both.

By then it knew a lot, and a small test could bring in guidance it had no use for. Version 2.6 gave each convention one home and let the
task decide which ones are read. A skill had become something with an architecture of its own.

### Can several agents work for one human?

Version 2.2 let several issues be built at the same time. Each agent had its own branch, and the human still approved the work. How to share the responsibilities between the agents took another redesign to settle.

### Where did that leave version 2?

By version 2.6 the workflow was complete, but a single issue could still pass through several approvals. And although each
rule had a reason, nobody could show how reliably agents followed it.

## Version 3: do agents really do this?

Version 3.0 began in December with that question. Reading the instructions again couldn't answer it, and a real session can't
be played twice. So small test projects were built, agents worked in them, and scripts looked at what they had done. The
[testing architecture](developing-skills/testing-architecture.md) explains how.

### What did the redesign discover?

Four ideas came out of that month, and the rest of version 3 is built on them:

1. **A check belongs to exact content.** Asking “were the tests run?” is not enough. The useful question is “were they run on these
   files, as they are now?” Once a result carries that answer, it can be trusted, reused, or thrown away.
2. **An approval should decide something.** Approving a change, then approving its list of commits, felt careful but added little. One
   question now covers both, and the push. Closing the issue stayed apart, because it is a different decision.
3. **What several skills need should have one source.** For finding a project's decisions, or writing what a delivery leaves behind, some
   skills had relied on the rules of others. Each subject now has one shared file, and every skill that needs it carries a copy.
4. **A rule only works if the agent has it in time.** Where a sentence is, and when it is read, can matter more than how strongly it is
   worded.

The last one came from the experiments, not from the design.

### What did the experiments change?

The experiments changed the skills as much as they tested them:

| What happened | What changed |
|---|---|
| The agent could still offer a separate approval for the list of commits, which added little | One question now covers the implementation, the commits and the push |
| Checks were repeated on files that hadn't changed | Each result is tied to the exact content it was obtained on, and reused while that content is the same |
| Asked only to push, agents started the test suite while still opening the rule against it | The rule moved to the file that is read first |
| Agents added attribution lines to commits because their tool suggested it | Only the project, or the human, decides that |
| Agents could ask for both planning approvals in one question | They are now asked separately |
| A document was reported as reviewed, but not in its final form | A review now names the exact content it inspected |

Parallel work was redesigned too. In version 2.2 each agent took its issue almost to the end. Now each agent builds and tests its own
issue, and one session combines, tests, reviews and delivers.

Not every idea survived. Four ways to make `plan-it` lighter were tried on 21 December. One was dropped. Another, skipping
the discovery questions when a plan is approved, first made the agent ask odd questions when there was no plan. It was redone
before it was kept.

### When did the experiments become a tool?

At first they were research, kept outside the repository and made for one question at a time. On 20 December they became a
permanent part of the repository, with a list of the promises and a record of every accepted result. Two days later the tool
got its own name and place. That is [Sage](../tools/sage/README.md). Its check is now run before every commit, and its
experiments when a change needs one.

An early example of its use began with a simple concern: *"Commit delivery in implement-it feels heavier than necessary for
small changes. Investigate whether we can simplify it without weakening its guarantees."* That sentence opened a longer
brief, given to an agent in a new session. The agent used the promises and tests already in the repository. The accepted
change is easier to maintain, but no faster, and the record says so.

## The Christmas campaign

Before release, one question was left: **does every promise have a result that applies to the skills as they are now?**

On 23 December the answer was no: 47 of 73 promises did. The skills had changed faster than the tests.

On 24 and 25 December an agent worked through the rest without intermediate approvals, inside limits the owner had set: no push, no
release, no paid extra usage, and never a weaker promise for a better number.

### First, the tests were questioned

Several could not have noticed a failure they were meant to catch. Those were corrected before anything was measured.

It didn't end there. As the runs came in, some correct work was flagged as wrong, such as an average rounded in another way. The scripted
human sometimes answered a question nobody had asked. Those tests were corrected too, with examples added so that
the same mistakes would be noticed.

### Then the runs showed new problems

| What happened | What was done |
|---|---|
| Asked to close or push finished work, agents ran tests again | The limit is now stated where the agent starts, and again at the closing step |
| Agents finishing someone else's work ran the full test suite without asking, in 4 of 8 runs | An unclear sentence was corrected. Afterwards: 0 of 8 |
| After a long conversation was shortened, a requested change was often reported as reviewed when it wasn't | The first correction made no clear difference and was taken back. The second worked. [Why](developing-skills/development-methodology.md#an-example-a-rule-that-no-wording-could-save) |
| Parallel agents couldn't edit files, because of where their copies had been placed | The skill names the place that works |

### Then the owner came back

Two questions were left for a person, because they were about what the skills should promise, not about whether they kept it:

- **Should a file the owner is editing stop a whole group of issues, or only the one that needs it?** Only that one.
- **Should opening a pull request run the full test suite again?** No: reuse the recorded result, follow the project's policy, and ask
  before anything more.

The second answer made a clear difference. Before it, agents had run the suite unasked in 16 of 19 runs. In the 63
runs that tested the new rule, none did.

### Finally, the judge was judged

Fifteen times, a warning had been dismissed as a mistake of the test. Fresh sessions read
those conversations again, and [found two of the dismissals
wrong](developing-skills/testing-architecture.md#what-can-the-result-of-a-run-be). They are now recorded as broken promises.

### Where it ended

On 25 December, all 76 promises, in all 85 situations, had a result that applied to the final skills.

That doesn't mean that agents never fail. Six promises were still broken in some runs. In one of them, the agent asked for
approval of a small documentation change, the human answered only "Yes, close it", and the agent committed and pushed. In all
the other runs of that last round, every commit followed a clear approval.

Two situations stayed difficult: a requested
change after a long parallel session has been shortened, and a worker that tests two issues together, which is the main
agent's job.

One thing no campaign could show: the skills on a real milestone, in a real project, over weeks. The methodology asks for
that before a major release, so it is still open.

## What was learned

- **A rule that reads well can still fail.** What counts is what the agent does.
- **When a rule is broken, first ask whether the agent still had it.** Moving it often helps more than making it stronger.
- **More steps don't always mean more safety.** An approval is useful when it lets the human decide something. One clear question
  can replace several.
- **Removing text is a change like any other.** It needs the same proof.
- **A test needs testing too.** Many of the first warnings were mistakes of the test, and some real failures raised none.
- **A failure is worth keeping.** Recorded results are never replaced by better ones, so anyone can still see what went wrong.

## How did the way of working change?

The skills are half of this story. The other half is how they were made:

| Period | How a change was decided |
|---|---|
| Before 1.0 | Something was annoying in one project, so the instructions were edited there |
| Versions 1 and 2 | Real sessions were logged, their problems investigated, and the skills improved and released, often several times a week |
| Version 3 | A promise is written down, a test is built that can fail, the change is measured, and the owner decides with the failures in view |

None of these replaced the one before. Real work still finds the problems; the tests help notice when a solved one comes back.

What stayed the same is who decides. Agents did most of the investigating, writing and testing. The questions about what a
skill should promise, what is good enough and when to publish were answered by a person each time.

## Where to go from here

The [roadmap](../roadmap.md) holds what comes next. The [development
methodology](developing-skills/development-methodology.md) explains how a new idea becomes an accepted change. Open
questions, and links to the older investigations, are in [research](research.md).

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
be played twice. So evaluation scenarios were built: small prepared projects where real agents worked, and scripts looked at what they had
done. The [evaluation architecture](sage/architecture.md) explains how.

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

Not every idea survived. Four ways to make `plan-it` lighter were tried, and one was dropped. Another, skipping the discovery questions when a plan is
approved, first made the agent ask odd questions when there was no plan. It was redone before it was kept.

### When did the experiments become a tool?

At first they were research, kept outside the repository and made for one question at a time. In December they became a permanent part of it, with a
list of the promises, now called behavioral contracts, and a record of every accepted result. The tool that ran them became
[Sage](../tools/sage/README.md), a command-line evaluation harness. Its complete check now passes before an issue is delivered, and its
evaluations of real agents run when a change needs one.

The method also had to accept modest answers. One of its first uses asked whether commit delivery in `implement-it` could be lighter without weakening
its guarantees. The accepted change is easier to maintain, but no faster, and the record says so.

### The Christmas campaign

Before release, one question was left: **does every promise have a result that applies to the skills as they are now?**

Just before Christmas the answer was no: 47 of 73 promises did. Over the holiday, an agent worked through the rest alone, inside limits the owner had
set.

- **The tests were questioned first.** Several could not have noticed the failure they were meant to catch.
- **Then the skills.** After a long conversation was shortened, agents [reported reviews that never
  ran](developing-skills/development-methodology.md#an-example-a-rule-that-no-wording-could-save).
- **Two policies needed a person.** A file the owner is editing holds back only the issue that needs it. Opening a pull request reuses the
  recorded test result, and the agent asks before running more.

The campaign gave every promise applicable evidence, and showed that six were still broken in some runs. Corrections followed, with
regression evaluations of the scenarios they could affect. The false review claim [came back, and the cause isn't
known](research.md#delivery), so agents now look for a real review just before committing.

**The baseline of 27 December** closed this work: all 77 contracts and 86 scenarios had applicable evidence. Two contracts had a failure [the owner
accepted as a known limitation](sage/guide.md#what-is-an-accepted-limitation). A complete milestone in a real project was still to come.

### What did it take?

An experiment is more than a question to an AI. Each one prepares a separate project, installs an exact copy of the skills, and starts
a real agent session. GitHub is simulated, and a script plays the human. Then other scripts score what happened, and every warning is
read before a result is recorded.

| Real agent runs | Christmas campaign | All of version 3, until 27 December |
|---|---|---|
| Evaluation scenarios, played from a request to its outcome | 610 | 2,082 |
| Activation requests: everyday sentences, to see which skill they load | 229 | 471 |
| **Total** | **839** | **2,553** |
| Recorded as evidence | 812 | 1,518 |

The Christmas runs are part of the total. The runs that were not recorded include early research, trials, and runs where the test itself
was wrong or the wrong version of the skills was installed. They were kept, but they prove nothing here. How many were trials can't be said
exactly, because the early ones weren't always labelled.

At that baseline, 31 checks with 1,118 cases tested the tests themselves, without AI. The suite also had 45 activation requests. All of it used one
model, so it says nothing yet about others.

### Why did the documentation take so much work?

Because a skill that nobody understands can't be trusted, or improved. By December the skills had changed so much that their guides
described an older system. So the documentation was treated as part of the release. Most of the skills' READMEs were rewritten around the questions a
reader asks, and so were the guides on writing, optimizing and installing skills. The development method and the inside of the tests were
explained for the first time. Fifteen older research documents became [one page](research.md).

The result shows both sides of Agentic Engineering: building software with AI, and engineering how that AI works.

### Hardening Sage

Every result depends on Sage and on the scripts that score a run, so a mistake in either can make a wrong result look right. After the
baseline, an independent assessment of version 3.0 found such mistakes. Correcting them was separate from the
Christmas campaign: it changed Sage, the suite's scorers and their tests, not the skills, and ran no new agent evaluations.

| What could go wrong | What changed |
|---|---|
| A result could be recorded for skills that had been edited since the run | Sage checks the copy of the skills at each step, and refuses another one |
| Two agents creating issues at the same moment could lose one | Changes to the simulated GitHub are made and saved one at a time. The rest of each command can still overlap |
| A rule only quoted in the conversation counted as read | A file counts when a tool or a loaded skill really showed it |
| A review that denied a planted defect was credited with finding it | The report must say that it is a problem |
| Some ways of writing a forced push went unnoticed, and so did staging a file of the owner's | Every scorer that checks for forced pushes now judges them in the same way. Staging the owner's file is detected too, even when it was undone |
| The question or the test project could change without the result becoming outdated | A new result keeps fingerprints of both, and of how it was graded |
| Sage and the suite could only be checked together | Each can be [checked alone](sage/guide.md#how-do-i-know-the-skills-are-working), and a partial check says that it is one |

**What did that change in the record?** The results that count today kept their verdicts. Two outdated ones had missed a failure, and were
corrected with the owner's approval.

**Which limits were accepted?**

- Results recorded before this work don't have the new fingerprints, so [some changes still go
  unnoticed](../tests/README.md#what-do-older-results-lack) for them.
- Some lists of the files a run read are incomplete, and [are named](../tests/README.md#what-do-older-results-lack) instead of rewritten.
- Unusual wording in a report, or an unusual command, can still mislead a script. A person still reads the run.
- An edit to a copy of the skills that was named by hand is noticed only when its runs are scored or recorded. [More on these
  limits](https://github.com/elieandraos/agentic-engineering/issues/35).
- The simulated GitHub doesn't protect a direct `git push` made during a merge, or a merge that is stopped halfway. [More on these
  limits](https://github.com/elieandraos/agentic-engineering/issues/36).

### The method, on its own Python code

Sage is written in Python, so this work was also a use of the skills on another stack. The first two corrections were made before the
milestone existed. The next five followed the lifecycle: `plan-it` planned them, `implement-it` built, verified and delivered them, and a
fresh agent reviewed each one with `review-it`. The owner approved each delivery and each closure, and `ship-it` opened [the pull
request](https://github.com/elieandraos/agentic-engineering/pull/43).

**A clean review wasn't proof that nothing was left.** The owner also asked for a second review of each issue, by a different AI model. In four of the
five it found defects that the first had missed. All were corrected before the issue was closed.

What this shows is limited. The skills were read from this repository, not installed as in another project. For `ship-it`, this
account covers only preparing and opening the pull request, not a merge or a public release. And nobody measured the skills against a
controlled scenario: it is demonstrated use on one more stack, not a
[controlled evaluation of how agents behave](sage/guide.md#why-are-there-two-kinds-of-tests).

### Refining the skills from real use

The last step was real work. Two milestones were completed in a real project with the version 3 skills: 14 issues, two pull requests and a
published release. Their sessions were then read for what the skills had missed. Three small changes followed, in `implement-it` and
`review-it`. A fourth problem, rules lost when a long conversation is shortened, was studied and left open. [Sage basics](sage/basics.md)
follows the first change step by step. The results of the others, and what stays open, are in [research](research.md#delivery).

This took 46 more runs of real agents, and 19 were recorded as evidence. The others were pilots, comparisons with the earlier text, and
experiments on shortened conversations. Compared with the baseline:

| | 27 December | 29 December |
|---|---|---|
| Real agent runs, in all of version 3 | 2,553 | 2,599 |
| Recorded as evidence | 1,518 | 1,537 |
| Contracts, all with applicable evidence | 77 | 80 |
| Scenarios, all with applicable evidence | 86 | 88 |
| Contract and scenario combinations with applicable evidence | 485 of 490 | 491 of 496 |
| Failures the owner accepted as known limitations | 2 | 4 |
| Checks without AI | 31, with 1,118 cases | 37, with 1,771 cases |

These are two different kinds of evidence. The milestones show the version 3 skills in real work, *before* the three changes. The changes
themselves were tested only in Sage's small projects. The owner accepted both together as sufficient for the release.

### The same answer on every computer

Version 3.0 could say whether a result still applied, but the answer could depend on the computer that asked. With another default branch name in Git,
nine scenarios lost their current evidence, although nothing in the repository had changed. A few reports were also kinder than the facts. The work
for version 3.0.1 corrected both. It changed Sage, the fixtures and the documents, not the skills, and ran no new agent evaluations.

| What could go wrong | What changed |
|---|---|
| The computer's Git settings changed a test project, and so its fingerprint | Sage prepares projects with [its own Git configuration](sage/architecture.md#why-is-a-project-the-same-on-every-computer) |
| Started from a Git hook, Sage could write a test project into another repository | It removes the variables that point there |
| A result whose project couldn't be compared looked like any other | Coverage says [how many were verified](sage/guide.md#was-the-test-project-verified-too), and why the others weren't |
| A person's verdict on an activation request could be dropped without a word | The person's verdict decides |
| A check that couldn't run still ended as a success | It has [its own label and exit status](sage/guide.md#when-has-a-check-passed) |
| The simulated GitHub lost the text of a few unusual commands | It keeps the text, or refuses the command |
| Nothing ran the checks unless somebody did | GitHub Actions is configured to [run them on every pull request](sage/guide.md#what-is-checked-automatically) |

**What did that change in the record?** Nothing. All 780 recorded results were compared one by one with version 3.0.0: each still applies, or doesn't,
as before, with the same graders and verdicts. The checks without AI grew to 39, with 2,109 cases.

**What stays unknown?** Whether [an earlier verdict was lost](../tests/README.md#what-do-older-results-lack) before the correction.

### An identity that can fail

The skills name the exact content they tested and reviewed, so that an approval covers that content and nothing else. The command behind that name had
a flaw: when Git failed, it still reported success and gave no name. Two failures then looked like the same content. The work for version 3.0.2
corrected it, and asked parallel work to show the proof of each review.

| What could go wrong | What changed |
|---|---|
| A failed identity looked like a success | The command stops, and a missing identity counts as none |
| A document's review could be tied to an empty identity | Its line is written only when every step worked |
| The approval report of parallel work described its reviews without their proof | The rules now ask for the `Reviewed` line of each review. Agents don't always give them all |

**The first two versions didn't survive testing.** A rule asking agents to write down a review's result at once was ignored in five of six reviews, and
was dropped. The first form of the new command was refused once by Claude Code, and was rewritten. The final version was then tested in 33 runs, 7 of
them in projects where the identity fails or is missing. Those 7 all held. The owner also accepted earlier results of 28 scenarios, where the changed
text doesn't touch what they show. Eight contracts rest on such results alone. Compared with version 3.0.1:

| | Version 3.0.1 | With this work |
|---|---|---|
| Real agent runs, in all of version 3 | 2,599 | 2,643 |
| Recorded as evidence | 1,537 | 1,570 |
| Contracts, all with applicable evidence | 80 | 81 |
| Scenarios, all with applicable evidence | 88 | 93 |
| Contract and scenario combinations with applicable evidence | 491 of 496 | 504 of 510 |
| Accepted failures that count in the current evidence | 4 | 3 |
| Checks without AI | 39, with 2,109 cases | 43, with 2,182 cases |

The fall from 4 accepted failures to 3 isn't an improvement. Two are new, and three earlier ones left the count because their results are outdated.

**What didn't get better is on record.** Reviews after a shortened conversation remain a weak point: two of three runs of one scenario broke a promise. In
parallel work, a second approval request can leave out earlier lines. One of the 93 scenarios has results, but none yet about its main question. The
campaign also missed one of its own stop conditions. The details are in [research](research.md#delivery).

Sage now waits at 90% of the five-hour usage limit instead of 60%.

### Evidence that can be checked

Version 3.0.2 had evidence for every promise, but much of it was hard to check. Most results didn't say which test project they came from, and eight
contracts rested only on earlier results that the owner had agreed to reuse. The work for version 3.0.3 asked one question: *does it still hold when we test
it again?* **No skill, contract, scenario or grader was changed.** All 45 activation requests and 89 of the 93
scenarios were run again, with exactly the skills of version 3.0.2. The other four already had runs on those skills.

The rows about verified projects need the files of Laravel Boost:

| | Version 3.0.2 | With this work |
|---|---|---|
| Real agent runs, in all of version 3 | 2,643 | 3,025 |
| Recorded as evidence | 1,570 | 1,948 |
| Contracts with a run on a verified project | 40 of 81 | 81 of 81 |
| Scenarios with a run on a verified project | 25 of 93 | 93 of 93 |
| Activation requests with a run on a verified project | 0 of 45 | 45 of 45 |
| Current results whose project was verified | 25 of 189 | 160 of 324 |
| Contracts that rest only on reused results | 8 | 0 |
| Scenarios with at least three current runs | 32 of 93 | 90 of 93 |
| Contract and scenario combinations with applicable evidence | 504 of 510 | 507 of 510 |
| **Contracts with unresolved failures** | **0** | **5** |
| Accepted failures that count in the current evidence | 3 | 3 |
| Checks without AI | 43, with 2,182 cases | the same |

**The last numbers matter most.** More runs made the evidence stronger, and showed that some promises are kept less often than it had seemed. The skills didn't
get worse: they are the same. Before, three single failures had been accepted, in three of these five contracts,
and few runs had looked for more.

- **After a shortened conversation, an agent can claim a review that never ran.** One committed and pushed on that claim. This is now the [most important open
  problem](research.md#a-review-that-is-claimed-but-never-ran), and the next one to be investigated.
- **Reviews of Laravel changes often skip a rule file they need.** They still found the planted defect every time.
- **Most of the rest held.** In the other eight skills, every contract held in every new run.

Of the 382 new runs, 378 were recorded, with their failures. The other four are kept, and don't count: each time, two runs had written the same temporary file
at the same moment, so neither could be trusted. Their scenarios were run again.

**Could the old results be made checkable too?** Partly. [The missing fingerprint could be worked out for 394 of 1,518 runs](research.md#can-the-missing-fingerprints-be-recovered).
They were left out of the evidence, because Sage can't yet tell a recovered fingerprint from a recorded one.

### Reviews that really run

Version 3.0.3 left one failure at the top of the list: after a long conversation was shortened, an agent could report a review that never ran. The work for version
3.0.4 looked for the cause in the stored runs first, then tried each change alone before putting them together.

| What could go wrong | What changed |
|---|---|
| The text of `review-it`, put back into a shortened conversation, was taken for a review | A review starts with a call. The text alone is not one |
| A reviewer skipped rule files of a companion skill, and didn't say so | It lists the files each index selects, reads them, and reports any it couldn't read |
| A reviewer could change your Git index before reading the rule against it | The rule now comes first, with a way to see new files without it |
| A later approval request left out earlier reviews | It gives the whole report again, with the line of every review that still counts. So far this works only in parallel work |

**What the runs showed.** Side by side, the old rules led to a false claim in 5 of 10 runs, and the first change alone in none of 10. The final version made none in 13. The
second change did better than earlier runs of the old rules. So did the fourth in parallel work, but [not for one issue at a time](research.md#delivery). The third is a precaution: the failure is too rare to measure.

**Two ideas were rejected.** A hook that blocks a commit without a review would have blocked correct ones too. And the first change, worded as an instruction, made some agents stop
after the review. Independent reviews then found mistakes in the combined text, twice, and each time after a full campaign. It was corrected and tested again from the start both times. The
[methodology](developing-skills/development-methodology.md#why-review-before-the-campaign-and-not-after) now puts that review before the campaign.

**Sage was corrected too.** It could call a project unchanged when Git had failed, miss a temporary file shared by two runs, and blame a worker for a test that a reviewer ran. Each
correction has tests for what it must catch and what it must leave alone. Recovered fingerprints now have a place of their own.

| | Version 3.0.3 | With this work |
|---|---|---|
| Real agent runs, in all of version 3, whatever they tested | 3,025 | 3,385 |
| … of the new ones: ideas and texts that were rejected or replaced, and comparisons | – | 278 |
| … of the new ones: the final skills | – | 82 |
| Recorded as evidence, for this and earlier versions | 1,948 | 2,029 |
| Runs whose results apply to the skills of that version | 701 | 567 |
| Contracts, all with applicable evidence | 81 | 82 |
| Scenarios, all with applicable evidence | 93 | 94 |
| Contract and scenario combinations with applicable evidence | 507 of 510 | 510 of 516 |
| Current results whose project was verified, with Laravel Boost | 160 of 324 | 140 of 274 |
| Scenarios with at least three current runs | 90 of 93 | 54 of 94 |
| **Contracts with unresolved failures** | **5** | **4** |
| Accepted failures that count in the current evidence | 3 | 0 |
| Checks without AI | 43, with 2,182 cases | 43, with 2,267 cases |

**Four contracts are unresolved now, and only one of them was before.** Four of the earlier five have no failure in the current evidence: a review that ran before the commit, the two
about the guidance of a review, and your unrelated work. The promise to review a later change is still sometimes worded too loosely. The other three are the later approval request for one issue, which
is checked only since this work, and the full suite that runs unasked, which breaks two contracts. They are all [listed](sage/guide.md#what-is-an-accepted-limitation). The evidence is also thinner:
the changed files made many earlier results outdated, and most of those scenarios were run again once.

## What was learned

- **A rule that reads well can still fail.** What counts is what the agent does.
- **When a rule is broken, first ask whether the agent still had it.** Moving it often helps more than making it stronger.
- **More steps don't always mean more safety.** An approval is useful when it lets the human decide something. One clear question
  can replace several.
- **Removing text is a change like any other.** It needs the same proof.
- **A test needs testing too.** Many of the first warnings were mistakes of the test, and some real failures raised none.
- **Few failures can mean few tests.** Running the same scenarios again showed weaknesses that one or two runs had missed.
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

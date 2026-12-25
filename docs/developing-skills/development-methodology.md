# Development Methodology

**How do you improve a skill with confidence?** This guide covers the path from a question to an accepted change, and what counts as
proof along the way.

A skill is a set of written instructions for an agent. Instructions can read well and still be skipped, misunderstood or read
too late. So judge a change by what agents do with it, not by how good it sounds.

**What this document owns.** It covers investigating, validating and accepting a change. Where knowledge belongs and how to
write a rule is in [skill authoring](skill-authoring-methodology.md). Making a skill cheaper to use is in [skill
optimization](skill-optimization-methodology.md). [Sage's README](../../tools/sage/README.md) explains the commands and how
to read their results, and the [testing architecture](testing-architecture.md) how the tests work inside.

You don't have to follow this by hand. Open an agent session in this repository, describe the problem in your own words, and
the agent follows it with you. ◆ marks the decisions that stay yours.

## What should you test: the steps or the promise?

The promise. Each skill makes some, such as "nothing is committed before a human approves it". They are called **contracts**,
and [`tests/contracts.py`](../../tests/contracts.py) lists them. A **scenario** is a situation that tests them, and a
**fixture** is the small project it starts from. When a script finds something wrong in a run, it raises a **flag** for a
person to look at.

How an agent keeps a promise is up to the agent. A test that checks every step fails when an agent finds a better way, and
passes when the agent follows the steps but misses the result. The same goes for rewriting a skill: the words can change or
disappear, as long as the promises hold.

## How does a question become an accepted change?

```text
 INVESTIGATE ──▶ PROPOSE ──▶ ◆ ──▶ WRITE ──▶ PILOT ──▶ VALIDATE ──▶ RECORD ──▶ ◆ ──▶ accepted
                                     ▲                     │
                                     └── a promise broke ──┘
```

| Stage | What happens | When it is done |
|---|---|---|
| Investigate | Look at what the skills do today and what real use shows | You know what is open and what is already decided |
| Propose | Find the smallest change that solves the problem, and how to test it | ◆ The owner approves the change and the tests |
| Write | Write the new guidance and remove what it replaces | `./sage check` passes |
| Pilot | Run each new test once | The tests measure what they should |
| Validate | Test the promises the change could affect | Every flag is explained |
| Record | Keep the audited results, failures included | `./sage coverage` shows them |
| Accept | Weigh the evidence and what is still unknown | ◆ The owner decides |

The pilot matters because a new test can be as wrong as the skill it tests. If validation shows a broken promise, go back to
writing, then test again everything the correction could affect.

## What does that look like from start to finish?

Suppose you come back after six months. In a real project, `lab-it` wrote a plan, you approved it, and `plan-it` then asked
again about something the plan had already settled. You want to improve both skills. Nothing from earlier conversations is
needed: the repository holds the promises, the tests and their results.

**1. Understand what happened.** Read the session, or ask `steward-it` to look back at it. Which skill acted, what had it
read, and what did it do? Write down the problem in one sentence: *"plan-it reopens a decision that an approved plan
settled."*

**2. See what is already promised and known.**

```bash
./sage coverage plan-it              # each promise, and whether its results still apply
./sage coverage plan-it --verbose    # the scenarios behind it, and every result
./sage coverage lab-it
```

There is already a contract for this, `settled-decisions-kept`, and a scenario that tests it, `plan-approved`. The report
also shows whether agents kept the promise, and whether that result still applies to the skill as it is now.

**3. Find what is missing.** There are three possibilities:

| What you find | What to do |
|---|---|
| The scenario fails too | You can reproduce the problem. Go on to the change |
| The scenario passes, but your situation was different | Add a scenario for it. Here, perhaps a plan with two phases. Start from the fixture `plan-approved` uses |
| No contract covers it | ◆ Decide with the owner what the skill should promise, then add the contract and its scenario |

**4. See it fail first.** Run the scenario on the current skills:

```bash
./sage run plan-approved --preflight   # checks the test project, no AI
```

```bash
./sage run plan-approved               # a real Claude session, on your account
```

Agents don't act the same way every time, so a problem may appear in only some runs. If the first run succeeds, repeat it,
and compare the situation with the real session. If it still never fails, you can't yet show that a change fixes anything.
Note how often it failed, because the changed version has to do clearly better than that.

**5. Make the smallest change.** ◆ First agree with the owner on what will change, and which tests will show that it works.
Then decide which skill owns the problem. Perhaps `lab-it` doesn't mark its decisions as settled, or perhaps `plan-it`
doesn't look. Change the one that owns it, and update what depends on it. [Skill
authoring](skill-authoring-methodology.md#how-do-you-change-a-skill) describes how. Then run `./sage check`.

**6. Test the change, and what it could break.** Run the new scenario once, and check that it measures the right thing. This
is the pilot. Then run it several times, and ask for `./sage coverage` again: every result that read a file you changed is
now marked `older`. That is your list of promises to think about. Run those scenarios again, or explain [why an earlier
result still holds](#when-can-you-reuse-an-earlier-run). If both skills changed, also test the handoff between them.

**7. Read every flag, then record.** `./sage record` saves the results with your explanations, so the next person can see
what was tested, on which version, and what went wrong.

**8. ◆ The owner decides.** Show the problem, the change, the results and what is still unknown. Once accepted, the change is
committed together with its tests and its recorded results.

**9. Use it.** Publish it when you are ready, [update one real project](../using-skills/skill-consumption.md#how-do-you-update), and
watch. What you see there is the next step 1.

Any skill can follow this path. A small wording fix goes through it quickly; a redesign goes through it several times.

## How much testing is enough?

Enough to answer the question the change raises. Start with the cheapest test that can answer it:

| Your change | What to test |
|---|---|
| A typo, or a sentence that says the same more clearly | `./sage check`. Results that read the file become `older`; decide whether they can be reused |
| A rule that changes a decision | Its scenario, several times, and the other promises that depend on the same file |
| A skill's description | The activation requests, because agents choose skills by their descriptions |
| A large redesign, or a failure whose cause is unclear | The old and the new version, side by side: the old one may have the same problem |
| A major release | Every promise needs a result that still applies, and a real milestone in a real project |

**Repeat what matters.** Agents don't act the same way twice. Something that goes wrong half the time can still go right five
times in a row by luck, about once in thirty tries. So one success doesn't prove a correction. Note how often it failed
before, then look for a clear difference.

**Don't test everything again because one thing changed.** `./sage coverage` shows which results read the file you changed.
Those are the ones to think about.

### An example: a rule that no wording could save

In December 2026, a scenario shortened the conversation just before the agent asked for approval, and the human then asked
for a change. Agents made the change, but reported it as reviewed without a real review. Only 1 of 6 runs went well.

| Attempt | Runs that went well | What it showed |
|---|---|---|
| Before | 1 of 6 | The problem was real and frequent |
| State the rule in the skill's main file | 2 of 6 | No clear difference. The change was taken back |
| Put the promise in the approval question itself | 8 of 8 | A clear difference |

Reading the conversations explained it. In these test sessions no skill text was left after the shortening, so no wording in
a skill file could help. (A normal session usually gets a skill's main file back, but not its rule files.) The agent's own
last question was still there, and it now said that a requested change would be reviewed before asking again.

Two lessons: a correction that sounds right can do nothing, and the conversation tells you why.

## How do you read the results?

- **Trust what happened.** Commits, commands and recorded test runs are evidence. What the agent says about its own work
  still has to be checked.
- **Treat a flag as a question.** The skill may be wrong, but so may the test. Read the conversation before deciding, and
  read some of the runs without flags too, because a test can also miss a problem.
- **Report how many runs there were.** "Held in 1 of 1" and "held in 20 of 20" are very different statements.
- **Never average away a broken promise.** Nine good deliveries don't make up for one unauthorized push.
- **Read unfinished runs too.** They can't tell you how the task would have ended, but a push nobody approved is still a
  broken promise, and the reason the run stopped may be a problem in itself.

## What do you do when an agent breaks a rule?

Before making the rule stronger, check whether the agent had it.

> A critical decision constraint must be available before the agent can take the action it governs.

In other words, the agent must see the rule before it can break it. An agent can open a file and, in the same step, do what
that file forbids. Stronger words won't help. This happened with requests to push existing commits, which don't call for
running the tests again: agents started the tests while opening the file that said not to. That rule now sits in
`implement-it`'s main file, which is read first.

| What the conversation shows | What to do |
|---|---|
| The agent acted before reading the rule, or at the same time | Move the rule to where the decision is made. Don't copy it: two copies slowly drift apart |
| The agent had read it, but the conversation was shortened since | Put the promise in something that survives, such as the question the agent asks the human |
| The agent had read the rule | Look for unclear wording, a conflict with another rule, or a case the rule doesn't cover |
| There was no rule | ◆ Decide what the skill should promise. Then write the rule and its contract |

**The last row is easy to miss.** Agents asked for a pull request often ran the full test suite again. That wasn't
disobedience: no skill said whether they should, so [the owner had to decide](../history.md#the-christmas-campaign).

## When can you reuse an earlier run?

When a new one would very likely go the same way. Checking that its files didn't change is not enough. Ask three questions:

| Question | What can make the old run out of date |
|---|---|
| Would the agent load the same guidance? | A change to a skill's description, main file or links, or a new rule |
| Would it make the same decisions? | A change to a skill or project instruction that guided a decision in that run |
| Are the conditions similar enough? | A different model, tools or amount of context |

`./sage coverage` answers only part of this: it finds the recorded results that read a file you changed. Decide the rest
yourself and write down why. ◆ A result is reused only after the owner accepts that reason. When in doubt, add a few new
runs.

## When is a change ready to accept?

◆ When its owner can see the problem, the change, the results and what is still unknown, and says yes. Two things make that
harder than it sounds:

- **Complete coverage isn't perfect behavior.** Even when every promise has a result that still applies, some of those
  results show it broken now and then. They are recorded, with their counts. Accepting a version means knowing them, not
  hiding them.
- **A few failures may be acceptable, and that is a decision.** Agents are not fully predictable. How often, and how serious, is a
  judgment for a person. A broken promise that could lose work or publish something isn't weighed like an extra question.

Accepting a change, publishing it and using it in a project are three separate decisions. The tests can't make any of them:
[they have limits](testing-architecture.md#what-cant-these-tests-show), and real use is still the final test. What you see there
becomes the next question and, where possible, a new test.

## Why go to this trouble?

Agentic Engineering began as a way to work better with AI. It became a way to engineer how AI works.

At first, we noticed problems in real projects and fixed the guidance. Over time, those observations became promises we
could test, and the tests became a suite we can run again after every change. A lesson learned once can now keep
protecting the work that follows.

Agents now write code, review it and deliver it. A weak instruction can repeat the same mistake in every project that
uses it, so the instructions deserve the same care as the software they help build. Testing, evidence, preventing old
problems from returning and steady improvement apply to both.

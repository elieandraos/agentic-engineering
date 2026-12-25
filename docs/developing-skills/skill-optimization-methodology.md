# Skill-Optimization Methodology

How to make a skill cheaper to use without making it worse.

Every skill costs something: text the agent must read, commands it runs, questions it asks you, and time spent repairing
mistakes. **Optimizing means getting the same correct result, or a better one, for less of that total cost.** It doesn't mean
making a file shorter. A longer rule is the cheaper one when it prevents an hour of repair.

**What this document owns.** It covers finding waste, deciding whether it really is waste, and choosing what to change.
[Skill authoring](skill-authoring-methodology.md) covers where the changed rule belongs and how to write it.
[Development methodology](development-methodology.md) covers testing and accepting the change.

## What can a skill waste?

| Cost | What it looks like | Question to ask |
|---|---|---|
| Reading | A large file opened for one paragraph, or guidance loaded twice | Did this text help with the task at hand? |
| Context | The same explanation in three files | Which copy owns it? |
| Work | The same search or test run again, with nothing new to learn | What did the second time prove? |
| Your attention | Two questions that could be one, or one asked too late to matter | Did this stop let you decide something? |
| Wrong decisions | The agent guesses because the rule is vague | Could a clear condition or a check prevent it? |
| Repair | Amended commits, undone work, repeated reviews | Which earlier step allowed this? |
| Checking | Two checks that always find the same things | What could one find that the other can't? |

They affect each other, so never improve one number alone. Removing a safety check saves tokens today and costs much more on
the day it would have caught something.

## Is it waste, or is it protection?

Work that looks repeated often isn't. Before removing a step, decide what it is:

| What it is | Example | What to do |
|---|---|---|
| **Repetition** | The full test suite runs twice on the same files | Remove one |
| **A second layer** | Tests check the behavior; a review checks the scope | Keep both, unless the cost is out of proportion |
| **Prevention** | A slow check before delivery that finds a missing requirement | Keep it, and compare its cost with the defect it catches |
| **Authorization** | Waiting for you to approve a push | Keep it. Make the question clear, and ask it once |
| **Repair** | Rewriting a commit after a late discovery | Fix the cause, not the repair |

A good result doesn't prove that the way there was efficient. A fast one doesn't prove that it was safe. A slow one doesn't
prove waste.

**Your time is a cost too.** Count the questions, the waiting and the decisions that came too late. But waiting for a real
decision is part of the work. The aim is to ask once, at the right moment, with enough information to answer.

## How strong is the evidence?

Start from something that happened, not from a file that feels long.

| Level | What you know |
|---|---|
| **Observed** | You saw it happen |
| **Inferred** | You think you know the reason, but haven't confirmed it |
| **Repeated** | It happened in several real sessions |
| **Validated** | You changed something, and later use got better without getting worse elsewhere |
| **Portable** | It also helps in other skills or projects |

Ten sessions in one project make a strong case for that project. They don't show that the change helps everywhere.

Small slips that the agent notices and fixes in seconds are worth watching. They don't need a rule until they keep
returning, cost something real, or get past the existing checks.

**Know where a number comes from:**

- **Measured:** the session recorded it.
- **Reconstructed:** you worked it out from times or events.
- **Unavailable:** you looked, and it isn't there. Missing isn't the same as zero.

The amount of context in use now isn't the total the session consumed. And a high cost next to a skill's name doesn't mean
that the skill caused it. Look at what was loaded and what happened next.

## From an observation to a better skill

1. **Observe** a real session. `steward-it` helps: it looks back at where time, tokens and attention went.
2. **Describe the cost**, with the evidence.
3. **Find the cause.** Was the text unnecessary, unclear, in the wrong place, or read too late?
4. **Say what you expect.** "This file is loaded by every run and changes no decision" can be tested. "This skill feels too
   long" can't.
5. **Name what must not change**: which approvals, checks and promises must hold.
6. **Make the smallest change** that could work.
7. **Test it, then watch it in real use.** Compare cost only between runs that kept their promises.
8. **Keep it, improve it, undo it or wait.** Until real use confirms it, it is still an idea being tried.

Steps 6 to 8 follow the [development methodology](development-methodology.md#from-a-question-to-an-accepted-change).

### An example

`implement-it` used to print which skills it had activated, and at which checkpoint.

| Step | What we found |
|---|---|
| Observed | Every delivery loaded long instructions about this report, and printed it |
| Cost | More to read for the agent, and more noise for the human |
| Cause | The report described a duty. It didn't enforce it |
| Must not change | Every skill the work needs is still activated before the first edit, and work stops if one can't be |
| Change | Remove the report and keep the duty: that rule file shrank to about a third |
| Test | Everyday requests still loaded the right skills, and complete deliveries kept their promises |

The file is shorter, but that isn't why it was a good change. It was good because the removed text did no work, and the
tests showed that nothing depended on it.

## When should a file be split?

Splitting helps when an agent can often finish without reading the part you move out. It hurts when every run opens both
files: the same text, plus one more step.

A good split has a clear answer to each question:

- When does an agent need this part, and when doesn't it?
- Can the rest be followed without it?
- Does the part make sense on its own, with one clear owner?
- What does the split cost in links and upkeep?

If a small fix removes the cost you saw, stop there. Size alone isn't a reason.

## What can be removed?

Remove copies, repeated procedures and old stories. Keep one owner for each rule and link to it. Keep details in the
rule file for their situation, and keep `SKILL.md` about what to do and when.

Don't remove a reason just because it takes space. First ask whether it prevents a known mistake or helps someone
choose. If it does, it is doing work.

## How to report a finding

Keep it short, and report only what could change a decision:

> **Observed:** the agent ran the full suite after a request to push existing commits.
> **Cost:** a wait nobody asked for, and nothing new was learned.
> **Cause:** the rule against it was in a file the agent opened while starting the tests.
> **Change:** move the rule to the main file, which is read first.
> **How we'll know:** the same request, repeated, runs no tests.
> **Confidence:** observed, with a likely cause.

Finding waste doesn't authorize changing a skill. `steward-it` and this method lead to a recommendation, and the owner decides.

## When has it worked?

Compare similar work before and after, and ask:

- Is the result at least as correct, and are decisions at least as reliable?
- Did the total cost go down, including your attention and repairs?
- Are all approvals and safety limits still there?

If you can't answer yet, keep the change as an experiment and collect more evidence.

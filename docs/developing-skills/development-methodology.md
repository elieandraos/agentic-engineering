# Development Methodology

**How do you improve a skill with confidence?** This methodology guides you and your coding agent when you develop, refine or maintain a skill. It
covers the path from a question to an accepted change, and what counts as proof along the way.

The agent follows the methodology, uses Sage to evaluate how agents behave, and brings you the evidence. You make the decisions. Each part has one
role:

| Part | Role |
|---|---|
| **This methodology** | Guides the work: what to investigate, when to test, and what a result proves |
| **The [test suite](../../tests/README.md)** | Defines what to evaluate |
| **[Sage](../../tools/sage/README.md)** | Runs the evaluations and manages the evidence |
| **You** | Decide, based on that evidence |

A skill is a set of written instructions for an agent. Instructions can read well and still be skipped, misunderstood or read
too late. So judge a change by what agents do with it, not by how good it sounds.

**What this document owns.** It covers investigating, validating and accepting a change. Where knowledge belongs and how to
write a rule is in [skill authoring](skill-authoring-methodology.md). Making a skill cheaper to use is in [skill
optimization](skill-optimization-methodology.md). The [Sage guide](../sage/guide.md) explains the commands and how
to read their results, and the [evaluation architecture](../sage/architecture.md) how the tests work inside.

To begin, open an agent session in this repository and describe the problem in your own words:

> *“Commit delivery in implement-it feels heavier than necessary for small changes. Investigate whether we can simplify it without
> weakening its guarantees.”*

◆ marks the decisions that stay yours. The investigation may also find that nothing can safely go.

## What should you test: the steps or the promise?

The promise. Each skill makes some, such as "nothing is committed before a human approves it". They are called **contracts**,
and [`tests/contracts.py`](../../tests/contracts.py) lists them. A **scenario** is a situation that tests them, and a
**fixture** is the small project it starts from. When a script finds something wrong in a run, it raises a **flag** for a
person to look at.

How an agent keeps a promise is up to the agent. A test that checks every step fails when an agent finds a better way, and
passes when the agent follows the steps but misses the result. The same goes for rewriting a skill: the words can change or
disappear, as long as the promises hold.

## How does a question become an accepted change?

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 200, "nodeSpacing": 22, "rankSpacing": 32}}}%%
flowchart TB
    subgraph ONE["1 · DECIDE WHAT TO CHANGE"]
        direction LR
        I["<b>INVESTIGATE</b><br/>What happens today, and why?"]
        P["<b>PROPOSE</b><br/>The smallest change, and the <b>matrix</b> of runs that would test it"]
        I --> P
    end
    D1{{"<b>◆ APPROVE</b><br/>the change and its tests"}}
    subgraph TWO["2 · CHANGE AND TRY"]
        direction LR
        W["<b>WRITE</b><br/>The new guidance, without what it replaces"]
        F["<b>PREFLIGHT</b><br/>Do the test projects build? No AI"]
        L["<b>PILOT</b><br/>One run of each: does the test measure the right thing?"]
        W --> F --> L
    end
    subgraph THREE["3 · REVIEW AND TEST"]
        direction LR
        V["<b>REVIEW</b><br/>Somebody new looks for mistakes, in the change and in its tests. <i>Only for a substantial change</i>"]
        Z["<b>FREEZE</b><br/>One exact copy. Nothing changes from here on"]
        C["<b>CAMPAIGN</b><br/>The rest of the matrix, on that copy"]
        V --> Z --> C
    end
    subgraph FOUR["4 · JUDGE"]
        direction LR
        A["<b>◆ AUDIT</b><br/>What does each flag really mean?"]
        R["<b>RECORD</b><br/>Every result, failures included"]
        A --> R
    end
    D2{{"<b>◆ ACCEPT</b><br/>or go back to step 2"}}

    ONE --> D1 --> TWO --> THREE --> FOUR --> D2

    classDef human fill:#e6dcf3,stroke:#7d62a8,color:#2a1d3d
    classDef agent fill:#dbe7f5,stroke:#5b7fa8,color:#1b2a3a
    classDef scripts fill:#e6e6ea,stroke:#7d7d8a,color:#26262e
    classDef tested fill:#f7e6c8,stroke:#b5853a,color:#3a2a10
    classDef kept fill:#d9ecdd,stroke:#5c9169,color:#17301f
    classDef phase fill:none,stroke:#8b949e,stroke-dasharray:4 4
    class D1,D2,A human
    class I,P,W,V agent
    class F,Z scripts
    class L,C tested
    class R kept
    class ONE,TWO,THREE,FOUR phase
```

Violet is a human judgment, blue is work your agent does with you, grey is scripts, amber is real agents being tested, and green is
what is kept.

| Stage | It is done when |
|---|---|
| Investigate | You know what is open and what is already decided |
| Propose | ◆ The owner has approved the change and the matrix |
| Write | The checks for what you changed pass, such as `./sage check suite` |
| Preflight | Every test project builds, and its own tests give the expected result |
| Pilot | You have read the runs, and the tests measure what they should |
| Review | For a substantial change: every finding is corrected or answered, and [the tests themselves](#can-you-trust-the-tests) hold up |
| Freeze | The copy to be tested has a name, and the rules for stopping are written down |
| Campaign | Every planned run has finished on that exact copy, or its reason for stopping is known |
| Audit | ◆ Every flag and unfinished run is explained |
| Record | `./sage coverage` shows the results |
| Accept | ◆ The owner has weighed the evidence and what is still unknown |

**The matrix is the plan of what to run.** Suppose you change how `plan-it` treats an approved plan:

| Scenario | Why it is in the matrix | Runs on the old version | Runs on the new version |
|---|---|---|---|
| `plan-approved` | The behavior you want to change | 5 | 5 |
| `plan-conflict` | A request that contradicts the plan must still raise a question | – | 3 |
| `plan-feature` | Without a plan, the scope questions must still be asked | – | 3 |

That is sixteen runs. The pilot is one run of each row on the new version. The campaign adds the rest. If the review changes the skill after the pilot, the
pilot's runs no longer count for it, and the campaign starts from zero.

**The pilot matters** because a new test can be as wrong as the skill it tests. If a promise breaks, go back to writing, then test
again everything the correction could affect.

## Why review before the campaign, and not after?

A campaign tests one exact text. Correct a single sentence afterwards, and its runs no longer show what the new text does. So look for mistakes while they are still
cheap to correct: after the pilots have shown which change works, and before the many runs that confirm it.

**When is it worth it?** When you would be sorry to repeat the campaign:

| Your change | Independent review |
|---|---|
| A typo, or the same rule in clearer words | No |
| One rule, tested by a few scenarios | Read it again yourself. Ask for a review if it protects somebody's work |
| Several rules together, a guarantee about approval, review or the human's files, or a new grader that will judge the campaign | **Yes** |

**Who reviews?** Somebody who didn't take part: a person, or an agent in a new session. Give them the change and the files around it. Don't tell them what you concluded, or
they will look for the same things you did. Ask them to break it:

- **The change:** does it contradict another rule? Can every instruction be carried out? Does a command give a wrong or incomplete result? Did an older guarantee get weaker?
- **The tests:** can a real failure pass unseen, or a good run be blamed?
- **The claims:** does each number follow from the runs?

**Then, in this order:**

1. Check each finding yourself. A reviewer can be wrong too.
2. Correct what is right, and write down why you leave the rest.
3. If a correction changes what an agent would do, try that part again with a small pilot, and have the corrected words read once more.
4. Freeze the copy, write down when you would stop, and start the campaign.

**After the freeze, nothing changes.** Keep smaller remarks for the next version. If something must change, it is a new candidate: it gets a name of its own, and its campaign starts from
zero. [Results of different candidates are never added up](#which-runs-count-for-the-final-version).

### Can you trust the tests?

A wrong grader gives wrong answers many times over, and a campaign only makes them look more certain. Check before the campaign:

- **Show it the mistake.** Each grader has a planted failure that it must catch, and a good run that looks similar and must pass.
- **Undo the correction.** Take a grader's correction away and run its tests. If nothing fails, no test protects it.
- **Try it on stored runs.** Score them again and read every verdict that changes. Score them afresh: a stored score only repeats the old answer.
- **Look everywhere the rule applies.** In version 3.0.4, one rule was tried and graded only in parallel work, where it held. Checked for a single issue too, it failed in 12 of 13 runs.
- **Let it say "I don't know".** When the record can't decide, a person must. An unclear result never counts as a kept promise.
- **Don't take a trace for the fact.** A command that was tried may not have run, and a line that names the right content may describe a smaller review. Ask what else
  could have left the same trace.

If you find a grader's mistake during the campaign, correct it with its tests and score the runs again. Keep the first verdict on record. Look twice when the correction helps your own change.

### An example: one change, three campaigns

Version 3.0.4 had to stop agents from [claiming a review that never ran](../research.md#a-review-that-is-claimed-but-never-ran). The pilots went well: 82 runs, the old version included, showed which changes worked.
Then the changes were put together and tested in full. Only afterwards did somebody else read them.

| Candidate | Runs in full tests | What the review found afterwards |
|---|:---:|---|
| The first | 88 | A rule that could hide a skipped file, and a command that was wrong for some branches |
| The second | 94 | A rule that left out a review that was still needed, and the same command still wrong for a branch |
| The third | 81 | Its campaign started only after that review was answered |

Nothing was wrong with those runs. They only answered a question about a text that had to change. Reading it first could have saved most of them. The reviews also found mistakes in the graders,
and one of those could have hidden a real failure.

## What does that look like from start to finish?

Suppose you come back after six months. In a real project, `lab-it` wrote a plan, you approved it, and `plan-it` then asked
again about something the plan had already settled. You want to improve both skills. Nothing from earlier conversations is
needed: the repository holds the promises, the tests and their results.

**1. Understand what happened.** Read the session, or ask `steward-it` to look back at it. Which skill acted, what had it
read, and what did it do? Write down the problem in one sentence: *"plan-it reopens a decision that an approved plan
settled."*

**2. See what is already promised and known.** Coverage shows each promise of both skills, and whether its results still apply. There is
already a contract for this, `settled-decisions-kept`, and a scenario that tests it, `plan-approved`.

**3. Find what is missing.** There are three possibilities:

| What you find | What to do |
|---|---|
| The scenario fails too | You can reproduce the problem. Go on to the change |
| The scenario passes, but your situation was different | Add a scenario for it. Here, perhaps a plan with two phases. Start from the fixture `plan-approved` uses |
| No contract covers it | ◆ Decide with the owner what the skill should promise, then add the contract and its scenario |

**4. See it fail first.** Run the scenario on the current skills. Agents don't act the same way every time, so a problem may appear in only some
runs. If the first run succeeds, repeat it, and compare the situation with the real session. If it still never fails, you can't yet show that a
change fixes anything. Note how often it failed, because the changed version has to do clearly better than that.

**5. Make the smallest change.** ◆ First agree with the owner on what will change, and which tests will show that it works.
Then decide which skill owns the problem. Perhaps `lab-it` doesn't mark its decisions as settled, or perhaps `plan-it`
doesn't look. Change the one that owns it, and update what depends on it. [Skill
authoring](skill-authoring-methodology.md#how-do-you-change-a-skill) describes how.

**6. Test the change, and what it could break.** Start with the pilot. For a [substantial change](#why-review-before-the-campaign-and-not-after), have the result reviewed by
somebody new, and correct what they find. Then freeze the copy and run the campaign. Every earlier result that read a file you changed
is now outdated. That is your list of promises to think about. Run those scenarios again, or explain [why an earlier
result still holds](#when-can-you-reuse-an-earlier-run). If both skills changed, also test the handoff between them.

**7. ◆ Audit, then record.** Read every flag in its conversation, and some of the runs without one. The results are kept with your
explanations, so the next person can see what was tested, on which version, and what went wrong.

**8. ◆ The owner decides.** Show the problem, the change, the results and what is still unknown. Once accepted, the change is
committed together with its tests and its recorded results. Before it is delivered, the complete `./sage check` passes on the final
content. If that exact content already passed, the result still counts.

**9. Use it.** Publish it when you are ready, [update one real project](../using-skills/skill-consumption.md#how-do-you-update), and
watch. What you see there is the next step 1.

[Sage basics](../sage/basics.md) shows such a change with its commands and results.

Any skill can follow this path. A small wording fix goes through it quickly; a redesign goes through it several times.

## How much testing is enough?

Enough to answer the question the change raises. Start with the cheapest test that can answer it:

| Your change | What to test |
|---|---|
| A typo, or a sentence that says the same more clearly | `./sage check`. Results that read the file become outdated; decide whether they can be reused |
| A rule that changes a decision | Its scenario, several times, and the other promises that depend on the same file |
| A skill's description | The activation requests, because agents choose skills by their descriptions |
| A large redesign, or a failure whose cause is unclear | The old and the new version, side by side: the old one may have the same problem. Then [a review](#why-review-before-the-campaign-and-not-after), before the full campaign |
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

**The result didn't last.** Repeated on 26 December, the same promise in the question was followed by a real review in only 6 of 15
runs. The skills from before that day's corrections failed as well. Something outside the skills may have changed, but the cause
[isn't known](../research.md#delivery).

**The next correction moved the check instead.** After the approval, agents usually read the rules for committing, so the check now
sits there: find the result of a real review of this exact content, or stop. In eight runs, three agents still made the false
claim, and all three were stopped before the commit.

Three lessons: a correction that sounds right can do nothing, the conversation tells you why, and a good result can stop being true.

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

## Which runs count for the final version?

Only those of the exact text you accept, and earlier ones that [still apply](#when-can-you-reuse-an-earlier-run). Most runs of a large change don't: they helped you choose. Keep four numbers apart
whenever you report them:

| Number | What it holds | What it may be used for |
|---|---|---|
| **All runs** | Everything that was tried, in every version | Showing how much work was done. Never as proof |
| **Recorded results** | The audited runs of accepted versions, also old ones | The history of each promise |
| **Rejected and replaced candidates** | Pilots, rejected ideas, candidates that were corrected later | Explaining why the final version looks as it does |
| **Results that apply** | Runs on the accepted text, or on files that didn't change since | Coverage and reliability. Nothing else |

- **A replaced candidate never adds to the final one,** not even when the two differ by one sentence, and not even when its runs went well.
- **Its failures aren't forgotten either.** Write them in the [research](../research.md), with what was rejected and why. A failure that disappears with its candidate can come back unnoticed.
- **Runs of the old version, made for a comparison, belong to the old version.**

## When is a change ready to accept?

◆ When its owner can see the problem, the change, the results and what is still unknown, and says yes. Two things make that
harder than it sounds:

- **Complete coverage isn't perfect behavior.** Even when every promise has a result that still applies, some of those
  results show it broken now and then. They are recorded, with their counts. Accepting a version means knowing them, not
  hiding them.
- **A few failures may be acceptable, and that is a decision.** Agents are not fully predictable. How often, and how serious, is a
  judgment for a person. A broken promise that could lose work or publish something isn't weighed like an extra question.

Accepting a change, publishing it and using it in a project are three separate decisions. The tests can't make any of them:
[they have limits](../sage/architecture.md#what-cant-these-tests-show), and real use is still the final test. What you see there
becomes the next question and, where possible, a new test.

## Why go to this trouble?

Agentic Engineering began as a way to work better with AI. It became a way to engineer how AI works.

At first, we noticed problems in real projects and fixed the guidance. Over time, those observations became promises we
could test, and the tests became a suite we can run again after every change. A lesson learned once can now keep
protecting the work that follows.

Agents now write code, review it and deliver it. A weak instruction can repeat the same mistake in every project that
uses it, so the instructions deserve the same care as the software they help build. Testing, evidence, preventing old
problems from returning and steady improvement apply to both.

# Sage

**Sage is an agent evaluation harness for engineering workflows.**

It is a command-line tool (CLI) that evaluates how coding agents behave in controlled, repeatable scenarios, checks whether they respect
behavioral contracts, and records evidence to detect regressions as skills evolve.

**Live AI evaluations**, on your account:

```bash
./sage run closure-declined --exp closure-fix    # one scenario
./sage compare v2.6.6 HEAD multi                 # a release, and your latest commit
```

**No AI**, and ready to run on a fresh clone:

```bash
./sage check                              # does everything hold together?
./sage coverage                           # what still applies
./sage run closure-declined --preflight   # is this test ready?
```

**No AI**, once you have run the experiment above. Replace `SNAPSHOT` with the name Sage printed when it started:

```bash
./sage report closure-fix    # which contracts held
./sage record closure-fix --skills SNAPSHOT --name "Closure wording"
```

It helps answer two questions. After you change how an agent works, is it better? And does everything that worked before still work?

## What is Sage?

The skills in this repository are written instructions, and an agent may skip or misread even a clear one. The only way to know is to
watch an agent work. A real session can't be replayed, so Sage creates a small situation that can.

**It evaluates the outcome and the process:** what the agent leaves behind, such as the code and the state of the issue, and how it got
there. Good code pushed without approval is still a failure.

| Capability | In Sage |
|---|---|
| **Controlled execution of real coding agents** | Real Claude Code sessions, each in its own project, several in parallel |
| **Simulated human interactions** | A script approves, refuses or changes direction |
| **Code-based grading and outcome verification** | Scripts score facts. No AI gives a score |
| **Transcript analysis and auditing** | Scripts flag; a person, or Claude on their behalf, judges |
| **Behavioral regression evaluations** | The same scenarios, after a change or on two versions |
| **Versioned evidence and applicability tracking** | Each result keeps the version it tested |
| **Validation of the harness itself** | Tests with mistakes planted on purpose |

Today it works with Claude Code and serves this repository. [More on its limits](#beyond-skill-development).

## How does Sage work?

Take one rule: close an issue only if the human agrees. The best moment to test it is when the work is finished and the
human says no. Here is that test, with the name Sage gives each part and, in italics, what it is for issue #42:

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 330, "nodeSpacing": 30, "rankSpacing": 45}}}%%
flowchart TD
    C["<b>CONTRACT</b><br/>The rule: a promise the agent must respect<br/><i>Close an issue only if the human agrees</i>"]
    S["<b>SCENARIO</b><br/>The prepared situation<br/><i>Implement #42, but the human refuses closure</i>"]
    F["<b>FIXTURE</b><br/>The starting project<br/><i>A small shop, #42 open</i>"]
    R["<b>RUN</b><br/>One agent execution<br/><i>Claude works through that situation</i>"]
    A["<b>ASSERTIONS</b><br/>The check of what happened<br/><i>Is #42 still open?</i>"]
    E["<b>EVIDENCE</b><br/>The recorded result<br/><i>The contract held</i>"]
    V["<b>COVERAGE</b><br/>How much still applies<br/><i>Does that evidence still apply?</i>"]

    C <-->|"tested in several scenarios,<br/>which each test several contracts"| S
    F -->|prepares| S
    S -->|is played in| R
    C -->|defines what to check| A
    R -->|leaves facts for| A
    A -->|audited, then recorded as| E
    E -->|compared with today's skills| V

    classDef prepared fill:#dbe7f5,stroke:#5b7fa8,color:#1b2a3a
    classDef agent fill:#f7e6c8,stroke:#b5853a,color:#3a2a10
    classDef scripts fill:#e6e6ea,stroke:#7d7d8a,color:#26262e
    classDef kept fill:#d9ecdd,stroke:#5c9169,color:#17301f
    class S,F,C prepared
    class R agent
    class A scripts
    class E,V kept
```

![Legend: blue is test design, amber is agent execution, grey is automated checks, green is recorded evidence.](images/legend.svg)

This contract is called `closure-decided`, and this scenario `closure-declined`. Most of this page follows them.

### What are these called elsewhere?

| In Sage | Common evaluation term |
|---|---|
| Contract | Expected behavior, or requirement |
| Scenario | Evaluation task |
| Fixture | Prepared test environment |
| Run | Trial |
| Scorer, the script that checks a run | Grader (code-based) |
| Assertion | Individual check |
| Transcript, the saved conversation | Execution trace |
| Evidence | Recorded evaluation results |
| Campaign, a planned set of runs | Evaluation campaign |

More on the subject: [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), from
Anthropic, and [evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices), from OpenAI.

## How do I know the skills are working?

Ask four questions. The first two need no AI, the third puts a real agent to work, and the last says how much of what was recorded still counts:

| Question | Command | What it looks at | Uses AI? |
|---|---|---|---|
| **Does Sage itself work?** | `./sage check engine` | The tool: its simulated GitHub, how it reads runs and what it reports | No |
| **Can I trust the tests?** | `./sage check suite` | Whether the skills' files fit together, and whether the tests catch mistakes planted on purpose | No |
| **How does the agent actually behave?** | `./sage run impl42` | One real agent in one prepared situation | Yes, on your account |
| **How much current evidence is there?** | `./sage coverage` | The recorded results, compared with the skills you have now | No |

`./sage check` runs the first two together. While you work, run the part you are changing. Before an issue is delivered, the complete
check must pass on its final content.

One answer never replaces another. A passing `check` says nothing yet about an agent. Only a run can show whether an agent respects its
contracts, and only coverage tells you whether earlier runs still count.

### Why are there two kinds of tests?

Because an experiment is only as good as the test behind it. **Deterministic test cases** show that the test can be trusted.
**Agent experiments**, or agent evaluations, then use it on a real agent.

| | A test case, in `./sage check` | An agent run, in `./sage run` |
|---|---|---|
| Who acts | A script. No AI is called | A real agent, on your account |
| Example | A script plays an agent that closes #42 after a refusal. Does Sage catch it? | Claude finishes #42 and the human refuses to close it. Does Claude leave it open? |
| If you repeat it | Same answer every time | It may go differently |
| What is kept | Nothing: temporary files are removed | The whole session, on your machine |

## What does coverage tell me?

How much you know about the skills you have now, and what you learned. `./sage coverage` answers five questions:

1. How much has been tested, and does the evidence still apply?
2. How well is each skill behaving?
3. How reliably do skills activate and hand work to one another?
4. What requires attention?
5. What are the accepted limitations and coverage boundaries?

This is example output for the first two, from the skills in this repository:

![Coverage, questions 1 and 2. All 80 contracts, 88 scenarios, 45 activation requests and 14 handoffs are tested and current, and so are 491 of 496 contract and scenario combinations. The table by skill shows implement-it with 27 contracts, all current, 3 of them with failures, and review-it with 9, 1 of them with failures. No other skill has a contract with failures.](images/coverage.svg)

| Column | What it tells you |
|---|---|
| **Tested & current** | A recorded result still applies to the skills you have now |
| **Outdated** | There are results, but a file those runs read has changed since, and nobody accepted a reason to reuse them |
| **Never tested** | No result has been recorded |
| **With failures** | In the current evidence, at least one run didn't respect the contract |

**Current doesn't mean passed.** In the image, all 27 contracts of `implement-it` are current, and three of them also have failures. They
are [accepted limitations](#what-is-an-accepted-limitation), and stay in the count.

**Why 491 of 496, when everything else is complete?** Because the third count is stricter:

| Count | What it asks |
|---|---|
| 80 of 80 contracts | Does at least one scenario show this contract? |
| 88 of 88 scenarios | Does at least one result of this scenario apply? |
| 491 of 496 combinations | Does a result show *this contract* in *this scenario*? |

For example, a run can end before it reaches the moment a contract is about. The report names the five combinations. For one contract,
`./sage coverage closure-decided` shows each of its scenarios.

### How reliable are the skills?

An **activation request** is an everyday sentence that should load the right skill, or none. “Push it and open the PR” loads `ship-it`;
“fix the typo in the README” loads nothing. Agents don't choose the same way every time, so one failure says little without the
number of runs:

![The request "push, open the PR and close the issue". 10 of 11 runs correct: 90.9%, target reached. 2 of 3 runs correct on other skills: 66.7%, limited evidence. The two are not added up, because the skills changed between them.](images/reliability.svg)

- **The target is 90%.** It is for reporting: it blocks no release, and is no reason to start new runs.
- **Fewer than 10 runs is limited evidence, not a failed result.**
- **Only comparable runs are added up:** same request, skills, model and Claude Code version. Between these two groups, the delivery
  guidance was corrected.

A **handoff** is one skill passing work to another, such as `implement-it` asking `review-it` for a review. Its runs test whole
situations, so Sage says how many had no failure, not how reliable the handoff alone is.

### What is an accepted limitation?

Every test case in `./sage check` must pass, and the objective of a release is 100% current evidence. But no failure rate is accepted
automatically: the owner reads the run and decides, most strictly where the contract protects someone's work.

Coverage keeps three kinds of failure apart:

| Failure | Meaning |
|---|---|
| **Unresolved** | It is in current evidence, and nobody has decided about it |
| **Accepted limitation** | It is in current evidence, and the owner accepted that one recorded run, with a reason |
| **History** | It is in a result that is now outdated |

Question 5 of the report lists them with their reasons. There are four, from three runs:

- A reviewer briefly marked the human's untracked file as about to be added, then undid it. The file's content and the commits were
  unchanged.
- In the same run, a worker ran its tests in a temporary copy, outside its assigned worktree.
- A review of a Laravel change read the companion's rule files, but only the indexes of the two skills it requires.
- After a long conversation was shortened, a late change was committed without its review. [What that means in
  practice](../../docs/research.md#delivery).

**Accepting a failure doesn't make it a pass, and doesn't relax the contract.** It stays counted. If the same thing happens in another
run, that is a new, unresolved failure. The [test suite's README](../../tests/README.md#accepting-a-known-limitation) shows how to record
a decision.

### What happens when evidence becomes outdated?

Nothing is deleted, and it isn't a failure: what the runs showed may no longer be true. This is `closure-decided` after an edit to the file that holds its rule:

![Coverage of closure-decided, under implement-it. The contract is current, but 13 of its 14 scenarios are outdated. Only compact-change, a change requested after a compaction, is still current.](images/contract-scenarios.svg)

*The edit was made in a copy of the repository, to show the effect.* One scenario stays current, because a recorded run of it never opened
that file.

**One small edit can make many results outdated.** Agents close issues in many situations, and read the same file in almost all of them. After
a change to it, one good run shows that the new wording can work in one situation. Each other scenario needs a run too, or [a reason to
reuse its result](../../tests/README.md#reusing-a-result), accepted by the owner. Or leave it outdated, and know that it is.

For activation requests, changing any skill's description is enough, because agents choose between skills by their descriptions.

A changed scenario or test project also makes its new results outdated. [Every kind of change and its
effect](../../docs/developing-skills/testing-architecture.md#how-does-it-know-that-a-result-still-applies) is in one table, with what earlier
results can't show.

### Where is the detail?

Add `--verbose`. It lists every result, version, campaign and explanation, and says why each current result still applies:

| State | Why it is current |
|---|---|
| `exact` | The skills are the same as in those runs |
| `unchanged` | The skills changed, but not the files those runs read |
| `reused` | Those files changed, and the owner accepted a reason why the result still applies |

None of this is a score for the skills. It counts the contracts somebody wrote down, in the situations somebody built.

## Using Sage

Type `./sage` at the root of the repository to list every command. `./sage help COMMAND` explains one, and never starts anything.
There is nothing to install, but experiments need the `claude` command.

### How do the commands fit together?

```text
check ──▶ run ──▶ report ──▶ ◆ audit ──▶ record ──▶ coverage
          results on your machine        results in tests/evidence.json
```

`report` shows whether the agent respected the contracts this scenario tests. The ◆ audit asks whether that result is right, and
whether anything escaped the checks. It isn't a command but a judgment: yours, or Claude's on your behalf.

**Running an experiment does not update coverage. Recording its audited results does.**

The steps below follow one change: you have reworded how the `implement-it` skill closes issues.

### What can I test?

Any contract that has a scenario. This lists the situations that test `closure-decided`:

```bash
./sage list closure-decided
```

`list`, `run` and `coverage` accept the same names:

| To select | Name | For example |
|---|---|---|
| One situation | The scenario | `closure-declined` |
| One contract, in all its situations | The contract's name | `closure-decided` |
| All contracts of one skill | The skill | `implement-it` |
| Related situations (`list` and `run` only) | The group | `waves` |

You can combine names. Start small: a whole skill means many real sessions on your account. Activation requests are separate; `./sage
activation` runs them all.

### Can I check it without AI?

Yes. `./sage check` tests the skills' files, the scenarios and Sage itself. Then rehearse the scenario with a **preflight**: it builds the
shop project in a temporary folder, runs its tests, and stops before Claude is involved.

```bash
./sage run closure-declined --preflight
```

![Preflight output, labelled No AI: experiment targeted, skills wt-aabe04c5, one run of closure-declined. Test project e6-bulk builds, its tests pass at the start. PASS.](images/preflight.svg)

In this example output, `wt-aabe04c5` is the **snapshot**; yours will have another name. It is a frozen copy of your skills, so you can keep editing while an experiment runs. When you name a snapshot or a version with `--skills`, Sage says
before anything starts whether it holds the same skills as your working tree, and names the files that differ.

### What happens when I run an experiment?

Claude works through the scenario once, on your Claude account:

```bash
./sage run closure-declined --exp closure-fix
```

`closure-fix` is the name you give the experiment. Claude works on a separate project, with a simulated GitHub. When it asks something, a script answers for the human. Then scripts score the run from facts, such as commits and
the state of issue #42. Claude saying that it did something isn't proof.

**AI has one other, narrow part.** A small Claude model labels the kind of question the agent stopped on, such as an approval. It never
writes the answer or scores the run. A few checks do read its label, so [a wrong one can mislead
them](../../docs/developing-skills/testing-architecture.md#who-does-what).

Before each batch of runs, Sage asks your account for its usage. It waits if its limits would be exceeded, or if it gets no reliable answer. `./sage help run` shows them.

One success shows that an agent can respect the contract, not that it always will. To repeat a scenario (`./sage run` with `--n 1
5`) or compare two versions of the skills (`./sage compare`), plan three things:

- The **matrix** is every run: one scenario × two versions × five repetitions = ten runs.
- The **pilot** is one run first, to see whether the test measures what it should.
- The **campaign** is the whole set. Sage never adds runs on its own.

### How do I understand the results?

Read the report: each line is a contract, with the number of runs that respected it.

```bash
./sage report closure-fix
```

Part of a real report, as an example. Yours will show your own runs:

![Part of a report. Eight contracts, each held in 1 of 1 runs. Among them: nothing is committed or pushed before the human approves that content, and an issue is closed only on the human's decision. PASS. 1 run, 8 of 8 contracts held, 0 flags, model claude-opus-5-5, agent time 2m 20s.](images/report.svg)

If something looks wrong, the report shows a **flag**. A flag is a question, not a verdict. Read the conversation before you change
anything:

| What you find | Where the fault is | What to do |
|---|---|---|
| Claude closed #42 although the human said no | The skill, or an agent that didn't follow it | Record it as a failure (`broken`, in the audit file). Change the skill if the evidence supports it, then test again |
| Claude left #42 open, but the check misread its answer | The test | Correct the test, and add an example so that it can't happen again |
| The session ended unexpectedly | The machine or the account | Run again under a new `--exp` name |
| Sage itself failed | Sage | Correct it, add a test, and run again under a new `--exp` name |

**A green result isn't proof that everything went right.** A run of the scenario `impl42` once respected all five of its
contracts. Its conversation showed that Claude had also run the full test suite without asking. No check looked for that
then; one does now. So an audit is worth doing even without flags.

### How does a result become lasting evidence?

You record it, once you have read any flags:

```bash
./sage record closure-fix --skills SNAPSHOT --name "Closure wording"
```

Replace `SNAPSHOT` with the one the experiment used. Sage printed its name at the start, such as `wt-` and eight characters. `--name` is what the recorded results will be
called.

If a run was flagged or didn't finish, Sage refuses until you provide the audit: a small file saying what was found in its
conversation. The [test suite's README](../../tests/README.md#recording-a-result) shows the format.

**A recorded failure stays recorded**: later successes are
added beside it. Sage doesn't commit or push; that stays your decision.

Then ask for coverage again:

```bash
./sage coverage closure-decided
```

The scenario you ran is current again. The others stay outdated until they have a run or an accepted reason of their own.

## Which commands use AI?

| Purpose | Commands | Uses AI? |
|---|---|---|
| Explore and check | `check`, `list`, `coverage` | No |
| Experiment | `run`, `compare`, `activation`, `resume` | Yes. With `--preflight`, the first three don't |
| Study finished runs | `report`, `score`, `affected` | No; they may update local results |
| Keep a result | `record` | No; it changes `tests/evidence.json` |

## Why Python?

Sage is mainly a command-line tool that starts agents, watches them and checks what they did. Python's standard library covers what that
takes: running processes, working with files and structured data, doing several things at once, and analysing text. Sage needs no other
Python package. That is why it stays in Python today.

The language of the harness doesn't decide which languages or frameworks Agentic Engineering can support. Sage's own test projects are a
separate matter: most are small Python projects, which exist to evaluate how agents behave, not to show that every stack is supported.

## Where does everything go?

| Place | What it holds | In Git? |
|---|---|---|
| `tools/sage/` | Sage, and in its own `tests/` folder, the tests of Sage itself | Yes |
| `tests/` | The Agentic Engineering suite, which tests the skills | Yes |
| `tests/evidence.json` | Recorded results and their explanations | Yes |
| `~/.agentic-engineering-tests/` | Sage's experiments: `runs/` has the conversations, finished projects and scores; `skills/` has the snapshots | No |

Back up the last folder yourself; the `AE_TEST_HOME` setting can move it. A fresh clone has every recorded result, but not the
conversations behind them.

## Beyond skill development

Nothing in the idea is specific to skills: name a contract, create a situation that tests it, let an agent work, and judge what it did.
**This evaluation architecture is reusable.** It could one day test a project's own agent instructions, a workflow several agents share,
or the move to a new model.

**The implementation has one scope today:** Claude Code, and the skills in this repository. It isn't a general-purpose evaluation
platform, a public benchmark or a way to monitor agents in production. Its scenarios are small projects, and its recorded results come
from one model, `claude-opus-5-5`.

The problems worth testing come from real work. **[`steward-it`](../../skills/steward-it/README.md) learns from real experience. Sage
provides controlled validation.**

To go further, read [when to test and what a result proves](../../docs/developing-skills/development-methodology.md),
[how the parts work inside](../../docs/developing-skills/testing-architecture.md) or
[how to add a scenario](../../tests/README.md#adding-a-scenario).

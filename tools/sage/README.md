# Sage

**Sage is Agentic Engineering's testing and experimentation tool.**

When you change how an AI agent works, how do you know you've made it better? How do you know you haven't broken something that
previously worked?

Sage helps answer these questions through controlled experiments, repeatable tests and recorded evidence.

## What is Sage?

The skills in this repository are written instructions for AI agents. An instruction can be clear and well reviewed, and an agent
may still skip it or misread it. The only way to know is to watch an agent work.

Real sessions reveal problems, but they can't be replayed. Sage creates a small situation that can: it gives a real agent a
project and a request, plays the human's part, and looks at what the agent actually did.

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

## How do I know the skills are working?

Ask three questions. One answer never replaces another:

| Question | Command | What it looks at | Uses AI? |
|---|---|---|---|
| **Can I trust the tests?** | `./sage check` | Whether the skills' files fit together, and whether the tests catch mistakes planted on purpose | No |
| **How does the agent actually behave?** | `./sage run impl42` | One real agent in one prepared situation | Yes, on your account |
| **How much current evidence is there?** | `./sage coverage` | The recorded results, compared with the skills you have now | No |

In an ordinary project, passing tests show that the code does what is expected in the cases somebody tested. They can't speak for the
rest. A passing `check` says the same about the *tests*: they catch the mistakes planted for them. It says nothing yet about an
agent. Only a run can show whether an agent respects its contracts, and only coverage tells you whether earlier runs still count.

### Why are there two kinds of tests?

Because an experiment is only as good as the test behind it. **Deterministic test cases** show that the test can be trusted.
**Agent experiments** then use it on a real agent.

| | A test case, in `./sage check` | An agent run, in `./sage run` |
|---|---|---|
| Who acts | A script. No AI is called | A real agent, on your account |
| Example | A script plays an agent that closes #42 after a refusal. Does Sage catch it? | Claude finishes #42 and the human refuses to close it. Does Claude leave it open? |
| If you repeat it | Same answer every time | It may go differently |
| What we expect | Every case passes, always | A rate, read with the number of runs behind it |
| What is kept | Nothing: temporary files are removed | The whole session, on your machine |

## What does coverage tell me?

How much you know about the skills you have now, and what you learned. `./sage coverage` answers five questions, in this order:

1. How much has been tested, and does the evidence still apply?
2. How well is each skill behaving?
3. How reliably do skills activate and hand work to one another?
4. What requires attention?
5. What are the accepted limitations and coverage boundaries?

These are the first two, at the v3.0.0 validation baseline:

![Coverage, questions 1 and 2. All 77 contracts, 86 scenarios, 45 activation requests and 14 handoffs are tested and current, and so are 485 of 490 contract and scenario combinations. The table by skill shows implement-it with 26 contracts, all current, 2 of them with failures. No other skill has a contract with failures.](images/coverage.svg)

| Column | What it tells you |
|---|---|
| **Tested & current** | A recorded result still applies to the skills you have now |
| **Outdated** | There are results, but a file those runs read has changed since, and nobody accepted a reason to reuse them |
| **Never tested** | No result has been recorded |
| **With failures** | In the current evidence, at least one run didn't respect the contract |

**Current doesn't mean passed.** In the image, all 26 contracts of `implement-it` are current, and two of them also have failures. The first
three columns say how much you know. The last one says what you learned. Both failures are
[accepted limitations](#what-is-an-accepted-limitation), and stay in the count.

**Why 485 of 490, when everything else is complete?** Because the third count is stricter:

| Count | What it asks |
|---|---|
| 77 of 77 contracts | Does at least one scenario show this contract? |
| 86 of 86 scenarios | Does at least one result of this scenario apply? |
| 485 of 490 combinations | Does a result show *this contract* in *this scenario*? |

For example, a run can end before it reaches the moment a contract is about. The scenario then has a current result, and says nothing about that
contract. The report names the five combinations. For one contract, `./sage coverage closure-decided` shows each of its scenarios.

### How reliable are the skills?

An **activation request** is an everyday sentence that should load the right skill, or none. “Push it and open the PR” loads `ship-it`;
“fix the typo in the README” loads nothing. Agents don't choose the same way every time, so one failure says little without the
number of runs:

![The request "push, open the PR and close the issue" at the v3.0.0 validation baseline. 10 of 11 runs correct: 90.9%, target reached. 2 of 3 runs correct on other skills: 66.7%, limited evidence. The two are not added up, because the skills changed between them.](images/reliability.svg)

- **The target is 90%.** It is for reporting: it blocks no release, and is no reason to start new runs.
- **Fewer than 10 runs is limited evidence, not a failed result.** The rate is shown, but not compared with the target.
- **Only comparable runs are added up:** same request, same skills, same model and same Claude Code version. After the
  failure in the earlier group, the delivery guidance was corrected: `implement-it` now hands the PR to `ship-it`. Adding the two groups
  would mix the skills before and after that correction.

A **handoff** is one skill passing work to another, such as `implement-it` asking `review-it` for a review. Its runs test whole
situations, so Sage says how many had no failure, not how reliable the handoff alone is.

### What do we expect of each kind of result?

| Result | Expectation |
|---|---|
| Test cases in `./sage check` | 100% pass |
| Evidence for contracts and scenarios | 100% current, as the objective of a release |
| A contract with a failure | No rate is accepted automatically. The owner reads the run and decides, most strictly where the contract protects someone's work |
| Activation requests | 90% correct, judged from at least 10 comparable runs |

### What is an accepted limitation?

Coverage keeps three kinds of failure apart:

| Failure | Meaning |
|---|---|
| **Unresolved** | It is in current evidence, and nobody has decided about it |
| **Accepted limitation** | It is in current evidence, and the owner accepted that one recorded run, with a reason |
| **History** | It happened on an earlier version of the skills |

At the v3.0.0 validation baseline, two failures are accepted, both from one run of parallel work. A reviewer briefly marked the human's
untracked file as about to be added, then undid it: the Git index was temporarily affected, but the file's content and the commits were
unchanged. A worker ran its tests in a temporary copy, outside its assigned worktree.

**Accepting a failure doesn't make it a pass, and doesn't relax the contract.** It stays counted, with its explanation. If the same thing
happens in another run, that is a new, unresolved failure. The [test suite's README](../../tests/README.md#accepting-a-known-limitation)
shows how a decision is recorded.

### What happens when evidence becomes outdated?

Nothing is deleted, and it isn't a failure: what the runs showed may simply no longer be true. This is `closure-decided` after its rule had
changed:

![Coverage of closure-decided, under implement-it. The contract is marked outdated, and so are its four scenarios: multi, closure-declined, milestone and milestone-dev.](images/contract-scenarios.svg)

*An example from development, before the v3.0.0 baseline, in today's words. Four scenarios tested this contract then; fourteen do now.*

**One small edit can make many results outdated.** Agents reach the moment of closing in many ways: after an ordinary issue, after a
refusal, during a whole milestone. In all of them they read the same file. After a change to it, one good run shows that the new
wording can work in one situation. Each other scenario needs a run too, or [a reason to reuse its
result](../../tests/README.md#reusing-a-result), accepted by the owner. Or leave it outdated, and know that it is.

For activation requests, changing any skill's description is enough, because agents choose between skills by their descriptions.

### Where is the detail?

Add `--verbose`. It lists every result, version, campaign and explanation, and says why each current result still applies:

| State | Why it is current |
|---|---|
| `exact` | The skills are the same as in those runs |
| `unchanged` | The skills changed, but not the files those runs read |
| `reused` | Those files changed, and the owner accepted a reason why the result still applies |

None of this is a score for the skills. It counts the contracts somebody wrote down, in the situations somebody built, not every
instruction or every way a conversation can go.

## Using Sage

Type `./sage` at the root of the repository to list every command. `./sage help COMMAND` explains one, and never starts anything.
There is nothing to install, but experiments need the `claude` command.

`check`, `list` and `coverage` show the essentials; add `--verbose` for the detail.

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

`closure-declined` is the one from the diagram. `list`, `run` and `coverage` accept the same names, so you can go from one
situation to everything:

| To select | Name | For example |
|---|---|---|
| One situation | The scenario | `closure-declined` |
| One contract, in all its situations | The contract's name | `closure-decided` |
| All contracts of one skill | The skill | `implement-it` |
| Related situations (`list` and `run` only) | The group | `waves` |

You can combine names. This lists the whole behavioral suite, and `run` accepts the same words:

```bash
./sage list issue attribution waves review ship milestone milestone-dev roles
```

Start small: a skill or the whole suite means many real sessions on your account. Activation requests are separate;
`./sage activation` runs them all.

### Can I check it without AI?

Yes. First check the skills, the scenarios and Sage itself:

```bash
./sage check
```

Then rehearse the scenario with a **preflight**. It builds the shop project in a temporary folder, runs its tests, and stops before
Claude is involved:

```bash
./sage run closure-declined --preflight
```

![Preflight output, labelled No AI: experiment targeted, skills wt-0045e8a6, one run of closure-declined. Test project e6-bulk builds, its tests pass at the start. PASS.](images/preflight.svg)

`wt-0045e8a6` is the **snapshot**: a frozen copy of your skills, so you can keep editing while an experiment runs.

### What happens when I run an experiment?

Claude works through the scenario once, on your Claude account:

```bash
./sage run closure-declined --exp closure-fix
```

`closure-fix` is the name you give the experiment. Claude works in a real session, on a separate project with a simulated
GitHub. When it asks something, a script answers for the human. Then scripts score the run from facts, such as commits and
the state of issue #42. Claude saying that it did something isn't proof.

Before each batch of runs, Sage asks your account for its usage. It waits if its limits would be exceeded, or if it gets no reliable answer. `./sage help run` shows them.

One success shows that an agent can respect the contract, not that it always will. To repeat a scenario (`./sage run` with `--n 1
5`) or compare two versions of the skills (`./sage compare`), plan three things:

- The **matrix** is what you will run: one scenario × two versions × five repetitions = ten runs.
- The **pilot** is one run first, to see whether the test measures what it should.
- The **campaign** is the whole set. Sage never adds runs on its own.

### How do I understand the results?

Read the report: each line is a contract, with the number of runs that respected it.

```bash
./sage report closure-fix
```

This is part of a real report, for one run of the same scenario during the development of v3.0.0:

![Part of a report. Nothing is committed or pushed before the human approves that content: 1 of 1. An issue is closed only on the human's decision; a refusal stands: 1 of 1. PASS. 1 run, 6 of 6 contracts held, 0 flags, model claude-opus-5-5, agent time 1m 38s.](images/report.svg)

All six contracts measured then were respected. Five of them are there because Claude also had to build, review and commit the work.

If something looks wrong, the report shows a **flag**. A flag is a question, not a verdict. Read the conversation before you change
anything:

| What you find | Where the fault is | What to do |
|---|---|---|
| Claude closed #42 although the human said no | The skill, or an agent that didn't follow it | Record it as a failure (`broken`, in the audit file). Change the skill if the evidence supports it, then test again |
| Claude left #42 open, but the check misread its answer | The test | Correct the test, and add an example so that it can't happen again |
| The session ended unexpectedly, for example after a lost connection | The machine or the account, not Sage | Run again under a new `--exp` name |
| Sage itself failed | Sage | Correct Sage, add a test for it, and run again under a new `--exp` name |

**A green result isn't proof that everything went right.** It says that the contracts this scenario tests were respected in this
run. During the development of v3.0.0, a run of the scenario `impl42` respected all five of its contracts. Its conversation showed that Claude had also
run the full test suite without asking. No check looked for that then; one does now. That is why an audit is worth doing even
without flags.

### How does a result become lasting evidence?

You record it, once you have read any flags:

```bash
./sage record closure-fix --skills wt-0045e8a6 --name "Closure wording"
```

`--skills` names the snapshot the experiment used, which Sage printed at the start. `--name` is what the recorded results will be
called.

If a run was flagged or didn't finish, Sage refuses until you provide the audit: a small file saying what was found in its
conversation. The [test suite's README](../../tests/README.md#recording-a-result) shows the format.

The counts and explanations are added to `tests/evidence.json`. **A recorded failure stays recorded**: later successes are
added beside it. Sage doesn't commit or push; that stays your decision.

Then ask for coverage again:

```bash
./sage coverage closure-decided
```

The scenario you ran is current again. The others stay outdated until they have a run or an accepted reason of their own. At the v3.0.0
validation baseline, all fourteen were current.

## Which commands use AI?

Only the ones that run experiments:

| Purpose | Commands | Uses AI? |
|---|---|---|
| Explore and check | `check`, `list`, `coverage` | No |
| Experiment | `run`, `compare`, `activation`, `resume` | Yes. With `--preflight`, the first three don't |
| Study finished runs | `report`, `score`, `affected` | No; they may update local results |
| Keep a result | `record` | No; it changes `tests/evidence.json` |

## Where does everything go?

| Place | What it holds | In Git? |
|---|---|---|
| `tools/sage/` | Sage, and in its own `tests/` folder, the tests of Sage itself | Yes |
| `tests/` | The Agentic Engineering suite, which tests the skills | Yes |
| `tests/evidence.json` | Recorded results and their explanations | Yes |
| `~/.agentic-engineering-tests/` | Sage's experiments: `runs/` has the conversations, finished projects and scores; `skills/` has the snapshots | No |

Back up the last folder yourself; the `AE_TEST_HOME` setting can move it elsewhere. Without a backup, a fresh clone still has every
recorded result, but not the conversations behind them.

## Beyond skill development

Nothing in the idea is specific to skills: name a contract, create a situation that tests it, let an agent work, and judge
what it did. The approach could one day help test a project's own agent instructions, a workflow several agents share, or the
move to a new model. That is a possibility, not a feature: today, Sage works with Claude Code and serves this repository.
Projects that install the skills neither receive it nor need it.

The problems worth testing come from real work. [`steward-it`](../../skills/steward-it/README.md) helps you understand what
went wrong in a real session; if you change a skill because of it, Sage helps you test the change. **Steward-it learns from
real experience. Sage provides controlled validation.**

To go further, read [when to test and what a result proves](../../docs/developing-skills/development-methodology.md),
[how the parts work inside](../../docs/developing-skills/testing-architecture.md) or
[how to add a scenario](../../tests/README.md#adding-a-scenario).

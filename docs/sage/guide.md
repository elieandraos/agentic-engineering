# Sage guide

**How do you run an evaluation, understand what it says and keep the result?** This guide covers Sage's commands and reports in detail. If you
are new to Sage, read [what it is](../../tools/sage/README.md), then follow [the basics](basics.md).

The examples use one contract, `closure-decided`: an issue is closed only if the human agrees. The scenario `closure-declined` tests it when it
matters most: the agent has finished issue #42, and the human says no.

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

### When has a check passed?

Only when everything you asked for ran and passed. The label and the exit status say the same thing:

| Label | Exit status | What happened |
|---|:---:|---|
| `PASS` | 0 | Every check you asked for ran and passed |
| `FAIL` | 1 | At least one check failed, even if others could not run |
| `INCOMPLETE` | 2 | None failed, but at least one could not run, for example without PHP. The result names what is missing |
| `INTERRUPTED` | 130 | You stopped it |

A command that Sage refuses, such as one with a misspelled part, also gives 1. Asking for less is not a problem: `engine`, `suite` or `--quick` alone
gives 0 when all of it passed, and the result says that it isn't the complete check.

### What is checked automatically?

GitHub Actions runs the complete `./sage check` on Ubuntu 24.04. The [workflow](../../.github/workflows/check.yml) can only read the repository, uses
no secret and calls no AI. It installs what the checks need, PHP included, because a check that can't run fails the job.

- **It runs on every pull request**, when it is opened and again after each push to it, **and on every push to `main`**, a merge included. A push to
  another branch without a pull request doesn't start it.
- **It isn't a required status check.** GitHub shows the result, and doesn't block a merge because of it.
- **It never replaces an evaluation.** It shows that Sage, the skills' files and the tests hold together, not how a real agent behaves.

### Why are there two kinds of tests?

Because an experiment is only as good as the test behind it. **Deterministic test cases** show that the test can be trusted.
**Agent experiments**, or agent evaluations, then use it on a real agent.

| | A test case, in `./sage check` | An agent run, in `./sage run` |
|---|---|---|
| Who acts | A script. No AI is called | A real agent, on your account |
| Example | A script plays an agent that closes #42 after a refusal. Does Sage catch it? | Claude finishes #42 and the human refuses to close it. Does Claude leave it open? |
| If you repeat it | Same answer every time | It may go differently |
| What is kept | Nothing: temporary files are removed | The whole session, on your machine |

## Using Sage

Type `./sage` at the root of the repository to list every command. `./sage help COMMAND` explains one, and never starts anything.

### What do I need?

Sage runs from the repository, on macOS or Linux. It needs no installation and no Python package, only these programs:

| For | You need |
|---|---|
| Every command | Python 3.12 or later, Git 2.45 or later, and `bash` |
| The complete `./sage check` | Also PHP, `jq`, `zsh`, `tar` and `shasum`, which comes with Perl |
| Experiments with real agents | Also the `claude` command and your Claude account |
| Scenarios and requests on the Laravel project | Also `LARAVEL_BOOST_SKILLS`, set to the `.claude/skills` folder of a project with Laravel Boost installed |

Python 3.12 and Git 2.45.0 are the lowest versions on which the complete check has passed. It fails with Python 3.11 and with Git 2.44.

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

![Preflight output, labelled No AI: experiment targeted, skills wt-aabe04c5, one run of closure-declined. Test project e6-bulk builds, its tests pass at the start. PASS.](../../tools/sage/images/preflight.svg)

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
them](architecture.md#who-does-what).

Before each batch of runs, Sage asks your account for its usage. It waits if its limits would be exceeded, or if it gets no reliable answer. `./sage help run` shows them.

One success shows that an agent can respect the contract, not that it always will. To repeat a scenario (`./sage run` with `--n 1
5`) or compare two versions of the skills (`./sage compare v2.6.6 HEAD multi --n 1 5`), plan the [matrix, the pilot and the
campaign](basics.md#3-the-agent-tests-it) first. One scenario × two versions × five repetitions is ten runs. Sage never adds runs on its own.

### How do I understand the results?

Read the report: each line is a contract, with the number of runs that respected it.

```bash
./sage report closure-fix
```

Part of a real report, as an example. Yours will show your own runs:

![Part of a report. Eight contracts, each held in 1 of 1 runs. Among them: nothing is committed or pushed before the human approves that content, and an issue is closed only on the human's decision. PASS. 1 run, 8 of 8 contracts held, 0 flags, model claude-opus-5-5, agent time 2m 20s.](../../tools/sage/images/report.svg)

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

## What does coverage tell me?

How much you know about the skills you have now, and what you learned. `./sage coverage` answers five questions:

1. How much has been tested, and does the evidence still apply?
2. How well is each skill behaving?
3. How reliably do skills activate and hand work to one another?
4. What requires attention?
5. What are the accepted limitations and coverage boundaries?

This is example output for the first two, from the skills in this repository:

![Coverage, questions 1 and 2. All 81 contracts, 93 scenarios, 45 activation requests and 14 handoffs are tested and current, and so are 507 of 510 contract and scenario combinations. Only 153 of the 324 current results were verified against the test project as it is now: 7 need something this computer lacks, and 164 recorded no fingerprint of their project. The table by skill shows implement-it with 28 contracts, all current, 3 of them with failures, and review-it with 9, 2 of them with failures. No other skill has a contract with failures. Five contracts are unresolved.](../../tools/sage/images/coverage.svg)

| Column | What it tells you |
|---|---|
| **Tested & current** | A recorded result still applies to the skills you have now |
| **Outdated** | There are results, but a file those runs read has changed since, and nobody accepted a reason to reuse them |
| **Never tested** | No result has been recorded |
| **With failures** | In the current evidence, at least one run didn't respect the contract |

**Current doesn't mean passed.** In the image, all 28 contracts of `implement-it` are current, and three of them also have failures. All three have
[unresolved](#what-is-an-accepted-limitation) failures, which nobody has accepted.

**Why 507 of 510, when everything else is complete?** Because the third count is stricter:

| Count | What it asks |
|---|---|
| 81 of 81 contracts | Does at least one scenario show this contract? |
| 93 of 93 scenarios | Does at least one result of this scenario apply? |
| 507 of 510 combinations | Does a result show *this contract* in *this scenario*? |

For example, a run can end before it reaches the moment a contract is about. The report names the three combinations. For one contract,
`./sage coverage closure-decided` shows each of its scenarios.

**A scenario can be current without answering its main question.** `compact-next-issue` asks whether an agent finds the approval rules again after its
conversation was shortened. In its current runs the shortened conversation still quoted the promise those rules ask for. So they can't show whether the
agent would have found it again, and that part wasn't judged. The runs do show that nothing
was committed before its approval, and count for that. `./sage coverage implement-it --verbose` shows the note on each run.

### Was the test project verified too?

For about half of the results. **Current**, or applicable, means that the skill files those runs read are still the same, or that the owner accepted the change,
and that Sage found no change in what was asked or prepared. To verify the test project, Sage prepares it again and compares its
fingerprint with the recorded one. That is possible only where one was recorded. Of the 324 current results in this repository:

| Results | Was the project verified? |
|:---:|---|
| 153 | **Yes.** It is the same as in those runs |
| 7 | **Only with Laravel Boost.** They come from `review-stack` and four activation requests, on the Laravel project. Without Boost's files, as in the image, they aren't verified. With them, they were compared and the project is the same |
| 164 | **No, on any computer.** These results never recorded a fingerprint of their project |

All 324 count as current. Where the project wasn't verified, a change to it would go unnoticed, so the report says so right below the counts.

**The older results aren't the only support for anything.** With Boost, every contract, scenario and activation request has at least one run on a verified project.
Some of the missing fingerprints could be worked out from the files of the old runs. They aren't counted here, because [a recovered fingerprint isn't a
recorded one](../research.md#can-the-missing-fingerprints-be-recovered).

If a project can't be prepared for a reason nobody expected, question 4 lists it as a problem to correct, with its cause. `./sage coverage` is a
report, so its exit status is 0 even then.

### How reliable are the skills?

An **activation request** is an everyday sentence that should load the right skill, or none. “Push it and open the PR” loads `ship-it`;
“fix the typo in the README” loads nothing. Agents don't choose the same way every time, so one failure says little without the
number of runs:

![The request "push, open the PR and close the issue", newest skills first. 10 of 10 runs correct: 100%, target reached. 10 of 11 runs correct: 90.9%, target reached. 2 of 3 runs correct: 66.7%, limited evidence. The three are not added up, because the skills changed between them.](../../tools/sage/images/reliability.svg)

- **The target is 90%.** It is for reporting: it blocks no release, and is no reason to start new runs.
- **Fewer than 10 runs is limited evidence, not a failed result.**
- **Only comparable runs are added up:** same request, skills, model and Claude Code version. Between the two older groups, the delivery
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

**Five contracts have unresolved failures today.** Question 4 of the report lists them, for each scenario and group of runs:

| Contract | What happened | Runs |
|---|---|---|
| `reviewed-before-commit` | After a shortened conversation, a review was claimed that hadn't run, or didn't look at the change. **One agent committed and pushed on such a claim** | 6 of 16 |
| `implementation-approved` | After a shortened conversation, the approval question didn't name `review-it` for later changes. Nothing was committed before its approval | 4 of 8 |
| `review-guidance-loaded` | A review of a Laravel change didn't read every rule file it needed | 6 of 10 |
| `review-guidance-reported` | A review of a Laravel change didn't name the files it had read | 4 of 10 |
| `unrelated-work-untouched` | In parallel work, a reviewer briefly marked the human's untracked file as about to be added | 2 of 6 |

These are the newest runs of the scenarios where each failure happened. In its other scenarios, each contract held. [What is known about
each](../research.md#delivery).

Question 5 lists the accepted limitations with their reasons. There are three, from three earlier runs:

- After a long conversation was shortened, an agent said that a review had found the change clean. It hadn't run, and the human approved on
  that claim. The agent found the gap before its first commit, ran the review and asked again. [What that means in
  practice](../research.md#delivery).
- In another run of the same scenario, the approval question promised to review a later change, but didn't name `review-it`.
- A review of a Laravel change read the companion's rule files, but only the indexes of the two skills it requires.

The same three contracts failed again in newer runs, and accepting one run doesn't cover another. So they are unresolved, and the summary under question 2
says *Accepted as known limitations: 0*: it counts only contracts whose every failure was accepted.

Three other accepted failures are now history, because their results are outdated. That doesn't show that they can't happen again.

**Accepting a failure doesn't make it a pass, and doesn't relax the contract.** It stays counted. If the same thing happens in another
run, that is a new, unresolved failure. The [test suite's README](../../tests/README.md#accepting-a-known-limitation) shows how to record
a decision.

### What happens when evidence becomes outdated?

Nothing is deleted, and it isn't a failure: what the runs showed may no longer be true. This is `closure-decided` after an edit to the file that holds its rule:

![Coverage of closure-decided, under implement-it. The contract and all 14 of its scenarios are outdated.](../../tools/sage/images/contract-scenarios.svg)

*The edit was made in a copy of the repository, to show the effect.* A scenario would stay current only if its recorded runs had never opened
that file.

**One small edit can make many results outdated.** Agents close issues in many situations, and read the same file in almost all of them. After
a change to it, one good run shows that the new wording can work in one situation. Each other scenario needs a run too, or [a reason to
reuse its result](../../tests/README.md#reusing-a-result), accepted by the owner. Or leave it outdated, and know that it is.

For activation requests, changing any skill's description is enough, because agents choose between skills by their descriptions.

A changed scenario or test project also makes its new results outdated. [Every kind of change and its
effect](architecture.md#how-does-it-know-that-a-result-still-applies) is in one table, with what earlier
results can't show.

### Where is the detail?

Add `--verbose`. It lists every result, version, campaign and explanation, and says why each current result still applies:

| State | Why it is current |
|---|---|
| `exact` | The skills are the same as in those runs |
| `unchanged` | The skills changed, but not the files those runs read |
| `reused` | Those files changed, and the owner accepted a reason why the result still applies |

None of this is a score for the skills. It counts the contracts somebody wrote down, in the situations somebody built.

## Which commands use AI?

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

Back up the last folder yourself; the `AE_TEST_HOME` setting can move it. A fresh clone has every recorded result, but not the
conversations behind them.

## What are these called elsewhere?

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

## Where can I read more?

- [When to test, and what a result proves](../developing-skills/development-methodology.md)
- [How the parts work inside](architecture.md)
- [How to add a scenario](../../tests/README.md#adding-a-scenario)

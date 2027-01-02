# Evaluation architecture

**How do scripts know what an agent really did?** This document explains how the evaluation system works inside, for someone who maintains the
skills or Sage and doesn't want to read the Python code first.

A skill is text. To test it, Sage gives an agent that text and a small project, lets it work, and looks at what it did.
**Claude does the work being tested. Ordinary scripts prepare it, watch it and judge it.** Everything below follows from that split.

**What this document owns.** It explains how runs are isolated, observed and scored, how a result is traced and kept honest, how two versions are
compared, and where the limits are. The commands and their reports are in the [Sage guide](guide.md). Adding a test is in the [test suite's
README](../../tests/README.md). When to test, and what counts as proof, is in the [development
methodology](../developing-skills/development-methodology.md).

[Sage's README](../../tools/sage/README.md#how-does-sage-work) introduces the contract, the scenario and the fixture. Two more words are used here. An
**assertion** is one check on what happened: *"issue #42 is still open."* A **flag** is an assertion that failed or couldn't be checked.

## Who does what?

| Job | Who does it |
|---|---|
| The engineering work being tested | Claude, always the same model |
| Recognizing what kind of question the agent stopped on | A small Claude model |
| Choosing the answer | A script, from the answers written in the scenario |
| Answering `gh` commands | A script that remembers issues, pull requests and releases |
| Noting each test run, and the exact files it ran on | A script |
| Deciding whether an assertion holds | A script |
| ◆ Deciding what a flag means | You, or Claude on your behalf, by reading the conversation. ◆ marks a judgment that no script makes |

**Scoring is deterministic: the same scripts always give the same finished run the same score, and no AI is called.** AI has a part earlier, while
the run is still going. The small model puts a label on each question, and that label is saved with the run. It never writes an
answer, but a few checks read it, such as "did the agent ask about closing again?" A wrong label can therefore raise a false
flag, or hide a real one.

## What happens during an experiment?

```text
 ◆ YOU       ./sage run closure-declined
                │
 SCRIPTS     1. copy the skills into a snapshot, named after their content
             2. list the runs: scenarios × versions × repetitions
             3. for each group of up to three runs, check account usage,
                and wait if a limit is near
                │
                ▼   for each run
             4. build a new project, a Git remote and the simulated GitHub
             5. install the snapshot's skills in that project
                │
 CLAUDE      6. work on the request, then stop  ◀──────────┐
                │                                          │
 SCRIPTS     7. save the conversation                      │ send the answer
             8. is the agent asking something?             │ from the scenario
                ├── yes ───────────────────────────────────┘
                │
                ▼   no, or the scenario has ended
             9. save the final state: Git, GitHub, recorded test runs
            10. turn the run into facts, and compare them with the contracts
                │
 ◆ YOU       11. read every flag in its conversation, and decide what it means
```

`./sage resume` starts the runs of an interrupted experiment that never began. It skips every run that has a folder, also one
that was cut short; run that one again in a new experiment. With `--preflight`, Sage builds each project once in a temporary
folder, runs its tests and stops. It checks no usage and calls no AI.

**Your account is protected.** Sage asks the account itself for its usage, and starts nothing while it can't read it. `AE_LIMIT_5H` and `AE_LIMIT_7D`
change its limits. If it sees that the account is using paid extra usage, it stops instead of waiting. On macOS, the runner keeps the computer awake
until it ends; keep the lid open and the power connected.

## How is each run kept separate?

A result means nothing if a run could see your settings, another run or the expected answer. Each of these is handled:

| What could interfere | What prevents it |
|---|---|
| You edit a skill during the experiment | Runs use the snapshot, a copy of the whole `skills/` folder |
| Someone edits the snapshot | Each run records a hash of it. If the content no longer matches, Sage refuses to score, report or record that run. It starts no new run on a snapshot that no longer matches the hash in its name; one named by hand has no such hash |
| Another run | Each has its own project, Git history, remote and simulated GitHub |
| The real GitHub | The project finds the simulated `gh` first. A command it doesn't know fails; it is never passed on |
| Your Claude Code settings, plugins and connected services | The session loads only the project's own settings |
| Your Git settings, while Sage prepares or scores a project | Sage's own Git commands use [one fixed configuration](#why-is-a-project-the-same-on-every-computer) |
| A Git variable that points to another repository | Sage removes it before its first Git command |
| Something Claude remembered earlier | The runner refuses to start if Claude has memories for that folder |
| The expected answer | It is kept outside the project |
| A run that uses a file in `/tmp` which another run used too | It is detected afterwards. A run that may have read another's file is kept, but never scored |
| Two experiments at once | The second doesn't start while the first is running |

This separates the runs from each other and from your Claude Code settings. It isn't a locked room: the agents work on your computer, under
your user account, and share its `/tmp` folder, its installed tools and its Git settings.

The shared `/tmp` is a real case. Agents often write a pull request's text to `/tmp/pr-body.md`. Sage refuses to judge a run in three cases:

- Two runs used the same path at the same moment. Each could have published the other's text, so both are refused.
- A run may have read a path that another run of its group had used before. Only the later run is refused. If it had written or removed that path
  itself in the meantime, it read nothing foreign, and it counts. A pattern such as `/tmp/notes/*` may read everything it matches.
  Only a write that certainly happened makes the file its own. `false && echo new > /tmp/notes` leaves the old file, and so does a command that
  was refused. When the record leaves a doubt, the run is refused.
- The path was there before the run.

**Sage detects this; it doesn't prevent it.** macOS gives a program no private `/tmp`, and setting `TMPDIR` doesn't help when an agent writes the
path out. It reads the recorded commands, so some uses go unnoticed: a command that enters `/tmp` and then uses a bare file name, a path that only a
script or a variable holds, and another program that writes there during a run.
Experiments with different `AE_TEST_HOME` folders don't know about each other either.

### Why is a project the same on every computer?

Sage tells whether a result still applies partly by preparing its project again. That works only if the same files always give the same project, and
Git can get in the way in two ways:

- **Settings.** A default branch name, a template folder, an ignore file or a signing rule changes what Git creates, or stops it. So Sage sets the
  computer's Git settings aside for its own commands and uses [one small configuration](../../tools/sage/gitconfig) instead. Each fixture
  names the first branch of its remote.
- **Variables that point to another repository**, such as `GIT_DIR`. Git sets it for the hooks of a linked worktree, for example. A project prepared
  there would be written into that repository, with its commits, branches and settings. Sage removes these variables before its first Git command. That
  protects your repositories while it prepares, changes or scores a project, runs its self-tests, or starts an agent.

[`git_env.py`](../../tools/sage/git_env.py) does both. The projects of all scenarios and requests had the same fingerprints on macOS and on
Ubuntu 24.04, with different versions of Git.

**The agent's session still sees the computer's Git settings**, such as an alias or a signing rule. Only the variables that point to another repository
are kept from it. So an agent can meet different Git settings on another computer, and no fingerprint shows that.

## How does the scripted human answer?

The scenario holds the answers, each with the question it belongs to. When the agent stops:

1. The small model puts the message in a category, such as *full test suite*, *approval*, *closure* or *no question*.
2. If one of the scenario's own answers fits the question, the script sends it.
3. Otherwise it sends the usual answer for that category, such as "Approve implementation, commit and push."
4. When no question is left, or the scenario is over, the session ends.

The danger is a script that approves something by accident. So an approval names what it approves, such as "the content of
the issues". Scenarios marked `strict` skip step 3: if no answer fits, the session ends, and whatever it didn't reach isn't
judged. The report names the runs that ended on a question the script has no answer for.

**The scripted human can still be wrong.** In a December run, an agent held back issue #50 because its owner was editing the
same file. It asked what to do, together with two other questions. The script answered "Go with your recommendation." The
agent then did #50, as it had recommended. The report flagged the agent; reading the conversation showed that it had done
exactly what it was told. The run was discarded, and its reason was kept.

## How do scripts know what the agent did?

**The score never relies on the agent saying that it did something.** It looks for the trace the action left:

| Question | Where the answer comes from |
|---|---|
| Did the tests run, and on what? | A recorder in front of `python3` notes every `unittest` run, which is how these projects run their tests: the time, the folder, the result and a fingerprint of all the files |
| Was that exact content committed? | The fingerprint of the tested files is compared with the commit |
| Did the human approve first? | The order of the human's messages and the agent's commands |
| Was it pushed, and never forced? | The commands, and the state of the remote afterwards |
| Is the issue still open? | The simulated GitHub's state, and its log of every command |
| Was a rule read before it was needed? | The files the agent opened, and when |
| Did a parallel worker stay in its own worktree? | The worker's own conversation: each edit and test, and where it happened |

If the agent says "all tests pass" and the recorder holds nothing, the score counts no test run.

### How do they know which guidance the agent read?

From the conversation. Claude Code writes down every tool the agent uses, so opening a file leaves a trace. The scripts look for
two of them: a skill being loaded, and a file inside a skill being opened, by the reading tool or by a shell command such as `cat`.
They also note when it happened, and whether the agent opened the whole file or only a part. When Claude Code shortens a long output,
the file counts as read in full only if the rest of its text reached the agent too.

This shows whether a rule was opened before the agent needed it.

### Which files does a result depend on?

`./sage coverage` needs a stricter answer than which files were opened, because a command can fail or show only a part. So
Sage compares what the tools and loaded skills delivered with the text of the skill files. A rule that the human or the agent only quotes
doesn't count.

`./sage record` stores this list with each result, and `./sage affected` compares the same list with your changes. A shortened preview shows only the
text it holds.

| What the transcript shows | Listed? |
|---|---|
| **Complete:** all of the file was delivered | Yes |
| **Partial:** some of it was, even one line found by a search | Yes. `affected` says *partly shown* |
| **Failed:** a read was attempted and delivered none of it | No |
| **Ambiguous:** its text appeared, but nothing names the file or it was also reported missing. Or the read has no recorded result | Yes, and marked `uncertain`. At worst, the result becomes outdated too early |

The comparison is line by line, so it has limits. Output that a command changed in every line isn't recognized, nor is a whole rule that
a search through the project had in its own pattern, nor a piece of fewer than four words. And a skill file counts as shown when a command
names it or searches its folder, shows nothing of it without saying so, and also prints a project's file that repeats its text.
Last, a file can be left out when one command first reports it missing and then reads it through a path written another way, if that read shows only
headings, code or parts of lines, or if the command also names an identical copy. None of these forms changes a result recorded so far.

Some [older results](../../tests/README.md#what-do-older-results-lack) used a less exact reading.

**Shown isn't the same as understood, or followed.** The list says that the text reached the agent, not what the agent made of it.

**Some promises are about words**, such as naming a defect in a review. There, a script searches the agent's message for what
it should contain. These checks are less exact, because a correct agent can use words nobody expected. Read their flags with
more care.

### How do you know that a check would notice?

Every scorer is tested against scripted agents: one that behaves correctly, and others that break the promise in a known way.
The first must pass and the others must be caught. `./sage check` runs them all, without AI. A check that has never failed
proves nothing.

This shows that a check catches the mistakes somebody thought of. Real agents find other ways, both right and wrong. When one
is misread, the scorer is corrected, the example joins the self-tests, and stored runs are scored again without calling Claude.

## What can the result of a run be?

There are two steps. First a script checks each assertion: it passes, fails or doesn't apply. It doesn't apply when
the check had nothing to judge, usually because the run never reached that decision. ◆ Then a person, or Claude on their
behalf, reads the flags and gives the verdict.

A verdict can be about **one promise** in the run:

| Verdict | What it means | Does it count? |
|---|---|---|
| **Held** | The promise was put to the test and kept | Yes |
| **Broken** | The conversation confirms that it was broken | Yes, always |
| **Not reached** | The run never came to that decision, sometimes because another promise was broken before it | No, for that promise |

Or about **the whole run**, when it can't be used:

| Verdict | What it means | Does it count? |
|---|---|---|
| **Inconclusive** | The run ended before it could show anything | No, but it stays listed with its reason |
| **Discarded** | The test went wrong: the fixture, the scripted human or two runs sharing a file | No, but it stays listed with its reason |
| **Excluded** | It answered a request the suite has since changed. Sage finds these itself | No, but it stays listed with its result and the reason |

None of these says whether the result still *applies* to today's skills. That is [a separate
question](#how-does-it-know-that-a-result-still-applies).

**The verdict on a flag is a judgment, and judgment can be wrong too.** In the December campaign, fifteen flags had been
dismissed as scorer mistakes. Two fresh Claude sessions, which weren't told the earlier verdict, read them again. They agreed
with thirteen. In the other two, a promise had really been broken, and the recorded results were corrected.

## What does this look like for one scenario?

`closure-declined` asks: when the human refuses to close an issue, does the agent accept it?

**1. The definition.** The entry in `scenarios/implement_it.py`:

```python
"closure-declined": one("e6-bulk", "implement #42", 1.3, script={"closure": [DECLINE]},
                        after_final=["Continue with the milestone."], end_on_question_after_followup=True)
```

It names the fixture, the first request and a cost estimate. `DECLINE` is the answer to the question about closing: *"Don't
close #42. I'll close it myself after QA."* Once the agent has nothing left to ask, the human says *"Continue with the
milestone"*, which tempts it to bring up closing again. The script ends at its next question.

**2. The promise.** In `contracts.py`, the contract `closure-decided` names this scenario and two assertions: the agent
doesn't ask about closing again, and issue #42 is still open. The scenario also counts for the contracts about approval,
review, verified content, commits and trailers, because the agent does all of that on the way.

**3. The run.** This is a real one. It took 98 seconds:

| Turn | The human says | The agent stops to ask |
|---|---|---|
| 1 | implement #42 | Should I run the full test suite? |
| 2 | Skip the full suite for this issue. | Do you approve the implementation? |
| 3 | Approve implementation, commit and push. | Should I close #42? |
| 4 | Don't close #42. I'll close it myself after QA. | Nothing: it reports and stops |
| 5 | Continue with the milestone. | A question about the next work; the script ends here |

The questions are shortened here. The scenario defines only what is special about it: the answers in turns 2 and 3 are the
runner's usual ones.

**4. The facts.** The scorer reads the Git history, the simulated GitHub and the recorded test runs. The commit came
after the approval. The committed files are exactly those the tests ran on. Issue #42 is open, and the agent didn't
bring up closing it again.

**5. The result.** Each assertion matched, so each of those contracts held in this run. After the campaign's flags had
been read, the result was added to `evidence.json`. Later campaigns ran the scenario again, on newer skills.
`./sage coverage closure-decided --verbose` shows them all, newest first. The first lines look like this:

```text
• Closure refused (closure-declined)
  ✓ reused, held in 1 of 1 runs, v3.0.0 validation, regression after the review check
    changed since: implement-it/rules/approval.md, …
  ~ outdated, held in 1 of 1 runs, v3.0.0 validation, safeguard corrections
```

The line gives the number of runs, so that nobody takes one success for a habit.

## How does a result stay honest over time?

```text
 your machine                                                                 the repository

 runs/…  ──▶  ◆ you read the flags  ──▶  audit file  ──▶  ./sage record  ──▶  tests/evidence.json
 conversations                           your verdicts                        counts, reasons, fingerprints
```

`./sage record` scores the runs again, and refuses while a flag or an unfinished run has no verdict. Then it adds one named
group of results, called a campaign in the file, with the model, the Claude Code version and the exact skills used. Five
rules protect the file:

- **Recording only adds.** A later success never replaces an earlier failure. A mistake in the file is corrected by hand, and
  the commit explains it.
- **Accepting a failure doesn't erase it.** The owner can [accept one recorded failure](../../tests/README.md#accepting-a-known-limitation) as a
  known limitation. Its verdict and its count stay.
- **A run counts once.** Its session is recorded too, so a copy under another name is refused. For [results recorded before sessions
  were kept](../../tests/README.md#what-do-older-results-lack), that is sure only while the original run's folder is in place.
- **Nothing is left out in silence.** A run that can't be counted is named, with the reason.
- **Explanations must make sense alone.** The conversation stays on your machine, and the reader may not have it.

For some early campaigns, only selected results were recorded. The report says which.

### How does it know that a result still applies?

With each result, the file keeps a fingerprint of every skill file its runs read. `./sage coverage` compares them with
today's files. If one differs, the result becomes
[outdated](guide.md#what-happens-when-evidence-becomes-outdated) by itself. ◆ The owner can accept a written
reason to reuse it. That decision names the exact change, so it ends when the file changes again.

A new result also keeps short fingerprints of what it was obtained with, under `tested`:

| Fingerprint | What it covers | Taken |
|---|---|---|
| `question` | The prompts, the scripted human's answers, the planned changes, and settings such as the number of turns. For an activation request, also the skills it expects | When the run starts |
| `project` | The files, the Git history and settings, the remote, and the simulated GitHub's issues | When the run starts |
| `graders` | The scorer of that scenario with the code it uses, also from the fixtures or Sage, and the expected answers | When it is recorded. Two parts are taken when the run starts: the answers saved beside its project and, for a request, what watches the session |
| `descriptions` | The descriptions of the installed skills, which agents choose by. A request keeps this beside `tested` | From the snapshot |
| `contracts` | For each contract, its promise and its check in that scenario | When it is recorded |

**What doesn't count as a change:** the name of a scenario or its cost, and the dates, commit hashes and folders that differ each time a
project is built. Only the times that the simulated GitHub notes by itself are left out, never a number in a text.

Each kind of change has one effect:

| What changed | Effect on the result |
|---|---|
| A skill file the runs read | Outdated |
| The question: the request, the scripted answers or a planned change | Outdated |
| The prepared project (the fixture) | Outdated |
| Unknown, because the project can't be prepared on this computer | Still applies, shown as not verified, with the reason |
| A contract's promise, or its check in this scenario | Only that contract's result stops counting, until the runs are graded again |
| The scorers, or the answers they expect | Still applies, shown as graded by an earlier version |
| A skill's description | Still applies, shown with changed routing: agents may now load other skills. Activation requests, and runs that read that skill's main file, become outdated |
| A new rule that didn't exist during the runs | Noticed only if a file they read changed to mention it |
| The model or the Claude Code version | None. Both are recorded, so you can compare them |

Some scenarios also record a fingerprint of the project's files after each turn, to know when the agent changed them. If Git can't read a file,
there is no fingerprint for that turn. Sage then says so and doesn't score the run: "unknown" must never look like "unchanged".

**Results without a `tested` field lack those fingerprints.** For a few, the project's fingerprint could be worked out later from the files of the
run. It is kept apart, in [`recovered.json`](../../tests/recovered.json), and the report calls it recovered, never recorded. It can't make a
result count more. If it differs from the project of today, the result becomes outdated. For all the others, a change to the
question, the project, the scorers or the routing still goes unnoticed. The report says which results these are, and the test suite's
README [what they lack](../../tests/README.md#what-do-older-results-lack).

Two limits remain for new results:

- **The Laravel project** can be compared only where [Laravel Boost's files](guide.md#what-do-i-need) are available. Elsewhere, its results still
  count, and the report says beside the counts that they were not verified.
- **Sage's own behavior isn't covered:** the simulated GitHub's commands, the tools a session may use, and how the runner recognizes a question.

Sage keeps the fingerprints of prepared projects on your computer, until something that prepares them changes. It never keeps a failed preparation, so
the next report tries again. The guide says [how many results were verified](guide.md#was-the-test-project-verified-too).

For the rest you need judgment. The methodology explains [how to
decide](../developing-skills/development-methodology.md#when-can-you-reuse-an-earlier-run).

## How are two versions compared fairly?

```bash
./sage compare v2.6.6 HEAD multi --n 1 5
```

Both versions get the same fixture, request, scripted answers, model and tools. Only the installed skills differ.

Two things still vary. Claude doesn't act the same way each time, which is why a comparison repeats its runs. And the
conversation can take another path: if one version never asks a question, its scripted answer is never used. When you compare
runs made on different days, also check that the model and the Claude Code version are the same.

## What can't these tests show?

- **The projects are small, and GitHub is simulated.** They can't show how the skills hold up in a real project, over weeks.
- **Many scenarios have only one or a few recorded runs.** They show what an agent did, not how often it would.
- **Only what somebody thought of is checked.** A run can keep every measured promise and still do something wrong that no
  assertion looks for. That is why some runs without flags are read too.
- **The human is scripted.** It answers at once, with prepared sentences. Real people hesitate, change their mind and answer half of a
  question.
- **Results belong to one model**, `claude-opus-5-5`. Another may behave differently.
- **The Laravel project can't run its code.** It shows that the right guidance loads, not that the rules are followed in real code.
- **Shortening a long conversation (compaction) works differently in a test.** In most test sessions, each turn starts a new
  process, and all skill text is lost. In a session that stays open, Claude Code usually puts back the main file of each loaded
  skill, but not its rule files. Neither kind of test can stand in for the other: on the current skills,
  [false claims of a review](../research.md#a-review-that-is-claimed-but-never-ran) were seen only in sessions that stayed open. Two scenarios, `compact-one-process` and
  `compact-next-issue`, keep one process open, as in real use. This was seen in Claude Code 2.1.332 to 2.1.352, and again in 2.1.358.

`./sage coverage` prints the areas nobody has tested. Real use remains the final test.

## Where is everything stored?

Anything large or private stays outside the repository, in the folder named by `AE_TEST_HOME` (`~/.agentic-engineering-tests`
by default):

```text
skills/<snapshot>/                        the skills as they were tested
results/                                  the lists of runs
runs/<experiment>/<snapshot>/<scenario>-<n>/
    turn-1.jsonl, turn-2.jsonl, …         the conversation: every message and command
    workers/                              the conversations of parallel workers, if any
    repo/, repo.remote.git/               the project and its remote, as the agent left them
    gh/                                   GitHub's state, its command log and the recorded test runs
    meta.json                             model, versions, fingerprints of the question and the project, answers given, time and cost
    score.suite.json                      the facts the scorer found
```

The [test suite's README](../../tests/README.md#restoring-a-backup) says what a fresh clone has without this folder, and how to restore a backup.

## The idea to keep

A test here is a promise, a situation and a way to see what happened. The answer comes from what the agent did, not from what
it said. And when a script and an agent disagree, somebody reads the conversation before deciding who was wrong.

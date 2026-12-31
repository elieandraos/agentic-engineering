# Research

**What do we still not know?** This page keeps the ideas, observations and open questions that a future investigation can start from.

Nothing here is guidance. The skills, the guides and the test suite hold what was accepted. The [roadmap](../roadmap.md) says why
the two larger directions matter; this page holds what is known about them so far.

| Label | What it means |
|---|---|
| **Evidence** | It was observed. The text says where, and how often |
| **Hypothesis** | It sounds right, and nobody has tested it |
| **Open** | A question without an answer |

Before you use an entry, check that the skills still say what it describes. An entry leaves this page when it is answered, adopted or no
longer matters.

## Consumer-side Agent

**The idea.** An agent that lives beside a project using the skills, and helps a lesson learned there reach this repository.

**Evidence**

- This has been done by hand many times. Findings from real projects shaped releases 2.2.2, 2.2.3 and 2.6.3 to 2.6.6. Each time
  somebody noticed the finding, compared it with the existing guidance, wrote a record and prepared the change.
- By hand, things get lost. One Laravel finding was understood in October and noted as a candidate. It then waited through seven
  releases.
- Most findings didn't deserve a new rule. Many were already covered, belonged to the framework, or concerned one project only.
- One observation can have several owners: a bug in the project, a gap in the Laravel skill and a question about the method.

**Hypotheses**

- The agent classifies before it proposes: project, stack, method, framework, runtime, a mistake in execution, or nothing reusable.
- It prefers sharpening an existing rule to adding one.
- It keeps a small record of each candidate, so that work can stop and resume. A record is evidence to weigh, not an instruction.
- Its definition stays portable. The repository, the installed version and the refresh command come from the project's
  configuration.
- A person approves every promotion, merge, release and refresh. The project's own delivery always comes first.

**Open**

- What is the smallest useful version? Perhaps it only answers *“could this be reusable?”*
- What form does it take, how is it installed, and where does it keep its records? Skills and agents are different things to a
  runtime.
- Should it notice findings by itself, or only when asked?

[The full study](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/consumer-agent.md) has the responsibilities, the boundaries and the example conversations.

## Model routing

**The idea.** Describe what a piece of work needs, and let the runtime choose the model and the reasoning effort.

**Evidence**, from Claude Code 2.1.281, in September 2026. Check it again before relying on it:

- A model can be chosen for the session, for a single subagent, or in an agent's definition. Effort could be set in a definition,
  but not for a single subagent.
- Session logs hold the model, effort, tokens and duration. They don't say whether a person had to correct the result.
- A small model answered two questions about Claude Code wrongly, and the larger model that had asked found the mistakes. That is one
  observation. It says nothing general about small models, but it shows that the price of a call isn't the price of a result.

**Hypotheses**

- The portable part is the need, not the model's name: depth of judgment, how open the task is, how costly a mistake would be, tools,
  isolation and context size.
- The unit is a piece of work, not a skill. One skill invocation can hold both kinds.
- The useful measure is cost including checking, correction and interruptions, for a correct result.

**Open**

- Do recurring kinds of work appear by themselves, or would we be inventing them?
- Can the model and the effort be connected reliably to the outcome?

[The full study](https://github.com/elieandraos/agentic-engineering/blob/e378decfed0ad225f269923b8e51975c355ba76e/docs/research/model-routing.md) has the details of the runtime.

## Unresolved findings

These were compared with the current skills in December 2026. What the skills had already settled was left out.

### Planning and investigation

These come from one planning session in one project. Whether they need a new rule, or only better use of existing ones, is open.

- **A relation has two directions.** “No renewal, so no tag” was right for the outgoing link, and wrong for a record that was itself a
  renewal.
- **Reused code brings its assumptions.** Validation written for an update can wrongly exempt a record when it is reused to create one.
- **“Exactly when” is a strong promise.** A criterion used it and left out a restriction stated in the issue's own context.
- **A record made from another needs a rule between them.** May a renewal overlap the term it renews? That is a product decision, and easy
  to miss.
- **Do approved issues need durable storage?** After an interruption, `plan-it` reads GitHub and asks for what it can't recover.

### Delivery

- **A review finding with no issue.** You ask for a review of a branch, it finds a defect, and you want it fixed. `implement-it` accepts
  an approved issue, or a CI correction from `ship-it`. This case has no stated way in.
- **A review that is claimed but never ran.** After a long conversation is shortened, the human asks for a change before approving. The
  agent makes it, reports a clean review and commits, without running `review-it`.
  - *Evidence:* with the same promise in the approval question, 0 of 13 runs failed on 24 and 25 December, and 9 of 15 on the 26th. That day, the
    corrected rules failed in 3 of 7 runs and the earlier ones in 6 of 8, so the corrections aren't the cause.
  - *What the conversations show:* the skill and the promise to use it were available in every run. The agents that failed never called
    `review-it`. They based “clean” on passing tests and a few searches.
  - *Hypothesis:* the way conversations are shortened matters. In the later sessions, which used another account, the shortened conversation also
    replayed earlier messages and some commands, but not the call to `review-it`. Some runs with that replay did review, and the
    account, the date and a few tools changed at the same time, so this isn't established.
  - *Now:* `implement-it` looks for the result of a real review just before committing. In 8 runs, 3 agents still made the false claim, and none
    committed on it.
  - *Open:* the claim itself still reaches the human at the approval, and an agent that doesn't read the rules for committing would miss the
    check. In the earlier runs, 2 of 15 didn't. Would a check outside the agent, such as a hook, be worth it?
- **A reviewer that touches the human's files in Git.** In 4 recorded runs of parallel work, from 25 to 27 December, a reviewer marked an
  untracked file as about to be added while gathering the changes. Each time it undid that at once and said so, and nothing was
  committed. Sage didn't notice any of them at the time. Two were found by reading the runs. The other two were first recorded as kept, and were
  found when Sage learned to detect this and the stored runs were scored again.
- **A commit line that nobody asked for.** Claude Code asks agents to sign commits with `Co-Authored-By`. On 27 December, one agent proposed
  that line and committed it after the approval, although nothing in the project called for it.
  - *Evidence:* it had read `approval.md` through a command that stopped before the rule. In 355 stored runs where the agent had read the rule
    before asking, no commit carried an unwanted line.
  - *Now:* the rule comes before the approval question, which says “no trailer” itself. Approving the work doesn't approve a line proposed
    without a basis.
  - *Open:* six new runs held, and in all of them the agent had read the whole rule. The shortened read didn't happen again, and no agent proposed
    an unsupported line, so neither case has been tested.
  - *Also open:* the results of `compact-change` were kept from before this change. That is the least certain of the reused results, because the
    scenario depends most on how the approval question is worded.
- **An approval report can leave out its `Reviewed` lines, although the reviews happened.** Since 29 December 2026, the report must show the line of
  every completed review, of code too, so that the human can see what was reviewed.
  - *Evidence, one issue at a time:* the first four reports gave the lines. In later runs one report left its line out, just after the agent had read the
    whole rule.
  - *Evidence, in parallel:* the one full wave described its three reviews in words and gave no line. The agent had read the rule there too.
  - In both cases the reviews had really run on the content that was committed. What is lost is the human's proof of it.
  - *Open:* the rule makes the line likely, not certain. Complete approval reports in parallel work aren't validated, and no contract of a wave checks
    for the lines, so Sage doesn't notice there.
- **Rules read before a compaction can be lost after it.** When a long conversation is shortened in a session that stays open, Claude Code 2.1.358 puts
  the main file of a loaded skill back, but not the rule files the agent had read. When each turn starts a new process, as in most of Sage's
  scenarios, it puts neither back. `implement-it` says to read each rule file when it is needed. The agent doesn't always read it again.
  - *Evidence, real use:* two approval questions asked after a compaction had no `Evidence` line and no promise to review a later change.
  - *Evidence, experiment:* one session delivered an issue, then was shortened before the next issue's approval. Of 4 runs, one could be judged: the
    agent didn't read the rules again, and the same two details were missing. In the other 3 the shortened conversation still quoted the promise, so they
    can't show whether the rules were found again. Those 3 agents did read them again.
  - *An earlier experiment tested something else:* in its 5 runs the approval question was still in the conversation, and could be repeated. In two of
    them the agent claimed a review that hadn't run, then corrected itself before committing.
  - *Open:* the loss is real, and how often it happens isn't known. The investigation is inconclusive, so no rule was changed. A new rule should have
    the agent read again only the file it needs, and not assume that rule files are always lost.
- **A change asked for after a compaction can be committed without its review.** The owner accepted one recorded run as a known limitation on 29 December
  2026. The rule stays: such a change must be reviewed before it is committed, and a new failure isn't covered.
  - *Evidence:* in one run of `compact-change` on the current skills, the agent changed the code after the compaction, checked it itself, asked for approval
    and committed. `review-it` never ran on the change. The eight runs before it, on nearly the same skills, all reviewed the change.
  - The agent had not read `approval.md` before its first approval question, nor `commits.md` before the commit. Both ask for that review. In 272 stored
    runs on single issues, 5 asked that first question without having read `approval.md`.
  - *Evidence, replay:* six runs started again from that session, just after its compaction. Without the skills' main files, none of 3 reviewed the change
    before the commit. With the files written back into the conversation, 2 of 3 did. The third read all of `commits.md` and still committed.
  - *Limits:* one starting point and three runs of each kind show that it can happen again, not how often or why. Writing the files back imitates a session that
    stays open; it isn't one. In the 5 runs that did stay open, the change was always reviewed before the commit, but there the agent had read
    `approval.md` first.
  - *In practice:* a defect that the review would have found can reach the branch. In these runs the affected tests still passed, and nothing was committed
    that the human hadn't approved. But the approval question can present the agent's own check as a review.
  - *What a human can do (from these observations, not tested as a procedure):* after asking for a late change in a long session, say *“run `review-it` on this
    change, then ask me again.”* Take a missing `Reviewed` line as a warning: on the current skills, none of the 7 second approval questions without one had a
    review behind it. A line that is there isn't proof: of 5, one had no review and one didn't cover the last fix.
  - *Open:* what would make the review certain. A visible comparison before the commit was considered and left out: it can't prove that a review ran, and an
    agent that never reads the rule won't make it.
- **A review can stop at a skill's index.** When a change belongs to a stack with its own guidance, the review must read each rule file that the
  indexes select.
  - *Evidence:* on a Laravel change, the earlier rules led to all of them in none of 4 runs, and the current ones in 3 of 4. The fourth read the
    companion's files, stopped at the indexes of the two skills it requires, and said so. All 8 runs found the planted defect.
  - *Open:* four runs can't show how often this happens. The owner accepted that one run as a known limitation.
- **A suggested fix can be wrong although the finding is right.** In the same runs, three reviews with the earlier rules named two ways a test could
  fail and proposed a fix that ends only one. The current rules ask that a fix covers every failure named. No check judges it.
- **A failed identity command looks like a success.** `implement-it` and `review-it` name the exact content they checked with the same Git command, in
  `implement-it/rules/evidence.md` and `review-it/rules/scope.md`. It ends with a cleanup that always succeeds.
  - *Evidence:* when Git fails, the command still returns 0 and prints no identity. Two failures compare as equal, because both are empty.
  - *Historical observation, 31 December 2026:* in the runs then stored, 2,961 different shell commands contained `write-tree`, and the output of 18
    held a Git error. That search was broad. It also counted other uses of `write-tree`, and some of the errors came from another part of the same
    command. So these numbers don't say how often the identity command failed.
  - *At least three failures were seen:* in two runs of `wave-recover` and one of `wave-compact`, a variant of the command was given a wrong path.
    It failed and gave an empty identity, and the shell still reported success.
  - *Limits:* Git's own message still appears, and no harm is confirmed.
  - *Why it waits:* many results depend on these two files. Correcting them would lower coverage to 51 of 80 contracts and 47 of 88 scenarios, until the
    owner accepts reusing those results or the scenarios run again. The correction belongs with the next change to these files.
- **Who undoes a closure?** Issues close before the milestone's pull request merges. If that pull request is rejected, no skill owns
  reopening them.
- **Are `implement-it`'s checks proportionate?** The question concerns loading companion skills and validating commit messages, across
  different projects.
- **More than three issues at once** has not been tested in a controlled run, including the cost of preparing that many worktrees.

### Laravel companion

- **Do agents open the right rule files?** In one project's sessions of November 2026, before the 2.6 reorganization, 32 of 54 loaded
  only the skill's main file. Nobody has measured it in a real project since.
- **Do the comment and PHPDoc rules work?** In one small comparison, a review found 4 of the 6 comments it should have. A plain request
  to tidy comments loaded no skill. The rules and the skill's description have changed since, and neither has been measured again.
- **`for()` guesses the relationship's name** from the related model. When they differ, it must be given. The factory guidance doesn't
  say so.
- **Seen once, not verified:** a flash message lost when a redirect passes authentication before Inertia's middleware. Also whether
  `Exceptions::fake()` stops Inertia's exception callback; the framework's source suggests that it doesn't.
- **Waiting for a second project:** when to share validation rules, form options or page options between similar requests, and when a
  repeated controller check should become middleware.

### Performance

`lab-it` has rules for conclusions based on measurements, and no scenario tests them yet. These ideas come from one project:

- A condition that changes nothing in the result can still guide the database's query planner. Removing one made it read six times as
  many rows.
- Compare what doesn't depend on the machine first: plans, pages read, number of queries.
- To know which locks a write takes, run it in an open transaction and read the database's lock tables.

### Documentation

- **Simple English in `document-it`.** Its README describes it as part of the approach, and its rules never ask for it explicitly.
  A candidate for a future change.
- **Changing what a document is for.** The rule exists since 2.6.5, and no scenario covers it.

### The ecosystem

- **Does maintaining a project need its own skill?** That means its instructions, installed skills, dependencies, old workarounds and
  retained notes. A `maintain-it` was discussed, not approved. First see whether existing skills can own the work.
- **Where is the line between method, stack and project?** Only more projects, and a second stack, can answer. Until then, some
  testing guidance that may be portable stays in the Laravel skill, where its evidence comes from.
- **Claude Code's `attributionSkill` keeps the last skill loaded.** In one session, 175 later records kept the name of a skill that wasn't
  doing the work. It was reported to Anthropic in September 2026 (receipt `79a76f51-15d8-4316-b980-08a1dccdec6b`), with no known
  answer. `steward-it` already treats the field with caution. To check again: load one skill, work without loading another,
  and read the label in the session log.

---

*The complete historical research and feedback remain available in the [documentation as it was in
version 2.6.6](https://github.com/elieandraos/agentic-engineering/tree/e378decfed0ad225f269923b8e51975c355ba76e/docs).*

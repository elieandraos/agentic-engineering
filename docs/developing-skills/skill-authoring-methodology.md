# Skill-Authoring Methodology

**How do you write a good skill?** This guide helps you decide what belongs in a skill, where it belongs, and how to say it
so that an agent can use it.

A skill is read by an agent that wasn't there when you learned the lesson. It has no memory of the project, the bug or
the discussion. **A skill is well written when that reader can make the right decision using only the files it has.**

**What this document owns.** It covers where knowledge belongs, and how a rule is written and kept in step with the files
around it. [Development methodology](development-methodology.md) covers testing and accepting a change.
[Skill optimization](skill-optimization-methodology.md) covers making a skill cheaper to run. What a particular skill
does is decided by that skill's own files.

If real work shows that a principle here is wrong, change it here. This document holds what is believed now; Git holds how it
got there.

## Where does this knowledge belong?

Suppose a session taught you this:

> Orders are locked with `lockForUpdate()` before a refund, because two admins refunded order 1042 at the same time.

That is one sentence and four kinds of knowledge:

| Part | Kind | Where it goes |
|---|---|---|
| Two people can change the same record at once, so check for it | Portable method | A portable skill |
| In Laravel, `lockForUpdate()` is how you lock a row | Stack knowledge | A stack skill |
| In this project, refunds always lock the order | Project rule | That project's instructions |
| It happened to order 1042 | History | Git, or the issue |

So **classify each idea, not each paragraph**, then split or rewrite the passage. Four questions settle most cases:

```text
 Can an agent look it up when it needs it?  ── yes ──▶  write it nowhere
        │ no
 Does it only explain how you got here?     ── yes ──▶  Git, the issue, or a research record
        │ no
 Is it true only in this project?           ── yes ──▶  that project's instructions
        │ no
 Is it true only for this technology?       ── yes ──▶  a stack skill
        │ no
        ▼
   a portable skill
```

These are all the kinds:

| Kind of knowledge | Home |
|---|---|
| **Portable method**: how to decide, check or stop, in any project | A portable skill |
| **Stack knowledge**: useful in every project on the same stack, shown by more than one project's habit | A stack skill or its references |
| **Project rule**: conventions, vocabulary and policies a whole team shares | The project's instruction file, such as `CLAUDE.md`. If it is long or only sometimes needed, a project skill or document that the file links to |
| **Decision for one initiative**: its architecture, scope and exclusions | The approved plan and the issues made from it |
| **Live state**: what the code, the configuration or the tracker says today | Nowhere else. Look it up when it is needed |
| **Personal preference**: how one person likes to work | That person's memory. Never the only home of a rule that teammates need |
| **History**: the cases that explain why a rule exists | Git, or a research record |
| **Obsolete**: wrong, repeated or replaced | Delete it. Git remembers |

Three rules apply to all of them:

- If an agent can reliably find a fact in the code, don't copy it into a skill. The copy will go out of date.
- Secrets and personal data never go into a skill or a record.
- An old note describes the past. Before repeating a defect it mentions, check that the file still has it.

A consuming project decides which of these homes it uses. This document only gives the criteria.

### How do you avoid losing a lesson when you rewrite?

Two things can go wrong with a large passage: a useful lesson disappears with the example around it, or every removed example
is saved somewhere "just in case". A small table prevents both. Write one row per idea:

| What to note | Example |
|---|---|
| Source and idea | `delivery.md`: wait for the owner before deleting a branch |
| Kind | Portable method |
| What survives, and where | The rule, shorter, in the same file |
| Status | Kept, generalized, rewritten, moved, postponed or dropped |
| Why, and how sure that is | Seen in two projects; not yet tested |

This is a working note, kept with the change. It is not part of the skill.

## When does a lesson become a rule?

A rule costs every future reader some attention, so it has to earn its place: **it must change a decision, or make the
result more correct.**

| Good reasons | Weak reasons |
|---|---|
| It went wrong in real use | It might go wrong one day |
| Two readers understood the guidance differently | It would look more complete |
| The existing guidance had no answer | It was an interesting session |
| The risk is concrete and serious, even if it hasn't happened yet | It happened many times, so it must be policy |

The last line on each side needs care. You don't have to wait for a disaster before writing a rule: a clear and serious
risk is enough. But repetition alone isn't proof. Something can happen ten times because of one project's habits.

Then choose the smallest change that the evidence supports:

- Fix one sentence before restructuring a skill.
- Replace an outdated rule. Don't surround it with exceptions.
- If the agent already has a safe way out, such as asking the human, a rare case may not need a rule.

### How much does the evidence prove?

Say what it shows, and no more:

| What you have | What you can say |
|---|---|
| The owner decided it | It is the rule here, starting now. Not that it works everywhere |
| Several sessions in one project | It worked in this project |
| Several different projects | It is likely to be portable. The next project can still show a limit |
| Someone new read only the file and applied it correctly | It was clear to that reader |
| It was used in real authoring or engineering work | It was usable there |
| Agents kept it in controlled runs | They kept it in those situations, that many times, with that model |

These are different checks. A rule can be clear to read and still fail in use. And a rule that held in every test can still
fail in a situation nobody tested.

## Who owns each rule?

**Every rule has one home. Other files link to it.** A link stays right when the rule changes. A copy slowly becomes a
second, different rule, and neither file shows that anything is wrong. When you find two copies, don't align their wording:
delete one.

A summary may say which file owns a decision. It must not decide it again.

### Is it one decision or two?

Many confusing rules come from getting this wrong, in either direction:

| | What happens | Example |
|---|---|---|
| **Two decisions written as one** | One answer authorizes something nobody discussed | "Approve the plan" hides two questions: is the content right, and may the agent create the issues? `plan-it` asks them separately |
| **One decision written as two** | The human approves the same thing twice, and learns to stop reading | "Approve the implementation?" then "May I commit?" then "May I push?" `implement-it` asks once |

◆ A good test: could the human reasonably answer yes to one part and no to the other? Then these are two decisions.

Change the structure, not the wording. Three related cases:

- An approval is not a result. "Ready" says what the work is; "approved" says who allowed the next step. Don't list them
  as alternatives.
- A file can hold guidance anyone may read and one procedure that needs permission. Say which part needs it, so that
  nobody thinks the whole file is off limits.
- If an exception leaves the normal path, say where it comes back.

## Which file should hold it?

| File | What it holds | When the agent reads it |
|---|---|---|
| `description` in `SKILL.md` | Which requests the skill is for | Always, to choose a skill |
| `SKILL.md` | The essential rules, the steps, and when to open each rule file | When the skill loads |
| `rules/*.md` | The details of one situation | When that situation comes up |
| Templates and examples | Something to copy or learn from | When a rule sends the agent there |
| `README.md` | For people: what the skill is for and why it works this way | Usually never |
| `docs/research.md` | Ideas and open questions, not accepted guidance | Never at run time |

Keep `SKILL.md` short, but complete enough to act safely. When you move details to a rule file:

- **Keep the trigger in `SKILL.md`.** The agent must know *when* to open the file without opening it.
- **Keep a critical limit where the decision is made.** An agent can open a file and, in the same step, do what that file
  forbids. The development methodology tells [how we learned
  this](development-methodology.md#what-do-you-do-when-an-agent-breaks-a-rule).
- **Have a real reason to split.** A new file needs its own situation, not just its own topic. [Skill
  optimization](skill-optimization-methodology.md#when-should-a-file-be-split) helps you decide.
- **Don't count on text the agent read long ago.** When a long conversation is shortened, an agent can lose what it read from
  a skill. A limit that must hold until the end also belongs in something that stays, such as the question the agent asks the
  human.

Add a README when people need a map or the reasons. It shouldn't repeat `SKILL.md`, and `SKILL.md` shouldn't explain
history. Read the two together after a change.

**Name and place a file by how it is used**, not by where it was first written or to match the files beside it. One
convention that applies on its own is a rule. Several classes and tests that only work together are a blueprint. A file
name can be wrong even when its content is right. Skills don't all need the same folders.

## How should it be written?

Write rules for an agent that will take each word seriously:

- Say who does what: "Ask the owner before closing the issue."
- Use one word for one idea. If it is an "approval" here, it isn't a "sign-off" there.
- Give one instruction per sentence when you can. Put conditions and exceptions in a list.
- Copy commands, paths and names exactly. Don't break a line inside inline code.
- Don't remove an exception or a limit to make a sentence shorter.

| Before | After |
|---|---|
| Consideration should be given to whether sign-off may be needed prior to issue closure. | Ask the owner before closing an issue. If they say no, leave it open and don't ask again. |

This style borrows from [Simplified Technical English](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf), but
doesn't claim to follow that standard. READMEs and documents like this one can be more relaxed. Don't rewrite a correct
skill only to change its style.

**How long should it be?** As short as it can be while still saying everything it must. A minimum length invites padding. A
shorter text isn't better if two decisions became one. Added text is worth it when it removes a real doubt or protects a
limit.

**Say "optional" everywhere, or it isn't.** If the rule says a step is optional, but the diagram, the table or the
example shows it as a normal step, expect agents to do it as a normal step. Check every place that shows the rule.

## What do examples and templates teach?

Agents tend to copy what they see, so treat an example as an instruction too.

| | Example | Template |
|---|---|---|
| Purpose | To understand one idea | To copy into a project and adapt |
| Complete? | It may leave things out, if that is clear | Yes |
| Must have | Valid code, neutral names, one idea at a time | A target path, what it needs, and how to fit it into a project that already has something similar |
| Check before use | Read it | Run it, or at least check its syntax |

Don't use a real project's names in a portable skill. If several examples show one flow, keep the same story, and write
the same operation the same way unless the difference is the point. Call something a "generator stub" only when a generator
really reads it. A complete file that a person copies is a template.

## How do you change a skill?

1. **Start from the current files.** Read the whole skill, and the skills that send work to it or receive work from it.
2. **Find the owner** of each rule you want to change.
3. **Sort the ideas** by kind, and find the general lesson inside each specific case.
4. **Rewrite the rule in its home**, and remove what it replaces.
5. **Update what depends on it**: `SKILL.md`, the README, links, summaries and other skills.
6. **Do a cold read.** Forget what you know, read only the files, and try to apply the rule. Better, ask someone who wasn't
   there.
7. **Check it**, then test it as the [development methodology](development-methodology.md) describes.

These are responsibilities, not a form to fill in. A small fix may take all seven in a few minutes.

**For scripts and commands, reading isn't enough.** Start them the way the skill really starts them. A helper can work
perfectly when called by hand, while the path that should reach it skips the very case it was written for. Then run the whole
sequence, including two conditions at once and its failure path, because steps that work alone can fail together.

**Fix the source, not the copy.** Projects use installed copies of a skill. If a problem appears in a project, fix it here
first, then [refresh the copy](../using-skills/skill-consumption.md#how-do-you-update). A fix made only in the copy disappears with
the next update.

## What else does a change affect?

Follow the dependencies. You don't need to re-read the whole repository, but the file you changed is never enough:

- **Who uses this rule?** Check the files that link to it or summarize it, including in other skills.
- **Did something move or change name?** Search the whole repository for the old name. A link checker finds broken links,
  but not a file name in a sentence or a code comment.
- **Will every reference exist after installation?** Only the skill's folder is copied to a project. A rule can't depend
  on this repository's `docs/`. It can name another skill it hands work to, or a tool it says it needs.
- **Does each decision still have one owner?** Files should agree in what they ask for. They don't need the same words.

**Guidance that several skills need** lives in [`shared/`](../../shared). Edit it there and run `shared/sync.sh`, which copies
it into each skill that uses it. A skill links only to its own copy. `shared/sync.sh --check` fails if a copy is missing or
different.

## What should you check before publishing?

`./sage check` covers names, description length, links, rule references, shared copies and template syntax. It can't judge
meaning, so check these yourself:

- The headings, tables and lists show correctly, and the order fits this subject.
- Examples are valid, and templates meet the stricter standard above.
- Only the files you meant to change have changed.
- Each claim says how it was checked. Reading a file, running a command, seeing a page in a browser and running the
  skill with an agent are four different levels of proof. Name the one you did.
- Each number says what it is. The size of one file, an estimate for a whole workflow and the tokens a real session used are
  three different things.

## What does this document not decide?

It doesn't say how to investigate, plan or deliver: `lab-it`, `plan-it`, `implement-it` and the other skills own that. It
doesn't own the tools that package skills or measure them either, although such a tool can be used at any point while
writing. Here you decide what a piece of knowledge is, where it lives, and how to say it.

# steward-it

Look back at a session that went badly, find out why, and decide what to improve.

## When to use it

- A session took much longer than expected.
- An agent ignored a rule, or did more than it should.
- The same problem keeps coming back.
- You want to know where the time and tokens went.

It runs only when you ask. It doesn't watch ordinary sessions.

## What to ask

```text
"Steward this session."
"Why did this take so long?"
"Why were the issues left unassigned? Did the agent miss the rule, or is the rule missing?"
"We've seen this before. Is it a recurring problem?"
```

## How it works

```text
 the session's log
        │
 rebuild what happened: times, waiting, skills and rules read, tests, approvals
        │
 compare it with what the skills say should happen
        │
 find the cause, and check whether it happened before
        │
        ├── a general request ────▶  the standard report
        └── a precise question ───▶  a direct answer, with its proof
        │
 recommend the smallest improvement, and where it belongs
        │
 ◆ YOU   decide whether to make it
```

## The standard report

It always has the same parts, so that two sessions can be compared: what was expected, how long it took, how much context it used,
which skills loaded, what was verified, what went wrong, why, whether it is a pattern, and what to do about it. Afterwards you can
ask for the time and tokens of each skill.

**Reading the numbers:**

- A number that can't be found is reported as unavailable. That isn't zero.
- A cost listed next to a skill doesn't prove that the skill caused it. Claude Code can keep naming a skill after its work is
  done.
- The time you took to answer is counted apart from the time the agent worked.

## Who does what?

| The agent | You |
|---|---|
| Separates what it saw from what it concludes | Say what you expected |
| Names the likely cause: the agent, the rule, the project or the tool | Judge whether it matters |
| Recommends | Decide. It never changes a skill or your project's instructions by itself |

If your project keeps a file of such observations, it can propose a short entry, so that a pattern becomes visible later.

## Where it stops

One bad session is an observation, not yet a reason to change a rule. Changing a skill follows the
[development methodology](https://github.com/elieandraos/agentic-engineering/blob/main/docs/developing-skills/development-methodology.md).

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill steward-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

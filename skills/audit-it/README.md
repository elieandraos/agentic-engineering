# audit-it

Check whether an existing system is sound. It reports problems with proof, and fixes nothing.

## When to use it

- You want to know whether customers' data is really separated, whether access rules hold, or whether background jobs survive a
  failure.
- A launch is coming up.
- The same business rule is written in several places, and you want to know whether they agree.
- You fixed the findings of an earlier audit and want them checked again.

It works at any time, on any code. To check a change, use [`review-it`](../review-it/).

## What to ask

```text
"Audit tenant isolation across the order pages, exports, and jobs."
"Audit the billing module for security and data-integrity risks."
"Check whether the upload jobs survive retries and worker restarts."
"Re-audit last week's database findings."
```

## How it works

```text
 what is in scope, and what must the system guarantee?
        │
        ├── Database          who reaches which records, integrity, simultaneous writes, slow queries
        ├── Security          entry points, untrusted input, data that leaves the server, files, dependencies
        └── Background work   retries, interruptions, ordering, outdated data
        │                     only the areas in scope are loaded
 follow the real paths through the code, and try to reproduce each problem
        │
 ask why the tests didn't catch it
        │
 report:  risk  ·  proof  ·  the smallest fix  ·  the test that would prove it
```

When business rules are involved, it also compares the places that apply the same rule.

## Reading the result

| The report says | Meaning |
|---|---|
| **Reproduced** | The problem was made to happen |
| **Established by reading** | The code shows it, without running it |
| **Unverified** | A suspicion. It costs no points |
| **Launch blocker** | Listed first. No score makes up for it |

Each area gets its own score out of 100, and there is no total across areas, so a good database can't hide unreliable jobs. What
couldn't be checked is marked as not assessed. The score of a partial audit can't be compared with that of a full one.

In a repeated audit, each old finding is marked as fixed, open, back again, accepted as a risk, or intended.

## Who does what?

| The agent | You |
|---|---|
| Tests risky things only in a local environment that can be thrown away | Say what is in scope |
| Reports and proposes corrections | Decide what to fix, and which risks to accept |
| Points out rules that contradict each other | Decide which rule is right, with [`lab-it`](../lab-it/) |

## Where it stops

It never changes code, issues or live systems. Corrections go through [`plan-it`](../plan-it/) and
[`implement-it`](../implement-it/).

It doesn't cover deployment, backups or monitoring, or performance outside the database.

## Install

```shell
npx skills add elieandraos/agentic-engineering --skill audit-it
```

How it works with the other skills: [workflow guide](https://github.com/elieandraos/agentic-engineering/blob/main/docs/using-skills/workflow-guide.md).
The complete rules: [`SKILL.md`](SKILL.md).

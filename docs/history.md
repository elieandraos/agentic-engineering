# History

How Agentic Engineering came to be what it is, and what each step taught us.

This page explains the direction. The details of each version are in the
[release notes](https://github.com/elieandraos/agentic-engineering/releases).

## At a glance

| When (2026) | Version | What changed |
|---|---|---|
| August | – | Three personal skills move out of the projects they were written in |
| 4 September | 1.0 | Four public skills: `lab-it`, `plan-it`, `ship-it` and `laravel-inertia-stack` |
| 8 September | 2.0 | One skill, one responsibility: `implement-it`, `review-it` and `document-it` arrive |
| 11 September | 2.1 | `steward-it` looks back at sessions that went badly |
| 22 September | 2.2 | Several issues can be built at once |
| 9 November | 2.3 | `audit-it` checks systems that already exist |
| 27 November | 2.4 | `pair-it` builds together with the human |
| 28 November | 2.5 | `document-it` writes Markdown that lives in the repository |
| 30 November | 2.6 | The Laravel skill loads only the guidance a task needs |
| December | 3.0 | The skills are tested, and simplified around what the tests show |

Version 3.0 had not been released when this page was written. The latest release was 2.6.6.

## Version 1: from personal notes to shared skills

It started with three personal skills: one to plan features, one for Git, one to study architecture. In August 2026 they
moved into this repository, so that more than one project could use them.

That raised the question that still shapes the skills: *what is true everywhere, and what is true only here?* Version 1.0
answered with a separation we have kept since. The method works in any project, a stack skill holds what is specific to a
technology, and the project holds the rest.

## Version 2: one skill, one responsibility

In version 1, `ship-it` did everything from writing the code to publishing the release. Version 2.0 split that work.
`implement-it` builds, `review-it` checks and `ship-it` delivers.

The skills that followed each came from a different need: looking back at a session, auditing a system, building together. The
later 2.x versions mostly refined what was there, from observations in real projects.

By version 2.6 the workflow was complete, but a single issue passed through several approvals. And although each rule had a reason, we
couldn't show how reliably agents followed it.

## Version 3: do agents really do this?

Version 3.0 began in December with that question. We built small test projects, let agents work in them, and looked at what they
did. [Testing architecture](developing-skills/testing-architecture.md) explains how.

The experiments changed the skills as much as they tested them:

| What we saw | What we changed |
|---|---|
| The agent asked for several approvals where one was enough | One answer now covers the implementation, the commits and the push |
| Checks were repeated on files that hadn't changed | Each result is tied to the exact content it was obtained on, and reused while that content is the same |
| Asked only to push, agents started the test suite while still opening the rule against it | The rule moved to the file that is read first |
| Agents added attribution lines to commits because their tool suggested it | Only the project, or the human, decides that |
| Agents could ask for both planning approvals in one question | They are now asked separately |
| A document was reported as reviewed, but not in its final form | A review now names the exact content it inspected |

Parallel work was redesigned too. In version 2.2 each agent took its issue almost to the end. Now the agents only build, and one
session combines, reviews and delivers.

The tests became a permanent part of the repository. Their command, [`./sage`](../tests/README.md), checks the skills before
every commit, and runs an experiment when a change needs one.

## What we learned

- **A rule that reads well can still fail.** What counts is what the agent does.
- **When a rule is broken, first ask whether it was read in time.** Moving it often helps more than making it stronger.
- **More steps don't always mean more safety.** An approval is useful when it lets the human decide something. One clear question
  can replace several.
- **Removing text is a change like any other.** It needs the same proof.
- **A failure is worth keeping.** Recorded results are never replaced by better ones, so we can still see what went wrong.

## Where to go from here

The [roadmap](../roadmap.md) holds what comes next. The [development methodology](developing-skills/development-methodology.md) explains how a new
idea becomes an accepted change. Older investigations are kept in [`docs/research/`](research/).

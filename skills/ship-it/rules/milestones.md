# Milestones

> A delivery milestone closes once its work is integrated and it has no open issues, checked now. An
> explicit request to close it is the authorization; nothing closes it automatically.

## Delivery milestones and Backlog

A delivery milestone bounds a body of work meant to ship together. It is recognized by purpose, as
`plan-it`'s conventions classify it, not by name.

A persistent Backlog or other catch-all milestone is exempt: no PR readiness, no completion assessment,
no closure, and a stretch of zero open issues on it means nothing.

## The scope contract

When a milestone has a description stating its intent, boundaries, exclusions or completion criteria,
that description is what a finding's membership is checked against. Consume it as written; `plan-it`
owns drafting it.

A milestone stays open through discovered work. Zero open issues is necessary for its PR and for its
closure, never sufficient, and a finding during acceptance can legitimately add an issue back.

## Completion assessment

Report, from current state:

- that it is a delivery milestone;
- its open issues, counted through REST with PRs excluded;
- whether its work is integrated as policy requires (normally its PR merged into the integration
  branch).

A question about completion is answered with this report and authorizes nothing.

## Closure

An explicit request to close the milestone ("close the milestone", "close it and prepare the release")
authorizes the closure; no second approval is asked. Close only when the assessment above holds at the
moment of closing. If it does not, report what is missing and stop.

1. Read the milestone by number: `gh api repos/{owner}/{repo}/milestones/<number>`. If it is already
   closed, a prior attempt succeeded: validate it and report it, without mutating again.
2. Close it: `gh api repos/{owner}/{repo}/milestones/<number> -X PATCH -f state=closed`.
3. Read it back by number and confirm `state` is `closed`.

Report the validated result in one line, without reprinting its issues.

Closure and release do not gate each other: either may come first, or one may happen without the other.

# CI

> A PR that looks ready and a PR that is green are different facts. Find the root cause of a failure,
> propose a bounded correction, and let `implement-it` deliver it under the human's authorization.

## Monitoring

Read the checks of the PR's current head commit (`gh pr checks <n>`, `gh run list`, `gh run view`). A
pending check is reported as pending, not passed. When asked to watch, follow the run to completion
rather than reporting an intermediate state. A red PR is never merged anyway, waited out, or treated as
passing because local verification is green; closure and publication that policy gates on CI wait too.

## Investigation

Investigation needs no permission. Read the failing job's log (`gh run view <id> --log-failed`),
reproduce locally where possible, and find the root cause before naming a remedy; the failure message
alone is not a diagnosis. Then classify it:

- **A correction within the work's approved scope** — the delivered work is wrong or incompletely wired
  for what its issues already approved (a workflow file, a dependency pin, a test that encodes the
  approved behavior). The issue may already be closed; it is not reopened.
- **New scope or a new decision** — the failure reveals work no issue scoped, or a choice with no clearly
  better answer. New scope goes through `plan-it`'s discovered-work intake; a decision is asked.
- **Outside the change** — an infrastructure or intermittent failure. Report the evidence; propose a
  re-run rather than assuming it fixes anything.

## The bounded correction

Propose it in one report: the root cause and its evidence, the change, its blast radius, the
verification it needs, and the branch it lands on (the PR's head). Ask once. The human may authorize
correction, verification, review, commit and push together, or only part of that.

Hand the authorized correction to `implement-it` by name, with the authorization as given, the scope
and the evidence. Within that authorization, `implement-it` delivers it without a second implementation
approval, and stops for:

- material scope expansion;
- a new product or architecture decision;
- risk outside what was authorized;
- an unresolved assurance failure.

This skill never edits the correction itself.

## After delivery

Once the correction is pushed, monitor the checks again at the new head commit. A further failure starts
again at investigation; there is no cap. Recommend the next action once the PR is green.

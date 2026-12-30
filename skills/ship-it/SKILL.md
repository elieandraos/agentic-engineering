---
name: ship-it
description: "Project-level delivery in the Agentic Engineering pipeline, as four independently callable responsibilities composed by the project's policy: pull requests (readiness, preparation, creation), CI (monitoring, root-cause investigation, bounded correction handed to implement-it), milestones (completion assessment, closure) and releases (cumulative preparation, publication, post-publication validation). Use when asked whether work is ready for a PR, to create or update a PR, why CI fails or to watch it, whether a milestone can close or to close it, to prepare, promote or publish a release, or to configure Agentic Engineering for this project or record project policy. Starts from the current Git and GitHub state. Not for deploying to production or any other environment: a release here is a GitHub release. Does not implement code, close issues, decide what work should exist, or approve or merge a PR."
---

# ship-it

`ship-it` delivers work at project level: it integrates verified work through pull requests, keeps CI
honest, closes milestones and publishes releases. Each responsibility is callable on its own, from the
current Git and GitHub state, without a prior session of this or any other skill.

## Responsibilities

- **Pull requests** (`rules/pull-requests.md`) — readiness proportionate to the work, preparation,
  creation, recovery and validation.
- **CI** (`rules/ci.md`) — monitoring, root-cause investigation, a bounded correction proposal, and the
  handoff to `implement-it`.
- **Milestones** (`rules/milestones.md`) — completion assessment and closure.
- **Releases** (`rules/releases.md`) — optional cumulative preparation, publication and validation.

Read the rule file in full when its responsibility is called.

## Composition by policy

The project's policy (`shared/project-policy.md`) decides how the responsibilities compose. It is read
once and reused; only live state is re-read. Common shapes:

- **Main only**: integrate into the trunk through a PR, close the milestone where there is one, then
  optionally prepare and publish a release.
- **Dev and main**: integrate into the integration branch, close the milestone, optionally prepare the
  release; promotion and publication are separate, later steps.
- **Promotion** is composition, not a separate procedure: a PR from the integration branch to the release
  branch, its CI, the human's merge, then publication.
- **Standalone fixes and hotfixes** go through a PR and CI as policy requires; they are never forced
  through milestone or release procedures.

## Authority

Human approval governs decisions, not mechanical progression.

- An explicit, unambiguous request for a mutation ("create the PR", "close the milestone") authorizes
  that mutation. Its safety prerequisites still apply: readiness, current state, validation.
- A readiness or status question ("is it ready?", "can it close?") authorizes nothing: report.
- Investigating and preparing never need permission. An approval that is still valid is not asked again.
- Publishing a release needs the human's approval of the specific version, target and content
  (`rules/releases.md`).
- The human reviews, approves and merges PRs. This skill never does.

## Verification

A PR, a milestone or a release is no reason to run tests again. Delivered work already carries its evidence;
this skill reads it and names it. Before starting any test run:

1. **Reuse what applies**: a result recorded for this content (an issue's closing comment, this session, a CI
   run), at this commit, at one with the same tree, or at one the later changes cannot affect.
2. **Follow the project's policy.** Run what it requires at this step, without asking. A check it gives to CI
   is read or waited for there, never replaced by a local run.
3. **Ask before a full suite that neither settles.** Say what evidence is missing, what CI will still run,
   the suite's cost when known and your recommendation. Until the human chooses it, never run the full suite,
   however fast it is: not to confirm a recorded result, and not to have evidence for a PR or release.

A failed CI job is different: its own command is what reproduces the failure and proves the correction.

## State and recovery

- Decide from authoritative reads. Count a milestone's issues through the REST API
  (`gh api 'repos/{owner}/{repo}/issues?milestone=<number>&state=all' --paginate`) and drop every item
  with a `pull_request` key. Search-backed listings (`gh issue list`) and milestone counters lag or count
  PRs: use them for discovery only.
- Validate every mutation by reading the result back by its ID or number, never from an exit code.
- After an interruption, read the current state before acting: perform only what is missing, never
  duplicate a mutation, never invent evidence, and never reuse an authorization for content that has
  changed.

## Boundaries

- `implement-it` performs every code change, including a CI correction, and owns verification, commits,
  pushes and issue closure. Issue closure precedes the merge of a milestone's PR, intentionally.
- `plan-it` owns issue and milestone conventions, drafting and publication, and the intake of a newly
  discovered finding.
- `review-it` and `document-it` own review.
- Deployment is out of scope.

## Writing

PR descriptions and release notes follow `shared/writing.md`. The agent owns their content; the human
sees it first only on request.

## What's next

At each completion boundary, recommend the next action that the policy, the current state and the
remaining work support: a PR, watching CI, closing the milestone, preparing, promoting or publishing a
release, or stopping. A recommendation is not authorization.

## Onboarding

"Configure Agentic Engineering for this project" or "record project policy": follow
`shared/project-policy.md`'s "Optional onboarding".

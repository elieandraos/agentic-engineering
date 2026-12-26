# Pull Requests

> A PR carries verified work into the branch policy names. Readiness is proportionate to the work, an
> explicit request to create the PR authorizes creating it, and the agent owns its content.

## Readiness

Assess readiness from current state on any request about a PR. A readiness question is answered with a
report and authorizes nothing.

### A milestone's PR

All of these hold together, checked now:

1. **It is a delivery milestone**, not Backlog (`rules/milestones.md`).
2. **Every issue in it is closed**, counted through REST with PRs excluded. An empty dependency-ready set
   is not enough: open issues can all be blocked.
3. **The human confirms that final manual acceptance was done.** Ask directly; never infer it from
   closed issues, time passed or a green build.
4. **Acceptance found nothing left to do.** A finding is scoped before the PR: it goes through
   `plan-it`'s discovered-work intake, normally as a new issue in this still-open milestone, checked
   against the milestone's description when it has one. A closed issue is not reopened by default.
   Assess readiness again once that work closes.

### A standalone fix or hotfix

No milestone procedure applies unless policy requires one. Readiness is:

- verification and review established for the content the PR carries, at its current commit. When
  either is missing, say so: it is established by the capability that owns it (`implement-it` for
  verification, `review-it` or `document-it` for review) when the request covers that, and otherwise
  reported as the gap. Never claim it;
- the branch and target the policy names for this kind of work.

A release afterwards is only recommended, never implied.

### A promotion PR

From the integration branch to the release branch, as policy names them: the integration branch's
checks are green at its head, and what the promotion carries is known (`rules/releases.md`'s intended
scope). It integrates work already delivered; it reopens none of its readiness.

## Preparation

Preparation needs no permission.

1. **Target and head.** From policy: the base branch for this kind of work and the head branch that
   holds it. Confirm both exist and that the head is pushed. When no recorded policy names the base, list the
   remote branches and the base of each past PR before choosing. They settle it only when they all point to
   one branch; otherwise ask (`shared/project-policy.md`). The default branch, or a session hint that names
   it, is not policy.
2. **Existing PR.** Look for an open PR with this head and base in this repository; a matching title is
   not identity. A failed or timed-out query is not proof that none exists: retry it.
3. **Content.** Title and description under `shared/writing.md`'s PR purpose. A milestone's PR references
   the milestone it integrates. Follow a PR template the project requires. Add an attribution line (a
   "Generated with" footer or similar) only when the project's convention calls for it
   (`shared/project-policy.md`'s "Commit and PR attribution").

## Creation

An explicit request to create the PR authorizes creation once readiness holds. Creation does not stop
for approval of the title or description. When the human asked to see the content first, present it and
create only on their confirmation. When readiness does not hold (acceptance not confirmed, an issue still
open, review not established), stop at the gap; never create a PR that claims readiness it lacks.

When an existing PR is found:

- it is never duplicated;
- a PR this session prepared is validated against what was prepared, and a mismatch is corrected and
  read back;
- a PR opened by someone else, or whose preparation is no longer known, is reported as found (number,
  base, head, title), never rewritten silently.

## Validation

Re-read the created or updated PR by number: base, head, title, description and milestone reference must
match what was prepared, the attribution convention included. Report the validated PR in one line with its link.

Creating the PR starts the project's CI (`rules/ci.md`). The human reviews, approves and merges it.
Recommend the next action: watching CI, or what policy puts after the merge.

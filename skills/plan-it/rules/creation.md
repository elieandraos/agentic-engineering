# Creating on GitHub

Read this file once both approvals in `SKILL.md` are given, before the first mutation. It owns creation order,
resuming an interrupted creation, and validating every mutation by reading GitHub back. The approval limits stay in `SKILL.md`.

## Dependency-safe GitHub creation

Before creation, canonical definitions may reference each other using canonical planning identifiers.
The complete set must pass `rules/review.md`'s applicable validations, then `SKILL.md`'s approval
gates, before creation in dependency-safe order — nothing is created merely because it has no internal
prerequisites or appears in an earlier wave.

Create issues in the stable topological order: capture each created issue's real GitHub number as it's
created, resolve a dependent issue's canonical references to real `#N`s before creating it,
and never derive the issue set back from created issues or a rendered preview. Writing those numbers
is a substitution both approvals already cover, not a change to the approved text: it needs no new
approval, and a dependency is never left as a title alone to avoid asking.

## Resuming an interrupted batch creation

Before creating or mutating more of an approved batch, re-query GitHub for members this same
interrupted attempt may already have created — a failed or timed-out call is not proof nothing
happened; the create may have succeeded before its response was lost. Search by the approved
canonical definition's actual content, not by title alone, since a title match doesn't prove it's
the same member. Validate each match found against its approved canonical definition
(`rules/review.md`'s applicable checks) before treating it as already done, capture its real GitHub
number the same way a fresh creation would, and create only the remaining approved members —
resolving their dependency references to the real `#N`s now captured for every member already
created, in this attempt or an earlier one. Never recreate, retarget, or duplicate a correctly
created member merely to restart the batch from the beginning.

Continue only from canonical definitions, approved scope, and approval evidence actually available
right now — and keep those as separate questions, because a live GitHub issue answers only the
first of them. A created issue, once fetched, establishes its own current published content and
identity — recovering that content directly from the issue is legitimate. It does **not**, by
itself, establish that a human ever approved that content, or approved it as part of the original
batch: the issue's existence, and even its conformity with `rules/issue-conventions.md`'s format,
are evidence of what got published, never evidence of who approved it or under what scope. Require
independently available evidence of the actual approval instead — this session's own record of it,
or an explicit statement from the human confirming it — before treating a recovered definition as
still approved.

If the canonical definitions, the approved scope, or that independent approval evidence can no
longer be reliably established — for example, a new session with no memory of the original planning
conversation, and nothing durable to recover them from — explain plainly what's missing and ask the
human. Never derive the approved batch from whatever subset already happens to be published, and
never reconstruct it from guesses. A recovered definition backed by genuine, independently evidenced
prior approval may resume straight into creation; recovering content without that evidence produces
a **draft**, not an already-approved member — take it back through `rules/review.md`'s normal review
and approval gates before creating it, the same as any other unapproved definition. Recovering
content and recovering approval are different acts; only the second authorizes skipping approval a
second time. A durable, canonical storage location for approved issue definitions is a deliberately
deferred decision, not implemented by this rule — see `rules/issue-conventions.md`'s "Canonical
definitions."

## Post-mutation live-state validation

> A successful mutation response or exit code proves only that GitHub accepted the request, not
> that the intended state now exists.

After each related mutation episode:

1. independently re-fetch the affected live resources;
2. compare them with the exact approved target;
3. report a compact result.

For live issue-body comparisons, trim whitespace only at the end of both complete bodies.
Preserve the original text and all internal whitespace, including Markdown line breaks.

Validate one related group of mutations as one episode, not one report per API call. No metadata
field — milestone, labels, or assignee — is mandatory merely because this skill supports it;
validate against whatever was actually approved, including its approved absence.

**By mutation type:**
- **Issue creation** — created count for the episode, titles, bodies, dependency references, and
  each issue's milestone, labels, and assignee match the approved target, including approved
  absence.
- **Issue-body edit** — the fetched live body matches the freshly rendered approved canonical
  definition and passes issue-body integrity.
- **Issue metadata change** — title, milestone, labels, and assignee match the intended complete
  state; unrelated fields remain unchanged.
- **Milestone creation** — title and any approved description match; intended state is correct
  where applicable.
- **Label creation** — name and color match.
- **Later mutation** — apply the same relevant checks; initial creation is not a special
  exemption.

Report compactly: mutation type, affected items, exact result, validation status. Use real `#N`
syntax only for actual GitHub issues or PRs; identify milestones and labels by their own names.

**If validation fails:** do not report success; state the exact resource and field that diverged;
state that GitHub is currently inconsistent with the approved target; identify whether a follow-up
mutation is needed. Never silently hide or normalize a failed mutation.

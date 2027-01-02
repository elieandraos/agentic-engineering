# Implementation Approval

## Principle

> One human decision covers the implementation and its delivery: approving the reviewed implementation
> authorizes building its semantic commits and pushing them. Commit planning is this skill's internal
> responsibility, not an approval. A genuine unresolved decision always gets an explicit stop.

```
implement → targeted + blast-radius verification
  → full-suite decision (human, only when discretionary — rules/verification.md)
  → full suite (if chosen) ‖ engineering review (rules/review.md)
  → implementation approval (human) — covers commit and push
  → commits (rules/commits.md) → push (rules/delivery.md)
  → closure decision (human — rules/delivery.md)
```

A clean review or silence never authorizes anything. Issue closure (`rules/delivery.md`) and
`ship-it`'s project-level delivery remain separate decisions.

## When to ask

Ask once, at one content identity (`rules/evidence.md`), when:

- the approved scope is implemented — the approved issue, or the authorized correction;
- the verification it requires is complete (`rules/verification.md`);
- the engineering review of every changed path is clean, or its findings are resolved, re-verified and
  re-reviewed (`rules/review.md`).

### When the human already asked to deliver existing work

A request to commit (and push) work that is already complete — typically in a fresh session — authorizes
delivering that content as found. It does not supply the evidence: establish the verification and the
engineering review it lacks first (`rules/evidence.md`'s "Recovery"). It does not settle the full-suite
decision either: when nothing else has, ask it before the review (`rules/verification.md`), and until the
answer run tests by name only, however fast the whole suite is.
If they are clean and nothing changed, deliver without asking again, and say what was established. A
gap they expose within the issue's approved scope — a review finding, a failing check, an unmet acceptance
criterion — is fixed like any review finding (`rules/review.md`), without a separate question; the fixed
content is no longer what the request covered, so ask for the implementation approval at the new identity.

### An authorized bounded delivery correction

When `ship-it` hands over a correction (`SKILL.md`'s "Delivery corrections") and the human's
authorization covers correcting, verifying, reviewing, committing and pushing it, that authorization is
the implementation approval for content within its scope. Perform the correction and establish its
verification (targeted and blast-radius, and the full suite as policy and the correction's risk settle
it in `rules/verification.md`) and its delta review. Then build the commits and push without asking
again, and report what was established. The approval-validity checks below still apply.

Stop and ask instead, at the current identity, when:

- the correction expands materially beyond the authorized scope;
- it needs a new product or architecture decision;
- it carries risk outside what was authorized (persisted data, a shared contract, security);
- an assurance failure stays unresolved: failing verification, a finding not fixed and re-reviewed, an
  inconclusive review.

An authorization that covers only part of the delivery (correct and verify, say) authorizes only that
part; the rest goes through the implementation approval as usual. This is a specific route, not a
general removal of the implementation approval.

## The report and the question

Outcome first, concise:

- what changed and the approach, with files or surfaces where useful;
- verification: targeted and blast-radius results and the full-suite decision with its source (run result,
  skip, or not applicable);
- engineering review: each reviewer's outcome, context and coverage — clean, or each finding and how it
  was resolved and re-reviewed — and the `Reviewed` line of each review, of code as of documentation
  (`rules/review.md`). The line is evidence, not a field to fill in: it comes from a completed review that
  inspected the content at that identity, in full or as a delta. When no such review covers the content you
  are asking about, request it before asking;
- `Evidence: <identity>`, so the approval binds to it.

**Settle attribution before writing the question.** The commits carry no trailer unless the project's own
instructions or the human require one (`shared/project-policy.md`'s "Commit and PR attribution"). A trailer
that only a system or session reminder or a tool default asks for has no such basis: don't propose it. When
the convention needs asking, put its options and recommendation in the question, so one stop answers both.
Approving the implementation does not settle attribution by itself: if this message named a trailer without
that basis, leave it out of the commits and say so, without asking again.

End with one question, through the consuming agent's question mechanism when available. Leave closure, of
this issue or another, out of the message: it is asked on its own, after the push.

> **Approve the implementation, commit and push?** Approving authorizes building the semantic commits for
> exactly this reviewed content (`Refs #N`, no trailer) and pushing them to `<remote branch>`.
> It does not close the issue. If you ask for a change instead, however small, I'll run `review-it` on it
> before asking again.

Always include that last sentence, with `document-it` in place of `review-it` for a documentation-only
issue: after a compaction, the question can be all that is left of this file. In a parallel wave, use the
sentence `rules/parallel.md`'s "Decisions" gives instead.

Replace "no trailer" only with what was settled above.

Wait for an explicit answer; a reply that only discusses the work is not approval. Honor exactly what was
authorized — the human can ask to see the commit plan, decline delivery, or approve without pushing.
Approval never authorizes closure, another issue, or milestone delivery.

**Closure never authorizes a commit or push.** "Yes, close #N" while #N's work is uncommitted or unpushed
decides closure only, even as the reply to this question: commit and push nothing, and ask for the
implementation approval again.

A change requested instead of approval is new implementation work: make it (in a parallel wave, the issue's
worker does: `rules/parallel.md`), renew verification for what it can affect, request a delta review
(`rules/review.md`'s "After a change"), and ask again at the new identity with the whole report: beside
the line of the new review, the line of every earlier review that still counts. An earlier review counts
until a later full review covers all its paths: a delta rests on the review it names. Copy its line as it was
given. One you can't find is never rewritten from memory: request that review again. A change
specified together with approval follows `rules/evidence.md`'s "Approval after a material change."

## The commit plan

Commit planning is internal (`rules/commits.md`): derived after approval, never a routine option. Show
the plan before building only when the human asked to see it, or when it holds a material unresolved
decision — two defensible decompositions with no clearly better one, a boundary that changes what is
delivered, a split the approved scope doesn't settle. Then end with: **Create these commits?** That answer
authorizes the commits; pushing stays covered only by an approval that authorized push for this content.
A requested change to the plan gets the complete revised plan shown again.

## Approval validity before commit and before push

Before building commits, and again immediately before push (`rules/delivery.md`), recompute the
identity and confirm the approval still covers it (`rules/evidence.md`):

- **Unchanged content.** Building commits moves `HEAD` and reshapes the remaining diff; that is not a
  change. The approval holds when the final commit's tree equals the approved identity and intermediate
  commits only partition that content.
- **Changed content.** A change the human did not specify invalidates the approval for it: renew
  verification and review, then ask again. A change the human specified with the approval is authorized;
  renew verification and review before committing (`rules/review.md`'s "After a change"), however small
  or verbatim it is.
- **Edited scope.** An issue body edited after approval, or a scope change, invalidates the approval for
  the affected work.
- **Reviewed content.** Before building commits, the name-level diff from the last reviewed identity to
  the identity being committed lists nothing (`rules/review.md`'s "After a change"). An approval never
  stands in for that review: what it does not cover is reviewed first, and the approval is asked again only
  if the review changes the content. Pushing commits that already exist builds none: it follows
  `rules/delivery.md`, and reports what is not established.
- **Remote presence** proves presence, not review or authorization. Resumed work confirms its approvals
  from the recorded evidence, not from the remote.

## When to stop and ask

Investigate and recommend; never turn a genuine unresolved human decision into an implementation fact by
silently choosing. Stop, before approval or during implementation, when:

- a product or architecture decision is missing;
- implementation evidence contradicts the approved architecture or assumptions;
- several valid sequencing choices exist and none is authorized — implementation order, or which
  dependency-ready issue comes next (`rules/delivery.md`'s "What's next");
- the commit decomposition has several defensible boundaries and none is clearly better.

Ordinary engineering choices that the scope, conventions, skills and evidence already support are normal
execution, not a stop. A stop is a report plus a question: investigate enough to understand the
decision, report the evidence, recommend when the evidence supports it, and ask.

## Do / Don't

**Do**
- Ask for implementation approval once per identity, with verification, review, the full-suite decision's
  source and the identity, ending in one question that covers commit and push.
- Derive the commit plan every time (`rules/commits.md`); show it only on request or for a material
  unresolved decision.
- Check approval validity by identity before committing and before pushing.

**Don't**
- Offer a separate commit-plan review as a routine option.
- Commit or push content that differs from the approved identity in a way the human did not specify.
- Invalidate an approval merely because building commits moved `HEAD`.
- Treat a review result, or a commit's presence on the remote, as authorization.
- Silently resolve a missing product or architecture decision.

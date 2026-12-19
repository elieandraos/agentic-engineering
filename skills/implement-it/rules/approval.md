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

A worker in a human-authorized concurrent wave (`rules/readiness.md`'s "Parallel workers") may complete
all three, but holds rather than asking until the wave's combined-verification decision is resolved — full-suite evidence covering its candidate from the wave's
combined state, or the human's explicit, recorded decision to skip that run. Cite that decision in place
of a per-worker full-suite result.

### When the human already asked to deliver existing work

A request to commit (and push) work that is already complete — typically in a fresh session — authorizes
delivering that content as found. It does not supply the evidence: establish the verification and the
engineering review it lacks first (`rules/evidence.md`'s "Recovery"), including the full-suite decision.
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

- `Activated skills:` — the activation checkpoint's result (`rules/companion-activation.md`), one line;
- what changed and the approach, with files or surfaces where useful;
- verification: targeted and blast-radius results and the full-suite decision with its source (run result,
  skip, or not applicable);
- engineering review: each reviewer's outcome, context and coverage — clean, or each finding and how it
  was resolved and re-reviewed;
- `Evidence: <identity>`, so the approval binds to it.

End with one question, through the consuming agent's question mechanism when available:

> **Approve the implementation, commit and push?** Approving authorizes building the semantic commits for
> exactly this reviewed content (`Refs #N`, no trailers) and pushing them to `<remote branch>`. It does
> not close the issue.

Wait for an explicit answer; a reply that only discusses the work is not approval. Honor exactly what was
authorized — the human can ask to see the commit plan, decline delivery, or approve without pushing.
Approval never authorizes closure, another issue, or milestone delivery.

A change requested instead of approval is new implementation work: make it, renew verification for what it
can affect, request a delta review (`rules/review.md`'s "After a change"), and ask again at the new
identity. A change specified together with approval follows `rules/evidence.md`'s "Approval after a
material change."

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

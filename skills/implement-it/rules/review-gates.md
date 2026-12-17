# Review Gates

## Principle

> One human approval covers the implementation and its delivery: approving the reviewed implementation
> authorizes building its semantic commits and pushing them. Commit planning is always done; the plan is
> presented only when the human asks for it or a material decision in it needs the human. A genuine
> unresolved decision always gets an explicit stop.

```
implement → targeted + blast-radius verification
  → [stop 1: full-suite decision, only when discretionary — rules/verification.md]
  → full suite (if chosen) ‖ review-it
  → stop 2: Review implementation — approve implementation, commit and push
  → derive commit plan → build and verify commits → authorized push (rules/push-readiness.md)
  → stop 3: closure (rules/issue-closure.md)
```

A clean review or silence never authorizes anything. Issue closure and post-merge release
(`rules/issue-closure.md`, `ship-it/rules/release.md`) remain separate decisions.

## Review implementation (stop 2, internally Gate 1)

Stop here once, at one content identity (`rules/evidence.md`):

- the approved scope has been implemented — the approved issue, or the explicitly authorized
  correction for a delivery correction;
- the verification it requires is complete (`rules/verification.md`'s "Review implementation evidence");
- `review-it`'s pass against the completed implementation is clean, or its findings have been resolved,
  re-verified and re-reviewed.

Invoke `review-it` once the first two hold — see "Consuming review-it's result," below. Its pass is
evidence this report cites, not authorization.

A worker in a human-authorized concurrent wave (`rules/sequencing.md`'s "Parallel workers in a
delivery/phase milestone") may complete the bullets above and `review-it`, but holds rather than
presenting this stop until the wave's combined-verification decision is resolved — successful
full-suite evidence covering its candidate from the wave's combined state, or the human's explicit,
recorded decision to skip the combined run. Cite that decision in place of a per-worker full-suite result.

Report concisely, outcome first:

- `Activated skills:` — the activation checkpoint's result (`rules/companion-activation.md`) in one line;
- what changed and the approach, with files or surfaces where useful;
- verification: targeted and blast-radius results, the full-suite decision and its source (run result,
  skip, or not applicable), at the stated identity;
- `review-it`'s result: clean, or each finding and how it was resolved and re-reviewed;
- the identity this report covers (`Evidence: <identity>`), so the approval is bound to it.

End with one question, through the consuming agent's question/selection mechanism when available:

> **Approve implementation, commit and push?** Approving authorizes building the semantic commits for
> exactly this reviewed content (`Refs #N`, no trailers) and pushing them to `<remote branch>`. It does
> not close the issue.

Do not offer a separate commit-plan review as a routine option. The human can still ask to see the plan,
decline delivery, or approve without pushing; honor exactly what was authorized. Wait for an explicit
answer — a reply that only discusses the work is not approval. Approval never authorizes issue closure,
another issue, or milestone delivery.

If the human requests a change instead of approving, it is new implementation work: make it, renew
verification for what it can affect, invoke `review-it` again through the skill mechanism scoped to the
changed surface, and present Review implementation again at the new identity. A check done inline is
not a `review-it` pass; never report it as one. If the human approves delivery together with a specified change, follow `rules/evidence.md`'s
"Approval after a material change."

If implementation surfaces a genuine unresolved decision before this point, stop and ask then, per "When
to stop and ask," below.

## Consuming review-it's result

Once implementation and verification are complete, invoke `review-it` the same way a standalone
caller would (`review-it/rules/scope.md`) against the completed working tree, supplying the intended
scope this invocation is actually working from:

- **Ordinary implementation work.** Supply the approved issue as the intended scope, exactly as
  today — this bullet does not weaken or make optional the ordinary issue-entry requirement above.
- **An authorized delivery correction.** No approved issue is required to reach this approval at all
  (`SKILL.md`'s "Delivery corrections"); supply the explicitly authorized correction scope and its
  supporting evidence instead — the investigated failure, the scope determination, and the human's
  authorization (`ship-it/rules/ci-failure-correction.md`'s "CI failure on an open milestone PR").

Either way, this approval always supplies whatever intended-scope evidence it actually has to
`review-it` — it never invokes `review-it` with no scope evidence at all, unlike a standalone caller
who may genuinely have none. Treat `review-it`'s result as follows before reporting here:

- **Clean.** Report it as such and proceed to the Review implementation report above.
- **Findings, within this skill's authorized scope to resolve.** Fix them, then request a re-review
  scoped to the affected surface — a material change invalidates `review-it`'s prior pass for that
  surface (`review-it/rules/verification.md`'s staleness rule). Report the original findings and
  their resolution, plus the re-review's clean result, at Review implementation.
- **A finding that reveals a genuine unresolved decision** — architecture, scope, or a choice with
  no clearly better answer — is not this approval's to resolve silently. Stop and ask, per "When to
  stop and ask," below, citing `review-it`'s finding as the evidence.
- **A material limitation `review-it` reports** — missing evidence, an unreachable diagnostic, or an
  ambiguity it proceeded past rather than resolved (`review-it/rules/verification.md`'s report shape). When
  the missing evidence is actually obtainable from this skill's own context (the approved issue, the
  authorized correction's scope, a project instruction `review-it` couldn't reach), supply it and
  request a fresh pass. When it isn't obtainable, report the specific blocker and the human decision
  it requires — this is a stop under "When to stop and ask," below, not a silent gap. An optional
  absent artifact that `review-it` itself treated as inapplicable — no stack companion, no PR
  description beyond what was already supplied — does not by itself trigger this bullet; only a
  limitation that leaves a required check genuinely unresolved does.

Never report a finding as resolved, or treat an unresolved finding or a material limitation as if it
were clean, without an actual fix — or actually obtained evidence — and an actual re-review behind
that claim, the same discipline `review-it` itself applies to its own report
(`review-it/rules/verification.md`). Stopping to ask about a limitation or an unresolved finding is
not, by itself, the Review implementation approval — it is the same kind of pause "When to stop and
ask" already describes, and the approval still requires its own explicit human decision of the
complete report afterward.

## Commit plan: always derived, presented when needed (internally Gate 2)

After approval, before any commit:

1. Inspect the completed diff (`rules/commit-boundaries.md`).
2. Derive the semantic commit plan: grouping, dependency order (checking runtime activation effects,
   with `rules/activation-ordering.md` only when one is found), which tests travel with which commit, the
   one-sentence decision each commit represents, and `Refs #N` for tracked-issue commits.
3. Keep the plan in the working session; it is part of the delivery report's evidence.

Present the plan for approval before building only when:

- the human asked to see it; or
- it contains a material unresolved decision — two defensible decompositions with no clearly better
  answer, a boundary that changes what is delivered, or a split the approved scope does not settle.

When presented, end with the exact decision: **Commit plan:** approve to create the proposed commit(s).
Plan approval authorizes creating those commits; pushing them stays covered only by an approval that
authorized push for this content.
A requested change to the plan gets the complete revised plan presented again; partial feedback is not
approval of the rest.

## Approval validity before commit and before push

Before building commits, and again immediately before push (`rules/push-readiness.md`), recompute the
identity and confirm the approval still covers it (`rules/evidence.md`):

- **Unchanged content.** Building commits from approved content moves `HEAD` and reshapes the remaining
  diff; that is not a change. The approval holds when the final commit's tree equals the approved identity
  and intermediate commits only partition that content.
- **Changed content.** A change the human did not specify invalidates the approval for it: renew
  verification and review for the change, then stop and present it. A change the human specified with
  the approval is authorized; renew verification and review for it before committing.
- **Edited scope.** An issue body edited after approval, or a scope change, invalidates the approval for
  the affected work.
- **Remote presence** proves presence, not review or authorization. Resumed work confirms its approvals
  from the recorded evidence, not from the remote.

## When to stop and ask

An agent may investigate and recommend. It must never convert a genuine unresolved human decision
into an implementation fact by silently choosing one. Stop, at either approval or during
implementation, whenever:

- a product or architecture decision is missing;
- implementation evidence contradicts approved architecture or assumptions;
- multiple valid sequencing choices exist and none is already authorized — whether that's
  implementation order or which dependency-ready issue to pick up next (`rules/sequencing.md`);
- the commit decomposition has multiple defensible boundaries with no clearly better answer.

Ordinary engineering choices — ones the approved scope, repository conventions, applicable skills,
and available evidence already support — are part of normal execution, not a reason to stop. Reserve
a stop for a genuinely missing decision, a contradiction, or a choice the evidence can't narrow down;
otherwise, keep executing.

A stop is a report plus a question, not a context-free question or a wall of unexplored options:

1. Investigate enough to understand the decision.
2. Report the relevant evidence.
3. State a recommendation, when the evidence supports one.
4. Ask the human to decide.

For example: implementation reveals that the approved plan assumed three affected surfaces, but the
repository actually has many more — or two commit decompositions are both structurally coherent and
neither is clearly better. Both call for a stop built the way above, not a silent pick.

## Do / Don't

**Do**
- Present Review implementation once per identity, with verification, review, the full-suite decision's
  source and the evidence identity, ending in one approval question that covers commit and push.
- Re-invoke `review-it` through the skill mechanism, scoped to the changed surface, after any change made
  after its pass, before presenting Review implementation again or committing.
- Derive the commit plan internally every time; present it only on request or for a material unresolved
  decision.
- Check approval validity by identity before committing and before pushing.
- Investigate a genuine unknown and recommend before asking the human to decide.

**Don't**
- Offer a separate commit-plan review as a routine second option.
- Commit or push content that differs from the approved identity in a way the human did not specify.
- Invalidate an approval merely because building commits moved `HEAD`.
- Treat a clean `review-it` result, or a commit's presence on the remote, as authorization.
- Report a finding as resolved without an actual fix and re-review behind it, or a material limitation as
  clean.
- Treat asking about a finding or limitation as the Review implementation approval.
- Silently resolve a missing product or architecture decision.

# Review Gates

## Principle

> Implementation approval is mandatory; separate review of the semantic commit plan is optional
> when the human explicitly delegates commit planning and authorizes delivery. A genuine unresolved
> decision always gets an explicit human stop.

```
implement + verify → Review implementation → derive commit plan
  → delegated: build and verify commits → authorized push
  → requested review: Commit plan → build and verify commits → authorized push
```

**Review implementation** (Gate 1) is mandatory. **Commit plan** (Gate 2) is a separate approval
only when requested or when an unresolved commit decision requires it. Commit planning itself is
always required. A clean review, silence, or plain implementation approval never authorizes
commits or push.

Push authorization remains explicit (`rules/push-readiness.md`); it may be granted at Gate 1 by
selecting Commit and push for the reviewed content. Issue closure and post-merge release approval
(`rules/issue-closure.md`, `ship-it/rules/release.md`) remain separate.

## Review implementation — first approval (Gate 1)

Stop here once:

- the approved scope has been implemented — the approved issue, for ordinary implementation work,
  or the explicitly authorized correction, for a delivery correction (see "Consuming review-it's
  result," below, for how each supplies `review-it`'s intended scope);
- the verification appropriate to it has been run (`rules/verification.md`);
- `review-it`'s pass against the completed implementation is either clean, or its findings have
  been resolved and re-verified.

Invoke `review-it` standalone against the completed working tree once the first two bullets hold,
before reporting at this approval stop — see "Consuming review-it's result," below. A `review-it`
pass does not grant authorization by itself; it is evidence this report cites, and Review
implementation's approval mechanics — the report below, then explicit human approval — stay exactly
as they were.

A worker in a human-authorized concurrent wave (`rules/sequencing.md`'s "Parallel workers in a
delivery/phase milestone") may complete the bullets above and `review-it`, but this stop is not reached
yet: report the implementation as ready for combined verification and hold, rather than presenting
Review implementation, until the wave's combined-verification decision is resolved — either successful
full-suite evidence covering this worker's candidate implementation from the wave's combined candidate
state, or the human's explicit, recorded decision to skip the combined run for the wave. Once that
decision is resolved, cite it below in place of a per-worker full-suite result.

Report concisely:

- `Activated skills:` — the activation checkpoint's result (`rules/companion-activation.md`), restated
  in one line: which candidates were activated through the skill mechanism, and any applicable
  candidate that wasn't, with why;
- what changed;
- the implementation approach;
- files or surface area touched, where useful;
- verification results;
- `review-it`'s result: clean, or each finding and how it was resolved and re-verified.

End the report with two single-select options, using the consuming agent's question/selection
mechanism when available (otherwise present the same two choices in text):

1. **Approve implementation, commit and push (Recommended)** — explicitly delegates the semantic
   commit plan and authorizes creating, verifying and pushing the commits for this reviewed scope
   to the correct remote branch (`rules/push-readiness.md` step 1), without a separate plan
   presentation or push question.
2. **Approve implementation, review commit plan first** — authorizes deriving and presenting the
   plan, but not creating commits or pushing.

Wait for an explicit selection or equivalent unambiguous instruction. Plain approval of the
implementation alone does not select either path; clarify the delivery choice before committing.
Do not derive the commit structure before implementation approval. Neither option authorizes
issue closure, further issues, or milestone delivery. If an unresolved decision emerges after
selection, stop under "When to stop and ask"; delegation does not resolve it.

If implementation surfaces a genuine unresolved decision before reaching this point, stop and ask
then, per "When to stop and ask," below, rather than silently choosing an answer and presenting the
choice as part of this report.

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

## Commit plan — mandatory planning, optional review (Gate 2)

Only after Review implementation is approved:

1. Inspect the completed diff (`rules/commit-boundaries.md`).
2. Derive the semantic commit plan.
3. Record the plan internally before creating any commit. Present it when the human chose review
   first, or when an unresolved commit decision warrants a stop.

The plan must establish:

- the proposed grouping — which files, in which commit;
- the commit order, and why — structural dependency order always, plus whether any commit could
  affect runtime activation (configuration, a feature flag, environment-conditioned behavior);
  consult `rules/activation-ordering.md` only when that check finds one;
- which tests travel with which commit, and why any commit is intentionally test-free
  (`rules/commit-boundaries.md`);
- draft commit messages, or at minimum the one-sentence implementation decision each commit
  represents;
- the `Refs #N` reference line for any commit implementing the tracked issue (`rules/commit-boundaries.md`).

On the review-first path, get explicit human approval of the complete plan before writing a single
commit. On the delegated path, the explicit Gate 1 selection authorizes construction of the
internally derived plan, provided no unresolved decision or material change intervenes. Keep the
plan and verification evidence available for the delivery report.

When presenting the plan for approval, the final line should state the exact decision requested.
For example:

> **Commit plan:** approve to create the proposed commit(s).

Approval here authorizes creating the proposed commits, not issue closure. It does not itself
authorize push; retain earlier push authorization only if it still demonstrably covers the exact
content and branch.

If the human requests a change — to grouping, ordering, splitting, merging, messages, or anything
else in the plan — revise it and present the complete, resulting plan again before committing.
Partial feedback on part of a plan is not approval of the rest of it.

## Approval validity before Commit plan and before push

> An approval is scoped to what it actually reviewed. Work, scope, or the proposed action moving on
after that approval doesn't automatically carry the approval forward with it.

Before deriving or executing the Commit plan, and again before push (`rules/push-readiness.md`), check
that the current work, its scope, and the action about to be proposed still match what the relevant
approval actually covered:

- **A material change requires the affected review and approval to be renewed.** A scope change
  since Review implementation, a diff that no longer matches the approved implementation or authorized commit plan, or an issue
  body edited since its own approval each invalidate the approval that covered the prior state —
  re-review and re-approve the affected surface before relying on it again. This is the same principle
  `review-it/rules/verification.md`'s staleness rule already applies to a `review-it` pass; where the
  change specifically affects a surface `review-it` already reviewed, follow that rule's own
  staleness contract for requesting the scoped re-review rather than duplicating it here.
- **Preserve an approval that demonstrably remains applicable.** This check exists to catch a real
  divergence, not to manufacture one. Ordinary staging and assembling of unchanged, already-approved
  content into its authorized commits must not automatically invalidate Review implementation
  merely because `HEAD` moved or the remaining working-tree diff changed shape while commits were
  being built — that's the expected, unavoidable effect of committing, not evidence the approved
  content changed. Confirm the actual content is unchanged before treating an approval as still valid,
  and confirm it again before treating it as stale.
- **Remote commit reachability proves presence, not verification or authorization.** Finding a
  commit already on the remote branch (`rules/push-readiness.md`'s step 2) shows only that it's
  there — it is not evidence that Review implementation, commit authorization, or push authorization actually
  happened for it. Resuming interrupted work from remote state still requires confirming those
  approvals independently, the same way any other resumed state does.

When this check surfaces a genuine material change with no already-renewed approval covering it,
that's a stop under "When to stop and ask," below — report the divergence and what it means, rather
than silently treating the stale approval as still valid or silently re-deriving a new one.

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
- Stop at Review implementation once implementation, verification, and a clean-or-resolved `review-it`
  pass are complete.
- Include the `Activated skills:` line in the Review implementation report, restating the activation checkpoint.
- Invoke `review-it` before reporting at Review implementation, and again, scoped to the affected surface,
  after fixing any finding it raises.
- End each human approval report with the exact decision requested and, when the workflow already makes
  the next action deterministic, the action that approval will unlock.
- Derive the Commit plan only after Review implementation is approved.
- Offer both delivery choices at Review implementation; derive the complete plan internally on
  either path, and present it for explicit approval on the review-first path.
- Check, before Commit plan and before push, that the current work, scope, and
  proposed action still match what was actually approved — renewing the affected approval on a material
  change, and preserving one that demonstrably still applies.
- Investigate a genuine unknown and offer a recommendation before asking the human to decide.

**Don't**
- Infer commit or push authorization from plain implementation approval.
- Treat delegated planning as permission to silently settle an unresolved decision.
- Invalidate Review implementation merely because `HEAD` or the remaining diff changed while assembling
  unchanged, already-approved content into its authorized commits.
- Treat a commit's mere presence on the remote branch as evidence it was ever reviewed or authorized.
- Report a `review-it` finding as resolved without an actual fix and an actual re-review behind that claim.
- Report `review-it`'s material limitation as a clean result, or leave it unaddressed when the missing
  evidence was actually obtainable.
- Treat asking the human about a `review-it` finding or limitation as Review implementation approval.
- Treat a clean `review-it` result as authorization by itself — it is evidence Review implementation's
  report cites, not a substitute for the human's approval.
- Create a commit without an internally derived plan and explicit commit authorization.
- Silently resolve a missing product or architecture decision.
- Ask the human to choose among unexplored options when evidence could narrow the decision first.

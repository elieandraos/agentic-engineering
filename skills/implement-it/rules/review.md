# Engineering Review

## Principle

> Every changed path gets one engineering review by the method that fits it, at the identity the human
> will be asked to approve. A review assesses; it never approves. Review the changed part again after a
> change, not the whole change.

## When

Once the approved scope is implemented and its required verification is complete
(`rules/verification.md`). The full suite, when chosen, may run at the same time. The review result
feeds the implementation approval (`rules/approval.md`); it is not a stop, so consume it and continue in
the same turn.

## Routing by surface

List every path that differs from the base, untracked files included, at the current identity
(`rules/evidence.md`), leaving out the pre-existing work readiness recorded (`rules/readiness.md`). Then:

- **Documentation already reviewed.** A document written or updated through `document-it` has had its
  review pass. The pass is the path's review only through its compact result, whose
  `Reviewed: <paths> at <identity>` line binds it to the paths inspected and the content identity taken after
  that inspection. When the line names the path and `git diff --name-only <that identity> <current identity>`
  doesn't list it, cite it, and pass the path to `review-it` as routed. A pass that returned no such line
  reviewed nothing this skill can rely on: the path is unreviewed and goes to `document-it`'s documentation
  review of a change. A correction made after the pass — even one the pass asked for — is a change (see
  "After a change").

  Bind a documentation review to what it inspected: after the last edit, one command prints each saved
  documentation path it covers and then the line itself —
  `cat <paths> && <the identity command> && echo "Reviewed: <paths> at $id"` — and the review judges
  that output, not the draft or the edit. A change made after the approval gets the same command before its
  commit. Give the line in the approval report.
- **Documentation-only change otherwise.** Invoke `document-it`'s documentation review of a change for
  those paths. `review-it` is not invoked: there is no code to review.
- **Everything else** — code, tests, configuration and any documentation not yet reviewed — goes to one
  `review-it` invocation, which assigns each path its method.

No path is reviewed twice, and none is left out.

## Invoking review-it

Invoke it through the skill mechanism, never as an inline check: a check done inline is not a
`review-it` pass and is never reported as one. Supply:

- the intended scope: the approved issue, or for a delivery correction the authorized correction scope
  and its evidence (`SKILL.md`'s "Delivery corrections"). Never invoke it without scope evidence;
- the identity to review, and the paths routed to `document-it`;
- for a re-review, the earlier reviewed identity and its result (see "After a change" below).

### Review context

Independence is proportionate to risk. Review in this session by default: the manifest makes the review
read every path from its content, not from memory of writing it. Run it in a **fresh context** — a
subagent that receives only the target, the scope source, the identity, the routed paths and the test commands
already passed at that identity, and invokes `review-it` itself — when risk, complexity or uncertainty justify an independent view, for example:

- a defect would be costly or hard to detect later: security, authorization, money, persisted data, a
  shared contract;
- the implementation rests on an interpretation of ambiguous or contradictory requirements;
- the change is large or cross-cutting enough that this session's understanding of it is itself a risk;
- the human or project policy asks for it.

A fresh context is never required universally. When one is warranted but unavailable, review in this
session and say so. Report the context the review actually ran in; a review in the session that wrote
the change is same-context and never described as independent.

## Consuming the result

- **Clean** — cite it at the implementation approval.
- **Findings within the approved scope** — fix them, renew the verification the fix can affect, and
  request a delta re-review proportionate to the affected delta, through the capability that owns the
  surface: `review-it` for code, tests and configuration, `document-it`'s review for documentation (see
  "After a change"). Checking your own fix inline is not that re-review and is never reported as one.
  Report the findings and their resolution at the approval.
- **A finding that exposes an unresolved decision** (architecture, scope, a choice with no clearly better
  answer) — stop and ask (`rules/approval.md`'s "When to stop and ask"), citing the finding.
- **A material limitation** — if the missing evidence is available to this skill (the issue, the
  correction scope, a project instruction), supply it and request a new pass. If it isn't, report the
  blocker and the decision it needs as a stop. An optional artifact `review-it` treated as inapplicable
  is not a limitation.

Never report a finding as resolved without an actual fix and re-review, or a limitation as clean.
Asking about a finding or limitation is not the implementation approval.

## After a change

Before asking for the implementation approval, and again before committing, run
`git diff --name-only <last reviewed identity> <current identity>`. Every path it lists is unreviewed at
its current content, whoever wrote it — a correction, a requested change, a line the human dictated —
and gets a delta review before the approval or the commit relies on it.

The last reviewed identity is the one a review report names: the identity on the "Reviewed" line of
`review-it`'s report or of `document-it`'s compact result. A check of your own names none. When no report
exists for the work — it was handed over complete, or never reviewed — there is no reviewed identity, and
every path is unreviewed.

A change to reviewed content makes the review stale for what it touches. Request a **delta review**:
name the earlier reviewed identity and its result, and `review-it` re-checks
`git diff <earlier identity> <current identity>` plus the surfaces it can affect — callers, consumers,
covering tests, and documentation that describes the changed behavior. Request a full review only when
the delta can't be bounded: a cross-cutting rename, a changed shared contract, or more changed than the
earlier review covered. A documentation-only delta goes to `document-it`'s documentation review of a
change, invoked through the skill mechanism like `review-it`; checking it inline is not that review. Content that returns to an already-reviewed identity needs no new review.

## Do / Don't

**Do**
- Account for every changed and untracked path: routed, or in the `review-it` manifest.
- Invoke `review-it` through the skill mechanism with the scope, identity and routed paths.
- Re-review only the delta after a change, naming the earlier identity, and confirm with the name-level
  diff that nothing is left unreviewed before the approval and before committing.

**Don't**
- Run `review-it` on documentation `document-it` already reviewed at the same content, or on a
  documentation-only change.
- Report an inline check as a `review-it` pass, or a same-context review as independent.
- Treat a review result as approval.

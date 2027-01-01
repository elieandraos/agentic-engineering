# Evidence

## Principle

> Progress rests on evidence: verification, review and authorization that demonstrably apply to the
> exact content and conditions being advanced. Reuse evidence that still applies; renew only what
> no longer does, or what cannot be established.

Each stop, commit, push and closure crosses a boundary. Before crossing one, recompute the content
identity and compare it with the identity the relevant evidence was obtained for. This replaces
remembering, re-reading or re-running as the way to know whether earlier work still holds.

## Content identity

The identity of the working content is the Git tree of the working tree, untracked files included,
computed without touching the real index:

```
id=$(t=$(mktemp) && GIT_INDEX_FILE=$t git read-tree HEAD && GIT_INDEX_FILE=$t git add -A \
  && GIT_INDEX_FILE=$t git write-tree; s=$?; rm -f "$t"; exit $s) && echo "$id"
```

A command that fails or prints no tree gives no identity: find out why and run it again. A missing identity
equals nothing, another missing one included, and `git diff` with an empty one can hide a changed file. To use
the result in the same call, continue with `&&` and `"$id"`: anything after `;` also runs when it failed.

When the checkout holds pre-existing work that is not this issue's (`rules/readiness.md`), leave those
paths at `HEAD` in the identity: replace `git add -A` with `git add -A -- . ':(exclude)<path>' ...` for each
recorded path, so the identity is exactly the issue's content.

- On a clean checkout it equals `git rev-parse HEAD^{tree}`.
- After commits are built from that content, the final commit's tree (`git rev-parse HEAD^{tree}`)
  equals the identity the content was verified and reviewed at. That equality is how evidence
  survives semantic commit construction: committing does not change the content it proved.
- `git diff --name-only <identity-a> <identity-b>` names exactly what changed between two identities.

Record the identity alongside each piece of evidence, together with the conditions it depends on when
they could differ: configuration, dependency state, runtime activation, cache or test-impact mode,
environment. Evidence holds only for the identity and conditions it was obtained under.

## Kinds of evidence

| Evidence | Obtained by | Applies to |
|---|---|---|
| Verification | targeted, blast-radius and any full-suite runs (`rules/verification.md`) | the identity and conditions it ran at |
| Engineering review | `review-it`'s or `document-it`'s result (`rules/review.md`) | the identity it reviewed |
| Implementation approval and delivery authorization | the human's explicit implementation approval (`rules/approval.md`) | the identity and scope the report presented |
| Remote reachability | the remote read after push (`rules/delivery.md`) | the commits it checked |

Remote presence proves only presence. It is never evidence of verification, review or authorization.

## Deciding what still holds

Before each boundary, compare the current identity with each piece of evidence the boundary needs:

- **Same identity and conditions.** The evidence holds. Reuse it, and do not re-run, re-review or
  re-ask for it. In particular, do not re-run tests at commit or push time on content already verified
  at that identity.
- **Changed, but only in content the evidence cannot depend on.** A change to documentation that no
  test, build or runtime path reads leaves verification evidence valid. Confirm that with the
  name-level diff between the two identities, not by assumption. The changed content still needs its
  own review, and the authorization still has to cover it.
- **Changed in content the evidence depends on, or conditions changed.** That evidence is stale.
  Renew it for the affected scope before relying on it: re-verify what the change can affect,
  request a delta review (`rules/review.md`'s "After a change"), and renew the
  approval as below.

Renewal is scoped, not repeated: the delta is `git diff <earlier identity> <current identity>`, and
only what it can affect is renewed. Content that arrives back at an identity already verified and
reviewed (a reverted experiment, a rebase with the same tree) needs nothing new: the identity, not the
history, decides.

### Approval after a material change

An approval covers the identity and scope it was given for.

- **A change made after approval that the human did not specify** invalidates that approval for the
  changed content. Stop and ask again with the renewed evidence before committing or pushing it.
- **A change the human specified together with authorizing delivery** ("approved, commit and push, but
  first change X") is authorized as specified. Make it, then renew verification and review for it
  before committing. If renewed evidence shows anything the human did not specify — a failing check,
  a review finding, a scope consequence — stop and ask; the authorization does not cover it.
- **A change requested before approval** ("before I approve, change X") is new implementation work.
  Make it, renew verification and review, and ask for the implementation approval again.

Never commit or push content whose identity no current verification, review and authorization covers.

## Recovery after compaction, resume, interruption or a fresh session

Treat the conversation's own record of evidence as the source, and recompute rather than recall. A fresh
session that picks up existing work (uncommitted changes, local commits, pushed commits) has no recorded
evidence for it: establish what the requested operation needs, and never infer verification, review or
approval from the work's existence, a commit message or remote presence.

In a parallel wave, read `rules/parallel.md` again before acting: its rules still apply, and a requested change
still goes to the worker that built the issue.

1. Recompute the current identity.
2. Find the evidence recorded for earlier identities: each implementation approval report,
   review result and verification result states the identity it applies to.
3. Reuse what still matches. Repeat only what cannot be established — for example, review whose
   result or identity is no longer recorded, or a decision whose answer is not in the record.

A summary saying that something was reviewed or verified is not evidence unless it carries the
identity it applied to. When in doubt, renew the specific piece of evidence; never skip it.

## Human decisions persist

A decision the human gave stands for the rest of the session unless the human changes it: a full-suite
choice for the same content, a declined closure, a delivery choice. Do not ask again for an answered
decision whose basis has not changed, and do not act against it — including after compaction and when
the human later asks to continue. A material change to what the decision covered is the one reason to
ask again, and the question then says what changed.

## Do / Don't

**Do**
- Recompute the content identity before each stop, commit, push and closure.
- State the identity in every verification result and implementation approval report.
- Reuse evidence whose identity and conditions match; renew only what is stale or unestablished.
- Confirm a "documentation-only" change with the name-level diff between identities.
- After compaction or resume, rebuild the evidence picture from recorded identities, not from memory.

**Don't**
- Re-run verification, re-request review or re-ask a decision merely because a boundary was reached.
- Treat a summary, a green exit code or remote presence as evidence for an identity it does not name.
- Commit or push content that no current verification, review and authorization covers.
- Carry an approval forward across a change the human did not specify.

# Exception handling findings

> **Status:** authoring record for v2.6.4. It reconciles findings from one consuming project's
> exception-handling milestone (a Laravel/Inertia application, milestone branch
> `core/exception-handling`, four issues) and its documentation-rule refinements against `document-it`,
> `plan-it`, `review-it`, `implement-it` and `laravel-inertia-stack` at v2.6.3, which the project had
> installed.
>
> All evidence comes from **one consuming project**. The changes are current guidance, not guidance
> validated as portable. The historical classification below is retained as evidence for a future
> skill-effectiveness investigation.

## Evidence

- The project's documentation rule (three commits) and the editorial sessions on its architecture,
  concurrency and tenancy guides.
- The `lab-it` investigation and `plan-it` session that produced the milestone, the four issue bodies
  and their closing comments.
- The implementation session: three `review-it` passes with findings, one scoped re-review, and
  owner-requested or issue-required browser checks.
- The milestone's commits, and Git history for the code each finding touched.
- Installed sources: Laravel 13 `Handler::shouldReturnJson()`, `PreventRequestForgery`,
  `TestResponse::assertInvalid()`, Inertia Laravel's `handleExceptionsUsing()` and `@inertiajs/vue3`
  3.11.0.

## Included in the patch

| Finding | Before | Change |
|---|---|---|
| Guides read as framework tutorials and instructed rather than explained | Only "not a generic tutorial", and only for references | `document-it` `doc-style.md`: explain the project's own system; framework behavior only as far as the project's architecture needs |
| Accepted documents are a reference for tone and hierarchy | Only the negative half: never copy another document's sections | `authoring.md` §1, conditional on accepted documents existing |
| Completeness judged by implementation detail | Implicit in purpose-based review | `review.md` Philosophy: completeness is relative to purpose and depth |
| An uncertain framework premise (a browser 419 on session expiry) became an issue's stated fact; another issue misstated a test's current state | `lab-it` named the uncertainty; `plan-it` had no check that carried it | `plan-it` `review.md` semantic review: Context states only verified behavior; an assumption that could materially change the requirement or scope is resolved through investigation, and only an immaterial one is left for implementation |
| An Acceptance Criterion required what the issue's exclusions ruled out | Exclusions had to be explicit, not consistent with the criteria | `plan-it` `review.md` semantic review bullet |
| Failure state after the first response (lost recovery feedback, stale or unrolled-back client state) | Edge cases named partial failure, concurrency and ordering; not the interaction's lifecycle | `review-it` `checklist.md` Correctness: one conditional sentence |
| Browser checks found three client defects and the real CSRF behavior; the owner had to ask for them | Limitations were reported honestly; no skill offered a runtime check | `implement-it` `verification.md` Gate 1 evidence: an optional, proportionate offer, not a gate; a check approved scope requires stays required verification |
| Error-response mechanics missing from the stack companion | Only `precognition.md` mentioned `shouldRenderJsonWhen` | New `laravel-inertia-stack` `rules/error-responses.md`, loaded only when response format or exception rendering matters, separating framework behavior from defaults; project architecture stays out |
| Meaning before mechanism, and hierarchy over length, confirmed by the project's later revision of its architecture guide's Errors section (#672: the same 39 lines, reorganized) | Substantially covered: concept before implementation; each element chosen for what it communicates | Sharpened existing wording only: `doc-style.md` orients through recognizable behavior before terminology, and states compactness as reader effort, not line count |

## Not included

- The project's depth tiers (overview, cross-cutting, subsystem) and house style (short bold-led
  paragraphs): project conventions.
- The suite's `APP_DEBUG=false` default: a project decision for now. The rule states only the fact that
  a test proves the rendering of the debug setting it runs with.
- A flash message lost when the redirect target passes authentication before the Inertia middleware:
  observed once, generality unverified.
- The project's own implementation (its negotiation helper, 419 sign-out flow, status lists, copy).
- A shared Checkbox's native state after a rejected toggle: a project defect.
- "`Exceptions::fake()` prevents Inertia's exception callback from running": recorded in the project
  during the milestone, but source reading suggests the fake delegates `render()` to the real handler,
  so a callback registered at boot still runs. Unresolved without a runtime check; not shipped.
- Already-covered guidance, left unchanged: concurrent and repeated invocation, exposed-defect
  classification, `lab-it`'s uncertainty rule, reaching the failure path a test names, honest
  limitation reporting.

After the release is installed, the project's duplicated test and bootstrap rule entries are
reconciled against `error-responses.md`.

## Historical classification of the covered findings

The methodology was first released on 2026-09-04. For each finding whose guidance already existed,
the question was whether that guidance existed when the code was written and whether the behavior was
later in an implementation's or review's scope.

| Finding | Code origin | Classification |
|---|---|---|
| `useHttp` consumers handling only `onError` (notes, tags, uploads, two-factor, notify) | 2026-07-19 to 08-18 | Pre-methodology debt; failure handling untouched since (a later identifier change was mechanical) |
| Notifications not rolling back a refused read | 2026-07-21, last fixed 08-19 | Untouched legacy behavior |
| Error page rendered for platform API errors, crashing on shared data | Handler 2026-08-01; platform API 2026-10-24 | Interaction defect invisible to a suite running with debug on; no guidance covered production-representative error rendering. Whether that change's review traced the handler was not checked |
| `shouldRenderJsonWhen` replacing `expectsJson()` | Starter kit 2026-06-07; changed 10-10 and 10-14 | In scope on 10-14: the mechanism was understood and recorded as a stack candidate, but only the 401 case was fixed and the validation consequence not followed. The candidate stayed unpromoted for seven releases. Insufficient stack guidance |
| `assertInvalid()` on a JSON request | 2026-11-09 | In scope: the portable "assertion too weak to fail" check existed, the framework fact did not. Insufficient stack guidance |
| Lost 419 feedback, refused tag name not inline, error left after Cancel, duplicate create while pending, model class in a JSON 404 | Introduced or exposed by the milestone | Successful detection by independent review (first pass, or the scoped re-review) |

**Conclusion:** most covered findings reflect a consuming project's evolution — pre-methodology code
untouched since, or defects that independent review caught within the milestone. The methodology
signals are the planning handoff (premises and exclusions) and missing stack mechanics; the patch
addresses those.

## Activation versus application

- **Confirmed activation:** every Gate 1 report in the milestone listed `laravel-inertia-stack` and the
  matching Boost skills as activated. No activation gap was observed.
- **Confirmed rule application:** `review-it`'s correctness and requirements checks (the lost 419
  feedback, the refused tag name, the error left after Cancel, and in the re-review the duplicate
  create), its exposed-defect classification (the JSON 404), `lab-it`'s uncertainty labelling, honest
  limitation reporting, and tracing `useHttp` against its installed source.
- **Not confirmable from the evidence:** whether a specific rule was applied in the earlier in-scope
  changes (2026-10-14, 2026-11-09); only their outcomes are known. A skill-effectiveness investigation
  needs session-level evidence to separate activation, compliance and guidance quality there.

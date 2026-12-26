# Policies engine rebuild findings

> **Status:** authoring record for v2.6.3. It reconciles findings from one consuming project's
> policies engine rebuild (a Laravel/Inertia application, milestone branch
> `core/policies-engine-rebuild`) against `document-it`, `laravel-inertia-stack` and `review-it` at
> v2.6.2. The consuming project had v2.6.2 installed, identical to this repository's `main`.
>
> All evidence comes from **one consuming project**. Every change below is current, authoritative
> guidance, not guidance validated as portable across projects.

## Evidence

- Seven documents accepted by the owner after several editorial iterations and independent
  source-level reviews: two engineering guides (the policies engine, application-wide concurrency)
  and five business-intelligence documents (the shared policy model, two policy types, the business
  safeguards, a business backlog).
- Their history on the branch: 71 commits, including the first drafts, the restructurings, the
  diagram redraws, and the accuracy corrections from independent review.
- The engineering commits behind the stack findings: a time-dependent flaky test and a false-positive
  tenancy assertion, factory defaults, dependent validation, transaction ownership, and resource
  loading.

## Included in the patch

### `document-it`

| Finding | Before | Disposition |
|---|---|---|
| Present knowledge, not delivery history | Owned only by `maintenance.md`, so new documents never met it. Both first drafts were new documents and cited plan entries, an issue number and dated runs. | **Consolidated.** `doc-style.md` now owns it for both workflows and names delivery records explicitly. It keeps verification limits, accepted risks and design reasoning where they matter. `maintenance.md`'s section is removed and its sequence step points to the new owner. |
| Knowledge is placed by perspective, not by originating feature; a guarantee is distinct from its mechanism | Missing. "Authoritative home" covered overview versus detail only. | **Added** to `doc-style.md`, in a "Knowledge ownership" section that absorbs the former "Connected and overview documents". It also distinguishes reinforcement from repetition. `review.md`'s connected-documents question checks it. The project's own five-perspective taxonomy is not shipped. |
| Guarantees stated at their actual strength | "Avoid unsupported certainty" and the absolute-claim review check already covered it. Review caught every defect; the drafts didn't apply the guidance. | **Sharpened.** Name where generalization happens (summary lists, principles, captions, table cells), and state the reach of verification evidence. Added matching review questions. |
| Explain the guarantee before the safeguard | Only "concept before code". The integrity sections led with mechanisms. | **Extended** the existing bullet. No review question added, because `review.md` deliberately doesn't flag ordering unless it obscures a claim. |
| Diagrams at the right detail | "Readable at a glance and accurate". A generic three-node diagram passed it. | **Clarified** both failure modes (needs the source to read; fits any application) and checking as rendered where the documentation is read. Mirrored in review. Styling stays unprescribed. |
| Business rule reference; rule-and-reason tables | A per-row code reference only | **Added as optional patterns**: a business rule reference where engineers must locate and change domain rules, and a reason beside a rule when the reason is known. Review treats a missing optional pattern as no finding. |
| Contextual links | Missing | **Added as an optional `Links` presentation note.** Review explicitly doesn't flag link style: the accepted business backlog still uses numbered section links. |
| Reader acceptance depends on purpose | Review checked "against purpose" without a stated reader outcome | **Clarified.** Authoring states what the reader should be able to do after reading, with the subsystem "return months later" question as an example, not a checklist. Review checks against it. |

### `laravel-inertia-stack`

| Finding | Before | Disposition |
|---|---|---|
| Deterministic scenario preconditions | `test-design.md` minimal test data; `factories.md` bounded defaults; Boost's time helpers | **Added** to `test-design.md`. Faker resolves relative bounds such as `'-1 year'` with `strtotime()` against the real clock, which `travelTo()` doesn't move; this was confirmed in the installed Faker and framework source. A test that controls time sets its scenario dates relative to that time. |
| A test that a record stayed unchanged must be meaningful | Stated only for update tests, inside the payload-builder section | **Generalized** into its own section; the update-test sentence moved there. Evidence: another organization's record wasn't stale, so "left alone" held whether or not tenancy worked. |

### Also updated

- `artifacts/document-it.md`: ownership-by-perspective, current knowledge and the optional
  patterns, with the confidence note below.
- `roadmap.md`: the deferred initiatives, recorded without investigating them (see "Boundary").

## Already covered, not changed

- **document-it:** purpose-driven structure and section responsibility; implementation depth.
- **laravel-inertia-stack:**
  - representative-type testing (`test-ownership.md`), added on 2026-11-30 while this rebuild was
    under way;
  - dependent validation (`custom-validation-rules.md`);
  - factory validity, bounded defaults and named states (`factories.md`);
  - intentional demo scenarios (`seeders.md`);
  - transaction ownership, nested participation, proportionate safeguards and after-commit side
    effects (`actions.md`, `SKILL.md`);
  - `whenLoaded()` and loading side effects (`resources.md`).
- **review-it:** every retained observation is covered, so the skill is unchanged:
  - passing tests don't justify an abstraction (the removal thought experiment; "a passing suite is
    not evidence");
  - extension assumptions (the next foreseeable change, with no speculative extension points);
  - kinds of evidence (self-verified versus supplied; "read what the command actually checked");
  - only material limitations;
  - findings versus observations.

## Not promoted

- **Project-specific:** the business / engineering / infrastructure / product / delivery
  documentation taxonomy, the policy lock order, the renewal domain, and the project's own `.ai`
  rules.
- **Needs evidence:**
  - whether shared eager-load lists should follow actual consumers (no defect observed);
  - whether `review-it`'s data-integrity category leads reviewers to demand locks where
    last-write-wins is accepted (no case observed).
- **Deferred:**
  - grouping page options (one instance);
  - responsibility boundaries (addressed in v2.6.x, with no new evidence).
- **Not established:** whether `document-it` was loaded during the documentation sessions. The
  dispositions hold either way, because the defects appeared while writing and were caught at
  review. Separating guidance from activation is the discovery and activation initiative's question.

## Validation

**Method.** A manual source walkthrough by the authoring agent, not a live skill invocation or an
automated evaluation. For each defect that later iterations or independent review corrected, the
defect was taken from its original draft. The walkthrough then asked whether the v2.6.2 guidance and
the patched guidance each give an author or reviewer a specific instruction that catches it. A
reverse check applied the new review questions to the seven accepted documents, to find
over-application. A cold read of each changed file came first.

| Defect in the draft | v2.6.2 | Patched |
|---|---|---|
| A new guide cites plan entries, an issue and dated runs as its verification narrative | Review only, indirectly ("narrating history"); the authoring path has no rule | Caught while writing and at review; verification limits kept |
| Summary lines overstate guarantees: "anything another request could change is re-checked", "every safeguard is a native database mechanism", "an Action owns its transaction", foreign keys without the nulling exception | Covered by the existing rules but not applied | Same rules, now pointing at summary lines, where all four occurred |
| Selected contention runs presented as evidence for the design as built | Status honesty only | Caught: the reach of the evidence must be stated |
| The business safeguards document holds atomicity, concurrency and retry mechanics and test file lists | Not caught: ownership meant overview versus detail | Caught: guarantee versus mechanism |
| The integrity sections open with mechanisms (atomicity, lock order) | Not caught | Authoring guidance only, by design |
| Sequence diagrams with method names and SQL, or a three-node diagram that fits any application | Dense case partly caught ("readable at a glance"); generic case passes | Both caught |
| 57 numbered section references | Not addressed | Optional authoring note; review doesn't flag it |

**Reverse check.**
- The accepted documents' remaining `plan.md` references serve navigation, which "Reference one only
  when the document's purpose needs it" allows.
- Their numbered section links aren't flagged.
- One residual over-generalization is flagged: the concurrency guide's principle "references are
  restricting foreign keys" contradicts its own documented exception for one nulling reference. This
  is reported to the consuming project, not changed here.

**Limits.**
- One project, read retrospectively.
- The walkthrough asks whether an instruction exists and targets the defect, not whether an agent
  follows it.
- No live session, forward-use authoring run or repeated evaluation was made; those belong to the
  skill-testing initiative.

## Boundary

This release refines existing guidance only. These stay separate initiatives, not investigated here.
They were first recorded in the roadmap; what is still unresolved is now in [open
questions](open-questions.md):

- skill discovery, activation and routing;
- automated skill testing and its expansion beyond the `review-it` spike;
- whether project maintenance needs its own capability.

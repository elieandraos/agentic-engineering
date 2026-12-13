# Design documentation findings

> **Status:** authoring record for v2.6.5's two `document-it` refinements.
>
> - **Reader relevance** (every section up to and including "Non-regression") reconciles one consuming
>   project's design and UX documentation (a Laravel/Inertia application, ten connected guides under
>   `docs/design/`, written with `document-it` at v2.6.4) against `document-it`'s guidance.
> - **Explicit editorial requests** (the final section) records a live maintenance session on the same
>   project's root README, run on this PR's earlier guidance, and the cold-read validation of the
>   refinement it led to.
>
> All evidence comes from **one consuming project**: its design documentation collection and its root
> README. The changes are current guidance, not guidance validated as portable.

## Evidence

- The collection's first draft and its reviewed baseline: eighteen commits from the initial draft to
  the accepted state, each guide individually edited by the owner, checked for implementation accuracy,
  corrected and independently verified. The commit messages record the intent of each refinement.
- The issue that scoped the collection, its acceptance criteria, and the comments that received the
  open findings removed from the guides.
- For non-regression, the same project's engineering, business-intelligence and infrastructure
  documents at the same baseline: 9 and 14 Mermaid diagrams in engineering and infrastructure,
  enforcement references, formulas and state tables, dated configuration statements, unverified
  capacity estimates, staging limitations, accepted and deferred concurrency outcomes, and a costs
  document's open verification items.

## Classification

| Observation | Before | Classification | Change |
|---|---|---|---|
| Guides carried adoption status, temporary precedence, areas awaiting redesign and tracked implementation gaps | "Current knowledge, not delivery history" excluded past delivery only; present-tense delivery state passed it. `review.md` asked every approved design for implementation status and pending verification unconditionally, and "an unstated gap is the finding" didn't say whose gap | Ambiguous guidance, with the unconditional review question contributing. Part came from the issue's own acceptance criteria, which asked for implemented experiences to be separated from direction and prototypes | `doc-style.md`: reader relevance decides delivery circumstances, not whether a delivery record tracks them; status, limitations, accepted risks and verification boundaries stay wherever they affect what the reader relies on, including where a worked example departs from its guidance; an expectations document says so where the reader orients. `review.md`: the gap bullet, the approved-design question and the currency question carry the same test |
| Mermaid diagrams repeated their surrounding prose; grounded captures, annotated specimens and composition illustrations communicated more | Only diagrams were covered, judged by specificity rather than by what they add | Missing guidance for images; ambiguous test for redundancy | `doc-style.md` "Diagrams and images"; `review.md` Presentation asks whether a visual adds something its text doesn't; `maintenance.md` treats a shown illustration as a printed fact that can go stale. Mermaid, plain-text diagrams and every visual remain optional |
| A concrete implementation risked reading as the universal convention (type-first entry, filtering depth, a two-column record) | Guarantee strength and convention-versus-fact covered overstated facts, not overstated prescriptions | Partly a missing nuance, mostly execution: the first draft already carried several of the conditions; the refinement led with the principle | `doc-style.md` bullet beside guarantee strength; `review.md` Consistency question |
| Evidence that verified a document isn't necessarily reader content (an authority reference, measurements, breakpoint references) | `SKILL.md` grounds material claims in evidence or enforcement references when a mechanism exists | Ambiguous | `doc-style.md` only: print a reference, measurement or source location when the reader uses it to locate, apply or check something. Consistent with `SKILL.md`, whose enforcement references serve exactly that use |
| Completeness is relative to the intended understanding, not to the accuracy of existing claims (a forms guide needed a new validation section) | The principle existed in review's philosophy; every general question checked claims present | Ambiguous | `review.md` General questions: one Coverage question. No new stage |
| Individually accurate documents felt disconnected as a collection | Ownership, linking and agreement across connected documents covered | Execution | None: existing connected-document guidance is sufficient |

## Not included

- The project's editorial preferences: bold lead-ins, grouped guide tables, top-down diagram layout
  for its renderer's controls, annotated captures as a default.
- Mandatory illustrations, or any preference against Mermaid.
- A required link from documentation to delivery records, a known-gaps register, or a collection
  README template.
- An addition to `SKILL.md` for this refinement.

## Observations on the consuming project, not acted on

Recorded for a separate decision by the project; the project's documentation is unchanged by this
patch.

- After the refinement, the design guides carry no status statements. Some expectations read as
  current fact while the issue tracks them as open: a sortable collection staying sortable at every
  width, while the reference list sorts only from its desktop column headers; metadata meeting
  contrast, while light-appearance contrast findings are open.
- The collection's introduction frames the guides as intent and reasoning, which signals only weakly
  that they set expectations rather than describe the implementation.
- A reader adapting the reference experience as a worked example could copy a deviation, such as the
  width-dependent sorting, that the guidance itself rules out.

Under v2.6.5 these are where a review would ask for expectation framing, or for a status note where
the worked example departs from the guidance.

## Non-regression

Read against the other three document families at the same baseline:

- **Engineering:** enforcement references serve the reader locating and checking mechanisms, so the
  evidence sentence keeps them; accepted and deferred outcomes are accepted risks the status test
  keeps; sequence and topology diagrams show what prose doesn't.
- **Business intelligence:** rules, formulas and state tables are the content, not an implementation
  illustrating guidance, so the principle bullet doesn't touch them.
- **Infrastructure:** commands, configuration, dated statements, unverified capacity, staging
  limitations and open cost verification all affect what the reader relies on and stay.

Size of the reader-relevance refinement: the three rule files grew by about 24 lines and the dossier
by 12; `SKILL.md` and `authoring.md` were unchanged by it, and no file, section, stage or
unconditional read was added. The editorial-request refinement below changes `SKILL.md`.

## Authorized editorial maintenance

**Evidence.** A live maintenance session in the same project, run with this PR's guidance at
`dce57b7`. The owner asked for the root README to become the entrance to the documentation instead of
a condensed copy of it. The approved structure removed a status table, a capabilities inventory, and
backup, monitoring and API detail owned by specialist guides. The owner asked for the API reference's
unique knowledge to be preserved before it was removed. That knowledge became a new engineering
guide, and the README went from about eight minutes of reading to five. Several stale claims were
corrected along the way.

**Classification: ambiguity, plus one missing safeguard.** Maintenance guarded well against
unsolicited restructuring: no taste-driven rewrites, a stop on unresolved intent, and relocation only
on authorization. It did not say what happens once the user has resolved the intent:

- `SKILL.md`'s update trigger and maintenance's restructuring reasons named only a verified change
  or a prior defect.
- Read literally, "no documentation event" applied whenever no claim changed. Sequence step 2 asked
  for a changed claim, and step 5 limited the edit to the claim graph.
- Claim-driven maintenance never drops a true claim, so it never needed to protect one. A narrower
  purpose does drop true content, and nothing required useful knowledge to stay reachable. The
  owner's brief supplied that rule; the skill would not have.

The session succeeded because the brief was explicit and detailed. A vaguer request would leave an
agent choosing between the taste guard and an unbounded rewrite.

**Change.** `maintenance.md` names the **explicit editorial request**: an explicit request to change
a document's purpose, audience, structure, presentation or knowledge ownership sets the editorial
scope even when no claim changed, while the claim graph still finds every place the change affects.
Four direct instructions follow: return an unclear purpose to the user as unresolved intent;
reconcile every claim the revised document keeps; remove content the revised purpose no longer
needs; and keep material knowledge that stays useful beyond that purpose reachable, through its
owner, creating a new document through authoring only when no suitable owner exists. The existing
continuity and identity safeguards are not restated. Technical classification applies to what
technical reconciliation finds, while the editorial request sets its own scope without a new
category. "No documentation event", the opening of "Follow the claim graph", and Sequence steps 2,
3, 5, 9 and 10 carry the term. Step 4 now names unresolved intent, as category 4 already did, and
step 8 allows the path the user authorized, as the identity rule already did. `SKILL.md`'s trigger
and ownership statement and the skill README name the request. There is no new workflow, rule file,
gate or stage, and `review.md` is unchanged because it already reviews against the confirmed
purpose.

**Not included:** length or reading-time guidance. The owner doesn't consider its absence a gap.

**Validation.** The live session ran on the guidance *before* this refinement and exposed the gap; it
did not exercise the refined text. The refinement was validated by a cold read, walking each scenario
through the revised `SKILL.md` and `maintenance.md`:

- The README request routes to maintenance, sets the editorial scope, removes the status table,
  links the specialist-owned detail, and sends the API knowledge, which had no owner, through
  authoring. Steps 3 and 10 cover the receiving guide. This reproduces the session's outcome.
- An editorial request that also names a new path saves at that path under step 8.
- An editorial request whose purpose is unclear, or that needs a product decision, stops under
  category 4 and step 4.

No live session has run on the refined text yet.

**Non-regression against ordinary claim-driven maintenance:**

- A narrow or connected technical change runs exactly as before: no request about the document
  itself means the new paragraph doesn't apply.
- Restructuring noticed during a claim update still falls under the taste guard, because the new
  paragraph applies only to an explicit editorial request.
- An issue that asks to "update the guide for X" reports a changed claim, not a change of purpose, so
  the claim graph still sets its scope.
- A path move still needs its own authorization, and an unresolved product or architecture question
  still stops the workflow.

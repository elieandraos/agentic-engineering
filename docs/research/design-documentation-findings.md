# Design documentation findings

> **Status:** authoring record for v2.6.5. It reconciles one consuming project's design and UX
> documentation (a Laravel/Inertia application, ten connected guides under `docs/design/`, written with
> `document-it` at v2.6.4) against `document-it`'s guidance.
>
> All evidence comes from **one consuming project** and one documentation collection. The changes are
> current guidance, not guidance validated as portable.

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
- An addition to `SKILL.md`.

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

Size: the three rule files grew by about 24 lines and the dossier by 12; `SKILL.md` and
`authoring.md` are unchanged, and no file, section, stage or unconditional read was added.

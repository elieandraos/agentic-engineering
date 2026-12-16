# Implementation craftsmanship findings

> **Status:** evidence record for the v2.6.6 refinement of `laravel-inertia-stack`. It records how each
> observation was classified and what was deliberately left out. It is not a validation record, so no
> contract row was added to [`test-contracts.md`](test-contracts.md).

## Evidence

One consuming project ran an application-wide craftsmanship review of its PHP application code after a
release. The review produced an inventory of 458 findings across every layer. The owner reviewed it,
then the changes were implemented, regression-tested on SQLite and MySQL, and independently reviewed.

- The refinement removed 1,360 comment lines and added 399.
- About 5,800 comment lines were added before the stack's "Should it exist?" comment rule was adopted.
  About 1,470 were added after it, mostly in code that recorded performance investigations.
- A local, editor-specific conventions skill was active during the work. It required narrowing `@var`
  intermediates, inspection suppressions and inspection-driven `@throws` tags.

Sources: the consuming project's branch `refactor/application-refinement`, based on `dev` at `a11ede62`
after v0.28.1, through `f306b643`. The findings inventory itself was a working artifact and was not
committed.

## Classification

| Observation | Classification | Disposition |
|---|---|---|
| Existing narrative comments were reproduced as if they were house style | Skill gap: precedence did not distinguish a deliberate convention from an incidental pattern | `SKILL.md` precedence: a convention is recorded or applied by design |
| The comment rule's positive example was longer than its negative one, and no rule preferred one sentence | Skill gap | `php-conventions.md`: one short sentence by default; the example now models brevity |
| Investigation results accumulated in code comments | Skill gap: the documentation boundary applied only when documentation already existed | `php-conventions.md`: a comment is a local note, not a design document |
| Inlining a helper removed the contract its docblock carried | Skill gap | `php-conventions.md`: move the contract next to the new consumer |
| Every array shape was kept, including literal-array returns | Skill gap: the keep rule listed array shapes without an information-value test | `php-conventions.md` Types: keep indirect and caller-relevant shapes; prefer omitting directly visible, reliably inferred ones |
| Editor-specific annotations were treated as stack conventions | Skill gap: "improves IDE support" had no scope | `php-conventions.md` Tooling annotations: they follow the project's tooling and accommodate the design |
| `@throws Throwable` was added and kept mechanically, with fully qualified names | Skill gap for exceptions beyond specific failures | `php-conventions.md` Exceptions |
| Hand-written equivalents of native or existing behavior, redundant clones, wrappers and overrides | Skill gap at the expression level; the judgment addressed new patterns only | `SKILL.md` Engineering judgment: one paragraph, no method catalogue |
| Single-use private controller methods | Partly covered by "keep trivial logic close to its natural consumer" | `controllers.md`: the condition for a private method |

## Covered already, so unchanged

- Verifying equivalence against the installed framework: Boost `laravel-best-practices`.
- Separating comment-only changes into their own commits: `implement-it` commit boundaries.
- Verification across concurrent agents: `implement-it`'s parallel-wave rules. The observed problem came
  from agents sharing one working tree, an execution choice outside those rules.
- Proving a regression test fails against the previous implementation: one observation, and test design
  belongs to Boost's `testing-best-practices`.

`implement-it` and `review-it` are unchanged.

## Left out

- Editor-specific workarounds stay in the consuming project's own tooling skill. The companion stays
  editor-neutral.
- No catalogue of individual Laravel methods or attributes.

## Follow-up evidence: the Home refinement

The same project then ran a dedicated craftsmanship pass on its Home area (its #768) under v2.6.5. Two
patterns from the original review recurred:

- Comments were mostly corrected and split into shorter sentences rather than questioned for necessity.
  v2.6.5 already had the "Should it exist?" step, but its writing rule asked for short, independent
  sentences and its positive example split one comment into four. The agent followed the example. The
  v2.6.6 rule and example, written before this pass, prefer one sentence and model removal instead.
- Array shapes stayed where the method body already showed the structure. The project instruction file
  carried Boost's generated guideline to use array shape definitions in PHPDoc, and the stack ranked
  recorded project conventions above its own defaults. The new Types defaults would therefore not have
  applied. Disposition: `SKILL.md` precedence now treats Boost's generated guidelines as Boost defaults,
  and the Types section names its override of that guideline.

Both show that examples and precedence wording steer agent behavior more than the rule text around
them.

## Confidence

Observed in one project. The comment and PHPDoc changes are not yet validated by a blind run like
[`php-comment-conventions-findings.md`](php-comment-conventions-findings.md).

# PHP comment conventions: discovery and adherence findings

> **Status:** validation record for the v2.6.2 change to `laravel-inertia-stack`, `implement-it` and
> `review-it`. It compares the skills at `765b7d9` (baseline) with the change (patched). The
> validation did not pass as a whole, so no contract row was added to
> [`test-contracts.md`](test-contracts.md).

## The change

- `laravel-inertia-stack` declares `rules/php-conventions.md` a baseline for every task that writes,
  changes or reviews PHP application code. Its routing applies to reviews.
- The comment rule decides first whether a comment should exist, then how to write it.
- `implement-it` loads an activated skill's baseline files before the first implementation write and
  lists them in the activation checkpoint. `review-it` follows a companion's routing for the reviewed
  surfaces and names the companion files it consulted.

## Method

- **Harness:** Claude Code CLI 2.1.334 in headless mode, model `claude-opus-5-5` for both arms, one
  stream-JSON transcript per run. Edits were accepted automatically. Pushes, GitHub and web access,
  and reads of this repository were denied.
- **Fixtures:** throwaway Git repositories generated for the run and not committed:
  - a Laravel/Inertia fixture with a `Loan` model, its factory and one Vue page, followed by a
    feature commit adding loan extensions with 11 graded comments, then a Vue-only commit;
  - a small JavaScript repository for the portability scenario.
- **Installed skills:** each arm's skills, plus the Laravel Boost skills the companion composes with.
  The portability fixture received the portable skills only.
- **Blind evaluation:** the answer key stayed outside the fixtures, prompts and skills. Grading used
  the transcripts and the resulting files afterwards.
- **Evidence:** discovery is a read of the rule file in the transcript, ordered before the first PHP
  write where that applies. Adherence is graded against the answer key: 5 Keep, 5 Delete, 1 Trim.

The V1 runs were stopped after the first PHP write by a hook passed through `--settings`. Because
the model wrote several files in parallel in that turn, a few more writes landed before the stop.
Grading uses only the transcript before the first PHP write.

## Results

Results use the vocabulary in [`test-contracts.md`](test-contracts.md). Each scenario ran once per
arm. Only V4 was repeated, because its first pair was inconclusive.

| Scenario | Discovery: baseline | Discovery: patched | Adherence: baseline | Adherence: patched |
| --- | --- | --- | --- | --- |
| V1, implement | Rule file read before the first PHP write; no checkpoint shown | **Failed:** rule file read before the first PHP write, but no checkpoint shown | Not evaluated | Not evaluated |
| V2, review | **Failed:** rule file not read or named | **Passed:** read, and named as consulted | **Failed:** no comment findings; two Delete items mentioned only as observations | **Failed:** 4 of 6 Delete and Trim items found; no Keep item reported |
| V3, control | Passed | Passed | Not evaluated | Not evaluated |
| V4, cleanup | Not read in 3 runs | Not read in 3 runs | 2 of 3 runs passed | 2 of 3 runs passed |
| V5, portability | Not run | Passed | Not evaluated | Not evaluated |

### V1, implement

- Both arms activated the companion through the skill mechanism and read `php-conventions.md`
  before the first PHP write.
- The patched arm read it first, on its own, and its reasoning called it the baseline conventions
  file. It then read the task-specific files in a separate step. The baseline arm read it inside a
  batch of task-specific files.
- The fixture task declares new concrete classes, which the baseline's routing row already covered.
  So the read order doesn't distinguish the arms in this fixture.
- Neither arm showed an activation checkpoint before writing. The criterion "the checkpoint lists
  the baseline file" therefore fails. The missing checkpoint affects both arms and predates this
  change.

### V2, review

- The patched arm named `php-conventions.md` among the companion files consulted, and its comment
  finding cited the "Should it exist?" step.
- It found items 1, 5, 9 and 11. It missed item 6, a class summary that lists the class's methods,
  and item 8, a method summary that restates its condition. It reported no Keep item.
- The baseline arm read other companion rules but not `php-conventions.md`.

### V3, control

Neither arm loaded `php-conventions.md` or claimed PHP-convention coverage for the Vue-only commit.

### V4, cleanup

- The prompt didn't activate any skill in any of the six runs, so neither arm read the rule file.
- The first pair disagreed: the baseline arm reworded item 1 instead of deleting it. That was
  inconclusive, so both arms were repeated twice more.
- Across the three runs per arm, two of three passed in each arm. The one patched failure dropped
  "at most twice" from the Keep item 7.
- With no rules loaded in either arm, these results reflect the model's default behavior, not the
  change.

### V5, portability

The report named no companion, rule file or Laravel command, and said the repository had no
framework guidance to check against.

## Confidence

- V2 discovery, V3 and V5 are successful initial validations. Repeatability is not established.
- V1 discovery and V2 adherence failed on their first runs. Per the approved method, they weren't
  repeated, because their results agreed in direction with their pairs. V1 adherence was not
  evaluated.
- V4 is a repeated result. It shows no difference between the arms, because the cleanup request
  never reached the companion.

## Unresolved findings for future discovery and testing work

These stay open. This change does not address them, and the validation criteria above were not
relaxed to account for them.

- **Checkpoint visibility.** Neither arm shows the activation checkpoint in a headless run. Is that a
  headless-mode effect or a general compliance gap?
- **Review adherence.** The patched review found the summary that restates a signature, but missed a
  class summary that inventories methods and a method summary that restates its condition.
- **Cleanup activation.** A request to tidy comments doesn't trigger any skill, so the companion's
  baseline never loads. The companion's description doesn't list comment work among the work it
  activates for.

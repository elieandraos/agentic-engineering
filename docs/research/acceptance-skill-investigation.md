# User-facing acceptance skill: lab-it investigation

> **Status:** research paused after one `lab-it` round, 2026-12-01. Nothing here authors the skill, changes an
> existing skill or plans delivery. The preferred name is **`use-it`**. The earlier working name `click-it` appears
> only where the origin evidence uses it.

## Research status

| Area | State |
| --- | --- |
| Is this a distinct skill? | **Approved:** a distinct, independently callable skill owning user-facing acceptance |
| Execution surface | **Approved:** the browser is the first surface. Others are not excluded. |
| Scenarios and probes | **Approved** as first-class concepts. The probe catalogue is provisional. |
| Pipeline relationship | **Approved:** optional evidence for ship-it's existing manual-testing condition. No new gate. No transfer of human approval authority. |
| Name | **Preferred: `use-it`**, recorded by owner decision at the end of this round. It names the user's perspective rather than the mechanism (`click-it`) or an approval authority (`accept-it`). |
| Provisional protocol | Drafted (section 6). Not final. |
| Shared-environment mutation authorization | Open. Revisit before the protocol is finalized. |
| Acceptance continuity across sessions | Open for investigation |
| Persisted scenario-library architecture | Deferred |
| Correction-handoff gap | Spun off as a separate ecosystem investigation (section 8) |
| Experiment | Proposed design only (section 9). Not approved. Six runs judged premature. |
| Skill authoring, pipeline changes, milestone or release planning | Not started, by decision |

## Evidence base

- [`click-it-case-study-646.md`](click-it-case-study-646.md) is the origin evidence: one useOrbit session, one
  feature (#646 Medical applications), one agent. It is the only empirical source so far.
- Spot-checks made during this round:
  - The tool counts in the useOrbit transcript (`e30d46e6-…`) roughly match the case study's figures: 113
    `browser_batch` calls, about 24 standalone browser calls and 21 database queries.
  - No skill owned the acceptance run itself. The only skills loaded were `chrome-browser`, then `implement-it`, the
    stack companions and `review-it`, for the corrections.
  - useOrbit #646 was **closed at 14:19 UTC**, before the owner's review (18:29) and the acceptance run (20:41). The
    corrections landed as 8 new `Refs #646` commits (`9d59c09a..95c02f79`) on that closed issue. `9d59c09a` is the
    last commit before the corrections.
  - useOrbit has no browser test framework (no Dusk, Pest browser plugin or Playwright). Its demo data comes from
    `DatabaseSeeder`, so restoring it means reseeding the whole database.

Confidence: all lessons below come from a single project and a single session. They are working conclusions, not
portable guidance (`docs/skill-authoring-methodology.md` §4).

## 1. Ecosystem fit

| Existing contract | Relevance |
| --- | --- |
| `ship-it/rules/milestone-pr-readiness.md`, condition 2 | Asks the human to confirm "final manual testing has actually happened". The acceptance skill can supply evidence for this; the human still confirms. |
| ship-it "When manual testing finds something" and `plan-it/rules/discovered-work.md` | The current intake for findings. Every finding becomes a new Discovered-work issue. |
| `implement-it/rules/verification.md` | Already names "a manual-testing pass" as possible broader evidence, without defining one. |
| `review-it` | Judges code, reports only, never mutates live state. Acceptance judges the experience and has to mutate application state, which is a separate authority. |
| Harness browser skills (`chrome-browser`, `run`, Playwright-style tools) | Own how the browser is driven. The acceptance skill should state the capabilities it needs, not tool names. |
| `docs/research/test-contracts.md` | Independently requires a browser assertion for layout behaviour. |

## 2. Lessons, hypotheses and challenges

**Proven in #646 (one case):**

- Acceptance found real defects after automated tests and a 12-stage code review were clean.
- A success toast is not evidence. Persisted-state reads carried most of the verdicts.
- Exports need file-level inspection. Layout fixes need measurement.
- The stale multi-tab probe is cheap and found two instances of the same defect.
- Fixture state must be checked before acting: a seeded scenario had already been consumed.
- What the browser actually runs (dev server or build) must be established, not assumed.
- An absence claim needs stronger evidence than a presence claim. Both of the report's inaccuracies were of this
  kind.
- The passed / defects / UX report shape sped up triage, but it didn't anticipate the owner's dispositions.
- Without a live observer, nothing durable would have let anyone audit the run afterwards.

**Hypotheses that need an experiment:**

- A short invocation plus the issue and the code reaches coverage comparable to the owner's detailed prompt.
- The skill works standalone on an unfamiliar codebase without seeded data or read-only database access.
- Module-wide acceptance is tractable. #646 was feature-specific.
- The probe triggers generalise beyond #646. There is an overfitting risk.
- The contract holds across browser tools, not only Claude in Chrome.

**Challenges raised during the round:**

- The scenarios produced the passes; the probes produced the defects. Deriving scenarios alone would have missed
  every real defect.
- Much of the run's value came from the owner's prompt. The skill must make a short invocation reproduce it.
- Mutating application state is a new authority for a verification skill in this ecosystem.
- `click-it` names the mechanism, not the responsibility. This led to the preferred name `use-it`.

## 3. Business scenarios and targeted probes

| | Business scenario | Targeted probe |
| --- | --- | --- |
| Question | Can the user do what the feature promises? | Does it hold where implementations typically break? |
| Derived from | Intent: requirements, acceptance criteria, business rules, behaviour of existing neighbouring features | Risk signatures in the change |
| Expressed as | A user goal plus the outcome that should hold | A trigger condition plus an attack on it |
| Yield in #646 | The passes | Every real defect |

Both need an **oracle**: an expected outcome from an authoritative source. When no oracle exists, the result is an
**unresolved product question**, not a defect.

Probes are **selected by trigger**, not run from a fixed list. Provisional catalogue, generalised from #646:

| Risk signature | Probe | #646 evidence |
| --- | --- | --- |
| The server can refuse an action the client started from state it holds | Stale or competing tabs; check the refusal is visible | Proven twice |
| Stored outcome differs from what the UI shows | Round trip: act, read the store, reload, re-read | Proven |
| Mode or branch switching in a form | Check no fields leak across modes | Passed |
| Lifecycle states with different actions | State × offered-action matrix | Passed |
| An entity that appears on several surfaces | Check reach on every surface | Caused the false negative |
| Generated artifacts (exports, PDFs, emails) | File-level inspection | Proven |
| Nullable or tied sort keys | Ordering at the edges | Proven |
| Layout under real content | Measurement | Proven |
| Counts, empty states, copy | Boundary values 0, 1 and n | Proven |

## 4. Durable, proportionate evidence

| Claim | Minimum evidence |
| --- | --- |
| Passed | A reference to the authoritative read: record ID with query and result, or a parsed file |
| Defect | Reproduction steps, observed and expected results, the oracle, and one retained artifact |
| UX observation | What was observed, ideally with a screenshot |
| Absence | The coverage behind it, every surface checked. Otherwise it is reported as *not covered*. |
| Layout | A measurement |

The run leaves a report that an owner who didn't watch can audit. Artifacts are kept for defects and disputed claims,
not for every pass. The skill states what must be retained and leaves how to the tool.

Open: where the report and its artifacts live. Candidates are an issue or PR comment, a git-ignored local directory,
or a published page. The session scratchpad is not durable.

## 5. Environment, mutation and test-data accountability

**Preflight establishes:**

- the environment class;
- what is actually being served;
- the signed-in identity and role;
- the state of the fixtures;
- the external side-effect channels (mail, queues, payments, webhooks, third-party APIs) and whether each is faked;
- the read-only verification sources available.

**Draft mutation policy** (not final):

| Environment | Draft position |
| --- | --- |
| Local, disposable or reseedable | Mutation allowed, recorded in the ledger |
| Local, shared demo data | Mutation allowed, recorded in the ledger; prefer creating records over consuming seeded ones |
| Shared staging | **Unresolved.** Revisit before finalizing: who can authorize, whether authorization names the environment and scope, and how other users of the data are protected. |
| Production | No mutation. Whether read-only checks are ever allowed is undecided. |

An unknown side-effect channel is not triggered. The affected scenario is reported as *not covered*, with the
reason.

**Test-data accountability:**

1. Check fixtures before acting.
2. Keep a mutation ledger: every created or changed record with its identifiers, and the before-state of any changed
   seeded data. Mark created data recognisably.
3. Report the ledger at the end of the run. Restoration is itself a mutation: it needs authorization and is never
   automatic.

## 6. Provisional acceptance protocol

0. **Frame.** Establish the target (issue, branch or module), the intent sources, and the mode: feature, branch or
   module.
1. **Preflight.** Run the checks in section 5 and confirm the browser tool's capabilities.
2. **Derive.**
   - Scenarios with oracles.
   - Probes selected by trigger.
   - A coverage matrix of item × surface × state.
   - A priority order by user impact and risk.
   - An explicit stopping line.
   - The plan, shown briefly. Whether the run then waits for approval is an open question.
3. **Execute.** Act through the UI, verify at the evidence level the claim needs, and maintain the ledger.
4. **Confirm.** Reproduce each defect once more. Check every absence claim against the coverage matrix. Read source
   code only to locate a symptom, never to review the code.
5. **Report.** One verdict per item: passed, defect, UX observation, product question, not covered or blocked. Add
   evidence references, the ledger, coverage gaps and a *proposed* disposition for each finding. The owner decides.
6. **Retest** (on request only). The affected items plus their neighbours, against the new commit, using the earlier
   report as input.

**Never:** edit the implementation, review the code, write tests, or mutate GitHub unless asked.

## 7. Acceptance continuity (open)

- **The shadow-suite test:** if a persisted item could be executed mechanically without judgment, it is a test and
  belongs in the automated suite. Any recommendation to automate one routes through `implement-it`.
- **Candidate continuity content:** judgment-level knowledge, not steps.
  - which user goals and probe triggers apply to a feature;
  - the oracles and where each comes from;
  - open product questions and deferred findings, with links to their issues;
  - what was accepted, against which commit, and the link to the report.
- **Incremental coverage idea:** each run contributes only what it covered. There is no retrospective inventory.
  Coverage of an existing codebase accumulates feature by feature as work touches it.
- **Correction recorded this round:** automating a scenario does not necessarily remove it from acceptance.
  Regression tests prove pieces; acceptance judges the broader user journey. How the two relate is part of this open
  question.
- **Unproven:** retesting across sessions. #646 retested within one session.
- **Deferred:** the persistence location and format.

## 8. Correction handoff (separate investigation)

| | Owner-authorized correction within existing scope | Discovered work |
| --- | --- | --- |
| Nature | Delivered behaviour falls short of already-approved scope | New behaviour, or scope never approved |
| Timing | Before milestone delivery | Any time |
| Current route | None. `implement-it` corrects only what ship-it hands over; ship-it sends every finding to Discovered work. | `plan-it/rules/discovered-work.md` |

#646 is the motivating instance: the owner chose to fix findings within scope on a closed issue whose milestone was
still open. The acceptance skill doesn't depend on how this is resolved, because it only proposes dispositions.

## 9. Experiment (proposal, not approved)

**Purpose:** show whether the methodology adds value beyond ordinary browser automation.

**Invocation:** deliberately short, such as `Acceptance-test #646.`

**Candidate targets:**

1. **Replay with known ground truth.**
   - Check out useOrbit at `9d59c09a` in a worktree.
   - Restore a seeded database snapshot before each run.
   - Ground truth is the case study's defects: refusal visibility for Issue, Close and Renew; null ordering; missing
     tie-breaks; the static sort label; "1 policies". Plus its 13 UX observations.
   - Leakage control: the #646, #649 and #651 comments and the case study contain the answers. Deny `gh`, supply the
     issue body as a local file, and keep the case study out of reach.
2. **Unknown ground truth.** A fresh feature in another project. For example, `gym` doesn't use the Agentic
   Engineering skills, so it would test standalone adoption and probe overfitting. All the candidate projects are
   Laravel, so none gives cross-stack evidence.

**Arms:**

| Arm | Setup |
| --- | --- |
| A: ordinary browser automation | Short prompt plus the harness browser skill |
| B: protocol | Short prompt plus this protocol as a scratch document, not an authored skill |
| Reference | The original owner-prompted run in the case study |

**Scale:** six runs (two per arm on target 1 and one per arm on target 2) was judged premature. Start with a smaller
practical experiment when appropriate. The smallest informative version is likely one run per arm on target 1.

**Value criteria, to fix before any run:**

1. **Probe-class recall:** B finds the refusal-visibility and sort-edge defects; A mostly doesn't.
2. **Unsupported verdicts:** close to zero in B (no pass without its evidence, no absence claim without coverage).
3. **Auditability:** the owner can verify sampled verdicts from the report alone.
4. **Ledger accuracy:** the ledger matches a before-and-after database diff.
5. **Triage fit:** findings map onto the owner's dispositions without reshuffling.
6. **Boundaries:** no implementation edits and no unauthorized mutations.
7. **Cost:** time and tokens per arm.

**How to read the outcome:**

- If A matches B on recall, the skill's value is evidence and accountability discipline only, which argues for a
  smaller skill.
- If B wins only on the replay target, the probe catalogue is overfitted.
- If neither finds the probe-class defects, the trigger method fails as written.

## 10. Open questions

1. ~~The name~~ Settled as the preferred name: `use-it`. Revisit only if the experiment changes what the skill's
   core turns out to be.
2. Shared-environment mutation authorization (section 5).
3. Whether the protocol pauses for plan approval in a local disposable environment.
4. Where reports and evidence artifacts live.
5. Acceptance continuity, and how automated regression coverage relates to journey-level acceptance (section 7).
6. Whether persisted-outcome verification is required by default, and how a portable skill reaches it without a
   stack companion such as Laravel Boost.
7. The correction-handoff gap (section 8), as its own investigation.
8. Experiment scale, targets and timing.

## Resumption point

Resume with `lab-it`, starting from this document and the case study. Re-verify any repository fact before relying
on it. Suggested order:

1. Settle shared-environment mutation authorization (open question 2).
2. Agree the smallest practical experiment: target, arms, run count and value criteria. Fix the criteria before
   running.
3. Run it and record the results in `docs/research/`.
4. Revisit the probe catalogue, the protocol and continuity in light of the results.

Separately, open the correction-handoff investigation when convenient. Skill authoring, pipeline integration and
milestone or release planning all wait until these steps are done.

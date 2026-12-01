# click-it case study: browser acceptance testing of useOrbit #646

> **Status:** research evidence for a possible Agentic Engineering skill, `click-it`. Captured 2026-12-01 from one
> Claude Code session in useOrbit. Nothing here designs or approves the skill. It records what happened so a fresh
> `lab-it` investigation can judge whether a skill is warranted and what it would own.

## How to read this

- **Recorded:** what the session transcript, tool output, database, git history or GitHub show.
- **Interpretation:** the agent's reading of that evidence, marked as such. Section 10 is all interpretation.
- **Owner decision:** a choice the human made. The agent didn't make these.

Evidence is one session, one project, one feature and one agent (Claude Code, Opus 5.5). Nothing here shows the
approach generalises.

## 1. Evidence sources

| Source | Location | What it holds |
| --- | --- | --- |
| Session transcript (this exercise) | `~/.claude/projects/-Users-elieandraos-Desktop-Code-useOrbit/e30d46e6-266b-4abf-ab7f-d48f34bebe0d.jsonl` (≈10.7 MB) | Every prompt, tool call and tool result for acceptance, correction, Renew follow-up, commits and push. Browser calls are in it: there's no separate browser log. |
| Large tool outputs saved aside | `~/.claude/projects/-Users-elieandraos-Desktop-Code-useOrbit/e30d46e6-266b-4abf-ab7f-d48f34bebe0d/tool-results/` | One Laravel log read too large to show inline. |
| Preceding session (context only) | `~/.claude/projects/-Users-elieandraos-Desktop-Code-useOrbit/ac297bbf-d217-4579-92da-da3319746272.jsonl` (≈4.2 MB, 18:29–20:36 UTC) | The owner's 12-stage code review of #646. It made no browser calls. A background full-suite run started in this session wrote its output under `/private/tmp/claude-501/-Users-elieandraos-Desktop-Code-useOrbit/ac297bbf-…/tasks/`, so task output paths don't follow the session id. |
| Session scratch files (temporary, may be cleared) | `/private/tmp/claude-501/-Users-elieandraos-Desktop-Code-useOrbit/e30d46e6-266b-4abf-ab7f-d48f34bebe0d/scratchpad/` | `dl/` (copies of downloaded exports), `reviewed.diff`, `committed.diff`, `full-suite.log`, issue comment drafts. |
| Downloaded exports | `~/Downloads/policies (5).xlsx`, `policies (6).xlsx`, `medical-application.pdf` | The real files the app produced. |
| GitHub records | useOrbit #646 [correction record](https://github.com/elieandraos/useOrbit/issues/646#issuecomment-7326243781), #649 [deferred sort findings](https://github.com/elieandraos/useOrbit/issues/649#issuecomment-7325849958), #651 [deferred related-page and export findings](https://github.com/elieandraos/useOrbit/issues/651#issuecomment-7325870410) | Owner-facing outcomes. |
| Commits | `core/policies-engine-rebuild`, `9d59c09a..95c02f79` (8 commits, `Refs #646`) | The corrections. |

**Not available:** no screenshots or GIFs were saved to disk. Screenshots went only to the agent, so nobody can view
them now, and the owner watched the browser live. The Chrome extension keeps no run log the agent can read. Network
and console reads only cover the period after they were first called.

## 2. Context

- **Project:** useOrbit, a Laravel 13 + Inertia v3 + Vue 3 broker app. #646 added Medical applications, which are
  recorded at Submitted or Pending approval and end in either *Mark as issued* or *Close application* (two reasons,
  optional note). Status is stored; applications have no policy number, dates or status.
- **Environment:** the local site `https://useorbit.test` with a seeded demo organisation. Chrome was already signed in
  as the seeded demo user, so the agent typed no credentials. The Laravel Boost MCP server gave read-only SQL access to
  the local MySQL database.
- **Tools used:** Claude in Chrome (`tabs_context_mcp`, `tabs_create_mcp`, `navigate`, `computer`, `find`, `form_input`,
  `get_page_text`, `read_page`, `javascript_tool`, `read_network_requests`, `read_console_messages`, `browser_batch`),
  Laravel Boost `database-query` / `database-schema` / `read-log-entries`, shell, and `gh`.
- **Pipeline position:** after the owner's code review of #646 and before #647. Concurrent MySQL verification was
  explicitly left for a later milestone-wide check.

## 3. The original instructions (owner, verbatim)

> We have completed the 12-stage owner-level code review of #646.
>
> Perform a structured browser acceptance test of Medical applications using the local development environment and
> seeded demo portfolio. I will observe the browser session.
>
> Cover:
> - Creating Submitted and Pending approval applications.
> - Editing applications and preserving their underwriting stage.
> - Switching between issued and application modes during creation.
> - Marking applications as issued, including quote prefilling, date calculation, confirmed amounts and validation errors.
> - Closing applications with both reasons, with and without a note.
> - Verifying available actions for each lifecycle stage.
> - Policy lists, status badges, filters, sorting and detail tabs.
> - Related client, agent and insurance company pages.
> - PDF and Excel exports.
> - Representative issued Medical and Motor regression scenarios.
>
> Verify actual persisted outcomes where relevant, not just success toasts.
>
> Use the browser rather than substituting automated PHP tests or direct API requests.
>
> Report passed scenarios, defects and UX observations separately. Do not modify implementation without my approval.
>
> Keep actual concurrent MySQL verification for the milestone-wide check.

## 4. Preflight and scenario discovery (recorded)

The owner gave coverage areas, not scenarios. The agent turned them into concrete steps from:

1. **The issue body** (`gh issue view 646`): acceptance criteria, rules (Medical only; neither ending is undoable;
   refusing a second ending; archived parties don't block) and the seeded scenario list.
2. **Environment checks:** `APP_URL`, how to sign in as the seeded user, and whether the built assets were newer than
   the last JS commit. *Later finding:* the Vite dev server was serving the page (the network log showed
   `useorbit.test:5173` module requests), so the build check didn't decide what the browser ran.
3. **Database state before acting:** `database-schema` and a read of every policy's stage, status, dates, figures and
   application columns. This showed that the seeded **Submitted** application had already been issued that day, during
   the review, so the agent created its own applications rather than assuming the seeded ones.
4. **Exploring the UI:** the create picker, mode switch, ⋯ menus, filter drawer and tabs were found by reading the page
   (`get_page_text`, `find`) as each was reached, not from a prepared list.

No written test plan or scenario matrix was produced before execution. The order followed the owner's list, with
regression last.

## 5. How the browser was driven (recorded)

- **Session start:** read the tab context, then worked in its own tab group (one tab, with extra tabs opened for the
  stale-action tests). All tabs were closed at the end.
- **Batching:** sequences of navigate, click, type, wait and screenshot ran through `browser_batch`. Totals by phase
  (from parsing the transcript):

  | Phase | Started (UTC) | Batches | Clicks | Screenshots | Navigations | DB queries |
  | --- | --- | --- | --- | --- | --- | --- |
  | 1. Acceptance | 20:41:53 | 78 | 123 | 54 | 32 | 19 |
  | 2. Correction + retest | 20:56:38 | 20 | 22 | 8 | 15 | — |
  | 3. Stale Renew reproduce + fix | 21:17:40 | 16 | 32 | 8 | 5 | 4 |
  | 4. Commits, push, records | 21:24:32 | 0 | 0 | 0 | 0 | 0 |

  Session-wide: 140 standalone browser calls and 550 actions inside batches.
- **Targeting:** `find` returned element refs for form fields and buttons. Menus and dropdown options were clicked by
  screenshot coordinates (scaled 0.5–0.7). Native `<select>`s (Day / Month / Year) were set with `form_input`, which
  fired the app's change handling. The automatic expiry date appeared, which confirmed that.
- **Reading state:** `get_page_text` for lists and detail pages; `javascript_tool` for values the text missed (select
  values, the footer message) and for **measurement** (rendered select width versus the canvas-measured width of the
  "Month" text).
- **Stale and concurrent actions:** simulated with two or three tabs on the same record. One tab opened a dialog and
  filled it; another tab completed a conflicting ending; then the first tab submitted. This was sequential, not truly
  concurrent, and was used only to check what the user sees.
- **Downloads:** Excel and PDF exports were triggered from the UI. The newest file in `~/Downloads` was copied to the
  scratchpad, the Excel parsed with the project's own PhpSpreadsheet (`php -r`), and the PDF read directly.
- **Network and console:** `read_network_requests` confirmed a refused submit (POST 302 → GET). `read_console_messages`
  checked for JS errors at the end of each phase.

## 6. How outcomes were verified (recorded)

| What was claimed | Evidence used |
| --- | --- |
| A create, edit, issue, close or renew happened | A read-only SQL query on the record: stage, status, number, dates, figures and the four `application_*` columns. Toasts were never accepted alone. |
| Switching modes didn't leak issued-only fields | The DB showed no policy number or dates on an application saved after typing them in issued mode |
| A refusal really refused | The DB unchanged (first ending kept, no duplicate renewal) plus the network trace |
| A list filter or sort is right | The page text compared with the expected rows from the earlier DB read |
| An export is right | The downloaded file's contents (row count, values, the filtered subset) |
| A layout fix worked | Measured pixels before (38 px available, 41 px needed) and after (45 px) |
| No server errors | Console errors per phase; the Laravel log, where the entries found were from earlier test runs |
| Behaviour comes from code, not chance | Source read after a symptom (e.g. `PolicyShowHeader.vue` mounting the dialogs only while open; `PolicySort` using a plain `orderBy`) |

## 7. Acceptance findings as reported to the owner

**Passed:** both application stages created; edits kept the stage; the mode switch saved cleanly; Mark as issued
(prefill from the edited quote, a year of cover, confirmed figures, required / duplicate / commission / date-order
validation); Close with both reasons, with and without a note; the actions offered per stage (Submitted / Pending:
Edit, Mark as issued, Close, Export PDF; Closed and Upcoming: Edit, Export PDF; Due: + Renew; Motor: no application
actions); the Closed / Pending / Submitted filters and the empty state; status sort; detail tabs; client, agent and
company Policies tabs; the Excel export (all rows, filtered rows); the PDF; regressions (direct issued Medical create,
Medical renew, Motor create and edit).

**Defects:** (1) a stale Issue or Close was refused, but its message vanished because the dialog unmounted when the
page reloaded; (2) applications come first when sorting by effective date ascending (MySQL nulls first); (3) no
tie-break in the sorts; (4) a static "Sorted by effective date · newest first" label; (5) "1 policies".

**UX observations:** 13 items, among them a clipped "Month", default-framework validation wording, the edit toast
wording, the "Ready to create." footer while errors showed, the History empty-state wording on applications,
type-wrong example numbers, the PDF leaving out the closed date and note, the Excel export leaving out the close
reason, and others.

**Inaccuracies in the agent's own report** (found later):
- It said closed applications "can't be reached from the client page". The client **History** tab shows them; the
  agent hadn't opened that tab. Found while drafting the #651 note, and corrected in the next report and the #651
  comment.
- It reported the PDF's UTC export time as a possible defect, then dropped it after checking the organisation had no
  timezone set.

## 8. Owner triage (owner decisions)

| Decision | Items |
| --- | --- |
| Fix now | Stale Issue/Close refusal visibility; singular counts; clipped Month; expiry wording; application edit toast; create footer with errors; History empty state; type-appropriate placeholders |
| Check against convention, no new validation design | Field errors that persist until resubmit: the agent found every dialog clears errors only when closing, so nothing changed |
| Record in #649 | Effective-date null ordering, tie-breaks, sort description |
| Record in #651 | Related-page application visibility, PDF closure info, zero-discount display, Excel close reason |
| Leave unchanged | Mode-switch clearing, how an issued policy shows its application origin, list-menu lifecycle actions |
| Follow-up after the first correction review | Reproduce the possible **stale Renew** problem the agent had flagged as unverified; fix it the same way if confirmed; no shared dialog abstraction |
| Full regression | The agent asked; the owner chose to run the full suite |

Other human input: the owner watched live, approved each gate (implementation review, commit plan, push), and
authorised the GitHub comments by asking for them.

## 9. Correction cycle and retesting (recorded)

1. **Implementation** went through `implement-it` with stack companions loaded and the project's `.ai/rules` read.
   The fixes were small and targeted (shared validation message, controller toast, Vue copy, a placeholder helper,
   dialog width, dialog mount condition).
2. **Automated verification:** targeted Pest 446 passed; full `composer test` 2,538 passed, 2 skipped (≈18 s); Pint,
   Prettier, ESLint, vue-tsc and the production build passed.
3. **Independent review** (`review-it`): clean, plus a clean scoped re-review after the Renew fix.
4. **Browser retest of each fix**, on the affected scenario, with DB checks:
   - Stale Issue and Close: three tabs on one Pending approval application. Each stale dialog now showed the server's
     message ("…has been closed, so it can't be marked as issued." / "…has already been closed."), and the DB kept
     the first closure.
   - Expiry wording, toast, History wording (open and closed), singular counts on four page types, MOT/MED
     placeholders, footer text: each seen in the UI.
   - Month: measured.
5. **Stale Renew:** reproduced first on an existing policy (POL-TEAITU): POST 302, the dialog gone, no message, one
   renewal in the DB. The one-line mount fix used for Issue/Close couldn't apply as-is, because the reloaded page no
   longer offers a renewal and the dialog needs one. The agent kept the offer the dialog opened with, inside the same
   component. **No renewable seeded policy was left** (each remaining due policy had an archived party), so the agent
   created a UAT policy already due for renewal through the UI and re-ran: the refusal showed, the DB kept one renewal,
   and Cancel and the menu behaved. A hot-reload console error, logged on the earlier page while edits landed one at a
   time, was identified as transient by its timestamp and URL.
6. **Delivery:** 8 commits; the committed range was compared byte-for-byte with the reviewed diff
   (`cmp`, SHA-1 `5bd68e7e…`); trailer checks per commit and over the range; normal push; reachability confirmed.
   The agent noticed that three subjects had lost their approved quotation marks and rebuilt the unpushed commits
   before pushing.

## 10. Interpretation: observations relevant to a possible `click-it`

These are the agent's readings, offered for `lab-it` to test. They aren't findings about existing skills.

- **Preflight checks of data and environment mattered.** Reading the DB before acting caught a seeded scenario that
  had already been changed. Checking build freshness turned out not to matter, because a dev server was serving the
  page. A skill might need to establish *what the browser actually runs* and *what state the fixtures are in*.
- **Saved-data assertions carried most of the evidence.** Most "passed" claims rest on SQL reads, not the UI. The
  owner asked for this explicitly; whether a skill should require it by default is an open question.
- **Multi-tab stale actions are a cheap, high-value probe.** They found the main defect, and later a second instance
  (Renew), which came from a suspicion the agent raised but hadn't checked.
- **Coverage drifted by tab and page.** The one false negative came from a tab that was never opened. The agent drew
  no explicit coverage matrix (scenario × page × state) before or after.
- **Exports need file-level inspection.** The real content (missing close reason, 0.00 discount) only showed when the
  downloaded files were parsed.
- **Measuring beat eyeballing for layout.** The clipped-label fix was sized from measured widths, not guessed.
- **The three-way report shape (passed / defects / UX) made owner triage quick.** The owner's triage reorganised
  findings into fix / record elsewhere / leave alone; the report didn't anticipate that shape.
- **Testing changed demo data.** Seeded records were closed, renewed and edited, and UAT records added. The agent
  disclosed this but didn't restore it. Cleanup and fixture ownership are unresolved.
- **Ordinary skill boundaries came up:** fixes went through `implement-it` and review through `review-it`. Acceptance
  testing itself had no owning skill and no defined handoff into triage.

## 11. Limitations and manual interventions

- **Interventions:** none in the browser by the owner. The agent created test data (applications, policies,
  renewals) and closed or renewed seeded records. When a client search didn't match, the agent picked another client.
  One `gh` comment hit a TLS timeout; the agent checked for a duplicate and retried. Two failed command forms were
  corrected (an un-split zsh file list; an absent `timeout` binary was known and avoided).
- **Tool limits seen:** a `javascript_tool` call was blocked for reading `location.href` with a query string; toasts
  were sometimes missed between waits and screenshots; coordinate clicks depend on viewport size, which changed once
  mid-session (753 → 809 px).
- **Coverage limits:** mobile layouts and dark mode weren't tested; Family members and Corporate employees were only
  shallowly exercised; archived-party endings weren't exercised in the browser; real database concurrency was out of
  scope by instruction; there was no accessibility or keyboard-only pass.
- **Evidence limits:** no saved screenshots or recordings; timestamps come from the transcript as recorded; the tool
  counts come from a transcript-parsing script and may slightly misattribute calls at phase boundaries.

## 12. Questions for a `lab-it` investigation

- Is browser acceptance a distinct capability (a skill), or a mode of `review-it` / `implement-it`'s verification?
- What should it own: scenario derivation, fixture preflight, execution, evidence capture, the findings report? And
  where does triage hand off (to `plan-it` for deferred findings, to `implement-it` for fixes)?
- Which verification standard should be the default (saved-data checks, file-level export checks, measurement)?
- How should test-data mutation and restoration be governed in a shared demo environment?
- What durable evidence should a run leave (screenshots, GIFs, coverage matrix) given the transcript is the only
  record today?

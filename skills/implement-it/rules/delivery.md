# Delivery

## Principle

> Delivery moves approved, verified commits to the remote branch readiness selected, closes the issue
> only on the human's decision, and reports what that changes for the rest of the milestone. Each
> mutation is validated by reading the result back from the source of truth, never from an exit code.

Each operation below starts from the current Git and GitHub state and the evidence in the session
(`rules/evidence.md`). It establishes what it needs, renews only what cannot be established, and never
assumes an authorization that was not given.

## Reading GitHub state

Decisions rest on authoritative reads:

- **One issue** — read it by number: `gh issue view <n> --json state,closed,body,title,milestone`.
- **A milestone's issues** — list them through the REST API, which reflects state immediately:
  `gh api 'repos/{owner}/{repo}/issues?milestone=<milestone number>&state=all' --paginate`, with the
  milestone number from `gh api 'repos/{owner}/{repo}/milestones?state=all'`. REST lists pull requests as
  issues: drop every item that has a `pull_request` key. Milestone counters count pull requests too, so
  never use them as an issue count.
- `gh issue list` and other search-backed listings can lag behind recent changes — a just-closed issue can
  still show as open. Use them for discovery only, never to decide readiness, closure or completion.

## Push

Push once commits exist for approved content, or when the human asks for commits to be pushed.

1. **Target.** The branch readiness selected (`rules/readiness.md`); for an authorized delivery
   correction, the open PR's branch.
2. **Unpushed range.** `git fetch origin <branch>`, then `git log origin/<branch>..HEAD --oneline` (for a
   new branch, every commit since its base). Empty means nothing to push.
3. **Range trailer check**, one commit at a time, before anything leaves the repository:

   ```
   for sha in $(git log origin/<branch>..HEAD --format=%H); do
     echo "$sha"; git log -1 --format=%B "$sha" | git interpret-trailers --parse
   done
   ```

   Each commit must show exactly the project's convention (`shared/project-policy.md`'s "Commit and PR
   attribution"); quote the command and result. When no convention is settled and a commit carries a
   trailer, ask before pushing: keep it or remove it. A violation is corrected before pushing through
   `rules/history-repair.md` — only for commits on no remote ref, preserving the tree and the author.
   Repeat the check and report the old and new hashes (`<old> → <new>`). A violation on any remote ref is
   reported, never rewritten without the human's explicit authorization.
4. **Authorization.** The push needs an authorization that covers this content and branch: the
   implementation approval (`rules/approval.md`) or the human's explicit request to push these commits.
   Confirm it still applies by identity immediately before pushing. When verification or review for these
   commits is not established in the session, say so and never claim it.
5. **Push** plainly (`git push origin <branch>`; `-u` for a new branch). Never `--force` or an equivalent.
   A rejected push is a problem to report, not to override.
6. **Validate against the remote**: `git ls-remote origin refs/heads/<branch>` must name the local `HEAD`
   (or a descendant of it), and `git fetch origin <branch> && git log origin/<branch>..HEAD --oneline`
   must be empty.

Pushing is not a reason to run a test, and it does not create, review or merge a PR or start a release.
When the same request also asks for a PR, do this skill's part (the push, and the closure if asked), then
load `ship-it` for the PR: it decides whether the PR is ready and creates it. Never create it, or hold it
back, from here.

## Closure

### Ask first

Once an issue's approved commits are validated on the remote, ask whether to close it — unless the human
already decided: an explicit request to close it ("close #46") is the decision; a decline stands
(`rules/evidence.md`'s "Human decisions persist"), and a later "continue" or compaction does not reopen it.
Never close on a green build, and never ask before the commits are on the remote. Only an answer that
addresses closing decides it: a general reply ("go ahead", "your call", "go with your recommendation") to a
question that bundled closure with other choices does not — settle the other choices, then ask about closure
on its own.

Closing before the milestone's PR exists is intended: closure records that the issue's work is done and
delivered to its branch. When an issue's own criteria cannot be satisfied at this boundary (one that needs
CI on a PR, say), state that before asking to close; whether to close with the gap disclosed, defer the
criterion, or send the issue back to `plan-it` is the human's call.

### Closing

When the decision is to close, run no test for it: closing records the evidence there is, and never
gathers more.

1. Confirm the issue's commits are on the remote (`git ls-remote` / `git merge-base --is-ancestor <sha>
   origin/<branch>`), whether this session pushed them or not.
2. Update the body: check every task that is done, and only those; explain a deferred or trimmed task in
   the comment instead.
3. Write the closing comment to its purpose in `shared/writing.md`: implementation outcomes and
   verification, not a transcript. State the verification evidence as it actually exists — what ran, at
   which commit or identity, reused or fresh — and, when none exists in this session, say that instead of
   running tests or restating an earlier claim. Include the delivered commit SHAs and the discoveries a
   future maintainer would otherwise have to reconstruct.
4. `gh issue edit <n> --body-file <file>`, `gh issue comment <n> --body-file <file>`, `gh issue close <n>`.
5. Validate by reading back: `state` is `CLOSED`, the checked-task count matches the tasks done, and the
   comment is present.

Report the validated result in one line with a link; don't reprint the body or comment.

## Consequences for other issues

Before closing, compare what was delivered with the issues it touches: open issues that depend on it,
issues whose text the delivered work makes stale (an assumption it no longer holds, a deferred follow-up,
a decision made here that they must know), and an earlier closed issue whose recorded outcome this work
now contradicts.

- Report each consequence concisely: the issue, what changed, what it means for that issue.
- Update another issue only when the human authorized it — a request to update affected issues covers it;
  otherwise ask. Write a cross-issue technical note to its purpose in `shared/writing.md`: a short
  comment, or a body correction when its stated assumption is now false. Never expand its scope. A
  retrospective correction to a closed issue's record is made only when the inaccuracy would mislead.
  Read the issue back to validate.
- Look only at the issues this work touches; don't sweep the milestone for unrelated context.

## What's next

After a validated closure, or when the human asks what's next:

1. Read the milestone's issues through REST (above) and each open issue's dependencies.
2. Classify: **newly ready** (its last open dependency just closed), **already ready**, and **blocked**,
   with what each blocked issue still waits on. An issue with no dependency is ready.
3. Recommend the next execution shape the evidence supports — normally one ready issue with a short
   reason (it unblocks the most, or continues the same context), or a concurrent subset only when the
   issues are independent enough that it materially helps, saying why it is safe. When the choice is a
   genuine judgment call, present the options.
4. When nothing is ready, distinguish: **zero open issues** — recommend `ship-it`'s next capability
   the project's policy (`shared/project-policy.md`) puts here, normally the milestone's PR readiness;
   **open issues all blocked** — report the blockers; the milestone is not done. A Backlog or hotfix
   issue has no milestone graph to recompute: recommend what policy puts after it, such as a PR through
   `ship-it` or nothing further.

A recommendation is not authorization. This pass ends here: never start the next issue in the same pass,
even on an immediate answer; that is a new `implement-it` pass with its own authorization.

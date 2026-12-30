# History Repair

## When to consult this file

When a commit that already exists must change: a trailer check fails (after a commit, `rules/commits.md`;
or the range check before push, `rules/delivery.md`), or a correction belongs in an existing local commit.

> Only unpublished history is rewritten, and a rewrite keeps the content and the author of what it does
> not correct. A published commit is reported, never rewritten without the human's explicit authorization.

## Confirm the commits are unpublished

A commit is rewritten only once `git branch -r --contains <sha>` prints nothing for it, confirming it is on
no remote ref. Rewriting a commit rewrites every commit after it: confirm this for each one from the commit
being corrected to `HEAD`. A commit on any remote ref is reported, with what is wrong, and rewritten only
with the human's explicit authorization.

## The message of the last commit

With nothing staged (`git diff --cached --quiet`), amend with a freshly written message, never by editing
the flagged text. The amend must preserve the tree and the author: `git rev-parse <sha>^{tree}` and
`git log -1 --format=%an%n%ae <sha>` give the same output for the old and the new commit. Run the trailer
check that failed again, and report the old and new hashes (`<old> → <new>`).

## An earlier commit, or a change to content

1. `git reset --mixed <parent of the owning commit>`: commits are undone, the index returns to the parent,
   and the working tree — the correction and any pre-existing work included — is untouched. If the index
   held pre-existing staged work, stop and ask first: this would unstage it.
2. Rebuild the commits from the commit context, staging only their content (`rules/commits.md`'s
   "Building the commits"), with the correction in its owning commit. If the correction cannot be
   separated from other changes in a hunk, or two candidate edits are identical so the diff cannot tell
   which is the correction, stop and ask rather than guess.
3. Run the trailer check after each commit. Keep each commit's author, its place in the order and its
   `Refs` line. Then compare each rebuilt commit's tree with the one it replaces, in order
   (`git rev-parse <old>^{tree} <new>^{tree}`):
   - **Every tree unchanged** — the rebuild only rewrote messages. Each commit holds the same content on
     the same parent content, so whatever verification and review the commits had still applies, under the
     conditions it was obtained under (`rules/evidence.md`), and nothing is run again. What they lacked is
     still lacking: a commit never verified is still unverified, and is reported as such.
   - **Any tree changed** — the rebuild corrected content. Verify each rebuilt commit with the full suite
     in a temporary worktree, except one whose tree already passed it.
4. Confirm the final tree equals the tree the repair started from — for a content correction, the
   corrected, re-verified and re-reviewed identity — and that the status shows only the pre-existing work.
   Report the old and new hashes.

A correction that changes content is a change to approved content: renew evidence and approval for it
first (`rules/evidence.md`).

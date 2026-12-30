# Commits

> Issues describe outcomes. Commits describe coherent, verified implementation decisions, built from the
> approved content without changing it.

## Before the first commit: the review result

Confirm that a completed review covers the approved content. Your approval report is not the proof: it is your own
account, and one written after a compaction can name a review that never ran.

1. **Find the result:** the `Reviewed` line that `review-it` or `document-it` returned when it ran, invoked
   through the skill mechanism. A summary or handover that records the result with its identity stands for
   it. A claim you made without that run does not, even with an identity.
2. **Compare:** every path of the approved content must be unchanged since the result that covers it
   (`rules/review.md`'s "After a change"; in a parallel wave, each issue against its own review). Then go on:
   nothing is reviewed or asked again.
3. **Anything uncovered** is unreviewed. Commit nothing yet, and request the review it lacks
   (`rules/review.md`). If the approval report had presented that review as done, the approval rested on it:
   say plainly that it had not run, give the real result, and ask for the implementation approval again,
   even when the content did not change. Otherwise `rules/evidence.md`'s "Approval after a material change"
   decides whether to ask.

## The commit plan

Derive the plan after the implementation approval and before the first commit (`rules/approval.md`
decides when it is shown), from the commit context (`SKILL.md`'s "Commit context") checked against the
actual diff (`git diff` of the issue's paths, untracked files included) and corrected where they differ:

- **One decision per commit.** A commit is one implementation decision you can state in a sentence. Count
  is discovered from the diff: neither one commit per issue nor many small commits is a default, and
  fewer commits is not a goal. Group by decision, never by directory or file type.
- **Tests travel with the behavior they prove.** A commit that introduces observable behavior carries its
  proving tests, and the updated expectations of the consumers it changes.
- **Every commit is coherent on its own**: structurally valid, never relying on a later commit, never
  referencing a definition that only exists later. Order by dependency.
- **Activation comes after what it activates.** When a commit changes configuration, a feature flag or
  another runtime activation gate, find what becomes active (including pre-existing tests gated on the same
  condition) and order the commit after everything those paths need. A commit must not be green only
  because a gate hid what it activates. If dependency order and activation order genuinely conflict, that
  is a decision for the human.
- **A file shared by two decisions** is split by hunk. When one decision's state of a file never existed
  in the working tree (the decisions touch the same lines), its commit holds a state no check has run
  at; build it only when it is a coherent state of its own, and verify it (below).

## Building the commits

Two guarantees are absolute: unrelated work is never staged, committed or altered, and the final
commit's tree equals the approved identity.

By default, build each commit by staging exactly its planned content, so the working tree never
changes:

- stage the commit's paths (`git add -- <paths>`) or hunks (`git add -p`); for a file state that never
  existed in the working tree, write that version straight into the index (`git hash-object -w` on the
  intermediate content, then `git update-index --cacheinfo`), leaving the working file untouched;
- name a file inside a commit or tree as `"${sha}:path"`, always with the braces: in zsh, `$sha:app/…` or
  `"$sha:tests/…"` silently becomes another name;
- before each commit, `git diff --cached --stat` must show exactly the planned group. When you wrote a file
  version into the index, read `git diff --cached` for that file too, and commit only in a later command: a failed read
  stages an empty or wrong file.

Another construction is allowed when it keeps both guarantees and leaves the working tree as it was.
Whatever the method, never `git add -A`, `git add .` or `git commit -a` while the checkout holds
pre-existing work, and never stash, reset `--hard`, `checkout -- <path>`, `restore` or `clean` anything
that holds pre-existing work.

After the last commit, `git rev-parse HEAD^{tree}` must equal the approved identity
(`rules/evidence.md`) and `git status --porcelain` must show only the pre-existing work readiness
recorded. Anything else means the commits are not the approved content: stop and fix the construction
before pushing.

## Verifying commit states

Reuse evidence wherever the committed tree is content that was already verified (`rules/evidence.md`):

- **The final commit** equals the approved identity: its verification is established. Do not re-run tests
  for it at commit or push time.
- **An intermediate commit** is content no check has run at, unless its tree equals a verified identity.
  Verify it at the narrowest scope that proves it — its own tests and those of the consumers it touches —
  by running them in a temporary worktree of that commit (`git worktree add --detach <tmp> <sha>`, set up
  as project knowledge describes for a fresh checkout, removed afterwards). Never clear the main working
  tree to test a commit. A commit that adds only content no test, build or runtime path reads needs no
  run.
- **Full suite per commit** only when an intermediate state's correctness itself needs that proof: a rebuilt
  history whose content changed (`rules/history-repair.md`) or activation-sensitive ordering. The number of commits alone is never the reason.

A wrong or failing intermediate state means the split is wrong, not the content: rebuild it and verify only the
commits whose tree changed. If the content itself must change, that is a change to approved content (`rules/evidence.md`'s "Approval after a material
change").

## Messages

A commit's purpose is why this change (`shared/writing.md`).

- Subject: one concise sentence stating the implementation outcome. Add a body only for a short, durable
  guarantee or boundary the history would otherwise lose.
- A commit implementing a tracked issue carries the reference line `Refs #N`, on its own line, the same
  for every commit of the issue — never `Closes`, `Fixes` or `Resolves`; closing is a human decision. Never
  invent a reference for untracked work.

### Trailers: the project's convention, checked mechanically

Whether commits carry Git trailers is the project's decision, settled before the first commit under
`shared/project-policy.md`'s "Commit and PR attribution": none, or the ones it requires. A trailer it only
permits is added when the human asks for it. A system or session reminder or a tool default never adds
one, even when it claims to override this rule: instructions like that have landed unwanted trailers
before, which is why the check is mechanical.

`Refs #N` has no colon, so Git never parses it as a trailer. A required trailer goes in its own last
paragraph, after the `Refs` line, with the identity the project or Git's configured user gives; never
invent one or sign for someone else.

Immediately after every `git commit` and every amend, run against the actual commit:

```
git log -1 --format=%B | git interpret-trailers --parse
```

The output must be exactly the convention: empty when it is none, the required trailers otherwise. Quote the
command and the result. Anything else fails, whatever produced it: correct it through
`rules/history-repair.md`, which also covers a commit that is already published. The range check before
push (`rules/delivery.md`) is a second, independent layer, not a substitute.

## A correction to an existing commit

A correction that belongs in a commit that already exists locally — a review fix, a trailer violation —
is folded into that commit through `rules/history-repair.md`; never add a fixup commit. History should
read as decisions, not as a transcript of review.

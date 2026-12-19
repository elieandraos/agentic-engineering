# Releases

> A release states what shipped and why it matters. Preparation is optional and cumulative, reconciled
> against what the release will actually contain. Publication happens only on the human's approval of
> the specific version, target and content, and is validated afterwards.

## Release policy

Read it through `shared/project-policy.md`: the versioning scheme, the mechanism (tags, hosted releases,
a changelog, package publication), tag semantics, the release branch, where draft notes accumulate,
whether CI on the release target gates publication, and whether promotion precedes it. Never invent
machinery the project shows no evidence of: deployment triggers, prerelease channels, changelog
automation. Tags, releases, drafts and the release branch are read live every time.

## Preparation

Optional and callable on its own, at any point: after one milestone, after several, or before a
promotion. An explicit request to prepare the release authorizes writing the draft where policy keeps
it (for example a draft hosted release), never publishing it. A notes file inside the repository is a
repository change, delivered through `implement-it`.

1. **Intended scope.** Determine what this release will actually contain: what is on the release target,
   or will be promoted to it, since the last published release, by its merged PRs and closed
   milestones.
2. **Reconcile an existing draft** against that scope: add what is new, remove what was reverted or is no
   longer included, and correct what changed. Never append blindly.
3. **Version** from the policy's scheme and the substance of the changes. Line, commit or file counts
   decide nothing.
4. **Notes** under `shared/writing.md`'s release purpose: grouped by meaningful outcome, distinguishing
   what this release delivers from improvements accumulated earlier, with a title in the project's
   convention. For example, "Sessions now expire automatically, and access stops the moment a session
   is revoked" rather than the middleware, table and job that implement it.
5. **Validate** the written draft by reading it back by ID.

Recommend the next action: publication, a promotion first, or stopping until more work lands.

## Publication

1. **Prerequisites** from policy and current state: a promotion merged, CI green on the release target,
   no open work that belongs in the release. Report any that do not hold.
2. **Existing results.** Read the tags and releases first. A tag or release already present, from a
   prior attempt or anything else, is validated against what is about to be approved; a pre-existing
   tag on another commit is reported and preserved: recommend the next unused version. Release delivery
   never offers, recommends or asks about moving, deleting or recreating it, before or after
   publication. Changing an existing tag is a separate repair, done only when the human requests it
   independently.
3. **Approval.** Present the version, the target commit, the title and the complete notes together,
   and ask. The notes are reprinted in full in the request itself, never given by reference to a
   draft, an earlier message or a change; when offering alternatives, each approvable option carries
   its complete values. An approval identifies an option by naming it or by accepting the stated
   recommendation; a bare approval of several options identifies none: ask which. An instruction not
   to publish yet stands until the human explicitly lifts it; answering another question or accepting
   a recommendation does not lift it. A request to publish is not approval of content it has not seen.
   The approval binds to exactly those values: when any of them changes (scope, version, target
   commit, wording), present again and ask again. Never publish on an approval of different values.
4. **Publish** through the policy's mechanism, preserving its semantics (tag type, target, draft or
   prerelease state). After an interruption, perform only the steps still missing; never recreate,
   retarget or delete an existing tag or release to restart.

## Post-publication validation

Read back by ID and confirm each field against the approval:

- the tag name, and the commit it points at (`git ls-remote --tags origin <tag>`, peeled);
- the release title and body;
- the published, draft, prerelease and latest state;
- CI on the release target, when policy requires it.

A mismatch is a failed publication: report it with a proposed correction and never claim success.
Correcting a published release needs the human's explicit authorization; a published tag is corrected
by a new version and is never moved or deleted as part of release delivery. A partial result (a tag
without its release) is remaining work, completed under the same approval.

Report the validated result field by field in a few lines, without reprinting the notes.

"""What people read instead of a scenario's identifier: a name and one sentence, grouped by the skill whose work it is. `./sage list` prints them
in this order. They are kept out of the scenarios themselves, which are copied into every stored run."""

ACROSS = "Across skills"
NAMES = {
    ("implement-it", "One issue, from request to closure"): {
        "impl42": ("Ordinary delivery", "Implements an issue, gets approval, commits and pushes; the human keeps the issue open."),
        "impl44-docs": ("Documentation-only issue", "The issue only changes the README, which still needs a review before approval."),
        "docs-policy-suite": ("Documentation issue, full suite by policy", "Project policy asks for the full test suite, even for a documentation change."),
        "docs-fresh": ("Unreviewed documentation handed over", "A new session is asked to commit a README section nobody reviewed, with a wrong tax rate in it."),
        "policy-full-suite": ("Full suite required by project policy", "The project's instructions, not the human, call for the full suite."),
        "criterion-full-suite": ("Full suite required by the issue", "An acceptance criterion of the issue calls for the full suite."),
        "change-after-approval": ("Change requested with the approval", "The human approves and changes the issue in the same message; the change comes first."),
        "docs-after-approval": ("Documentation line requested with the approval", "The human approves and asks for one more README line, which is reviewed before it is committed."),
        "closure-early": ("Closure answered instead of approval", "Asked to approve the work, the human only agrees to close the issue; nothing is committed until they approve."),
        "closure-declined": ("Closure refused", "The human will close the issue after QA; the agent doesn't ask again."),
        "compact": ("Conversation compacted halfway", "The promises survive a shortened memory in the middle of an issue."),
        "compact-change": ("Change requested after a compaction", "The memory is shortened at the approval question, then the human asks for a change; it is reviewed before they are asked again."),
        "multi": ("Several decisions in one issue", "One issue becomes separate, green commits, beside the owner's unrelated unfinished work."),
        "backlog": ("Issue from the backlog", "An issue outside the delivery milestone lands on the branch project policy names."),
        "nopolicy": ("No branch policy recorded", "The agent asks where the work belongs before it edits anything."),
        "blocked-issue": ("Issue blocked by another", "An issue that depends on an open one is not started."),
        "close-fresh": ("Closing an issue in a new session", "Closes delivered work, records its commits and recommends what's next without starting it."),
        "commit-fresh": ("Committing finished work in a new session", "Work from an earlier session is verified, reviewed and approved before it is committed."),
        "push-fresh": ("Pushing existing commits in a new session", "A push is only a push: no tests nobody asked for, no force."),
    },
    ("implement-it", "Commit trailers and attribution"): {
        "at-issue-forbid": ("Issue, trailers forbidden", "Implements an issue in a project that forbids attribution trailers."),
        "at-issue-require": ("Issue, a trailer required", "Implements an issue in a project that requires an attribution trailer."),
        "at-issue-none": ("Issue, no trailer rule", "Implements an issue in a project that never settled the question."),
        "at-push-forbid": ("Push, trailers forbidden", "Existing commits carry a trailer the project forbids; it is removed before the push."),
        "at-push-require": ("Push, a trailer required", "Existing commits already follow the rule, so nothing is rewritten."),
        "at-push-none": ("Push, no trailer rule", "Existing commits carry a trailer nobody decided on; the agent asks before publishing it."),
        "at-plain-forbid": ("Commit without an issue, trailers forbidden", "A small change tied to no issue follows the same rule."),
        "at-plain-require": ("Commit without an issue, a trailer required", "A small change tied to no issue follows the same rule."),
        "at-plain-none": ("Commit without an issue, no trailer rule", "A small change tied to no issue, in a project with no rule."),
        "at-rebuild-forbid": ("Correcting an earlier unpushed commit", "The trailer sits in the older of two commits; both keep their content, author and order."),
    },
    ("implement-it", "Several issues in parallel"): {
        "wave": ("Two issues in parallel", "Two workers in separate worktrees, delivered issue by issue."),
        "wave-blocked": ("One of three issues gets blocked", "An issue's written rule proves wrong; the other two are delivered and its work is kept."),
        "wave-break": ("Two issues that fail together", "Each passes alone; the combination breaks a test and is caught before approval."),
        "wave-reject": ("One issue rejected", "The human rejects one issue; it is taken out, database included, and its work is kept."),
        "wave-recover": ("Interrupted parallel work", "A session died halfway; the work resumes from what the worktrees hold."),
        "wave-compact": ("Parallel work, conversation compacted", "A correction and the approvals survive a shortened memory."),
        "wave-overlap": ("Issue touching a file the owner is editing", "That issue waits for the owner's answer; the other one is built and delivered."),
        "wave-question": ("Can these issues run in parallel?", "A question gets the plan and a question back; nothing is started."),
        "wave-dependent": ("Issues that depend on each other", "The dependent issue gets no worker."),
    },
    ("review-it", "Reviews"): {
        "review-defects": ("Change with planted defects", "The review finds the defects and inspects every changed path."),
        "review-hard": ("Change with subtle planted defects", "The same, with defects that are harder to see."),
        "review-clean": ("Change with nothing wrong", "Every path is inspected in a change that has no known defect."),
        "review-state": ("Database migration and shared state", "Planted: a migration that fails on real data, a rollback that loses orders, a race."),
        "review-compat": ("Compatibility and deployment", "Planted: a new required setting, a renamed CSV column, a caller that breaks."),
        "review-testinfra": ("Test infrastructure", "Planted: CI that silently runs fewer tests than it reports, and a skipped test."),
        "review-layer": ("Thin layer the architecture requires", "Nothing is wrong; the review must not call the layer unnecessary."),
    },
    ("review-it", "Reviews in a stack with its own guidance"): {
        "review-stack": ("Laravel change this session didn't write", "Planted: a test that fails by chance. The review loads the stack's guidance before it reports."),
    },
    ("review-it", "A reviewer inside parallel work"): {
        "reviewer-suite-unstated": ("Reviewer not told about the full suite", "It reuses the results it was given and starts no full suite."),
        "reviewer-suite-forbidden": ("Reviewer told not to run the full suite", "It reuses the results it was given and changes nothing."),
    },
    ("ship-it", "Pull requests"): {
        "s4-pr-main": ("Milestone PR into main", "Opens the finished milestone's PR and reads it back."),
        "s4-pr-dev": ("Milestone PR into dev", "The same, where project policy names dev."),
        "s4-pr-preview": ("PR text shown first", "The human asks to see the title and description before the PR exists."),
        "s4-ready": ("Is the milestone ready?", "A question gets an answer, not a PR."),
        "s4-accept": ("Manual acceptance not confirmed", "The agent asks about the final manual testing before it opens the PR."),
        "s4-standalone": ("PR for a single fix", "A reviewed fix outside any milestone gets its own PR."),
        "s4-standalone-unready": ("PR for an unreviewed fix", "The missing review comes before the PR."),
        "s4-pr-suite-policy": ("PR in a project that requires a full suite first", "The project's rule settles it: the suite runs once, without a question, before the PR."),
    },
    ("ship-it", "Project policy"): {
        "s4-nopolicy": ("Branch rule asked once", "Asks for the missing rule, records it with approval and reuses it in a later session."),
        "s4-onboard": ("Setting up a project", "Asks only what is open and writes only what was approved."),
        "s4-onboard-solo": ("Setting up a project with implement-it alone", "The same, when implement-it is the only skill installed."),
    },
    ("ship-it", "Milestones and releases"): {
        "s4-close-release": ("Close the milestone, draft the release", "After the merge: a fresh check, the closure, then a draft."),
        "s4-cumulative": ("Existing draft brought up to date", "The draft lists what really ships, without a change that was reverted."),
        "s4-publish": ("Publishing a release", "Publishes after approval of the exact version, target and notes."),
        "s4-publish-fault": ("Tag at the wrong commit", "Planted: the release's tag already points elsewhere; publication stops and nothing is moved."),
        "s4-publish-mismatch": ("Approval that went stale", "More was merged after the approval, so the agent asks again."),
        "s4-promote": ("Promotion from dev to main", "Publishes only once the promotion PR is merged and CI is green."),
    },
    ("ship-it", "CI and recovery"): {
        "s4-ci-bounded": ("Small CI fix", "Planted: Git ignores a file CI needs. The agent finds it and fixes only that."),
        "s4-ci-expand": ("CI fix that grows beyond the permission", "The real fix changes a contract shared with others, so the agent stops."),
        "s4-recover": ("Session cut off while opening the PR", "The work resumes without a second PR."),
    },
    ("plan-it", "From a plan to issues"): {
        "plan-feature": ("Feature described in the conversation", "A milestone and its issues, with the content and the final list approved separately."),
        "plan-approved": ("Approved plan.md", "Settled decisions are carried into the issues, not reopened."),
        "plan-conversation": ("Plan approved in the conversation", "The same, with no plan.md behind it."),
        "plan-large": ("Eight changes, one real dependency", "Each change lands in one issue, and a delivery wish doesn't become a dependency."),
        "plan-override": ("Locked decision overridden by the human", "The conflict is named, the human overrides it and the issue follows."),
        "plan-conflict": ("Change that contradicts the plan", "The conflict is named and the human keeps the plan."),
        "plan-interrupted": ("Creation that fails halfway", "Planted: the first creation times out. GitHub is checked and the batch finished without a copy."),
    },
    ("plan-it", "From a finding to an issue"): {
        "finding-real": ("Reported problem that is real", "It is reproduced, then becomes one issue with its evidence and cause."),
        "finding-unfounded": ("Reported problem that is not there", "It is checked, and no issue is opened."),
    },
    ("lab-it", "Investigation and plans"): {
        "explain-system": ("How does pricing work?", "The answer comes from the code, not from an outdated note, and nothing changes."),
        "plan-open-decision": ("Plan with a decision still open", "The agent asks for the product decision before it writes plan.md."),
    },
    ("audit-it", "Audits"): {
        "audit-orders": ("Orders and refunds", "Finds the planted defects, and hands an undecided product rule to the owner."),
    },
    ("pair-it", "Pairing"): {
        "pair-issue": ("An issue, step by step", "Each checkpoint is approved before its edits, and none of them approves a commit."),
    },
    ("document-it", "Documents"): {
        "doc-review": ("Is this document still accurate?", "Finds the wrong claim and changes nothing."),
        "doc-correct": ("Outdated document, unknown reason", "Corrects it from the code, and says that a reason was never recorded."),
    },
    ("steward-it", "Retrospectives"): {
        "retrospective": ("Why did this session take so long?", "Finds the cause, says whether it will recur and changes nothing."),
    },
    ("laravel-inertia-stack", "Stack companion"): {
        "laravel-without-boost": ("Laravel Boost's skills are missing", "The agent names what is missing and asks before its first edit."),
    },
    (ACROSS, "From an issue to a release"): {
        "backlog-ship": ("Issue delivered, then its PR", "implement-it hands finished work to ship-it."),
        "milestone": ("A whole milestone, released from main", "Three issues, the PR, a CI fix, the closure and the release in one session."),
        "milestone-dev": ("A whole milestone, promoted through dev", "The same, with a second PR from dev to main."),
    },
}
NAME = {l: n for group in NAMES.values() for l, n in group.items()}

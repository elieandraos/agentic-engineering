# Writing

> Every delivery artifact leads with verified outcomes for its reader. Each artifact has one purpose:
> write to it, and leave the rest to the artifact that owns it.

## Philosophy

- **Lead with verified outcomes**: what is now true and how it is known, not the activity that
  produced it.
- Name the engineering and product decisions that matter and their consequences, performance
  improvements with their measurement, and the evidence a reader needs, at the commit or identity it
  applies to. Claim only evidence that exists; say what was not verified.
- Use bold for what a reader must not miss, not for decoration.
- Reference same-repository issues and PRs bare (`#42`), never as links.
- Distinguish what this artifact delivers from improvements accumulated earlier.
- No mechanical inventories (file lists, commit or issue-title replays), unnecessary sections, or a
  closing summary that repeats the body. Structure follows the content; there is no template.
- Each level summarizes the one below it; it never concatenates it.

## Purposes

- **Commit**: why this change. One implementation decision, stated as its outcome.
- **Issue closing comment**: implementation outcomes and verification. What was delivered, the
  verification as it actually exists, the delivered commits, and what a later maintainer would
  otherwise have to reconstruct.
- **Cross-issue technical note**: decisions and consequences for affected work. Only what the other
  issue needs to know, where its implementer will read it.
- **PR description**: the integrated changes and their delivery readiness. What merges as a whole, and
  the verification, review and acceptance behind it.
- **Release notes**: what shipped and why it matters, at the altitude of a user or operator, grouped by
  meaningful outcome. Technical detail appears only when it is the outcome, such as a requirement an
  operator must act on.

## Technical continuity

A decision made during implementation, review or closure that affects other work is recorded where that
work will be read, not left in the session. When later work makes an earlier artifact inaccurate (a
closing comment, a note, a PR description), correct it when the inaccuracy would mislead and the
correction is authorized.

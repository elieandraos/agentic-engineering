# Open Questions

Status: maintenance record. These are unresolved findings and candidates, kept so that they aren't lost. None is approved work or
a commitment. The [roadmap](../../roadmap.md) holds the larger directions.

## Skills

- **Simple English in `document-it`.** Its README describes simple English as part of its editorial approach. `rules/doc-style.md`
  leads to it (the concept before its implementation, familiar behavior before technical terms) but never asks for it explicitly.
  Candidate: add the explicit instruction.
- **Does a loaded stack companion lead to the right rule files being read?** Activation is measured; this isn't, in real projects. A
  baseline exists. In one consuming project's transcripts from 3–30 November 2026, before the v2.6.0 restructure, 54 sessions
  activated `laravel-inertia-stack` or read its files, and 32 of them loaded only `SKILL.md`.
- **Who undoes an issue closure** when a milestone PR is rejected, or materially revised, after its issues have closed? Issues close
  before the PR merges by design. Neither `ship-it` nor `implement-it` owns reversing that.
- **Are `implement-it`'s mechanical checks proportionate?** This concerns companion activation and commit messages. Revisit them if they
  prove unreliable or cost too much; their behavior across distinct consuming projects hasn't been analyzed.
- **Do approved issue definitions need durable storage?** Recovery queries GitHub today. Revisit if real interrupted work shows that
  this isn't enough.
- **Does project maintenance need its own skill?** The subject covers project rules and instructions, installed skills and their
  versions, dependencies, obsolete workarounds and configuration, documentation currency, and retained memory. A `maintain-it`,
  distinct from `steward-it`, has been discussed but not approved. First gather evidence from real maintenance sessions, and
  establish whether existing skills can own these responsibilities.

## Portability and stacks

- **Where is the line between portable, stack and project knowledge?** Comparing behavior across several consuming projects would
  refine it, and a project on another stack would test it.
- **A second stack companion** only when repeated real needs justify it. Until one shows that they hold there too, the engineering
  judgment and the portable parts of the testing guidance stay in `laravel-inertia-stack`, where their evidence comes from.

## Testing

- The suite has no fixture for a second stack.
- Waves of more than three issues are untested.

## Around the project

- Lightweight tooling to install and refresh the skills, for projects not ready for a repository-managed `npx skills` setup. The
  existing modes are in [skill consumption](../using-skills/skill-consumption.md).
- A public landing page that tells the ecosystem's story.

# Shared guidance

**Some guidance belongs to several skills at once.** This folder holds the one version you edit. Each skill that needs it carries its own
copy, so the guidance is there even when that skill is installed alone.

## What is shared, and with which skills?

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 260, "nodeSpacing": 24, "rankSpacing": 70}}}%%
flowchart LR
    P["<b>project-policy.md</b><br/>How to find and respect<br/>a project's decisions"]
    W["<b>writing.md</b><br/>How to write what<br/>a delivery leaves behind"]
    PL["<b>plan-it</b>"]
    IM["<b>implement-it</b>"]
    SH["<b>ship-it</b>"]

    P --> PL
    P --> IM
    P --> SH
    W --> IM
    W --> SH

    classDef source fill:#dbe7f5,stroke:#5b7fa8,color:#1b2a3a
    classDef skill fill:#e6e6ea,stroke:#7d7d8a,color:#26262e
    class P,W source
    class PL,IM,SH skill
```

The other skills use neither file.

**[`project-policy.md`](project-policy.md) doesn't set your project's policy.** It teaches a skill where to look for it, when to ask, and how
to respect the answer. The decisions stay in the project's own instructions. For example, a project's `CLAUDE.md` may say that
commits carry no `Co-Authored-By` line. The shared file only tells the skill to look for that decision and follow it.

**[`writing.md`](writing.md) gives everything a delivery leaves behind the same editorial approach**: commits, issue comments, pull
requests and release notes. It explains what each one is for, so that they don't repeat each other.

## How do I change it?

Suppose release notes should explain something better. Edit `shared/writing.md`, never the copies in `skills/*/shared/`, then
distribute it:

```bash
shared/sync.sh
```

This updates the copies in `implement-it` and `ship-it`. Commit them together with the original.

To verify the copies without writing anything:

```bash
shared/sync.sh --check
```

It names any copy that is missing or different, and any file it doesn't expect. The list of which skill receives which file is at the top
of [`sync.sh`](sync.sh).

A change here affects every skill that receives it. The [development methodology](../docs/developing-skills/development-methodology.md) explains how to
test it, and [skill authoring](../docs/developing-skills/skill-authoring-methodology.md) when guidance should be shared.

# Skill Consumption

**How do you install skills in your project, keep them under control, and update them safely?**

**What this document owns.** It covers what happens in the project that *uses* the skills. How a skill is written is in
[skill authoring](../developing-skills/skill-authoring-methodology.md), how it is tested is in [development
methodology](../developing-skills/development-methodology.md), and what it does is in the skill's own README and `SKILL.md`.

## What happens when you install a skill?

You get a copy, and a `skills-lock.json` that says what was installed and from where.

```text
 source repository                your project, with Claude Code only

 skills/plan-it/    ──install──▶  .claude/skills/plan-it/    the real files
                                  skills-lock.json
```

The copy doesn't follow the source: nothing changes in your project until you update it. This also means that **editing the
copy doesn't improve the skill**. Your edit affects only this project, and the next update replaces it. If a skill needs to
change, change it in its source repository, then update.

### Where do the files go?

It depends on the agents you install for. Claude Code looks in `.claude/skills/`. Others, such as Codex, read `.agents/skills/`, a
location that several agents share.

| You install for | The real files are in | Links |
|---|---|---|
| Claude Code only | `.claude/skills/` | None |
| Codex only | `.agents/skills/` | None |
| Claude Code and Codex | `.agents/skills/` | `.claude/skills/<name>` points to them |
| Claude Code and Codex, with `--copy` | Both folders, one copy in each | None |

This was checked with version 1.13.1 of the installer, in a project. Another version or another agent can differ, so look at what
`git status` shows after installing.

## Which way of installing fits you?

First decide **who should have it**:

| You want | Install it | Who gets it |
|---|---|---|
| A skill for yourself, in all your projects | In your home folder, with `-g` | Only you |
| To try a skill once | In a project, without committing it. `npx skills use` can also turn a skill into a prompt, with nothing installed | Only you, for now |
| The whole team to use the same skills | In the project, and commit it | Everyone who clones the project |

Then decide **which version it follows**:

| You install | You get | Good when |
|---|---|---|
| `<owner>/<repo>` | What is on the default branch at that moment | You want improvements early, and you read each update |
| `<owner>/<repo>#<tag>` | That published version | You want to choose when to move to the next one |

In both cases the files stay as they are until you update them. The rest of this page is about a team that shares the skills in
its project.

## How do you install?

**A first example.** You want to plan and build with these skills in a project the whole team shares. These skills work with
GitHub, so you need the GitHub CLI, signed in (`gh auth status`). In the project's folder:

```bash
npx skills add elieandraos/agentic-engineering --skill plan-it --skill implement-it --skill review-it --agent claude-code
git status        # .claude/ and skills-lock.json are new
```

Commit those files, open a new agent session, and ask for something small: *"Review my current changes."* If the agent loads
`review-it`, the installation works.

This is the smallest useful set. Add `document-it` if your issues also change documentation, and `lab-it` and `ship-it` to
follow the whole [workflow guide](workflow-guide.md).

The general form:

```bash
npx skills add <owner>/<repo>                        # choose from all its skills
npx skills add <owner>/<repo> --skill <skill-name>   # one skill
npx skills add <owner>/<repo>#<tag>                  # a fixed version
```

Without a tag, branch or commit after `#`, you get what is on the default branch now. `--agent` chooses the agent, such as
`claude-code`; repeat it for several. Without it, the installer can choose for you, from your last choice or the agents it finds. `--yes`
skips the questions.

You don't need a release, an npm package or a plugin marketplace entry. Private GitHub repositories work too, with your
GitHub access.

**Install only what the project needs.** A stack skill such as `laravel-inertia-stack` is useful only in a project on that
stack, so leave it out elsewhere. This one also needs the skills of Laravel Boost: if one is missing, the agent stops before
editing and asks you whether to continue.

## What should you commit?

| Commit | Why |
|---|---|
| The `skills` tool, as a development dependency | Everyone uses the same version of the installer |
| `skills-lock.json` | It records the source and a fingerprint of each skill and, with a recent installer, the exact commit |
| The real files, in [the folder your installation uses](#where-do-the-files-go) | After a fresh clone, the skills work without a network |
| The links, if your installation made any | An agent that looks in another folder needs them. Install only for agents the project uses |

The links are relative, so they work wherever the project is cloned. On Windows, Git creates them as links only if symbolic
links are enabled (`git config core.symlinks`). Otherwise the agent finds a small text file instead of the skill.

Keep the rest of `.claude/` out of Git: it holds personal settings and session files. This `.gitignore` allows only the
skills you name, whether they are real files or links:

```gitignore
/.claude/*
!/.claude/skills
/.claude/skills/*
!/.claude/skills/<skill-a>
!/.claude/skills/<skill-b>
```

Name each skill. If you allow the whole folder, a skill someone is only trying out can be committed by accident.

## How do you update?

Put the command in the project, so that nobody has to remember the options:

```json
{
  "scripts": {
    "skills:refresh": "skills update <skill-a> <skill-b> -p -y"
  }
}
```

`-p` limits the update to this project, and `-y` skips the questions. Naming the skills leaves others alone.

If the project follows published versions, install a tag instead: `skills add <owner>/<repo>#<tag> -s <skill-a> <skill-b>
-y`. Be careful if a script picks the newest tag by itself: Git's version sort puts `v3.0.0-beta` above `v2.6.6`, so a test
version could be installed by surprise.

Then:

1. **Read the diff.** See which skills changed, and what changed in them. To look before you change anything, `npx skills check`
   lists the available updates.
2. ◆ **Try what changed, and decide.** Give the agent a small, real task that uses the changed part, and [the work around
   it](#which-other-skills-can-an-update-affect).
3. **Commit** the update on its own, with a message that says what changed. Git history then shows when each version
   arrived and why. You don't need a separate log.

The source repository tests its skills before a release, but mostly in small test projects. Your project has its own code, rules and
habits, so this last check is yours.

### Which other skills can an update affect?

The skills are independent, but they pass work to each other. So an update to one can change a workflow you use, even if the
others are the same:

| If this changed | Also try | Because |
|---|---|---|
| `lab-it` | An approved plan turned into issues | `plan-it` relies on what the plan settled |
| `plan-it` | One of the new issues, implemented | `implement-it` builds what the issue says |
| `review-it` or `document-it` | A small issue, up to the approval question | `implement-it` asks them to review the change |
| `implement-it` | A pull request for the finished work | `ship-it` reuses the test results `implement-it` wrote down |
| `ship-it` | A failing CI job, when you have one | It finds the cause, and `implement-it` makes the fix |
| `laravel-inertia-stack` | A small change to PHP code or a test | The skill doing the work loads it |

**Update the skills you use together at the same time.** They are tested together, not in every mixture of versions. This also keeps
the guidance some of them [share](../../shared/README.md) the same in each copy.

If only the wording of one skill changed, a single task with that skill is usually enough.

## What does the lock file prove?

It lets you check that the installed files are still the ones that were downloaded, and it says where they came from.

It doesn't prove that:

- the source is still the same today;
- the skill is right for your project;
- **your agent is using this copy.**

The last one surprises people. If you also have a personal skill with the same name, the agent may use that one instead.
Nothing in the project shows it. Claude Code documents which location wins; other agents have their own rules.

So when a skill doesn't do what its files say, first check *which copy was loaded*. Only then look for a problem in the
skill. To avoid the confusion, don't keep a personal copy of a skill the project manages, unless you want to override it.

## Can a command touch more than you meant?

Yes. A project option such as `-p` says what you want, but tools and versions can behave differently. Before removing or
cleaning up skills:

1. Look at what is installed in the project and in your home folder.
2. Run the command.
3. Check that the project's files, links and lock file are still right.

If the skills are committed, Git shows any unexpected change and can restore it. This advice comes from a real incident, recorded
in commit `ac27640`.

## What about skills.sh and telemetry?

[skills.sh](https://skills.sh) is a public directory for finding skills. You don't need it to install from GitHub, and
authors don't submit anything: public repositories appear there once people install from them. Private ones don't appear.

The installer sends anonymous usage data, including the names of skills installed from public repositories. To turn it off,
set `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1`.

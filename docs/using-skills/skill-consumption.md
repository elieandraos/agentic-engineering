# Skill Consumption

How a project installs skills from a repository like this one, keeps them under control, and updates them safely.

**What this document owns.** It covers what happens in the project that *uses* the skills. How a skill is written is in
[skill authoring](../developing-skills/skill-authoring-methodology.md), how it is tested is in
[development methodology](../developing-skills/development-methodology.md), and what it does is in the skill's own README and `SKILL.md`.

## What happens when you install a skill?

You get a copy.

```text
 source repository                your project

 skills/plan-it/    ──install──▶  .agents/skills/plan-it/    the real files
                                          ▲
                                          │ link
                                  .claude/skills/plan-it     where Claude Code looks

                                  skills-lock.json           what was installed, and from where
```

The copy doesn't follow the source: nothing changes in your project until you update it. This also means that **editing the
copy doesn't improve the skill**. Your edit affects only this project, and the next update replaces it. If a skill needs to
change, change it in its source repository, then update.

`.agents/skills/` is a shared location that several coding agents can read. Links let each agent find the same files.

## Which way of installing fits you?

| You want | Install it | Who gets it |
|---|---|---|
| A skill for yourself, in all your projects | In your home folder | Only you |
| To try a skill once | In a project, without committing it. The tool can also turn a skill into a prompt, with nothing installed | Only you, for now |
| The whole team to use the same skills | In the project, and commit it | Everyone who clones the project |

The rest of this page is about the third way.

## How do you install?

```bash
npx skills add <owner>/<repo>                        # choose from all its skills
npx skills add <owner>/<repo> --skill <skill-name>   # one skill
npx skills add <owner>/<repo>#<tag>                  # a fixed version
```

Without a tag, branch or commit after `#`, you get what is on the default branch now. `--agent` chooses the agent, such as
`claude-code`, and `--yes` skips the questions.

You don't need a release, an npm package or a plugin marketplace entry. Private GitHub repositories work too, with your
GitHub access.

**Install only what the project needs.** A stack skill such as `laravel-inertia-stack` is useful only in a project on that
stack. It isn't tied to the portable skills, so install it there and leave it out elsewhere.

## What should you commit?

| Commit | Why |
|---|---|
| The `skills` tool, as a development dependency | Everyone uses the same version of the installer |
| `skills-lock.json` | It records the source, its commit, and a fingerprint of each skill |
| `.agents/skills/<name>/` | The real files. After a fresh clone, the skills work without a network |
| `.claude/skills/<name>` | The link your agent needs. Add links only for agents the project uses |

The links are relative, so they work wherever the project is cloned.

Keep the rest of `.claude/` out of Git: it holds personal settings and session files. This `.gitignore` allows only the
skills you name:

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

If the project follows published versions, install a tag instead:
`skills add <owner>/<repo>#<tag> -s <skill-a> <skill-b> -y`. Be careful if a script picks the newest tag by itself: Git's
version sort puts `v3.0.0-beta` above `v2.6.6`, so a test version could be installed by surprise.

Then:

1. **Read the diff.** See which skills changed, and what changed in them.
2. **Try only those.** Give the agent a small, real task that uses the changed part. Skills that didn't change don't
   need to be checked again.
3. **Commit** the update on its own, with a message that says what changed. Git history then shows when each version
   arrived and why. You don't need a separate log.

The source repository tests its skills before a release, but mostly in small test projects. Your project has its own code, rules and
habits, so this last check is yours.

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

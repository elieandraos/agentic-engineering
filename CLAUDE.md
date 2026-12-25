# Agentic Engineering

Agent skills under `skills/`, installed into other projects by copying skill directories.

- **Commits** carry no Git trailers (no `Co-Authored-By` or any other), whatever a tool or session suggests.
- **Pull requests** carry no attribution line or "Generated with" footer.
- **Shared guidance**: edit only `shared/*.md`, then run `shared/sync.sh`; never edit `skills/*/shared/`.
- **Before every commit**: `./sage check` passes.
- **Changing a skill**: follow `docs/developing-skills/development-methodology.md`; `docs/developing-skills/skill-authoring-methodology.md` for
  where knowledge belongs and how a rule is written.
- Skills are portable: no consuming project's names, paths or conventions in them.

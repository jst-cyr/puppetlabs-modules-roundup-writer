# Docs

Project documentation that isn't an entry point. Files that tools or readers expect at the
repo root stay there: `README.md`, `AGENTS.md`, `CLAUDE.md` and `LICENSE`.

| Folder / file | What goes here |
|---|---|
| [specs/](specs/) | Design specs for features: one file per feature, written before implementation and kept as the design record afterwards |
| [analysis/](analysis/) | Investigations and post-mortems that informed a design but aren't specs |
| [quickstart.md](quickstart.md) | Manual, stage-by-stage walkthrough of the monthly roundup pipeline |

Related locations outside `docs/`:

- [templates/](../templates/) holds post templates with `{{PLACEHOLDER}}` tokens, one per article type.
- [data/SCHEMA.md](../data/SCHEMA.md) documents the intermediate data files. It sits next to the data it describes.
- `.claude/skills/` holds the operating procedures for running each pipeline.

## Current specs

| Spec | Status |
|---|---|
| [module-releases-report.md](specs/module-releases-report.md) | Implemented |
| [new-modules-roundup.md](specs/new-modules-roundup.md) | Draft, not implemented |

## Spec conventions

- **File name:** kebab-case feature name, with no `_SPEC` suffix since the folder already
  says it's a spec.
- **Header:** a `Status:` line (draft, approved, implemented, superseded) and a revision note
  saying what changed and why.
- **Sections**, roughly in this order:
  - Goal
  - Verified findings: claims tested against live systems, with numbers
  - Design decisions
  - Proposed file layout
  - Verification plan
  - Open questions
  - Not in scope
- **Measure, don't assume.** If a design choice rests on how an external API or data source
  behaves, check it and record what was measured and when.
- **Links** are relative to the spec's own location, so repo-root files are `../../<path>`.
- When a spec is implemented, update its status line and the table above. Keep the spec;
  later extensions append to it, as `module-releases-report.md` does with `--all-publishers`.

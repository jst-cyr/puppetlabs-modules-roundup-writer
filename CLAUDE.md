# Puppetlabs Modules Roundup Writer

This project automates the creation of monthly blog posts summarizing new releases in the [puppetlabs namespace on the Puppet Forge](https://forge.puppet.com/modules/puppetlabs). The pipeline fetches release data, parses changelogs, extracts highlights, and generates a finished Markdown post saved to `posts/puppetlabs-modules-roundup/`.

## Running the pipeline

**Use the `monthly-roundup` skill** — it holds the full procedure, the highlights YAML spec,
the polish pass, and the known failure modes. Do not reconstruct the workflow from the script
help text.

| Command | Purpose |
|---------|---------|
| `/roundup [Month] [Year]` | Run the whole pipeline for a target month (defaults to last month) |
| `/roundup-verify [post path]` | Audit a finished post against the `AGENTS.md` checklist and count contributions |
| `/new-modules [Month] [Year] [--spotlight slug,slug]` | Run the separate **New Modules on Puppet Forge** pipeline for a target month (defaults to last month): modules published to the Forge for the first time by anyone other than `puppetlabs`, plus earlier arrivals that now qualify. Spotlights only when you name the modules |
| `/module-releases-report [start] [end] [--all-publishers]` | Standalone CSV report of every module release in a date range, with per-release change/contribution counts (defaults to year-to-date). `--all-publishers` extends it to every Forge publisher, for comparing against Vox Pupuli / others |

Stages at a glance, for a target month/year:

| Stage | Script | Output |
|-------|--------|--------|
| 1 – Discover | `01_discover_modules.py --month March --year 2026` | `data/march_2026_modules_discovered.json` |
| 2 – Fetch notes | `02_fetch_release_notes.py --input <stage 1 json>` | `data/march_2026_release_notes_raw.json`, `data/raw_html/*.html` |
| 3 – Highlights | `03_extract_highlights.py --input <stage 2 json> --from-file <yaml>` | `data/march_2026_highlights_candidates.yaml` |
| 4 – Generate | `04_generate_roundup.py --highlights <yaml> --release-notes <stage 2 json>` | `posts/puppetlabs-modules-roundup/2026-03 March 2026 Puppetlabs Modules Roundup.md` (exits 1 if its checks fail) |
| 4 – Validate | `04_generate_roundup.py --validate <post> [--release-notes <json>] [--allow-link URL]` | Pass/fail; **exits non-zero on failure**, lists every problem |
| 5 – Contributions | `05_count_contributions.py --post <post md>` | Perforce vs. community counts (stdout) |

Run from the repo root with `.venv\Scripts\python.exe`.

Stage 3 does no analysis: Claude writes the highlights YAML directly (see
`.claude/skills/monthly-roundup/references/highlights-yaml.md`) and the script only validates and
installs it (`--from-file` is required). It reports content problems as warnings and still
exits 0 — read its output rather than trusting the exit code; a file without the required keys
exits 1. **Stages 1, 2 and 4 fail loudly:** Stage 1 exits 1 (nothing written) when the Forge
listing can't be read completely and 2 when a hidden-release lookup failed; Stage 2 exits 2
when any discovered module has no entry in its output; Stage 4 exits 1 when its checks fail
(structure, a module missing or out of order, or an injection-style problem), still writing the
post. Failed requests are retried first. All untrusted text (changelog bullets, external-docs
text, the highlights YAML) is sanitised in Stage 4, and `04_generate_roundup.py --validate`
re-checks any post, including a hand-polished one, so run it after polishing.

Two steps need human sign-off: the curator review of the highlights YAML before Stage 4, and
the polish pass on the generated post before publishing.

`scripts/report_module_releases.py` is a **separate, standalone tool** — not a pipeline stage.
It reuses the same parsing/classification engine (`scripts/lib/`) but talks to Forge's
`v3/modules` JSON API directly instead of scraping HTML, and produces a CSV rather than a post.
See the `module-releases-report` skill and [docs/specs/module-releases-report.md](docs/specs/module-releases-report.md).

## New Modules on Puppet Forge (second pipeline)

A **second, independent pipeline** that produces a different monthly article: modules published
to the Forge for the first time by anyone other than `puppetlabs`, which readers can try with
Puppet Core or Puppet Enterprise. It shares `scripts/lib/` helpers with the roundup but has its
own scripts (prefixed `new_modules_`, not `NN_`), template, data files and skill, and its posts
live in their own folder, `posts/new-modules-on-puppet-forge/`, apart from the roundup posts. **Use the `new-modules-roundup` skill** (or
`/new-modules`). The design spec, [docs/specs/new-modules-roundup.md](docs/specs/new-modules-roundup.md),
is implemented.

| Step | Script | Output |
|------|--------|--------|
| 1 – Discover, filter, catch-up | `new_modules_discover.py --month November --year 2026` | `data/november_2026_new_modules.json`, `data/november_2026_new_modules_filter_report.md`, `data/new_modules_readmes/{slug}.md` |
| 2 – Calibration gate | (human) | Review the filter report while `calibration_mode` is true |
| 3 – Content YAML | (Claude) | `data/november_2026_new_modules_content.yaml` |
| 4 – Generate | `new_modules_generate.py --discovery <json> --content <yaml>` | `posts/new-modules-on-puppet-forge/2026-11 November 2026 New Modules on Puppet Forge.md` |
| 5 – Validate | `new_modules_generate.py --validate <post> --discovery <json>` | Pass/fail; **exits non-zero on failure** |

Filtering is done entirely in code. Rules and thresholds live in `config/new_modules_filters.yaml`,
and a human-labelled answer key in `config/new_modules_labels.yaml` guards against regressions
(`new_modules_discover.py --check-labels`). Unlike the roundup's Stages 3 and 4, the generator and
`--validate` exit non-zero on any failure. Spotlights are operator-requested only. Tests run offline:
`pip install -r requirements-dev.txt`, then `.venv\Scripts\python.exe -m pytest`.

Things to know about this pipeline:

- **Q4 (source unreachable)** is the one rule that touches the network: a module whose source repository answers
  404 or 410 is excluded, since its Source link would be dead. Every such exclusion is listed for a human under
  "Excluded for unreachable source: review" in the filter report and the discover summary (a 404 can also be a
  vendor with a private repository), and the calibration gate shows it to the user.
- The post lists modules **newest first** (first-release time, ties by slug A to Z), so earlier arrivals sit
  after the month's new modules instead of burying them.
- The content YAML has no `intro_hook` (removed: the opening comes from the template, and the key is rejected).
- The post's H1 is **"New Open Source Modules on Puppet Forge – {Month} {Year}"** ("Open Source" stays in it: it
  explains the public-source criterion). The pipeline, the scripts and the **file names** keep the shorter
  "New Modules on Puppet Forge" (`... New Modules on Puppet Forge.md`), because the featured-set lookup and validation
  match that file name against the posts already committed, so don't rename files to follow the title.
- **The template is the source of truth for the post's skeleton.** `new_modules_generate.py` (`parse_structure()`)
  and `--validate` read the H1, the `**Tags:**` line, every `##` heading and its order, and the intro's closing line
  ("Let's take a look at the list!") from `templates/new-modules-roundup.md`, so rewording one of them needs no code
  change. Roles are found by what a section holds (the Spotlight section holds `{{SPOTLIGHT_TITLE_1}}`, the list holds
  `{{OWNER_1}}`, the closing section is the last `##`), not by its words. `--validate` fails when a post's title isn't
  the template's with the right month and year, when the tags line differs, or when a template heading is missing,
  repeated or out of order (only Spotlight may be absent). The featured-set lookup ignores titles entirely.

## Repository layout

- Root: entry points only (`README.md`, `AGENTS.md`, `CLAUDE.md`, `LICENSE`, `requirements.txt`).
- `docs/specs/`: feature design specs. `docs/analysis/`: investigations. Conventions are in `docs/README.md`.
- `templates/`: post templates, one per article type.

## Key Files

| File | Purpose |
|------|---------|
| `.claude/skills/monthly-roundup/` | Pipeline workflow, YAML spec, polish and validation guidance |
| `.claude/skills/module-releases-report/` | Standalone releases-report workflow |
| `AGENTS.md` | Generation rules and validation checklist for any LLM |
| `templates/monthly-roundup.md` | Roundup post template with `{{PLACEHOLDER}}` tokens |
| `templates/new-modules-roundup.md` | New-modules post template (its AI Disclosure is emitted verbatim; there is no Python copy) |
| `.claude/skills/new-modules-roundup/` | New Modules on Puppet Forge workflow, content YAML spec, polish guidance |
| `config/new_modules_filters.yaml` | New-modules rules, thresholds, eligibility, catch-up window, overrides, calibration switch |
| `config/new_modules_labels.yaml` | Human-labelled answer key for the new-modules filter rules |
| `tests/` | Offline pytest suite for the new-modules pipeline (`requirements-dev.txt`) |
| `docs/specs/module-releases-report.md` | Design spec for the module-releases-report tool |
| `docs/specs/new-modules-roundup.md` | Design spec for the New Modules on Puppet Forge article (implemented) |
| `scripts/lib/` | Shared parsing/classification engine used by both the pipeline stages and the report |
| `scripts/lib/roundup_safety.py` | The roundup's text sanitiser and post checker (Liquid, HTML, images, link allowlist) |
| `scripts/lib/new_module_source_check.py` | Rule Q4: the guarded request that checks a module's source link (new-modules pipeline only) |
| `config/release_notes_sources.yaml` | Overrides default Forge source for specific modules |
| `config/perforce_contributors.yaml` | Hand-maintained map of GitHub handles to Perforce Puppet employees, community contributors and bots |
| `data/SCHEMA.md` | Schema for all intermediate JSON/YAML files and the releases-report CSV |
| `scripts/README.md` | Detailed per-stage script documentation |
| `posts/puppetlabs-modules-roundup/`, `posts/new-modules-on-puppet-forge/` | Final output, one folder per article type — tracked in git |

## Setup

```powershell
pip install -r requirements.txt
```

No API keys required. Claude writes the Stage 3 YAML directly.

## Notes

- `data/` is gitignored; `posts/` and `.claude/` are tracked.
- Raw HTML snapshots land in `data/raw_html/` for audit purposes.
- `config/release_notes_sources.yaml` maps modules that use external docs (help.puppet.com) instead of the default Forge changelog.
- Stage 1 automatically recovers modules whose *current* release lands just after the target month but which also shipped a release inside it — see `recover_overshot_releases()`. No manual patching of the discovery JSON should be needed.
- The AI Disclosure text is duplicated in `templates/monthly-roundup.md` and `AI_DISCLOSURE` in `scripts/04_generate_roundup.py`; keep the two identical. (The new-modules post has no such duplication: its generator emits the disclosure straight from its template.)
- `posts/` has one subfolder per article type: `posts/puppetlabs-modules-roundup/` (`... Puppetlabs Modules Roundup.md`) and `posts/new-modules-on-puppet-forge/` (`... New Modules on Puppet Forge.md`). Anything that looks up a month's post looks in its own article's folder and still matches the full file name, not just the `YYYY-MM` prefix. Every `--posts-dir` option takes the `posts/` root, scripts create their output folder if it is missing, and a missing input folder is an error (there is no fallback to a flat `posts/`).
- New-modules posts use `posts/new-modules-on-puppet-forge/` as their memory: the featured set that stops a module appearing twice is derived from the published posts, so don't delete a module from a published post unless you want it to become eligible again.
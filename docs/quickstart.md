# Quick Start

Run a full monthly roundup in four stages.

## 1) Install dependencies

```powershell
pip install -r requirements.txt
```

## 2) Discover modules released in the target month

```powershell
python scripts/01_discover_modules.py --month March --year 2026
```

Expected output file:
- data/march_2026_modules_discovered.json

Notes:
- Automatically recovers modules whose *current* release lands just after the target month but which also shipped a release inside it (e.g. released twice within days, straddling a month boundary). No manual patching of the discovery JSON should be needed — see `AGENTS.md`.

## 3) Fetch release notes and parse bullets

```powershell
python scripts/02_fetch_release_notes.py --input data/march_2026_modules_discovered.json
```

Expected output files:
- data/march_2026_release_notes_raw.json
- data/raw_html/*.html

Notes:
- Forge-backed modules are rolled up by month: if a module has multiple releases in the target month, Stage 2 aggregates bullets from all of them.
- The module `version` and `release_date` in `release_notes_raw.json` represent the latest release in that month.

## 4) Generate highlights candidates

Have an agent (or write it yourself) read `data/march_2026_release_notes_raw.json`, pick out the themes,
breaking changes, major features and security updates, and write the highlights YAML. The schema and
selection rules are in `.claude/skills/monthly-roundup/references/highlights-yaml.md`.

Then validate it and install it where Stage 4 reads it. `--from-file` is the YAML you wrote; it is copied to
`data/march_2026_highlights_candidates.yaml` (or to `--output`):

```powershell
python scripts/03_extract_highlights.py --input data/march_2026_release_notes_raw.json --from-file highlight_results.yaml
```

Problems with the content (an empty file, a theme with no `affected_modules`) print as warnings and the script
still exits 0, so read its output. A file that is not a mapping with the required keys exits 1.

Expected output file:
- data/march_2026_highlights_candidates.yaml

**Before running Stage 5:** Review and curate the YAML — delete or edit entries that are not worth featuring in the post.

## 5) Generate final post

```powershell
python scripts/04_generate_roundup.py --highlights data/march_2026_highlights_candidates.yaml --release-notes data/march_2026_release_notes_raw.json
```

Expected output file:
- posts/puppetlabs-modules-roundup/2026-03 March 2026 Puppetlabs Modules Roundup.md

Notes:
- Stage 4 uses a special release line for brand new modules (typically `1.0.0`): `🌟 ***New Module:*** YYYY-MM-DD (🌐 View on the Forge)`.

## Notes

- `config/release_notes_sources.yaml` is an override map plus a default source.
- `external_docs` should only contain modules that need non-Forge URLs.
- Any module not explicitly overridden uses `default_source: forge_changelog`.

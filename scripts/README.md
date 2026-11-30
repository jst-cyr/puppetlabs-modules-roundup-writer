# Puppetlabs Module Roundup Automation Scripts

Four-stage pipeline for semi-automated generation of monthly roundup posts.

## Overview

This pipeline automates the mechanical parts of the roundup process while preserving editorial judgment:

1. **Stage 1 (Discover)**: Crawl Puppet Forge to find modules released in target month
2. **Stage 2 (Parse)**: Fetch and extract release notes from Forge and external docs
3. **Stage 3 (Curate)**: Validate and install the highlights YAML (written by an agent or a person) for human review
4. **Stage 4 (Generate)**: Fill template with curated highlights and module entries

Shared parsing/classification logic (Forge changelog parsing, external-docs parsing, PR
attribution, Perforce/community classification, HTTP session setup, date-range resolution)
lives in `scripts/lib/` and is imported by the numbered stages above rather than duplicated.
`report_module_releases.py` (see [Standalone: Module Releases Report](#standalone-module-releases-report) below) is a separate tool built on that
same shared library — it is not part of the four-stage pipeline.

A second, independent pipeline, **New Modules on Puppet Forge** (`new_modules_discover.py` and
`new_modules_generate.py`), produces a different article. It is documented in
[New Modules on Puppet Forge](#new-modules-on-puppet-forge) below and is not one of the four stages.

## Prerequisites

Install dependencies:

```bash
pip install -r requirements.txt
```

**No API keys needed.** Stage 3 only validates and installs a YAML file that an agent or a person has written.

## Usage

### Stage 1: Discover Modules

Crawl Puppet Forge listing to find all puppetlabs modules released in target month.

```bash
python scripts/01_discover_modules.py --month March --year 2026
```

**Output:**
- `data/march_2026_modules_discovered.json`

**What it does:**
- Fetches https://forge.puppet.com/modules/puppetlabs (up to 50 modules/page)
- Extracts: name, slug, version, release_date, Forge URL
- Recovers "hidden" releases: the Forge listing only exposes each module's single
  *current* release, so a module that shipped a release in the target month and then
  shipped again early the following month would otherwise be missed entirely (its
  current release now falls outside the target month). For every module whose current
  release postdates the target month, the script fetches that module's full release
  history and checks for a release inside the target month, adding it if found. See
  `recover_overshot_releases()` / `_find_release_in_month()`.
- Filters for modules with `release_date` in target month
- Looks up each module in `config/release_notes_sources.yaml` to determine where to fetch release notes
- Outputs JSON with `released_in_target_month` flag for downstream stages

**Failure behaviour.** A failed request is retried (3 attempts, short backoff; `lib/http_common.get_with_retry`)
before it counts as a failure. After that this stage fails loudly rather than reporting a quiet month:

| Exit | Meaning |
|---|---|
| 0 | Success |
| 1 | The listing could not be read completely: the first page failed, a later page failed (the month would be truncated), or the first page held no puppetlabs modules. **Nothing is written.** |
| 2 | The listing was read and the output **was written**, but the release history of one or more modules whose current release postdates the target month could not be fetched or read, so an in-month release of theirs may be missing. Each is named in an `INCOMPLETE` summary at the end and recorded in the output's `metadata.recovery_failures`. Re-run, or check each module's `/releases` page by hand, before going on. |

### Stage 2: Fetch Release Notes

Fetch and parse release notes for discovered modules.

```bash
python scripts/02_fetch_release_notes.py --input data/march_2026_modules_discovered.json
```

**Output:**
- `data/march_2026_release_notes_raw.json`
- `data/raw_html/{module}_{version}.html` (raw HTML snapshots for audit trail)

**What it does:**
- For each module where `released_in_target_month == true`:
  - Fetches Forge changelog (default) or external docs (help.puppet.com) based on config
  - Parses HTML to extract 3-5 bullet points
  - Stores raw HTML snapshot for reproducibility
- Outputs JSON with parsed bullets per module

**Failure behaviour.** Each fetch is retried like Stage 1's. A module that still has no entry in the output (its
fetch failed, or it is an external-docs module with no release-notes URL) is **never dropped quietly and never
replaced by a stub**. At the end the stage prints an `INCOMPLETE` summary of discovered versus processed modules,
naming each missing one with the reason, records them in `metadata.modules_missing`, and **exits 2**. The output
is still written so you can inspect or repair it. Exit 0 means every discovered module has an entry; exit 1 is a
missing input file. Stage 4 refuses to call a post clean while a module in `metadata.modules_missing` still has no
entry, so fix the cause and re-run (or add the entry by hand) before generating.

**Source mapping** (from `config/release_notes_sources.yaml`):
- Most modules: Forge changelog (default)
- SCE modules (sce_linux, sce_windows): help.puppet.com with version-specific URL patterns
- CD modules (cd4peadm, comply): help.puppet.com with fixed URLs
- Others: manual_review (for complex cases)

### Stage 3: Highlights (write, validate, install)

An agent (or a person) reads the Stage 2 release notes, decides which themes, breaking changes, major
features and security updates deserve a mention, and writes the highlights YAML. This script does not
analyse anything: it checks that file and copies it to the path Stage 4 expects.

```bash
python scripts/03_extract_highlights.py --input data/march_2026_release_notes_raw.json --from-file <highlights.yaml>
```

`--from-file` is required. `--output` overrides the destination (default:
`data/march_2026_highlights_candidates.yaml`, derived from `--input`).

**Output:**
- `data/march_2026_highlights_candidates.yaml` (for the curator to review and edit)

**What it does:**
1. Reads `--input` (it must exist and be UTF-8)
2. Loads the YAML and exits 1 if it is not a mapping with the `themes`, `breaking_changes`,
   `major_features` and `security_updates` keys
3. Prints warnings (and still exits 0) for an empty file or a theme with no `affected_modules`
4. Copies the file to the output path

Read the warnings: they do not change the exit status.

**How to write the YAML:** the schema, the selection rules and the cross-checks are in
[the monthly-roundup skill's `references/highlights-yaml.md`](../.claude/skills/monthly-roundup/references/highlights-yaml.md).
The Stage 4 generator reads the `bullet` field of each entry, so the file is not done until you have
checked the generated post's Highlighted Updates section.

**Editor mode (optional):**
Before Stage 4 you can edit `data/march_2026_highlights_candidates.yaml` directly to:
- Keep highlights that are noteworthy
- Delete trivial or module-specific items
- Edit descriptions to match your wording
- Add highlights for patterns the first pass missed

### Stage 4: Generate Roundup

Fill template with curated highlights and module entries.

```bash
python scripts/04_generate_roundup.py \
  --highlights data/march_2026_highlights_candidates.yaml \
  --release-notes data/march_2026_release_notes_raw.json
```

**Output:**
- `posts/puppetlabs-modules-roundup/2026-03 March 2026 Puppetlabs Modules Roundup.md`

**What it does:**
- Reads curated highlights YAML (after curator has deleted rows)
- Reads release notes JSON
- Fills `templates/monthly-roundup.md` with:
  - Title: "Puppetlabs Modules Roundup – Month Year"
  - Intro: Month/year paragraph
  - Highlighted Updates: Themes, breaking changes, security updates (from curated YAML)
  - Module entries: Alphabetical list with version, date, URL, and bullets (a module with no name, slug or
    version is skipped with a warning on stderr, and the count check below then fails)
  - New module entries: Automatically uses `🌟 ***New Module:***` (instead of `Latest release`) when a module appears to be a brand new release (typically `1.0.0`)
  - Closing: Standard closing paragraph
- **Sanitises every piece of untrusted text before writing it** (changelog bullets, external-docs text and every
  field of the highlights YAML) with `scripts/lib/roundup_safety.py`. It never tries to work out which bracket the
  renderer would close, because every such mismatch was a bypass; it removes the author's link syntax at the source:
  every `[` and `]` (and a `(` after a `]`) is backslash-escaped, with any backslash run beside it dropped first;
  Liquid markers (`{%`, `%}`, `{{`, `}}`) are removed; every `<` is escaped (a renderer starts a tag at `<` followed by a letter, digit, `/`, `!` or `?`, so `<number>` is
  shown, not swallowed); images are removed; `://`, `www.` and `user@host` are broken with an HTML entity so nothing
  autolinks; invisible characters are dropped; YAML text is flattened to one line; a field over 5000 characters is
  cut with a warning. The only live links are re-created by the script from a plain label and a target of an exact
  shape: a GitHub PR or issue (`https://github.com/{owner}/{repo}/pull|issues/N`), a GitHub profile
  (`https://github.com/{login}`), a Forge module page, or a `https://help.puppet.com/...` page, which covers the
  credits the pipeline adds and the pages it links to. Any other link (including `releases/download` or OAuth paths
  on those hosts, and the `[text] (url)` form) is reduced to its label text. A bracket in a changelog, such as
  `[MODULES-123]`, still reads the same once rendered, but shows a visible backslash inside a backtick code span
- Checks the finished post (the same checks as `--validate` below, plus that every module in the release-notes
  file has its block) and **exits 1 on any problem**. The post is still written so it can be inspected; do not
  publish it until the problems are fixed. Earlier versions printed warnings and exited 0.
- Saves final markdown to `posts/puppetlabs-modules-roundup/` (created if missing)

**Checking a post: `--validate`.**

```bash
python scripts/04_generate_roundup.py --validate "posts/puppetlabs-modules-roundup/2026-03 March 2026 Puppetlabs Modules Roundup.md"
python scripts/04_generate_roundup.py --validate <post> --release-notes data/march_2026_release_notes_raw.json
python scripts/04_generate_roundup.py --validate <post> --allow-link https://example.com/related-article
```

Reads any roundup post (including a hand-polished one), prints **every** problem, and exits 1 if there is any
(0 when clean, nothing written). It checks the `AGENTS.md` structure (no unresolved `{{PLACEHOLDER}}` tokens,
module blocks in alphabetical order, a Forge URL on each release line, the Highlighted Updates and Until Next
Time sections) and the injection backstop: Liquid markers, raw HTML tags and comments (a `<` followed by a letter, digit, `/`, `!` or `?`
must be written `\<`, including inside backticks), any `![` (an escaped `\!` still makes an image), any `]` followed by
`(` (after optional whitespace) that is not part of a plain `[label](target)` link of an allowed shape, link targets and
bare URLs outside the allowed shapes, `www.` addresses, email addresses, reference-style link definitions, and
control or invisible characters. It never pairs brackets, so it can't be fooled by how a renderer would. With `--release-notes` it also checks the post has exactly the modules in that file.
`--allow-link URL` (repeatable) permits one exact URL a person added by hand, such as a related article.
Best-effort: it reads Markdown the way Redcarpet does but is not a renderer, and it does not check prose.

### Stage 5 (optional): Count Perforce vs. Community Contributions

Count how many contributions in a finished post came from Perforce Puppet
employees vs. community contributors.

```bash
python scripts/05_count_contributions.py --post "posts/puppetlabs-modules-roundup/2026-03 March 2026 Puppetlabs Modules Roundup.md"
```

**What it does:**
- Scans the post for `([user](https://github.com/user))` attributions
- Classifies each GitHub handle as Perforce, community or bot using
  `config/perforce_contributors.yaml`. Handles are matched without regard to case, and
  `Octocat` and `octocat` count as one contributor
- Counts **contributions**, not unique contributors: a person with 5 PRs
  counts 5 times
- Reports automation accounts (the `bots` list) on their own line, outside both totals
- Flags any handle not yet in the config as "Unknown" so it can be classified
  and added for next month

`config/perforce_contributors.yaml` is a hand-maintained map. Its header says what each list means and
what counts as evidence that a new handle belongs to a Perforce Puppet employee. Update it whenever a
new contributor shows up in a roundup. A config that still uses the old `internal` key is refused
(exit 1) rather than read as empty.

## Full Workflow Example

Generate roundup for March 2026:

```bash
# Stage 1: Discover modules released in March 2026
python scripts/01_discover_modules.py --month March --year 2026

# Stage 2: Fetch release notes for those modules
python scripts/02_fetch_release_notes.py --input data/march_2026_modules_discovered.json

# Stage 3: Write the highlights YAML (see the monthly-roundup skill's references/highlights-yaml.md),
# then validate it and install it where Stage 4 reads it
python scripts/03_extract_highlights.py --input data/march_2026_release_notes_raw.json --from-file highlight_results.yaml

# 📝 (Optional) Curator review: Edit data/march_2026_highlights_candidates.yaml
# Delete rows you don't want, add new patterns if you spot them

# Stage 4: Generate final roundup
python scripts/04_generate_roundup.py \
  --highlights data/march_2026_highlights_candidates.yaml \
  --release-notes data/march_2026_release_notes_raw.json
```

Once complete, the final roundup markdown is in `posts/puppetlabs-modules-roundup/2026-03 March 2026 Puppetlabs Modules Roundup.md`.

## Configuration

### Release Notes Source Mapping

Edit `config/release_notes_sources.yaml` to control where release notes are fetched from:

```yaml
release_notes_sources:
  forge_changelog:
    # Default: fetch from Forge changelog tab
    modules: [apache, docker, firewall, ...]
  
  external_docs:
    sce_linux:
      type: help_puppet_versioned
      base_url: https://help.puppet.com/sce/current/linux/
      url_pattern: scel_relnotes_{version_underscore}.htm
    sce_windows:
      type: help_puppet_versioned
      version_transform: v
      url_pattern: scew_relnotes_{version_underscore}.htm
    cd4peadm:
      type: help_puppet_fixed_url
      url: https://help.puppet.com/cd4peadm/...
```

**Version underscore examples:**
- `2.6.0` → `260`
- `2.2.1` → `221`
- With transform `v`: `2.2.1` → `v221`

## Data Schema

See `data/SCHEMA.md` for complete documentation of:
- Module Discovery JSON format
- Release Notes Raw JSON format
- Highlights Candidates YAML format
- File naming conventions
- Raw HTML snapshot storage

## Troubleshooting

**Stage 1: No modules discovered**
- Check Forge URL is accessible
- Verify release_date filtering logic (modules must have release in target month)
- Check user-agent headers aren't being blocked

**Stage 2: Missing release notes**
- Verify Forge changelog URLs are correct
- For external docs modules, check config/release_notes_sources.yaml for correct URL pattern
- Check raw_html/ directory for downloaded HTML (debug what was parsed)

**Stage 3: "not valid UTF-8"**
- The YAML or JSON was saved in a Windows code page (smart quotes and dashes are the usual cause). Every
  script reads and writes UTF-8 explicitly now; re-save the file as UTF-8.

**Stage 3: YAML parsing fails**
- The file must be plain YAML with no markdown code fence or commentary around it; remove any
  ```yaml ... ``` markers before saving
- Exit 1 with "missing required keys" means the top level is not a mapping with `themes`,
  `breaking_changes`, `major_features` and `security_updates`
- Validate YAML with: `python -m yaml <file.yaml>`

**Stage 3: Highlights incomplete**
- The patterns differ each month, so nothing here is fixed
- If important themes are missing: edit the YAML to add them, or ask whoever wrote it to look again at specific modules

**Stage 1: exit 1 or 2**
- Exit 1 with nothing written: Forge was unreachable, a page failed after retries, or page 1 had no modules.
  Re-run; if it persists, compare the listing's markup against `discover_from_html()`.
- Exit 2: the output exists but the `INCOMPLETE` summary names modules whose `/releases` page could not be read.
  Re-run, or open each page on the Forge and check for an in-month release.

**Stage 2: exit 2 (INCOMPLETE)**
- The summary names each module with no entry and why. Fix the cause (a transient outage: re-run; an
  external-docs module with no URL: `config/release_notes_sources.yaml`) rather than building the post from the
  file as it stands.

**Stage 4: exit 1 (check failed)**
- The post was written but the problems printed under `FAIL` must be fixed first. Structure problems mean a
  module is missing or out of order (compare against the release-notes file) or a section is missing. Injection
  problems in generated text should not happen, since the text is sanitised; if one does, report it. Problems in
  a hand-edited post are usually a link you added: pass `--allow-link URL`, or write `\<` for a literal `<`.
- Ensure highlights_candidates.yaml was hand-curated before running Stage 4

## Manual Import Workflow (if Stages 1-2 Fail)

If Forge crawling fails, you can manually populate the JSON files:

1. Open https://forge.puppet.com/modules/puppetlabs (in browser)
2. For each module listed:
   - Copy name, version, release_date
   - Create manual entry in `data/march_2026_modules_discovered.json`
3. Run Stage 2 (fetch_release_notes.py) as normal
4. Continue with Stages 3-4

## Standalone: Module Releases Report

`report_module_releases.py` is **not** part of the four-stage pipeline above — it's a separate
report tool for "how many modules released, and how much community contribution was in them"
over an arbitrary date range, output as a CSV rather than a blog post. Use the
`module-releases-report` skill / `/module-releases-report` command rather than invoking it
directly; see [docs/specs/module-releases-report.md](../docs/specs/module-releases-report.md) for the full
design.

```bash
python scripts/report_module_releases.py
python scripts/report_module_releases.py --start-date 2026-01-01 --end-date 2026-08-17
```

**Output:** `data/module_releases_report_<start>_<end>.csv`, one row per release:
`module_name, version, release_date, num_changes, num_community_contributions,
num_unknown_contributions`. Blank vs. `0` in the count columns is meaningful — see
`data/SCHEMA.md`.

**Why this doesn't reuse Stages 1-2 directly:** those stages scrape Forge's rendered HTML pages
one target month at a time. This report instead calls Forge's public `v3/modules` JSON API
directly, which returns every puppetlabs module's complete release history (and, for
Forge-hosted changelogs, the complete changelog markdown) inline in ~2 paginated requests total
— cheaper and simpler for a report that can span many months. It shares the same bullet-parsing
and contributor-classification logic as Stages 2 and 5 via `scripts/lib/`, just with a different
data-fetching front end.

**GitHub API use:** live PR-author lookups (for changelog bullets that reference a PR but don't
already credit an author inline) are on by default, seeded first from a free cache mined from
already-published `posts/puppetlabs-modules-roundup/*.md` files, with a per-run circuit breaker that disables further live
lookups for the rest of the run the first time GitHub rate-limits a request. Pass
`--no-github-lookups` to skip live lookups entirely.

This preserves the benefits of Stages 2-4 (parsing, curation, validation) even if web scraping is problematic.

## New Modules on Puppet Forge

A second, independent pipeline for a different monthly article: modules published to the Forge
for the **first time** by anyone other than `puppetlabs`, plus earlier arrivals that now qualify
and have never been featured. It has two scripts, prefixed `new_modules_` because `NN_` means
"stage N of the puppetlabs roundup". Use the `new-modules-roundup` skill or `/new-modules`
rather than invoking them directly. Design: [docs/specs/new-modules-roundup.md](../docs/specs/new-modules-roundup.md).

| Step | Who | Command / output |
|---|---|---|
| 1. Discover + filter + catch-up | script | `new_modules_discover.py` writes the discovery JSON, a filter report and one README per included module |
| 2. Filter review | human | Only while `calibration_mode` is true in `config/new_modules_filters.yaml` |
| 3. Content YAML | Claude | Descriptions, highlights and any operator-requested spotlights |
| 4. Generate | script | `new_modules_generate.py` writes the post |
| 5. Review + validate | Claude (read-only) | `new_modules_generate.py --validate`; Claude never edits the post's prose, and the person publishing may edit their own copy |

Run everything from the repo root with the project venv's Python (`.venv/Scripts/python.exe`).

### `new_modules_discover.py`

```bash
python scripts/new_modules_discover.py --month November --year 2026
python scripts/new_modules_discover.py                                  # previous calendar month
python scripts/new_modules_discover.py --start-date 2026-01-01 --end-date 2026-11-30 --report-only
python scripts/new_modules_discover.py --month December --year 2026 --series-start 2026-01-01   # backtest override
python scripts/new_modules_discover.py --check-labels
```

| Option | Meaning |
|---|---|
| `--month` / `--year` | Target calendar month. With neither, and no dates, the script uses the previous month |
| `--start-date` / `--end-date` | A custom window (`YYYY-MM-DD`); end defaults to today |
| `--report-only` | Write only the filter report: no discovery JSON, no README files. For multi-month backtests |
| `--check-labels` | Re-run the rules over every module in `config/new_modules_labels.yaml` and report disagreements (exit 1 if any) |
| `--series-start` | Override `catch_up.series_start` for this run, for backtests |
| `--config`, `--labels`, `--posts-dir`, `--data-dir` | Alternative locations for the filters config, the labels file, `posts/` (the root; the featured set is read from its `new-modules-on-puppet-forge/` folder), and the output folder |
| `--delay` | Seconds between per-module requests (default 0.3) |

The **script** resolves the window and prints `Resolved range: <start> to <end>` to stderr before
any network work, along with the catch-up pool range. Then it:

1. Pages `v3/modules?sort_by=latest_release` newest-first with **no scope filters** (so deprecated
   and hidden modules reach the report with a stated reason), stopping once a page's oldest
   current release predates the pool start.
2. Splits modules by their **first-release** date (earliest of all releases, deleted ones
   included, in UTC) into window candidates and the catch-up pool, and counts out-of-scope owners.
3. Runs the listing-only rules (including E3, the eligibility rule) before fetching anything, and
   drops pool members already featured in an earlier post. A module that is out costs nothing more.
4. Fetches each remaining module (`v3/modules/{slug}`), its same-name modules, and each distinct
   owner's `v3/users` record once, with a short delay and retries. A failure on one module is
   recorded and the run continues.
5. Runs the remaining rules, then **Q4** (see below) for each module nothing else excluded, applies
   overrides, and writes the outputs.

**Output** (see `data/SCHEMA.md`):

- `data/{month}_{year}_new_modules.json`: the discovery JSON (a custom window uses
  `{start}_{end}` in place of `{month}_{year}`)
- `data/{month}_{year}_new_modules_filter_report.md`: every excluded module, the rule and the
  evidence, the Q4 exclusions to review ("Excluded for unreachable source: review"), near-misses, the catch-up
  pool, overrides applied, label disagreements and fetch errors
- `data/new_modules_readmes/{slug}.md`: each included module's README

**Exit status:** 0 on success; 1 for bad arguments or config, a failed listing request, or label
disagreements under `--check-labels`; 2 when the run finished but some modules couldn't be
fetched (they are excluded as `X1_fetch_failed` and listed in the report, so re-run to retry them).

The summary on stdout gives the resolved range, candidates, included, catch-up modules, exclusions
by rule, how many modules E3 held back, the Q4 exclusions to review (module, publisher, source URL and status), near-misses, overrides applied, label disagreements, and
which live month of the calibration period the run is in. It says `EMPTY MONTH` when there are no
new modules and no earlier arrivals.

**Rules** (`scripts/lib/new_module_filters.py`, configured in `config/new_modules_filters.yaml`):
scope (S1), eligibility (E1 all releases deleted, E2 deprecated, E3 no declared Puppet
requirement and no Validated or Supported badge), quality (Q1 placeholder name, Q2 short README,
Q3 no source, Q4 source link unreachable), transfer/fork/continuation (T1 to T4), and non-excluding
signals (W1 to W5). Each rule returns an ID, a verdict (`exclude` or `signal`) and evidence. The
engine is pure: it never touches the network. The one exception is Q4, which lives in
`scripts/lib/new_module_source_check.py`. Because the listing-only rules run before any fetch, a module that fails E3
is reported under E3 even if a transfer or fork rule would also have fired.

**Q4 (source link unreachable)** requests the module's source URL (the one the post links as "Source"),
so a private or blocked repository doesn't produce a dead link. It runs only for modules every other
rule would include, for debut and catch-up modules, one request per distinct URL, with
`source_check.delay_seconds` between requests (`config/new_modules_filters.yaml`; switch it off with
`rules.Q4_source_unreachable: false`). Only a definitive **404 or 410** (HEAD, confirmed by a GET) excludes.
Everything else is inconclusive and becomes a signal in the report's "Included with signals" table:
401, 403, 429, other 4xx, 5xx, a redirect with no target, too many redirects, a timeout, a connection,
TLS or DNS failure, an `http` source, and any URL refused by the safety checks (not `https`, a port other
than 443, credentials in the URL, an IP-address host, a host that resolves to a loopback, private,
link-local or other non-public address, including on a redirect hop). Redirects are followed by hand and
re-validated at every hop, the body is never downloaded, and no cookies or credentials are sent.
A module with no usable https source URL is excluded by Q3. That URL comes from one shared helper
(`derive_source_url`): `metadata.source`, else `metadata.project_page`, else `homepage_url`, with SSH and scp-style
git addresses converted to https and a trailing `.git` or `/` removed. The post's Source link and Q4's request use it too. The discover summary reports how many source
links could not be checked. Every Q4 exclusion is also listed, with its source URL and status, in the filter
report's "Excluded for unreachable source: review" section and in the summary, because a 404 can be a
private repository, a vendor publishing with a private repository, or a deleted one, and a person should
look at the publishers that might be legitimate vendors.

### `new_modules_generate.py`

```bash
python scripts/new_modules_generate.py --discovery data/november_2026_new_modules.json --content data/november_2026_new_modules_content.yaml
python scripts/new_modules_generate.py --validate "posts/new-modules-on-puppet-forge/2026-11 November 2026 New Modules on Puppet Forge.md" --discovery data/november_2026_new_modules.json
```

Generation checks the content YAML against the discovery JSON first (exactly one entry per
included module, no excluded or unknown slugs, spotlights only for included modules, 1 to 4
sentences per description, at most 3 highlights, no stray tokens or comments, and plain prose only: after
NFKC normalisation, letters, numbers, spaces, combining marks and the punctuation in
`content_allowed_punctuation`, with anything else refused rather than stripped, no web addresses or
entities, single-line descriptions and highlights, and the length limits in `content_limits`; a spotlight
`usage` field and an `intro_hook` key are rejected as no longer supported), then fills
`templates/new-modules-roundup.md`:

- one list, sorted by first-release time descending, newest first (ties by slug A to Z), with earlier arrivals in it
- conditional pieces handled from the data: the Spotlight section (only when `spotlights` is
  non-empty), the "Published earlier" line (one fixed sentence built from the module's first-release
  month), the intro's earlier-arrivals sentence, and the "no new module met the bar" intro when only
  earlier arrivals qualify
- the intro's "This month we have N new modules being featured from M publishers" sentence, where N counts
  every module in the list (debuts and earlier arrivals) and M the distinct owners among them. The
  earlier-arrivals sentences continue the same paragraph, and "Let's take a look at the list!" is always
  its own final paragraph of the intro
- author link `[{author_name}](https://forge.puppet.com/modules/{owner})`
- all HTML comments stripped, and a failure if any `{{` token remains
- the title (H1, currently "New Open Source Modules on Puppet Forge – {Month} {Year}"), the `**Tags:**` line, every
  `##` heading and the intro's closing line taken from the template, never from the code: `parse_structure()` finds
  each section by what it holds (the Spotlight section holds `{{SPOTLIGHT_TITLE_1}}`, the list holds `{{OWNER_1}}`, the
  last `##` is the disclosure), so rewording one needs no code change
- the AI Disclosure emitted exactly as the template has it (no copy in Python)

The post is written to `posts/new-modules-on-puppet-forge/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md`
(the folder is created if missing; `--output` overrides; `--posts-dir` is the `posts/` root), then validated. A discovery window that spans several months needs
`--month` and `--year`. For a launch post (earlier arrivals but no earlier post) it prints a
reminder that the person publishing should reword the "This month" sentence by hand (keeping "Let's take a
look at the list!" as the intro's final paragraph).

`--validate` checks a finished or hand-edited post: no tokens or comments, no Liquid marker (`{%`) anywhere,
the title (the template's H1 with the post's month and year, and only one H1), the template's `**Tags:**` line, each
template `##` heading exactly once and in the template's order (only Spotlight may be absent), a block for every included module and none for an excluded one,
first-release order, Forge and author links, "Published earlier" lines on exactly the earlier arrivals and with
exactly the fixed wording, the
intro sentence present exactly when needed, "Let's take a look at the list!" as the intro's final paragraph
(and only once), and nothing already featured in another post (this post excluded). It also checks **every link in the post**: in a module's block only the Forge or that
module's own source URL, and everywhere else the Forge, a link the template itself carries (derived from the
template, `--template`), or a link passed with `--allow-link URL` (repeatable, for related articles added by hand).
Links written with a space before the `(`, images, reference definitions, bare URLs, bare `www.` addresses and email
addresses all count. It does not check prose accuracy or the words used outside the module list. **Every failure exits 1.** Warnings, such as a description outside 2 to 3 sentences or a
bare "Puppet" used for the product in content text, print without failing. A bare "Puppet" is fine before a
proper name (Core, Enterprise, Forge, Development, Bolt, Server, Labs, Module, Community, agent) or one of
these generic nouns, in any case: code, manifest(s), DSL, language, module(s), class(es), resource(s).

### Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The suite under `tests/` runs offline against small hand-made fixtures shaped like Forge API
records. It covers each rule, the featured set, catch-up pool boundaries, sequential replay, the
generator's conditional blocks and ordering, and validation exit codes.

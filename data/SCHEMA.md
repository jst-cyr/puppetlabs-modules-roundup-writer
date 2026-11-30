# Data Schema for Roundup Automation

## Overview

This directory contains intermediate data files used in the roundup generation pipeline:

1. **Module Discovery**: `{month}_{year}_modules_discovered.json` - Raw list of all puppetlabs modules from Forge listing, filtered for the target month.
2. **Release Notes**: `{month}_{year}_release_notes_raw.json` - Raw parsed bullets from Forge changelogs and external docs.
3. **Highlights Candidates**: `{month}_{year}_highlights_candidates.yaml` - Auto-detected themes and candidates for "Highlighted Updates" section (curator curates this).
4. **Final Output**: `posts/puppetlabs-modules-roundup/{year}-{month_num:02d} {Month_Name} {Year} Puppetlabs Modules Roundup.md` - Generated markdown post.

The **New Modules on Puppet Forge** pipeline is a second, independent pipeline with its own files, documented in sections 7 to 10: a discovery JSON, a content YAML, a filter report, and two config files.

---

## 1. Module Discovery Schema

**File**: `march_2026_modules_discovered.json`

```json
{
  "metadata": {
    "target_month": "March",
    "target_year": 2026,
    "discovered_at": "2026-03-30T18:00:00Z",
    "query_url": "https://forge.puppet.com/modules/puppetlabs?limit=50&sort_by=latest_release&module_groups=base%20pe_only"
  },
  "modules": [
    {
      "name": "docker",
      "slug": "puppetlabs/docker",
      "forge_url": "https://forge.puppet.com/modules/puppetlabs/docker",
      "latest_version": "10.4.0",
      "release_date": "2026-02-10",
      "released_in_target_month": false,
      "release_notes_source": "forge_changelog",
      "changelog_url": "https://forge.puppet.com/modules/puppetlabs/docker/changelog"
    },
    {
      "name": "peadm",
      "slug": "puppetlabs/peadm",
      "forge_url": "https://forge.puppet.com/modules/puppetlabs/peadm",
      "latest_version": "3.36.0",
      "release_date": "2026-03-15",
      "released_in_target_month": true,
      "release_notes_source": "forge_changelog",
      "changelog_url": "https://forge.puppet.com/modules/puppetlabs/peadm/changelog"
    },
    {
      "name": "sce_linux",
      "slug": "puppetlabs/sce_linux",
      "forge_url": "https://forge.puppet.com/modules/puppetlabs/sce_linux",
      "latest_version": "2.6.0",
      "release_date": "2026-03-20",
      "released_in_target_month": true,
      "release_notes_source": "external_docs",
      "release_notes_url": "https://help.puppet.com/sce/current/linux/scel_relnotes_260.htm",
      "changelog_url": "https://forge.puppet.com/modules/puppetlabs/sce_linux/changelog"
    }
  ]
}
```

**Key Fields**:
- `latest_version`, `release_date`: From Forge listing
- `released_in_target_month`: Boolean, parsed from release_date
- `release_notes_source`: Type from `config/release_notes_sources.yaml`
- `release_notes_url`: Constructed if external_docs, else null
- `metadata.recovery_failures`: present only when a hidden-release lookup failed during overshoot
  recovery: a list of `{"slug", "reason"}`. Stage 1 exits 2 in that case, because a release inside the
  target month may be missing from `modules`.
- `recovered_from_overshoot`: `true` if this entry was recovered because the module's
  current release postdates the target month but an earlier release that month was
  found by checking full release history (see `recover_overshot_releases()` in
  `scripts/01_discover_modules.py`). Absent/false for normally-discovered modules.

---

## 2. Release Notes Schema

**File**: `march_2026_release_notes_raw.json`

```json
{
  "metadata": {
    "target_month": "March",
    "target_year": 2026,
    "fetched_at": "2026-03-30T19:00:00Z"
  },
  "modules": {
    "docker": {
      "version": "10.4.0",
      "release_date": "2026-02-10",
      "released_in_target_month": false,
      "source": "forge_changelog",
      "source_url": "https://forge.puppet.com/modules/puppetlabs/docker/changelog",
      "raw_html_snapshot": "data/raw_html/docker_10.4.0.html",
      "parsed_bullets": []
    },
    "peadm": {
      "version": "3.36.0",
      "release_date": "2026-03-15",
      "released_in_target_month": true,
      "source": "forge_changelog",
      "source_url": "https://forge.puppet.com/modules/puppetlabs/peadm/changelog",
      "raw_html_snapshot": "data/raw_html/peadm_3.36.0.html",
      "parsed_bullets": [
        "Added support for Puppet Enterprise 2025.9",
        "Fixed timeout issues in cluster conversion",
        "Improved node group environment assignment"
      ]
    },
    "sce_linux": {
      "version": "2.6.0",
      "release_date": "2026-03-20",
      "released_in_target_month": true,
      "source": "external_docs",
      "source_url": "https://help.puppet.com/sce/current/linux/scel_relnotes_260.htm",
      "raw_html_snapshot": "data/raw_html/sce_linux_2.6.0.html",
      "parsed_bullets": [
        "Added support for Rocky Linux 9 CIS Benchmarks",
        "Fixed AIDE file verification issues",
        "Updated CIS benchmark definitions"
      ]
    }
  }
}
```

**Key Pattern**:
- `metadata.modules_discovered` (count) and `metadata.modules_missing` (list of module names) record whether
  every discovered module got an entry. A non-empty `modules_missing` means Stage 2 exited 2 and those modules
  have **no** entry (none is invented). Stage 4 fails while a listed module is still absent from `release_notes`.
- Only include modules where `released_in_target_month == true`
- `parsed_bullets`: List of 1-5 key changes extracted from changelog/docs
- `raw_html_snapshot`: Path to archived HTML for reproducibility

---

## 3. Highlights Candidates Schema

**File**: `march_2026_highlights_candidates.yaml`

```yaml
# Auto-detected themes and highlights for curator review
# Delete rows you don't want in final post; keep ones that matter

themes:
  - title: "Puppet 7 Support Removed Across Multiple Modules"
    summary: "With Puppet 7 now reaching end-of-life, several modules have deprecated Puppet 7 support."
    modules:
      - docker
      - firewall
      - inifile
      - sqlserver
    frequency: 4
    candidate_reason: "Repeated pattern across 4+ modules"
    
  - title: "Ruby Version Standardization to 3.1"
    summary: "Modules standardizing on Ruby 3.1, dropping support for older versions."
    modules:
      - docker
      - firewall
      - inifile
    frequency: 3
    candidate_reason: "Appears in 3+ module updates"

breaking_changes:
  - module: peadm
    version: "3.36.0"
    bullet: "BREAKING: Cluster conversion now requires minimum PE 2023.8.x"
    severity: "high"
    
major_features:
  - module: sce_linux
    version: "2.6.0"
    bullet: "Added support for CIS Benchmarks for Rocky Linux 9"
    importance: "high"
    
  - module: sqlserver
    version: "5.1.0"
    bullet: "Support added for SQL Server 2025"
    importance: "high"

security_updates:
  - module: pwshlib
    version: "2.0.1"
    bullet: "Fixed per-property change event reporting in PE when using DSC resources with custom_insync"
    cves: []

single_important_updates:
  - module: docker
    version: "10.4.0"
    bullet: "Now uses puppetlabs-apt for modern APT keyrings on Debian family"
    reason: "Improves compatibility with latest Debian distributions"
```

**Curator's role**: Open this file, delete themes/updates that aren't important, keep the ones that make the roundup. This becomes the source for the "Highlighted Updates" section.

---

## 4. File Naming Convention

All data files follow this pattern for easy tracking:

```
{month_name_lower}_{year}_modules_discovered.json
{month_name_lower}_{year}_release_notes_raw.json
{month_name_lower}_{year}_highlights_candidates.yaml
```

Examples:
- `march_2026_modules_discovered.json`
- `march_2026_release_notes_raw.json`
- `march_2026_highlights_candidates.yaml`

---

## 5. Raw HTML Snapshots

Stored in `data/raw_html/{module}_{version}.html` for audit trail and reproducibility.

Each snapshot is a gzipped archive of the exact HTML fetched, so if a changelog URL changes or docs are updated, you can still reference what was actually parsed.

---

## 6. Module Releases Report Schema

**File**: `data/module_releases_report_{start:%Y%m%d}_{end:%Y%m%d}.csv` (e.g.
`module_releases_report_20260101_20260817.csv`), produced by
`scripts/report_module_releases.py` — a standalone tool, not one of the four pipeline stages
above. See [MODULE_RELEASES_REPORT_SPEC.md](../MODULE_RELEASES_REPORT_SPEC.md) for the full
design.

One row per release (not per module — a module with 3 releases in the date range gets 3 rows),
sorted by `publisher`, then `release_date` ascending, then `module_name`, then `version`
descending:

| Column | Type | Meaning |
|---|---|---|
| `publisher` | string | Raw Forge owner slug, e.g. `puppetlabs`, `puppet` (Vox Pupuli), or an individual maintainer's own username. Only populated with a value other than `puppetlabs` when run with `--all-publishers`. |
| `module_name` | string | e.g. `stdlib` |
| `version` | string | e.g. `10.0.2` |
| `release_date` | `YYYY-MM-DD` | **UTC** date of the release, matching the convention already used elsewhere in this pipeline (and what's published in `posts/`) |
| `num_changes` | int or blank | top-level changelog bullets found for this version |
| `num_community_contributions` | int or blank | subset of those bullets credited to a handle listed under `community` in `config/perforce_contributors.yaml`. Only ever computed for `puppetlabs` rows — see below. |
| `num_unknown_contributions` | int or blank | subset credited to a handle in **neither** list — a to-do counter meaning `config/perforce_contributors.yaml` needs updating, not a contribution type. Only ever computed for `puppetlabs` rows — see below. |

**Blank vs. `0` is meaningful, not incidental:**

- **Blank** = not knowable from the available source: no changelog section matched this
  release's version at all (`num_changes` only), or this module's release notes carry no
  GitHub attribution structure to count (`num_community_contributions` /
  `num_unknown_contributions`, for modules whose release notes are prose docs on
  help.puppet.com rather than a GitHub-hosted changelog) — **or**, in `--all-publishers` mode,
  the release's `publisher` simply isn't `puppetlabs`. The two contribution columns are never
  computed for other publishers: `config/perforce_contributors.yaml` is curated against
  Perforce Puppet employees and doesn't generalize to other publishers' contributors, and resolving
  attribution for the whole Forge catalog's changelog bullets would need far more live GitHub
  lookups than the unauthenticated 60/hour limit allows.
- **`0`** = knowable and genuinely zero — a changelog section was found and parsed
  successfully; it simply had no bullets, or no community/unknown-credited bullets.

The columns do not necessarily sum to `num_changes`: a bullet with no PR reference at all (a
pure-maintenance change with nobody to credit) counts toward `num_changes` only, not either
contribution column. The remainder after subtracting community + unknown from `num_changes` is
Perforce-authored, bot-authored and unattributed changes.

Deleted/withdrawn releases (Forge's `deleted_at` set) are excluded entirely, never rowed.

**`--all-publishers`** drops the `owner=puppetlabs` filter on the Forge API query and pages the
entire catalog (~1,500 modules as of 2026-08) instead of just the ~108 puppetlabs modules. Use
it to compare puppetlabs against Vox Pupuli (`puppet`) or the rest of the Forge; the run
summary buckets rows into `puppetlabs` / `puppet (Vox Pupuli)` / `other` for a quick read, but
the CSV itself always carries the raw per-row `publisher` slug.


---

## 7. New Modules Discovery Schema

**File**: `data/{month}_{year}_new_modules.json` (for example `november_2026_new_modules.json`;
a custom date range uses `{start:%Y%m%d}_{end:%Y%m%d}` in place of `{month}_{year}`), produced
by `scripts/new_modules_discover.py` for the **New Modules on Puppet Forge** pipeline, a second
pipeline that is independent of the four roundup stages above. Not written with `--report-only`.

```json
{
  "window": {"start": "2026-11-01", "end": "2026-11-30"},
  "series_start": "2026-01-01",
  "catch_up_window": {"start": "2026-01-01", "end": "2026-10-31"},
  "catch_up_lookback_months": 12,
  "requirement_labels": {"puppet": "Puppet Core"},
  "generated_at": "2026-11-26T18:30:00Z",
  "filters_config_sha": "<sha256 of config/new_modules_filters.yaml>",
  "featured_count": 0,
  "out_of_scope_count": 0,
  "modules": [ { "...": "see below" } ]
}
```

| Top-level field | Meaning |
|---|---|
| `window` | The resolved range, inclusive, on the UTC date of each release's `created_at` |
| `series_start` | The earliest debut date the series considers (`catch_up.series_start`, or the `--series-start` override) |
| `catch_up_window` | The catch-up pool's debut range, or `null` when the pool is empty |
| `catch_up_lookback_months` | Used by the generator for the "How Modules Make This List" text |
| `requirement_labels` | Product labels for a declared requirement in the facts line (`puppet` shows as "Puppet Core") |
| `featured_count` | How many distinct modules earlier new-modules posts already featured. 0 means this looks like a launch post |
| `out_of_scope_count` | Window debuts skipped because their owner is in `excluded_owners` |

`modules` holds one record per **candidate** (first release in the window) and per **catch-up
pool member** (first release in the pool range), included and excluded alike, sorted by
`first_release_at` then `slug` (oldest first; the generated post lists them newest first). Out-of-scope owners are counted, not listed.

Every record has:

| Field | Type | Meaning |
|---|---|---|
| `slug` | string | Forge slug, `owner-name`. May contain capitals; comparisons elsewhere ignore case |
| `owner` | string | Forge username |
| `author_name` | string | The owner's Forge display name, or the username when it's blank or the lookup failed. Only fetched for modules that got past the listing-only rules, so other records hold the username |
| `name` | string | Module name |
| `decision` | `include` \| `exclude` | The outcome after rules and overrides |
| `status` | `included` \| `excluded` \| `already_featured` | `already_featured` is a pool member an earlier post already linked. Never fetched |
| `kind` | `debut` \| `catch_up` | `debut`: first release in the window. `catch_up`: first release in the pool |
| `rule_hits` | list | `{rule, verdict: "exclude", evidence}` for every exclude rule that fired. Also `F1_already_featured` (a debut module an earlier post already linked) and `X1_fetch_failed`. `Q4_source_unreachable` appears here, with the URL and the HTTP status as evidence, when the source URL answered 404 or 410 |
| `signals` | list | `{rule, verdict: "signal", evidence}` for near-misses (W1 to W5), and `Q4_source_unreachable` when the source link could not be checked (see below). Empty for modules never fetched |
| `override` | object or null | `{type: force_include\|force_exclude, reason, overridden_rules}`, only when an override changed the outcome |
| `first_release_at` | UTC ISO timestamp | `min(created_at)` over **all** releases, deleted ones included. The sort key |
| `first_release_date` | `YYYY-MM-DD` | UTC date of `first_release_at` |
| `debut_month` | `YYYY-MM` | |
| `debut_version` | string | Version of that first release |
| `forge_url` | string | `https://forge.puppet.com/modules/{owner}/{name}` |
| `owner_url` | string | `https://forge.puppet.com/modules/{owner}`, the namespace page (never `/users/...`) |
| `featured_in` | list | Only on records an earlier post already featured: the post file names |
| `unreachable_source` | object | Only on a record Q4 excluded: `{url, http_status}`, the source URL that answered 404 or 410 and the status. Feeds the report's review section and the discover summary |

Records with `decision: "include"` add:

| Field | Type | Meaning |
|---|---|---|
| `window_version`, `window_version_date` | string or null | Newest non-deleted release created inside the window, which the post shows. `null` for `catch_up` records |
| `latest_version` | string | The current latest version. A `catch_up` module shows this |
| `releases_in_window` | int | Non-deleted releases created in the window (0 for `catch_up`) |
| `source_url` | string or null | The module's https source URL, from `derive_source_url`: `metadata.source`, else `metadata.project_page`, else `homepage_url`; SSH, scp-style and `git://` addresses are converted to https and a trailing `.git` or `/` is removed. Kept only if it is a plain URL with no spaces, brackets, parentheses, quotes or other markup characters. Included modules always have one (Q3 excludes the rest) |
| `summary`, `license` | string or null | From the module's metadata |
| `operatingsystems` | list | Distinct `operatingsystem` names from `operatingsystem_support`, keeping only names made of letters, digits, spaces and `. _ + -` |
| `puppet_requirement` | string or null | The version range declared for the `puppet` requirement, or `null` (also `null` when the range holds anything but version characters) |
| `puppet_requirement_name` | string or null | The requirement entry's name that matched, lowercased (the product label is looked up case-insensitively) |
| `endorsement` | string or null | `supported`, `validated`, `approved`, `partner` or `null` |
| `eligible_via` | `puppet_requirement` \| `validated` \| `supported` \| null | What made the module eligible. `null` only for a `force_include` override |
| `dependencies` | list | `owner/name` of each declared dependency |
| `task_count`, `plan_count` | int | Number of tasks and plans in the current release |
| `pdk` | bool | |
| `readme_path` | string | `data/new_modules_readmes/{slug}.md` |
| `readme_chars` | int | Trimmed README length |

READMEs are saved as separate files rather than inlined because some run to hundreds of KB.

Pseudo-rule IDs `F1_already_featured` and `X1_fetch_failed` are recorded by the discover script
itself, alongside the engine's rules (S1, E1 to E3, Q1 to Q3, T1 to T4, and signals W1 to W5).
`Q4_source_unreachable` is also recorded by the discover script, because it needs the network. It runs
last, only for a module no other rule excluded: a definitive 404 or 410 from the module's `source_url`
(confirmed by a GET) is an `exclude` hit, and anything inconclusive (a timeout or connection error, 5xx,
429, 403, a failed DNS lookup, an `http` source, a redirect or host the safety checks refuse) is a
`signal`. See `docs/specs/new-modules-roundup.md`, "Q4".

The "Published earlier" sentence is not stored in the JSON. The generator builds it from
`first_release_date`: "This module was first released in {Month Year} but hasn't been featured before in
our recaps." `eligible_via` records why a catch-up module qualified, for the report.

---

## 8. New Modules Content YAML

**File**: `data/{month}_{year}_new_modules_content.yaml`, written by Claude from the discovery
JSON and the saved READMEs, and read by `scripts/new_modules_generate.py`. The authoring guidance
is in `.claude/skills/new-modules-roundup/references/content-yaml.md`.

```yaml
month: November
year: 2026
spotlights: []                   # empty unless the operator named modules to spotlight
# spotlights:
#   - slug: datajt-proxmox_virtual_environment
#     title: "Declarative Proxmox, end to end"
#     write_up: |
#       Two short paragraphs.
#     (no usage field: a spotlight usage snippet is no longer supported)
modules:                         # exactly one entry per included slug, debut or catch-up
  - slug: datajt-proxmox_virtual_environment
    description: "2-3 sentences, present tense, describing what the module does."
    highlights:                  # 0-3 bullets
      - "..."
```

The generator rejects (exit 1): a `month`/`year` that doesn't match the discovery window; an
included slug with no entry, a duplicate entry, or an entry for an excluded or unknown slug; a
spotlight that isn't an included module; an empty description or one over 4 sentences; more than
3 highlights; `{{`, `}}` or an HTML comment in any text; a spotlight `usage` field ("spotlight usage is no
longer supported"); an `intro_hook` key, even an empty one ("intro_hook is no longer supported"); and
anything that isn't plain prose in a description, highlight, title or write-up. Plain prose is checked as follows. The text is NFKC-normalised, and the generator publishes the
normalised text. It may then hold only letters, numbers, spaces and combining marks plus the punctuation in
`content_allowed_punctuation`, and any other character is refused (never stripped) with an error that lists
it. Also refused: `://` and `www.`, character entities, a line starting with a list marker or made only of
dashes or plusses, a line indented 4+ spaces, a newline in a single-line field, a template heading, and text
over the `content_limits` lengths. It warns (and continues) on a
description of 1 sentence, and on the bare word "Puppet" used for the product. A bare "Puppet" is
fine when the next word is a proper name (Core, Enterprise, Forge, Development, Bolt, Server, Labs, Module,
Community, agent, Agent) or one of these generic nouns, in any case: code, manifest(s), DSL, language,
module(s), class(es), resource(s). So "Puppet code" passes, and "compatible with Puppet", "for Puppet" and
"Puppet 8" warn. Only content text is checked, never the template.

---

## 9. New Modules Filter Report

**File**: `data/{month}_{year}_new_modules_filter_report.md` (custom ranges use
`{start}_{end}`), written on every discover run, including `--report-only`. Markdown, because a
person reads it. Sections, in order:

- a title and a header: resolved range, candidate, included and excluded counts, out-of-scope
  count, the catch-up pool range and how many catch-up modules qualify, and the calibration status
- **Excluded (n)**: window candidates only. `Module` (linked to its Forge page), `Debut`
  (version and date), `Rule` (every rule that fired), `Evidence`
- **Excluded for unreachable source: review (n)**: every module Q4 excluded, debut and catch-up alike (`None.` when
  there are none). A one-line note says a 404 can mean a private repository, a vendor or organisation publishing
  with a private repository, or a deleted one, and that a person should look at the publishers that might be
  legitimate vendors. `Module` (linked), `Forge owner` (username and display name), `First release`, `Source`
  (the URL) and `Status` (`HTTP 404`). Shown at the calibration gate, and the discover summary prints the
  same list
- **Included with signals (n)**: the near-misses, which is the first place to look when a fork
  slips into the article. A `Q4_source_unreachable` signal here means the source link could not be
  checked (the evidence gives the URL and why), so check it by hand
- **Included, no signals (n)**: names only
- **Catch-up pool (n)**: every pool member and its status: *already featured in {post}*,
  *qualifies now (included, via {how})*, *still ineligible: {rule}, {evidence}*, or *held back by
  force_exclude: {reason}*
- **Overrides applied (n)**
- **Label disagreements (n)**: labelled modules this run evaluated whose rule-engine decision
  differs from the label
- **Fetch errors (n)**: only when some modules couldn't be fetched

Because the listing-only rules (including E3) run before any fetch, a module that fails one is
reported under it even if a transfer or fork rule would also have fired.

---

## 10. New Modules Config Files

Both live in `config/`, are tracked in git, and are read by `scripts/new_modules_discover.py`.

**`config/new_modules_filters.yaml`**: every key is optional and falls back to the default in
`scripts/lib/new_module_filters.py` (`DEFAULT_CONFIG`).

| Key | Meaning |
|---|---|
| `calibration_mode`, `calibration_started`, `calibration_months` | While `calibration_mode` is true the skill stops after discovery for a filter-report review. `calibration_started` is the month of the first live post, and the discover summary counts live months from it (of `calibration_months`, default 6) |
| `excluded_owners` | Publishers out of scope (default `[puppetlabs]`) |
| `rules` | `{rule ID: true/false}` toggles |
| `thresholds` | `readme_min_chars` (Q2, 500), `mature_debut_major` (T4/W4, 2), `fork_phrase_link_window_chars` (T3, 80) |
| `source_check` | Settings for Q4 (`rules.Q4_source_unreachable` is its on/off switch): `timeout_seconds` (8, connect and read, at most 60), `max_redirects` (3, at most 10), `delay_seconds` (0.5, waited before every request) |
| `patterns` | `placeholder_name` (Q1 regex) and `fork_phrases` (T3/W3) |
| `eligibility` | `puppet_requirement_names` (default `[puppet]`), `requirement_labels` (`puppet: Puppet Core`), `waive_endorsements` (`validated`, `supported`) |
| `catch_up` | `lookback_months` (12) and `series_start` (2026-01-01) |
| `content_limits` | Maximum characters per written field: `description_max_chars` (600), `highlight_max_chars` (200), `write_up_max_chars` (3000), `title_max_chars` (120) |
| `content_allowed_punctuation` | The only punctuation allowed in written text, on top of letters, numbers, spaces and combining marks (default `. , ; : ! ? ' " - ( ) / & % + $` and the typographic ’ “ ” – —). The config refuses to load if it includes any of ``[ ] { } < > ` * _ # | ~ ^ \ @ =`` or a control or separator character |
| `force_include`, `force_exclude` | Last-resort overrides: lists of `{slug, reason}`. **`reason` is required**, and a config without one fails to load |

**`config/new_modules_labels.yaml`**: the human-labelled answer key. A mapping keyed by slug:
`{expected: include|exclude, reason: "...", labelled: YYYY-MM-DD}`. `expected` is the decision for
the rule engine alone, without overrides, and says nothing about which rule decides it. `--check-labels` makes
live requests (Forge and, for a module no other rule excludes, its source URL), so a label that depends on Q4
can change if the repository is made public. `new_modules_discover.py --check-labels` re-runs the
rules over every labelled module and reports disagreements (exit 1), and a normal run checks the
labelled modules it happens to evaluate. An empty mapping (`{}`) is valid.

**Untrusted metadata.** Source URLs, display names, operating systems, version ranges and versions
come from whoever published the module, so they are sanitized when the record is built
(`scripts/lib/new_module_safety.py`) and checked again by the generator, which also escapes
Markdown characters in author names. `new_modules_generate.py --validate` rejects any link that is
not a Forge URL or the module's own source URL (including a link written with a space between `]` and
`(`), any raw HTML tag, any Liquid marker (`{%` or `%}`) anywhere, any backtick or `~~~` fence in the module
list or a spotlight (the generator emits no code), a template heading that appears twice or is missing or out of order,
a title other than the template's H1 with the post's month and year, and a changed tags line (the title, tags line,
headings and intro closing line are read from the template, not hard-coded). The link check covers
the whole post: outside a module's own block a link must be a Forge URL, a link the template itself carries, or one
passed with `--allow-link`, and bare `www.` addresses and email addresses count as links.

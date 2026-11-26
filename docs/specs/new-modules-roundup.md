# New Modules on Puppet Forge — Implementation Spec

Status: **draft, not yet implemented.** Design for a second monthly article, **"New Modules
on Puppet Forge"**, that celebrates modules published to the Forge **for the first time** by
anyone other than `puppetlabs`. Nothing here has been built yet.

Revision 4 (proposal, awaiting sign-off) adds a **Puppet compatibility notice**: modules that
declare no Puppet version requirement are still included, but flagged in the post with a
warning and an invitation to try them and report back. See
[Puppet compatibility notice](#puppet-compatibility-notice). Findings 11 and 12 back it.

Revision 3 makes spotlights operator-requested only (never chosen automatically) and sets
calibration to six months. It also fixes the "Puppetlabs Modules Roundup" link as a literal
series URL in the template.

Revision 2. Rev 1's open questions are now resolved:

- the series name
- ordering by first-release date
- author credit as the Forge display name
- employee accounts treated as community
- a flat `posts/` folder
- no change to the releases report

Rev 2 also adds verified findings on display names and owner-page URLs. The numbers in
[Verified findings](#verified-findings) were measured against the live Forge API on
2026-11-26. They're a calibration baseline, not a guarantee.

## Goal

Each month, publish a community-focused post that introduces every genuinely new module that
landed on the Puppet Forge during the previous calendar month, excluding:

- modules published by `puppetlabs`, since the monthly Puppetlabs Modules Roundup already
  covers those with its 🌟 *New Module* marker
- modules that are new to their namespace but aren't new software: transfers (for example,
  Vox Pupuli adopting an existing module), forks, and continuations of an abandoned module
- test uploads and placeholder modules with too little substance to write about

The post introduces each module (what it does, who made it, where to find it). A module gets a
fuller **spotlight** write-up only when the operator asks for one.

### Confirmed requirements

| Decision | Choice |
|---|---|
| Cadence and window | **Monthly**, on the same calendar-month window and UTC date basis as the puppetlabs roundup, so the two posts pair up |
| Publisher scope | Every Forge publisher **except `puppetlabs`**, with no other carve-outs |
| Transfers, forks, continuations | **Excluded** from the article |
| Filtering | **Done entirely in code.** No curator YAML approval gate. The human review happens in the article itself. When something slips through, fix the filter rules rather than hand-editing the module list. |
| Filter calibration | While the rules are being tuned, every run produces a **filter report**: each excluded module, the rule that excluded it, and the evidence. Reviews continue until the algorithm is trusted (see [Calibration](#calibration-and-rollout)). |
| Depth | **Medium.** Every module gets a 2–3 sentence description, author credit, Forge and source links, and key facts. |
| Spotlights | **Off by default, operator-requested only.** The pipeline assumes there are no spotlights and never picks modules to spotlight itself. If the operator names one or more modules to spotlight, those get a fuller write-up in a Spotlight section. With none named, the section is omitted. |
| Series name | **"New Modules on Puppet Forge – {Month} {Year}"**. "Puppet" stays in the name for search keywords and to distinguish it from other software called "Forge". |
| Ordering | **By first-release timestamp, oldest first**, with ties broken by slug. The module listing and any spotlights both use this order. Nothing about the name, owner, category or any badge affects placement, so there's no advantage in an `aaaa` username. |
| Author credit | The owner's Forge **display name** (for example "Vox Pupuli", not `puppet`), linked to `https://forge.puppet.com/modules/{username}`, the Forge's listing of all that user's modules. Falls back to the username when there's no display name (see [finding 9](#verified-findings)). |
| Employee accounts | Puppet and Perforce employees publishing under personal accounts are **treated exactly like any other community member**: no marker and no special handling. |
| Post location | **Flat `posts/` folder**, next to the roundup posts and told apart by file name: `posts/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md` |
| Releases report | **No change.** `report_module_releases.py` works as-is. This feature only adds a new article. |
| Puppet compatibility (rev 4, proposed) | Modules that **declare no `puppet` requirement** in their metadata and hold no Puppet-testing badge are **still included**, but carry a visible notice that Puppet Core and Puppet Enterprise compatibility isn't confirmed, plus a call to try them and report back. Detected in code, never a filter. See [Puppet compatibility notice](#puppet-compatibility-notice). |

## Verified findings

Everything below was checked against the live Forge API rather than assumed. Scope: every
module whose first-ever release fell between 2026-01-01 and 2026-11-26 (UTC).

**1. Discovery is cheap if the API sorts by latest release.** `v3/modules?sort_by=latest_release`
returns modules newest-first. A module first released in the window must have
`current_release.created_at >= window_start`, so paging can **stop as soon as a page's
oldest `current_release` predates the window**. Reaching back to 2026-01-01 took 7 pages. A
single month takes 1–2 pages. Each module dict embeds its complete `releases` history, so the
first-release date comes from `min(created_at)` across that array with no extra requests.

**2. Existing scope filters change nothing here.** For 2026 first releases, running with and
without `module_groups=base+pe_only&hide_deprecated=true&hide_contribution=true` produced
identical candidate lists. The new pipeline **drops those filters** so that deprecated or
otherwise hidden modules appear in the filter report with a stated reason, instead of
disappearing silently upstream.

**3. Volume.** 107 first releases in the window. Two were `puppetlabs` (`audit_policy`,
`security_policy`), leaving **105 candidates** from 60+ publishers. Per month: 9, 6, 12, 6,
9, 4, 6, 3, 11, 16, 23 (November through the 26th).

**4. "First release under this name" often isn't new software.** Examples from the window:

| Module | Debut version | What it actually is |
|---|---|---|
| `puppet/cups` | 3.0.2 | Vox Pupuli adoption of `leoarnold/cups`; the changelog carries 15 of leoarnold's versions |
| `puppet/augeasproviders` | 2.5.0 | Adoption of `herculesteam/augeasproviders` |
| `puppet/authselect` | 2.0.0 | `jcpunk/authselect` is marked `superseded_by: puppet-authselect` |
| `freepenguins/influxdb` | 2.0.0 | README: "fork of …"; the name is also published by `puppetlabs`, `halyard` and 10 others |
| `marckri/sudo` | 3.2.0 | Fork of `saz/sudo`; the changelog shares 5 versions with saz |
| `bwitt/cis_security_hardening` | 1.0.0 | Continues `tomkrieger/cis_security_hardening`; 22 shared changelog versions |

**5. The obvious signals are too noisy on their own.** Each was tested and rejected as a
standalone rule:

- **A matching name under another owner.** Generic names collide heavily: a new `nginx`
  module collides with 31 older ones and `nagios` with 14, yet both can be genuinely new work.
- **Changelog versions that predate the Forge debut.** Common for genuinely new modules that
  iterated on GitHub first: `miharp/codavox` (6 earlier versions), `pdemon/kea_dhcp` (11),
  `albatrossflavour/seamstress` (5).
- **A naive README phrase scan.** It produced false positives in testing:
  - `moved from` matched inside "re*moved from*"
  - `transferred` matched "agents can be transferred"
  - `formerly` matched "Sicura (formerly SIMP)"
  - `fork of` matched a README's passing mention of an unrelated project's fork

  The phrase is only reliable when it's **immediately followed by a link** to the module
  being forked.

**6. Combined signals are accurate on this sample.** The rule set in
[Filter rules](#filter-rules) excludes **19 transfers/forks and 4 low-quality uploads**,
leaving **82 included modules**. Manual spot-checks of every excluded module's README found
no false positives. Unknown false negatives will exist, and the calibration phase exists to
find them.

**7. Monthly output after filtering:**

| Month | Candidates | Transfer/fork | Low quality | **Included** |
|---|---|---|---|---|
| 2026-01 | 9 | 4 | 2 | **3** |
| 2026-02 | 6 | 1 | 0 | **5** |
| 2026-03 | 12 | 3 | 0 | **9** |
| 2026-04 | 6 | 0 | 0 | **6** |
| 2026-05 | 9 | 1 | 0 | **8** |
| 2026-06 | 4 | 0 | 1 | **3** |
| 2026-07 | 6 | 1 | 0 | **5** |
| 2026-08 | 3 | 0 | 0 | **3** |
| 2026-09 | 11 | 2 | 0 | **9** |
| 2026-10 | 16 | 4 | 0 | **12** |
| 2026-11 (to 26th) | 23 | 3 | 1 | **19** |

Expect 3–20 modules per post. No month has dropped to zero yet, but the pipeline must handle
it (see [Empty months](#empty-months)).

**8. Fields that look useful but aren't populated.** `validation_score` and `malware_scan`
were `null` for all 105 candidates. Every candidate had a `metadata.source` URL. None were
deprecated, and none had every release deleted. The quality rules below therefore rest on
README length and name patterns. The deprecation and deletion rules stay in as cheap
insurance.

**9. Display names are available from the public API, with no API change needed, but not
in the module payload.** The module's embedded `owner` object only carries `uri`, `slug`,
`username` and `gravatar_id`. A separate `v3/users/{username}` call returns `display_name`,
for example `puppet` → **"Vox Pupuli"**, `albatrossflavour` → "Tony Green", `datajt` →
"Data JT". It also returns `module_count`, `release_count` and the account's `created_at`.

That's one request per **distinct owner**, cached for the run. Across the 49 distinct 2026
owners:

- **41** have a display name distinct from their username.
- **7** have a display name identical to their username (`bwitt`, `deric`, `marckri`,
  `pheeef`, `psreed`, `saksham`, `samuraiii`).
- **1** has an empty one (`kfrlabs`).

The rule is to use `display_name` when it's non-blank and fall back to `username` otherwise.
For the 7 identical cases the result is the same either way.

**10. Owner-page URL.** `https://forge.puppet.com/modules/{username}` is the Forge's
namespace page, which lists all of that user's modules. Its Next.js route is
`/modules/[namespace]`. Do **not** use `/users/{username}`. It redirects to
`/modules/users/{username}`, which the Forge routes as a *module* page
(`/modules/[namespace]/[name]`) for a module called `users/{username}`.

**11. Compatibility is declared in `metadata.requirements`, and many new modules don't
declare Puppet.** Each entry is `{name, version_requirement}`. Checking the 105 candidates for
an entry named `puppet`:

| | Candidates | Of the 82 included |
|---|---|---|
| Declares a `puppet` requirement | 71 | 59 |
| Doesn't | 34 | 23 |

So **23 of the 82 included modules (28%)** would carry the notice. By month it ranges from 0
(March, May) to 5 of 5 in July (three of those are `halyard` modules with an empty
requirements list), and October is 6 of 12. The modules that don't declare Puppet include ones
that list other requirements only (for example just `openbolt`, as in `miharp/ovadm`), ones
with an empty list, and test uploads that the quality rules already drop.

**12. The Validated badge is `endorsement == "validated"`, and it's independent of the
`puppet` requirement.** The module payload carries `endorsement` (`supported`, `validated`,
`approved`, `partner` or null) and a separate boolean `supported`. In a 700-module sample, 46
modules are `validated`, and **none of those 46 declares a `puppet` requirement**. So the
badge can't be inferred from the requirements, and a missing `puppet` requirement doesn't mean
a module is unvetted. The two signals have to be read separately. All 105 new candidates have
`endorsement: null`, as expected for modules too new to be in a test harness. The check must
still read the field at run time, since a badge could be awarded between a module's debut and
the discovery run.

**Feedback links exist.** 31 of the 34 flagged candidates publish an `issues_url`
(`metadata.issues_url` or the module-level `issues_url`). The other 3 have a `source` URL.

## Definitions

- **Window**: the target calendar month, inclusive, using the **UTC date** of
  `created_at`. This is the same date basis as `01_discover_modules.py` and the releases
  report.
- **First release date**: `min(created_at)` over **all** entries in the module's `releases`
  array, **including deleted ones**. A module whose first release in 2025 was later yanked
  and republished in 2026 is not new.
- **Candidate**: a module whose first release date falls in the window and whose owner isn't
  in `excluded_owners`.
- **Window version**: the newest **non-deleted** release created inside the window. This is
  the version the post shows. A module that debuted at 0.1.0 and reached 0.4.0 within the
  month is listed as 0.4.0, with "4 releases this month" noted. Releases after the window are
  ignored, matching the roundup's "latest within the month" convention.

## Filter rules

All rules live in [scripts/lib/new_module_filters.py](../../scripts/lib/new_module_filters.py)
as **pure functions** over pre-fetched data. Their thresholds, patterns and on/off switches
live in `config/new_modules_filters.yaml`. Every rule returns a stable **rule ID**, a
**verdict** (`exclude` or `signal`), and **evidence**, which is a short human-readable string
that ends up in the filter report.

A candidate is **excluded if any `exclude` rule fires**. `signal` results never exclude. They
are recorded so the filter report can show near-misses, the modules most likely to be false
negatives.

### Scope

| ID | Rule | Measured hits |
|---|---|---|
| `S1_excluded_owner` | Owner slug is in `excluded_owners` (default `[puppetlabs]`) | 2 |

Out-of-scope modules are counted in the report but not listed. The roundup covers them.

### Eligibility

| ID | Rule | Measured hits |
|---|---|---|
| `E1_all_releases_deleted` | Every release has a non-null `deleted_at` | 0 |
| `E2_deprecated` | The module has a non-null `deprecated_at` | 0 |

### Quality

| ID | Rule | Default | Measured hits |
|---|---|---|---|
| `Q1_placeholder_name` | Module name matches the placeholder pattern | `^(test\|hello_?world\|example\|demo\|sample\|my_?module\|foo\|bar\|tmp\|temp)\d*$` | 3 (`joseph/test`, `joseph/test2`, `saksham/helloworld`) |
| `Q2_readme_too_short` | README is shorter than N characters (whitespace-trimmed) | 500 | 5: the three above, plus `icann/debian` (284 chars) and `puppet/cups` (0 chars; also excluded by T2) |
| `Q3_no_source` | `metadata.source` is empty | — | 0 |

`Q2` has a practical justification as well as a quality one. A 2–3 sentence description
can't be written honestly from a README with nothing in it.

### Transfer, fork and continuation

| ID | Rule | Measured hits |
|---|---|---|
| `T1_supersedes_existing` | Another module's `superseded_by.slug` or `deprecated_for` names this module | 1 |
| `T2_continues_version_line` | The changelog lists one or more versions **lower than** the debut version that also exist as Forge releases of an **older module with the same name** | 13 |
| `T3_declared_fork` | README contains a fork or continuation phrase (`fork of`, `forked from`, `continuation of`, `successor to`, `migrated from`, `previously published as`) **followed within 80 characters by a Markdown link or a Forge `owner/name` reference**. Use word boundaries. | 9 (2 not caught by any other rule) |
| `T4_mature_debut` | Debut version's major is ≥ 2 **and** either an older same-name module exists or the changelog has pre-debut versions | 14 (3 not caught by any other rule) |

Combined: **19 distinct exclusions.**

**Data needed beyond the listing.** T1 and T2 need the other modules that share this name.
Get them with `v3/modules?query={name}`, then filter for an exact `name` match and an
earlier first release. T2 and T3 need the full `changelog` and `readme`, from
`v3/modules/{slug}`. That adds 2 requests per candidate: about 10–50 a month, sent with a
small delay.

### Signals (recorded, never exclude)

These show up in the filter report as near-misses. They are the first place to look when a
fork slips into the article.

| ID | Signal |
|---|---|
| `W1_same_name_exists` | An older module with the same name exists under another owner |
| `W2_pre_forge_history` | The changelog has versions older than the debut version, with no Forge overlap |
| `W3_fork_phrase_unlinked` | A fork or continuation phrase appears without a nearby link |
| `W4_major_debut_alone` | Debut major ≥ 2 with no corroborating signal |
| `W5_new_account` | The owner's Forge account was created inside the window. Informational only. |

### Overrides (last resort)

`config/new_modules_filters.yaml` holds `force_include` and `force_exclude` lists, keyed by
slug. **Each entry requires a `reason`.** They exist for the case where something slips into
the article and no general rule can catch it without collateral damage. When a rule *can*
catch it, change the rule instead. Every override that's applied is listed in the filter
report so overrides don't accumulate unnoticed.

Off-topic uploads (for example, an SEO-auditing tool published as a Puppet module) are the
expected main use of `force_exclude` until a pattern emerges that a rule can catch.

### Ground-truth labels

`config/new_modules_labels.yaml` builds up a human-labelled answer key as calibration
reviews happen:

```yaml
# slug: {expected: include|exclude, reason: "...", labelled: YYYY-MM-DD}
puppet-cups:            {expected: exclude, reason: "Vox Pupuli adoption of leoarnold/cups", labelled: 2026-12-01}
datajt-proxmox_virtual_environment: {expected: include, reason: "genuinely new", labelled: 2026-12-01}
```

`new_modules_discover.py --check-labels` runs the rules over every labelled module and
reports any disagreement. This is the regression harness for rule changes. A rule edit that
fixes this month's escapee mustn't break a previously labelled month.

## Puppet compatibility notice

**Status: proposed in rev 4.** Some included modules don't declare Puppet compatibility in
their metadata. They also haven't been through the test harness that earns the Validated
badge, so nobody can yet assure readers they work on Puppet Core or Puppet Enterprise. The post
still promotes them, but says so plainly and invites readers to try them and report back.

**Messaging focus.** The compatibility wording is about Puppet Core, Puppet Enterprise and the
Validated badge, and about inviting readers to help test. It states only what a module has
declared in its metadata and which badge it holds. See
[Messaging focus](#messaging-focus-perforce-products) for how that's kept in place.

This is a **classification, not a filter rule.** It never excludes a module. It lives in
`scripts/lib/new_module_compat.py` as a pure function over the module's metadata and
endorsement, with unit tests alongside the filter rules.

### Detection

Inputs: `current_release.metadata.requirements` and the module's `endorsement`. The metadata
is the **current release's**, since that's what a reader installs today. If the current release
came after the window, the discover summary notes that.

A module gets **`compat_notice: true`** when both of these hold:

1. its `requirements` has **no entry named `puppet`** (case-insensitive), and
2. its `endorsement` is not in `waive_notice_endorsements` (default `[validated, supported]`).

A module that declares nothing, or lists other requirements only, is treated the same way: no
Puppet version is declared.

**Why only `validated` and `supported` waive the notice:** both describe testing against
Puppet. `approved` is a documentation and maintenance review, and `partner` describes who
published it, so neither says the module works on Puppet. All of these badges are rare on
first releases (none of the 105 candidates had any), so this mostly future-proofs the rule.
In config:

```yaml
compatibility:
  waive_notice_endorsements: [validated, supported]
  # a requirement name that counts as declaring Puppet support
  puppet_requirement_names: [puppet]
```

**What the check deliberately doesn't do:**

- **No inference from the README.** A README that says "tested on Puppet 8" doesn't change the
  result. Metadata is the machine-readable declaration, and readers of the Forge page see the
  same thing. Whether a README mentions Puppet versions is recorded as evidence in the filter
  report so you can see likely false positives, the same near-miss approach the filter rules
  use.
- **No judgment about whether it works.** These modules may well run fine on Puppet. The
  notice says compatibility *isn't confirmed*, never that the module is incompatible.
- **No reading of version ranges.** A `puppet` requirement counts as declared whatever its
  range. Checking that a range is sensible is a different problem.

### Discovery JSON additions

These replace the single `puppet_requirement` field:

```json
"requirements": [{"name": "openbolt", "version_requirement": ">= 5.0.0 < 6.0.0"}],
"puppet_declared": false,
"puppet_requirement": null,              // the puppet range, e.g. ">= 7.0.0 < 9.0.0", when declared
"endorsement": null,
"compat_notice": true,
"compat_notice_text": "No Puppet version is listed in its metadata. It hasn't earned the Validated badge yet.",
"compat_evidence": {"readme_mentions_puppet_versions": false},
"feedback_url": "https://github.com/datajt/puppet-glpi/issues"
```

`feedback_url` is `issues_url` when present, then `source_url`, then null (the template then
omits the link).

`compat_notice_text` is built by code from fixed sentences held in config, so the wording
can't drift into a claim the data doesn't support. It's two sentences joined:

| Part | Condition | Sentence |
|---|---|---|
| Declaration | always | "No Puppet version is listed in its metadata." |
| Badge | `endorsement` is null | "It hasn't earned the Validated badge yet." |
| Badge | `approved` or `partner` | "It holds the {Approved or Partner} badge, which isn't a Puppet compatibility test." |

### Output in the post

The template gets three additions (see `templates/new-modules-roundup.md`):

1. **A short conditional callout** in the intro, emitted only when at least one module has
   `compat_notice: true`. It sits after the optional intro hook and before the "This month"
   lead-in sentence, so the intro stays one continuous block and readers reach the module list
   quickly. It's a blockquote with a bold "Puppet compatibility" lead, with no heading of its
   own: a heading there would leave the lead-in sentence stranded under it. It stays to about
   three sentences: the count, why those modules are marked, a one-line invitation to try them
   and report back, and a link to the full explanation (see item 3).
2. **A per-module notice line** under the facts line of each flagged module, with the
   generated `compat_notice_text` and a link to `feedback_url`.
3. **A conditional "What the Compatibility Warning Means" section** after "How Modules Make
   This List", holding the full explanation: what the marker means, that it isn't a verdict on
   whether the module works, the invitation to test and report back, and a tip that authors
   can remove the warning by listing tested Puppet versions in `metadata.json`. The callout
   links to it by anchor (`#what-the-compatibility-warning-means`), so the heading text is
   fixed. It's emitted exactly when the callout is, so the link never dangles.

A **spotlighted** module with `compat_notice: true` repeats the notice line in its Spotlight
block, so a longer write-up never promotes it without the warning. Modules without
`compat_notice` render exactly as before, and the callout and explanation section are removed
when no module is flagged. When a module declares a Puppet requirement, the facts line shows it
(`Puppet >= 7.0.0 < 9.0.0`). When it doesn't, the facts line omits the requirement, as it
does for any fact with no data. Only the Puppet requirement is ever shown there.

### Messaging focus: Perforce products

The compatibility messaging is about Puppet Core, Puppet Enterprise and the Validated badge,
and about inviting readers to help test. It reports only what a module declared in its
metadata and which badge it holds. Three things keep it that way:

1. **Generated text is built from fixed strings.** The callout, the per-module notice, the
   explanation section and the facts line use fixed sentences plus a short allowlist of
   fields: the module's Puppet requirement, its badge name and its feedback link. No other
   requirement entry or free text from the metadata reaches them. A unit test renders every
   generated string for each case and asserts that it contains only the fixed sentences and
   those allowlisted fields.
2. **Content guidance is positive.** The skill's `references/content-yaml.md` tells the writer
   to describe what each module does for Puppet users, in factual terms, focused on the
   module's own function. `intro_hook` and any spotlight write-up follow the same rule.
3. **The polish pass reads for it.** The post-polish checklist includes a read-through of the
   module descriptions for tone and focus.

Module names, links and verbatim README usage snippets are facts about the module and are
used as they are.

### Reporting and calibration

- The **filter report** gets a "Compatibility notices (n)" section listing each flagged
  module, its declared requirements, its endorsement and the README evidence. This is part
  of the six-month calibration review.
- The discover summary prints how many modules were flagged.
- Corrections follow the same rule as filters: if a flagged module shouldn't be flagged,
  change the rule or config, add a label, and avoid per-module overrides. Labelled entries in
  `new_modules_labels.yaml` gain an optional `expected_compat_notice: true|false`, and
  `--check-labels` verifies it.

### Open points for you

- **Tone and wording** of the note and notice line are a first draft for you to edit.
- **Whether `approved` and `partner` should waive the notice** (proposed: no).
- **Whether modules that do declare a `puppet` requirement** need any mention (proposed: no,
  they render as normal).

## Pipeline

The structure mirrors the roundup: deterministic scripts do the mechanical work, Claude
writes the content YAML and does the polish pass, and a human reviews the post. The scripts
use a `new_modules_` prefix instead of `NN_`, because `NN_` means "stage N of the puppetlabs
roundup."

| Step | Who | Command / output |
|---|---|---|
| 1. Discover + filter | script | `new_modules_discover.py --month November --year 2026` → `data/november_2026_new_modules.json`, `data/november_2026_new_modules_filter_report.md`, `data/new_modules_readmes/{slug}.md` |
| 2. Filter review gate | human | **Calibration phase only.** The skill stops and presents the filter report. See [Calibration](#calibration-and-rollout). |
| 3. Content YAML | Claude | `data/november_2026_new_modules_content.yaml` (descriptions, highlights, and any operator-requested spotlights) |
| 4. Generate | script | `new_modules_generate.py --discovery … --content …` → `posts/2026-11 November 2026 New Modules on Puppet Forge.md` |
| 5. Polish + validate | Claude | Rewrite the intro and closing and check facts against the READMEs. Then run `new_modules_generate.py --validate <post>`. |
| 6. Article review | human | The final review happens in the post. Filter escapes found here go back into rules and labels. |

### `scripts/new_modules_discover.py`

```
Usage:
    python scripts/new_modules_discover.py --month November --year 2026
    python scripts/new_modules_discover.py --start-date 2026-01-01 --end-date 2026-11-30 --report-only
    python scripts/new_modules_discover.py --check-labels
```

1. Resolve the window and print `Resolved range: <start> to <end>` to stderr. As with the
   releases report, the script computes dates; the skill doesn't.
2. Page `v3/modules?sort_by=latest_release` with no scope filters, stopping per
   [finding 1](#verified-findings).
3. Compute each module's first release date. Keep candidates, and count `S1` exclusions.
4. For each candidate, fetch `v3/modules/{slug}` (full README and changelog) and
   `v3/modules?query={name}` (same-name modules). For each **distinct owner**, fetch
   `v3/users/{username}` once for the display name and account age (see
   [finding 9](#verified-findings)).
5. Run the rule engine and apply overrides.
6. Write the outputs below, then print a summary: the resolved range, candidates, included,
   excluded by rule, near-misses, overrides applied and label disagreements.

`--report-only` writes only the filter report and skips the per-module JSON detail needed for
writing. Use it for multi-month backtests during calibration.

**Discovery JSON** (`data/{month}_{year}_new_modules.json`): one object per candidate,
included and excluded alike. Document it in `data/SCHEMA.md`.

```json
{
  "window": {"start": "2026-11-01", "end": "2026-11-30"},
  "generated_at": "…",
  "filters_config_sha": "…",
  "out_of_scope_count": 0,
  "modules": [{
    "slug": "datajt-proxmox_virtual_environment",
    "owner": "datajt",
    "author_name": "Data JT",          // display_name, or username if blank
    "name": "proxmox_virtual_environment",
    "decision": "include",
    "rule_hits": [],
    "signals": [],
    "override": null,
    "first_release_at": "2026-11-06T14:02:11Z",   // UTC; the sort key
    "first_release_date": "2026-11-06",
    "debut_version": "0.1.0",
    "window_version": "0.1.2", "window_version_date": "2026-11-20",
    "releases_in_window": 3,
    "forge_url": "https://forge.puppet.com/modules/datajt/proxmox_virtual_environment",
    "owner_url": "https://forge.puppet.com/modules/datajt",
    "source_url": "https://github.com/…",
    "summary": "Manages Proxmox Virtual Environment resources declaratively via the PVE REST API.",
    "license": "Apache-2.0",
    "operatingsystems": ["Debian", "Ubuntu"],
    "puppet_declared": true,
    "puppet_requirement": ">= 7.0.0 < 9.0.0",
    "compat_notice": false,
    // plus the other compatibility fields; see "Puppet compatibility notice"
    "dependencies": ["puppetlabs/stdlib"],
    "task_count": 0, "plan_count": 0,
    "pdk": true,
    "readme_path": "data/new_modules_readmes/datajt-proxmox_virtual_environment.md",
    "readme_chars": 18234
  }]
}
```

READMEs are saved as separate files rather than inlined in the JSON. Some run to hundreds of
KB, and the content step needs to read them selectively.

**Filter report** (`data/{month}_{year}_new_modules_filter_report.md`). It's Markdown
because a person reads it.

```markdown
# New modules filter report — November 2026
Resolved range: 2026-11-01 to 2026-11-30 · Candidates: 23 · Included: 19 · Excluded: 4 · Out of scope (puppetlabs): 0

## Excluded (4)
| Module | Debut | Rule | Evidence |
|---|---|---|---|
| arakmar/clamav | 3.0.0 | T4_mature_debut | debut major 3; 7 older same-name modules (simp/clamav 2016, …) |
| arakmar/etckeeper | 3.0.0 | T2_continues_version_line | changelog shares 7 versions with bodgit/etckeeper |
| freepenguins/omsa | 4.0.0 | T2_continues_version_line | changelog shares 1 version (3.0.1) with vpgrp/omsa |
| icann/debian | 0.1.1 | Q2_readme_too_short | README 284 chars < 500 |

## Included with signals — check these for missed forks (n)
| Module | Debut | Signals |
...

## Included, no signals (n)
(names only)

## Compatibility notices (n)
| Module | Requirements declared | Endorsement | README mentions Puppet versions |
|---|---|---|---|
| datajt/glpi | none | none | no |

## Overrides applied (n)
## Label disagreements (n)
```

Each excluded row links the module's Forge page so you can check it in one click.

### Content YAML (`data/{month}_{year}_new_modules_content.yaml`)

Claude writes this file from the discovery JSON and the saved READMEs. The spec for it
belongs in the skill's `references/content-yaml.md`.

```yaml
month: November
year: 2026
intro_hook: "Optional one-line observation for the intro, e.g. three Proxmox modules from one author."
spotlights: []                   # empty unless the operator named modules to spotlight;
                                 # each slug must also appear in modules
# spotlights:
#   - slug: datajt-proxmox_virtual_environment
#     title: "Declarative Proxmox, end to end"
#     write_up: |
#       Two short paragraphs: the problem it solves, how it approaches it, who it's for.
#     usage: |                   # optional; must be copied from the README, never invented
#       proxmox_virtual_environment_vm { 'web01': ... }
modules:                         # exactly one entry per included slug
  - slug: datajt-proxmox_virtual_environment
    description: "2–3 sentences, present tense, describing what the module does."
    highlights:                  # 0–3 bullets of notable capabilities from the README
      - "..."
```

**Spotlights are operator-requested.** The skill never chooses them. The operator names the
modules when invoking the command, for example
`/new-modules November 2026 --spotlight datajt-glpi,albatrossflavour-soundwave`. Only
those slugs go in `spotlights`, and each must be an included module. A slug naming an
excluded or unknown module stops the run with an error rather than being skipped. The order
of the `spotlights` list doesn't matter: the generator renders spotlights in first-release
order, the same as the main listing. Spotlight write-ups follow the same accuracy rule as
descriptions, below.

**Accuracy rule:** every description and highlight must be supported by the README or
metadata. First releases rarely have meaningful changelogs, so the README is the main source.
Never infer features from the module name.

### `scripts/new_modules_generate.py`

```
Usage:
    python scripts/new_modules_generate.py --discovery data/november_2026_new_modules.json \
        --content data/november_2026_new_modules_content.yaml
    python scripts/new_modules_generate.py --validate "posts/2026-11 November 2026 New Modules on Puppet Forge.md" \
        --discovery data/november_2026_new_modules.json
```

Generation:

1. Load the template from `templates/new-modules-roundup.md`.
2. Validate the content YAML against the discovery JSON before writing anything:
   - every `include` slug has exactly one `modules` entry
   - no `exclude` slug or unknown slug appears
   - each spotlight slug appears in `modules` (and so is an included module)
   - each description is 1–4 sentences (warn outside 2–3)
   - there are at most 3 highlights per module
3. Fill the template. If `spotlights` is empty, remove the Spotlight section entirely. Module
   blocks and spotlights are sorted by `first_release_at`
   ascending, with ties broken by slug. Order is never decided by name, owner or category.
   The author link is `[{author_name}](https://forge.puppet.com/modules/{owner})`. Facts
   lines are built from discovery JSON fields only, and a fact with no data is omitted rather
   than left as a blank placeholder. For modules with `compat_notice: true`, add the notice
   line. If at least one module is flagged, keep the compatibility callout (filling its counts)
   and the "What the Compatibility Warning Means" section, otherwise remove both.
4. Write to `posts/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md`.

`--validate` runs the post-polish checks against an edited post:

- no `{{`/`}}` tokens remain
- every included module still has a block
- no excluded module appears
- module blocks are still in first-release order (hand edits can reorder them)
- every module block has a Forge link and an author link to `forge.puppet.com/modules/{owner}`
- the AI Disclosure section is present
- every module with `compat_notice: true` still has its notice line
- the compatibility callout and the "What the Compatibility Warning Means" section are both
  present exactly when at least one module is flagged, and the callout's anchor link matches
  that heading's slug

**Unlike Stages 3 and 4 of the roundup, validation failures exit non-zero.** The roundup's
"warnings, exit 0" behaviour is a known trap (see CLAUDE.md), and a new script shouldn't
repeat it.

**AI Disclosure is not duplicated.** The roundup keeps the disclosure text in both its
template and a Python constant, and has to keep the two in sync by hand. Here the generator
emits the template's disclosure section unchanged, with no Python copy.

### Empty months

If no candidate is included, the discover step says so plainly. The skill reports it and
asks whether to skip the month or fold it into the next post. It never generates an empty
post.

## Calibration and rollout

Calibration is a mode switch in `config/new_modules_filters.yaml`
(`calibration_mode: true` to start).

**Phase 0: backtest, before the first post.**

1. Run `--report-only` over 2026-01-01 → 2026-11-30 and present the full filter report.
2. You label every excluded module and every included-with-signals module, plus anything else
   that looks wrong. Those labels seed `config/new_modules_labels.yaml`.
3. Fix rules until `--check-labels` reports zero disagreements.

These candidates from the measured sample deserve an early look. The rules currently
**include** all of them.

| Module | Debut | Why it's worth a look |
|---|---|---|
| [puppet/openproject](https://forge.puppet.com/modules/puppet/openproject) | 1.1.0 | Possible missed Vox Pupuli migration: its changelog has a 1.0.0 that isn't on the Forge |
| [puppet/networkmanager](https://forge.puppet.com/modules/puppet/networkmanager) | 0.1.0 | Possible missed migration: older `camptocamp/networkmanager` and `jednoprsak/networkmanager` exist |
| [arakmar/nagios](https://forge.puppet.com/modules/arakmar/nagios) | 1.0.0 | Generic name shared with 14 older modules; no fork phrase or version overlap found |
| [slauger/etckeeper](https://forge.puppet.com/modules/slauger/etckeeper) | 1.0.0 | Generic name shared with 3 older modules; no fork phrase or version overlap found |
| [davidiss/linux_basics](https://forge.puppet.com/modules/davidiss/linux_basics) | 1.0.0 | Possibly a personal baseline rather than a reusable community module |
| [davidiss/server_configuration_baseline](https://forge.puppet.com/modules/davidiss/server_configuration_baseline) | 1.0.0 | Same as above |
| [jaiganesh6999/seowebchecker](https://forge.puppet.com/modules/jaiganesh6999/seowebchecker) | 1.0.0 | Possibly off-topic: an SEO-auditing tool packaged as a module |

**Phase 1: calibration (live months).** The skill stops after discovery and presents:

- the filter report
- the excluded list, with rule and evidence
- the near-miss list

You confirm or correct. Corrections become a rule change where possible, with a new label
either way. Then the run continues.

**Exit criterion:** calibration lasts **six months**. The gate stays on for the first six live
monthly posts. After the sixth, review the filter-correction history and the
`--check-labels` result, and if you're satisfied, set `calibration_mode: false`. If recent
months still produced corrections, extend calibration rather than exiting on the calendar
alone. The discover summary prints which live month of the six the run is in, counted from
`calibration_started` in `config/new_modules_filters.yaml`.

**Phase 2: steady state.** There's no gate. The filter report is still written, and its
summary line (included, excluded by rule, near-miss count) appears in the hand-off message.
Corrections found during the article review still go back through rules and labels.

## Proposed file layout

```
config/
  new_modules_filters.yaml          # NEW — excluded_owners, thresholds, patterns, rule toggles,
                                    #       calibration_mode, calibration_started,
                                    #       force_include/force_exclude,
                                    #       compatibility (waive_notice_endorsements, …)
  new_modules_labels.yaml           # NEW — human-labelled answer key
scripts/
  lib/
    forge_api.py                    # EXTEND — iter_modules_by_latest_release(session, since),
                                    #          get_module(session, slug),
                                    #          find_modules_by_name(session, name),
                                    #          get_user(session, slug)
    new_module_filters.py           # NEW — rule engine (pure; no network)
    new_module_compat.py            # NEW — Puppet compatibility classification (pure)
    date_utils.py                   # REUSE — month → (start, end) window
  new_modules_discover.py           # NEW
  new_modules_generate.py           # NEW
templates/
  new-modules-roundup.md            # NEW — first pass included with this spec
.claude/
  commands/new-modules.md           # NEW — /new-modules [Month] [Year]
  skills/new-modules-roundup/
    SKILL.md                        # NEW
    references/content-yaml.md      # NEW — schema, operator-requested spotlights, accuracy rule
    references/post-polish.md       # NEW — intro/closing rewrite, checklist
tests/
  test_new_module_filters.py        # NEW — unit tests per rule, fixtures from the 2026 sample
```

**Flat `posts/` is safe.** The only code that reads `posts/` is
`posts_attribution_cache.build_pr_author_cache()`, which globs `posts/*.md` and therefore
*will* read new-module posts. It only matches the exact
`[#N](pull-url) ([login](github-url))` shape that the roundup's changelog enrichment
produces. New-module posts don't contain that shape, and if one ever did, the credit would
still be correct. No code change is needed.

Two places that look up a month's post must match the **full file name**, not just the
`YYYY-MM` prefix, now that each month has two posts side by side:

- the roundup skill's "a post for this month already exists" check
- this feature's own skill, in the same step

**Why the rule engine is pure:** the network-derived inputs (same-name modules, user record,
README, changelog) are fetched once by the discover script and passed in. The rules can then
be unit-tested from saved fixtures, and `--check-labels` can re-run them without re-fetching
when the fixtures are cached.

### Skill outline (`new-modules-roundup`)

0. Resolve the target month. Default to the previous calendar month and state that in one
   line. Check whether `posts/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md`
   already exists. Match the full name, since the roundup post for the same month sits next
   to it.
1. Run discover and read the summary. If nothing is included, see
   [Empty months](#empty-months).
2. **If `calibration_mode` is true, stop.** Present the filter report and wait for
   confirmation or corrections. Apply corrections through rules and labels, and re-run
   discover if the rules changed.
3. Write the content YAML, reading each included module's saved README. Leave `spotlights`
   empty unless the operator named modules to spotlight, and never pick spotlight modules
   yourself.
4. Generate the post. A non-zero exit means fix the YAML.
5. Polish: rewrite the intro and closing, and check every description against its README.
   Then run `--validate`.
6. Report:
   - the post path and module count
   - which modules were spotlighted, if the operator requested any
   - the filter summary
   - in calibration, any rule or label changes made this run

   Leave the post uncommitted.

## Documentation to update (part of implementation)

- [CLAUDE.md](../../CLAUDE.md): command table, Key Files, and a note that this is a second,
  independent pipeline.
- [AGENTS.md](../../AGENTS.md): add a "New Modules on Puppet Forge" section with its own
  generation rules and validation checklist. The existing rules are written for the roundup.
- [scripts/README.md](../../scripts/README.md): per-script sections.
- [data/SCHEMA.md](../../data/SCHEMA.md): the discovery JSON, content YAML and filter report.

## Verification plan

1. **Backtest reproduces the baseline.** `--report-only` over 2026-01-01 → 2026-11-26 should
   give about 105 candidates, 19 T-rule exclusions and 4 Q-rule exclusions. Small drift is
   expected as modules change, but any large delta must be explained.
2. **Unit tests per rule** cover the positive and false-positive cases from
   [finding 5](#verified-findings):
   - "removed from" must not trigger T3
   - a passing mention of an unrelated project's fork must not trigger T3
   - a new `nginx` module with no other signals must be included
3. **`--check-labels` is clean** once the Phase 0 labels exist.
   - **Compatibility notice baseline:** the backtest should flag about 23 of 82 modules.
     Spot-check that `puppet/openproject` is flagged and that a module declaring a `puppet`
     requirement is not.
   - **Generated-text test:** render every generated string for each case and assert it
     contains only the fixed sentences and the allowlisted fields (see
     [Messaging focus](#messaging-focus-perforce-products)).
   - **Unit tests** (fixtures from real modules, such as Validated Vox Pupuli modules like
     `puppet/systemd`):
     - a `puppet` requirement, alone or alongside others, is not flagged
     - requirements without a `puppet` entry are flagged
     - empty requirements are flagged
     - a module listing only `openbolt` is flagged
     - `endorsement: validated` waives the notice
     - `endorsement: approved` doesn't
4. **Dry-run post for October 2026** (12 modules). Generate it, run `--validate`, and
   confirm:
   - blocks are in first-release order
   - `puppet/victorialogs` is credited to **Vox Pupuli** and links to
     `https://forge.puppet.com/modules/puppet`
   - `kfrlabs` modules fall back to the username
   - no excluded module appears
5. **No regression in existing tools.** `forge_api.py` gains functions but
   `iter_forge_modules()` is unchanged, so `report_module_releases.py` output for a known
   window should be byte-identical apart from timestamps. The releases report itself isn't
   modified.

## Open questions

None outstanding at the design level. The remaining unknowns are the filter rulings, which
the Phase 0 backtest review settles.

## Not in scope

- Any change to the puppetlabs roundup's behaviour or output
- Any change to the releases report (`report_module_releases.py`)
- Moving or reorganising existing posts
- Detecting off-topic uploads by rule. These use `force_exclude` until a pattern emerges.
- Covering forks and transfers in any form. Excluded by decision. Could be revisited as a
  separate "New homes" section later.

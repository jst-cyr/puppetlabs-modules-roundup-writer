# New Modules on Puppet Forge — Implementation Spec

Status: **implemented.** Design for a second monthly article, **"New Modules
on Puppet Forge"**, that promotes modules published to the Forge **for the first time** by
anyone other than `puppetlabs`, and that readers can try with Puppet. It is built: see
`scripts/new_modules_discover.py` and `scripts/new_modules_generate.py`.

Revision 5 makes **compatibility a hard eligibility filter** and adds a **catch-up** path. A
module is featured only if it declares the Puppet versions it supports or holds a
Puppet-testing badge. Modules that don't yet qualify aren't dismissed: if they qualify within
the lookback window and haven't been featured, a later post picks them up. At launch that
includes this year's earlier modules, which get their chance in the list, marked "Published
earlier". See
[Eligibility](#eligibility) and
[Catch-up](#catch-up-earlier-arrivals-that-now-qualify), and findings 11 to 13.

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

Each month, publish a community-focused post that promotes the genuinely new modules that
landed on the Puppet Forge during the previous calendar month and that readers can try with
Puppet. A module is included when it:

- made its **first-ever Forge release** in the month, and
- shows it's ready for Puppet, meaning it **declares the Puppet versions it supports** in its
  metadata or **holds the Validated badge** (see [Eligibility](#eligibility)).

It's excluded when it is:

- published by `puppetlabs`, since the monthly Puppetlabs Modules Roundup already covers
  those with its 🌟 *New Module* marker
- new to its namespace but not new software: transfers (for example, Vox Pupuli adopting an
  existing module), forks, and continuations of an abandoned module
- a test upload or placeholder with too little substance to write about
- a module whose declared source repository is gone or private (a definitive 404 or 410), so
  its "Source" link would be dead and the module isn't meant for collaboration (see
  [Q4](#q4-source-link-reachability))

A module that debuts without showing Puppet compatibility isn't lost. If it later qualifies,
for example by earning the Validated badge, a later post features it once, in the main list
with a "Published earlier" note.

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
| Series name | **Pipeline and file names: "New Modules on Puppet Forge"**. **The post's H1: "New Open Source Modules on Puppet Forge – {Month} {Year}"** (changed after the first draft). "Puppet" stays in the name for search keywords and to distinguish it from other software called "Forge". "Open Source" stays in the title for every post: it explains the public-source criterion (a module whose source can't be opened is left out). The file name keeps "New Modules on Puppet Forge" because the featured-set lookup (`posts_featured.POST_GLOB`) and the skills match that file name against the posts already committed; the featured-set parser never reads the title, so both H1 wordings work. |
| Ordering | **By first-release timestamp, newest first**, with ties broken by slug (A to Z). The module listing and any spotlights both use this order. Newest first because the earlier arrivals of a catch-up would otherwise bury the month's news. Nothing about the name, owner, category or any badge affects placement, so there's no advantage in an `aaaa` username. |
| Author credit | The owner's Forge **display name** (for example "Vox Pupuli", not `puppet`), linked to `https://forge.puppet.com/modules/{username}`, the Forge's listing of all that user's modules. Falls back to the username when there's no display name (see [finding 9](#verified-findings)). |
| Employee accounts | Perforce Puppet employees publishing under personal accounts are **treated exactly like any other community member**: no marker and no special handling. |
| Post location | **Its own subfolder of `posts/`**: `posts/new-modules-on-puppet-forge/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md`. (Rev 1 to 5 kept a flat `posts/` folder, told apart by file name; see [Done in this PR](#follow-ups-for-separate-prs).) |
| Releases report | **No change.** `report_module_releases.py` works as-is. This feature only adds a new article. |
| Eligibility (rev 5) | **Hard filter.** A module is eligible only if its metadata declares a `puppet` requirement, or it holds the Validated or Supported badge. Read from the Forge API only. The harness's own results ledger isn't used (see [finding 13](#verified-findings)). |
| Catch-up (rev 5) | Modules first published within a **lookback window** (12 months, never before the **series start** of 2026-01-01) that qualify now and have **never been featured** appear once, in the same list as the month's new modules and in first-release order (newest first), with a conditional "Published earlier" note on the entry and **no cap**. "Featured" is derived from our own published posts. The launch settings let this year's earlier modules in (see [Backlog at launch](#backlog-at-launch)). |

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

| Month | Candidates | Transfer/fork | Low quality | No Puppet compatibility (E3) | **Included** |
|---|---|---|---|---|---|
| 2026-01 | 9 | 4 | 2 | 1 | **2** |
| 2026-02 | 6 | 1 | 0 | 2 | **3** |
| 2026-03 | 12 | 3 | 0 | 0 | **9** |
| 2026-04 | 6 | 0 | 0 | 2 | **4** |
| 2026-05 | 9 | 1 | 0 | 0 | **8** |
| 2026-06 | 4 | 0 | 1 | 1 | **2** |
| 2026-07 | 6 | 1 | 0 | 5 | **0** |
| 2026-08 | 3 | 0 | 0 | 1 | **2** |
| 2026-09 | 11 | 2 | 0 | 4 | **5** |
| 2026-10 | 16 | 4 | 0 | 6 | **6** |
| 2026-11 (to 26th) | 23 | 3 | 1 | 1 | **18** |
| **Total** | **105** | **19** | **4** | **23** | **59** |

E3 counts only modules that passed the transfer/fork and quality rules, so the columns sum.
Without E3 the totals were 82 included.

Expect 0–18 modules per post. **July would have no debut modules**, and four other months
would have 2 or 3, so the pipeline must handle thin and empty months (see
[Empty months](#empty-months)). Catch-up is the main way those months fill up.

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

| | Candidates | Of the 82 that pass the other rules |
|---|---|---|
| Declares a `puppet` requirement | 71 | 59 |
| Doesn't | 34 | 23 |

By month, E3 removes between 0 (March, May) and all 5 of 5 in July. Three of July's are
`halyard` modules with an empty requirements list. The modules that don't declare Puppet
include ones with an empty list, ones that list other requirements only, and test uploads
that the quality rules already drop.

**12. The Validated badge is `endorsement == "validated"`, and it's independent of the
`puppet` requirement.** The module payload carries `endorsement` (`supported`, `validated`,
`approved`, `partner` or null) and a separate boolean `supported`. In a 700-module sample, 46
modules are `validated`, and **none of those 46 declares a `puppet` requirement**. So the
badge can't be inferred from the requirements, and a module without a `puppet` requirement
isn't necessarily unvetted. The two signals are read separately, and either one qualifies a
module. All 105 new candidates have `endorsement: null`, as expected for modules too new to
have been through testing.

**13. How compatibility reaches the Forge, from the harness owner (not measured here).**
- The compatibility harness (`puppetlabs/puppet-module-compat-harness`) **tests any module on
  request**, and a module with no `puppet` requirement can still be tested and earn
  Validated. The harness exists so authors who can't test against Puppet Core or Puppet
  Enterprise themselves can find out whether there's a problem.
- Requests go through an issue form, "Request a module", labelled `module-request`.
- **The badge isn't automatic.** Maintainers create tasks monthly to award Validated to
  modules that have earned it, so there's a real **lag** between a request and the badge
  appearing in the Forge API.
- Authors almost never add a `puppet` requirement after their module's debut. So metadata
  alone won't recover modules the filter holds back, but the badge will.
- The harness publishes a results ledger (`status/ledger.json`), keyed by Forge slug. None of
  the 105 new candidates was in it, and it isn't used: the Forge API's `endorsement` is the
  only source this design reads. If compatibility detail is added to the API later, the
  design can adopt it.

Together these mean the filter would drop 23 of 82 modules, and the realistic route back for
those authors is the badge, which only arrives weeks after the debut. That's why catch-up isn't optional.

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
- **Eligible**: passes the [E3 rule](#eligibility) against the module's **current** release
  and endorsement, read at discovery time.
- **Series start**: `series_start` in config, the earliest debut date the series will ever
  consider (default `2026-01-01`, so this year's modules get a chance). No module that
  debuted before it is ever a catch-up candidate.
- **Catch-up pool**: modules whose first release date falls in
  `[max(series_start, window start − lookback), window start)`.
- **Featured**: a module whose Forge link already appears in an earlier published new-modules
  post (see [Catch-up](#catch-up-earlier-arrivals-that-now-qualify)).
- **Catch-up module**: a pool member that is eligible, passes every other rule, and hasn't
  been featured.

## Filter rules

All rules live in [scripts/lib/new_module_filters.py](../../scripts/lib/new_module_filters.py)
as **pure functions** over pre-fetched data. Their thresholds, patterns and on/off switches
live in `config/new_modules_filters.yaml`. (The one exception is Q4, which needs the network and is
described under [Quality](#quality).) Every rule returns a stable **rule ID**, a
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
| `E3_no_puppet_compat` | `metadata.requirements` has **no entry named `puppet`** (case-insensitive), **and** `endorsement` is not in `waive_endorsements` | 34 of 105 candidates; 23 of the 82 that pass the other rules |

**E3 reads the current release's metadata**, since that's what a reader installs today, and
the module's current `endorsement`. A module that declares nothing, or lists other
requirements only, fails E3 in the same way: no Puppet version is declared.

**`puppet` is a metadata key, not a product name.** It's how Forge metadata expresses a
Puppet version range. There's no separate entry for Puppet Core or Puppet Enterprise, so E3
looks for that one key. The post then labels the range with a product name (see
`requirement_labels` below), and because Puppet Enterprise includes Puppet Core, the range
also tells readers which Puppet Enterprise versions match. In config:

```yaml
eligibility:
  puppet_requirement_names: [puppet]
  # product name shown in the post's facts line for a declared requirement (the post never
  # uses the bare word "Puppet" for the product). Puppet Enterprise includes Puppet Core, so
  # a Puppet Core version range also tells readers which Puppet Enterprise versions match.
  requirement_labels: {puppet: "Puppet Core"}
  waive_endorsements: [validated, supported]
catch_up:
  lookback_months: 12      # long enough to cover slow badge turnaround; not meant to shrink
  series_start: 2026-01-01
```

**Why only `validated` and `supported` waive E3:** both describe testing against Puppet.
`approved` is a documentation and maintenance review, and `partner` describes who published a
module, so neither says it works on Puppet. All badges are rare on first releases (none of the
105 candidates had any), so the waiver matters mostly for catch-up.

**What E3 deliberately doesn't do:**

- **No inference from the README.** A README saying "tested on Puppet 8" doesn't make a module
  eligible. Metadata and the badge are the machine-readable declarations, and Forge readers
  see the same thing.
- **No reading of version ranges.** A `puppet` requirement counts as declared whatever its
  range.
- **No judgment about whether a module works.** E3 decides whether a module has shown its
  readiness, not whether it's good.

E3 uses only fields already in the paged module listing, so it runs **before** any per-module
fetch. A module that fails E3 and isn't a catch-up candidate costs nothing further.

### Quality

| ID | Rule | Default | Measured hits |
|---|---|---|---|
| `Q1_placeholder_name` | Module name matches the placeholder pattern | `^(test\|hello_?world\|example\|demo\|sample\|my_?module\|foo\|bar\|tmp\|temp)\d*$` | 3 (`joseph/test`, `joseph/test2`, `saksham/helloworld`) |
| `Q2_readme_too_short` | README is shorter than N characters (whitespace-trimmed) | 500 | 5: the three above, plus `icann/debian` (284 chars) and `puppet/cups` (0 chars; also excluded by T2) |
| `Q3_no_source` | No usable https source URL can be derived: `metadata.source`, then `metadata.project_page`, then `homepage_url`, with SSH and scp-style git addresses converted to https and `.git` stripped (`derive_source_url` in `new_module_safety.py`) | — | 0 |
| `Q4_source_unreachable` | The declared source URL (the one the post links as "Source") answers 404 or 410. Needs the network, so it runs last (see below) | `source_check` in config | 5 in the November 2026 run (for example `saksham/nginx`, and `beyondtrust/passwordsafe`, a vendor namespace: see "Review flag" below) |

`Q2` has a practical justification as well as a quality one. A 2–3 sentence description
can't be written honestly from a README with nothing in it.

#### Q4: source link reachability

A module whose declared source repository answers "not found" is excluded. Private and blocked
repositories look like this to an anonymous client (GitHub answers 404 for a private
repository), and a module whose code isn't open to readers isn't meant for collaboration: it is
probably someone's personal work, and the post's Source link would be dead. The concrete case
is `saksham/nginx`.

Q4 is the only rule that makes requests beyond the Forge, so it isn't a pure function in
`new_module_filters.py`. It lives in
[scripts/lib/new_module_source_check.py](../../scripts/lib/new_module_source_check.py), the
discover script runs it **last**, and only for modules that every other rule would include, for
debut and catch-up modules alike. That keeps the request count small (one per surviving module,
and one per distinct URL). A module with no usable source URL is not checked: Q3 already
excludes it. Q3, the Source link in the post and Q4's request all use the same URL, derived by
`derive_source_url` (an SSH address such as `git@github.com:owner/repo.git` becomes
`https://github.com/owner/repo`), so the link the post shows is exactly the one Q4 checked.

How the answer is classified. **Only a definitive not-found excludes.**

| Answer | Result |
|---|---|
| 2xx | reachable, no effect |
| 404 or 410 on HEAD, **confirmed by a GET** (HEAD is unreliable on some servers) | **exclude** |
| 405 or 501 on HEAD | ask again with GET and classify that answer |
| 3xx with a `Location` | followed by hand, at most `max_redirects` hops, re-validated each time |
| anything else: 401, 403, 429, other 4xx, 5xx, a 3xx with no `Location`, too many redirects, a timeout, a connection or TLS error, a failed DNS lookup, a URL the safety rules refuse | **inconclusive**: no exclusion, a `signal` in the report |

**Review flag.** A 404 does not prove the module is personal work. It can equally mean a private
repository, a vendor or organisation publishing a module whose source is private, or a deleted
repository, and only a person can tell a legitimate vendor from a throwaway. So Q4 exclusions
are surfaced for a human rather than buried in the long Excluded table. The filter report has a
dedicated section, **"Excluded for unreachable source: review"**, listing every Q4 exclusion (debut and
catch-up modules alike) with the module, the Forge owner and display name, the first-release date,
the source URL and the HTTP status, under a one-line note saying what a 404 can mean and that the
person should look at the publishers that might be legitimate vendors. The discover summary prints
the same list, and the calibration gate (Step 2 of the skill) shows it to the user. The decision
for now is to leave such modules out (Q4 already does), so no `force_exclude` is needed. The Forge's
owner record (`username`, `display_name`, `module_count`, `release_count`, `created_at`) has no
field that says whether an owner is an organisation or a vendor, so the section makes no guess:
it shows the display name and leaves the judgement to the person. The URL and status come from the
discovery record's `unreachable_source` field (see [the schema](../../data/SCHEMA.md)).

An inconclusive result never excludes, because it says nothing about whether the repository
exists: 403 and 429 are rate limits or blocks, 5xx and timeouts are transient. A failed DNS
lookup is deliberately **not** treated as a definitive "no such host": a resolver that is
misconfigured, offline or behind a proxy fails the same way for every host, and a single such
run would exclude every module. The module stays in, with a signal for a human to look at, and
the report's "Included with signals" table shows the URL and the reason.

The URL is untrusted Forge metadata, so the check is a poor SSRF tool by construction:

- only `https`, the standard port, no credentials in the URL, no IP-address hosts, no
  single-label hosts. An `http` source is **refused as inconclusive**, not excluded: it was never
  requested, so nothing is known about the repository, and an on-path attacker could forge a
  404 on a cleartext request. A redirect to `http` is refused the same way
- the host's addresses are resolved first and **every** one must be public (no loopback,
  private, link-local, reserved, multicast or unspecified address, including IPv4-mapped IPv6).
  A host that resolves to a non-public address is **refused as inconclusive**, not excluded,
  because that says nothing about the repository, and the request is never made
- redirects are followed by hand and each hop is validated again from scratch (including the same
  character rules as the first URL, and a check that the host read by the check is the host the HTTP
  library would connect to), so a redirect to a private address, to `http`, or with a backslash that
  would make the two disagree is refused
- HEAD first, then at most one GET that is closed without reading the body: no response body is
  ever downloaded, and only the status code and the `Location` header are used
- no cookies, no credentials of any kind (not even from a `.netrc` file), the project's generic
  User-Agent, a short timeout, and a delay before every request
- any exception is inconclusive. The check never stops the run

One gap is not closed: the name is resolved to check it and then resolved again by the HTTP
library to connect, so a hostile DNS server could answer differently the second time (DNS
rebinding). The impact is limited to a status-code-only GET or HEAD request to a host the
attacker chose, with the answer never shown or stored. Separately, each source request reveals the
operator's IP address to the source host, which is the price of checking the link at all.

Config (`config/new_modules_filters.yaml`): the rule's on/off switch is `rules.Q4_source_unreachable`
(the existing switch for every rule), and its settings are:

```yaml
source_check:
  timeout_seconds: 8      # connect and read timeout for each request
  max_redirects: 3        # at most 10
  delay_seconds: 0.5      # wait before every request
```

The filter report's excluded table shows the rule and, as evidence, the URL and the status
(`source https://github.com/saksham/puppet-nginx returned HTTP 404 (confirmed by GET)`). The
label file can hold a label for a module excluded this way (`saksham-nginx`), but it states the
outcome, not the rule, and `--check-labels` makes live requests (so it is not an offline check) and
the answer can change if the repository is made public.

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

## Catch-up: earlier arrivals that now qualify

A module can debut without being eligible and become eligible later, usually by earning the
Validated badge. Without catch-up it would never be featured, because it's only "new" in its
debut month. Catch-up lets the scan find modules that are **recently published, now eligible,
and never advertised**.

### Selection

For a target window, the discover script builds the **catch-up pool**: modules whose first
release date is within `lookback_months` before the window start, and never earlier than
`series_start`. A pool member becomes a **catch-up module** when all of these hold:

1. it passes E3 now, including via a badge it didn't have at debut
2. it passes every other filter rule now. Rules are re-run against current data, so a module
   that was too thin at debut and has since improved can qualify as well
3. its slug isn't in the **featured set**
4. it isn't on the `force_exclude` list

The pool excludes the target window itself. Modules that debuted in the window go through the
normal list.

### Featured set: derived from published posts

`scripts/lib/posts_featured.py` provides `build_featured_set(posts_dir, exclude_post=None)`,
the same pattern as `posts_attribution_cache`. It:

- reads every `posts/new-modules-on-puppet-forge/*New Modules on Puppet Forge.md`, and nothing else in `posts/` (a roundup post never counts; a missing folder is an error, with no fallback to a flat `posts/`)
- extracts each `forge.puppet.com/modules/{owner}/{name}` link, from module blocks, catch-up
  entries and spotlights alike
- returns `{owner}-{name}` slugs

There's no separate state file to forget to commit. **Rules:**

- When generating or regenerating the post for window M, **that post is excluded**
  (`exclude_post`), so re-running a month gives the same result.
- The set only needs to cover posts that are already published, because `posts/` is tracked
  output.
- **If an editor deletes a module from a published post**, it drops out of the featured set and
  can reappear as a catch-up. To keep a module out for good, add it to `force_exclude` with a
  reason.
- Only module links count. Mentions in prose don't.

### Backlog at launch

This is the first time the scan has run, and plenty of modules published earlier this year
haven't been featured. With no earlier posts, **every** module that has debuted since
`series_start` counts as "never featured", so those modules get their chance. Measured on
2026-11-26, the number of modules that debuted each month and pass every rule today is:

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | **Jan–Oct** |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 3 | 9 | 4 | 8 | 2 | 0 | 2 | 5 | 6 | **41** |

The launch settings are:

- `series_start: 2026-01-01`, so all of this year's modules are in play.
- `lookback_months: 12`, permanently. It lets the November post's pool reach back to January
  (a 6-month lookback would only reach May and leave January–April, 18 modules, unreachable).
  It also gives a module a full year to earn its badge, which comfortably covers a slow
  turnaround, because badges are awarded in monthly batches after a request.

**There is no cap on catch-up modules.** Every qualifying catch-up is featured in the first
post that sees it. After launch the queue should stay small, because badges are processed by
hand in a monthly batch, so few modules newly qualify in any month.

**The launch post is the one large exception, and it doesn't depend on badges.** The 41
backlog modules already qualify because their metadata declares a Puppet requirement. So the
November post would feature **59 modules**: 18 new ones plus 41 catch-ups. If that's too long
for one post, raising `series_start` (for example to 2026-05-01) is a config-only way to
leave out the oldest modules, with no code change. The decision for launch is to keep the
full year, as the first puppetlabs roundup did when it covered several months at once.

### What a catch-up entry shows

A catch-up module is a normal entry in the main list, with one extra conditional line under its
first-release line: **"Published earlier:"** followed by a fixed sentence built by code, never free
text.

Every catch-up entry carries the same sentence, whatever qualified it:

> This module was first released in {Month Year} but hasn't been featured before in our recaps.

{Month Year} is the full month name and four-digit year of the module's first release, for example
"March 2026". The line gives no rationale. The sentence is a constant in the code
(`catch_up_note()` in `new_module_discovery.py`) and the generator builds the line from the
module's first-release date alone, so a stale or hand-edited discovery JSON can't change it and
`--validate` checks every such line against the same text. Why each module qualified is still
recorded in the discovery JSON (`eligible_via`) and shown in the filter report.

Other differences from a new module's entry:

- The module's **current latest** non-deleted version is shown, not a window version, since a
  catch-up module has no release in the window.
- Its **first-release line** still shows the real debut date.
- It's otherwise identical: description, facts line and author credit.

**One list, one sort.** New modules and catch-ups share the same list, ordered by
first-release timestamp, newest first, so earlier arrivals naturally appear after the month's new modules.
The intro's "This month" sentence counts every module in the list, debuts and earlier arrivals
together, and the distinct publishers among them ("This month we have 59 new modules being
featured from 39 publishers"), and the sentences saying how many of them are earlier
arrivals follow it **in the same paragraph** ("That includes 41 earlier arrivals that are now
ready to try. Look for the "Published earlier" note on their entries."). "Let's take a look at
the list!" is always its own paragraph and the last line of the intro, before the next `##`
heading, in every variant. Spotlights may name a catch-up module.

### Cost

The listing is paged newest-first, as in [finding 1](#verified-findings), reaching back to
the start of the pool: about 7 pages for a 12-month lookback, as measured over the 11 months
of 2026. E3 runs first on the listing payload alone. Only pool members that pass E3
and aren't featured need the per-module fetches. The first run needs up to 41 of them, with
the usual short delay between requests, and later runs far fewer. Q4 then adds one request
(a HEAD) per surviving module, and per distinct source URL, to the source host.

### Reporting and calibration

- The **filter report** gets a "Catch-up pool" section listing every pool member and its status:
  featured already, qualifies now (included), still ineligible (with the rule), or held back
  by `force_exclude`.
- Because of the backlog, the first posts will have catch-ups that qualified through a declared
  Puppet requirement, not a badge. Catch-ups that arrive through a newly earned badge are the
  signal that the harness-to-badge loop is working.
- Corrections follow the same rule as filters: change the rule or config and add a label,
  rather than adding per-module overrides.

## Pipeline

The structure mirrors the roundup: deterministic scripts do the mechanical work, Claude
writes the content YAML and reviews the post read-only, and a human reviews the post. The scripts
use a `new_modules_` prefix instead of `NN_`, because `NN_` means "stage N of the puppetlabs
roundup."

| Step | Who | Command / output |
|---|---|---|
| 1. Discover + filter + catch-up | script | `new_modules_discover.py --month November --year 2026` → `data/november_2026_new_modules.json`, `data/november_2026_new_modules_filter_report.md`, `data/new_modules_readmes/{slug}.md` |
| 2. Filter review gate | human | **Calibration phase only.** The skill stops and presents the filter report. See [Calibration](#calibration-and-rollout). |
| 3. Content YAML | Claude | `data/november_2026_new_modules_content.yaml` (descriptions, highlights, and any operator-requested spotlights) |
| 4. Generate | script | `new_modules_generate.py --discovery … --content …` → `posts/new-modules-on-puppet-forge/2026-11 November 2026 New Modules on Puppet Forge.md` |
| 5. Review + validate | Claude | Read the post (never edit its prose), check facts against the READMEs, and run `new_modules_generate.py --validate <post>`. The opening and closing come from the template, and the person publishing may edit their own copy by hand. |
| 6. Article review | human | The final review happens in the post. Filter escapes found here go back into rules and labels. |

### `scripts/new_modules_discover.py`

```
Usage:
    python scripts/new_modules_discover.py --month November --year 2026
    python scripts/new_modules_discover.py --start-date 2026-01-01 --end-date 2026-11-30 --report-only
    python scripts/new_modules_discover.py --month December --year 2026 --series-start 2026-01-01   # backtest override
    python scripts/new_modules_discover.py --check-labels
```

1. Resolve the window and print `Resolved range: <start> to <end>` to stderr. Also print the
   catch-up pool range and the series start. As with the releases report, the script computes
   dates; the skill doesn't.
2. Page `v3/modules?sort_by=latest_release` with no scope filters, stopping once a page's
   oldest `current_release` predates the pool start (or the window start when the pool is
   empty), per [finding 1](#verified-findings).
3. Compute each module's first release date. Split modules into **candidates** (debut in the
   window) and the **catch-up pool**. Count `S1` exclusions.
4. Run E3 on every candidate and pool member from the listing payload alone. Drop pool members
   that are already **featured** (from `posts_featured`) before any fetching.
5. For each remaining module, fetch `v3/modules/{slug}` (full README and changelog) and
   `v3/modules?query={name}` (same-name modules). For each **distinct owner**, fetch
   `v3/users/{username}` once for the display name and account age (see
   [finding 9](#verified-findings)).
6. Run the rest of the rule engine, then Q4 (the source-link check) for each module nothing
   else excluded, and apply overrides. A pool member that now passes every rule becomes a
   catch-up module.
7. Write the outputs below, then print a summary: the resolved range, candidates, included,
   catch-up modules, excluded by rule (including E3), the Q4 exclusions to review (module,
   publisher, source URL and status), near-misses, overrides applied and label disagreements.

`--report-only` writes only the filter report and skips the per-module JSON detail needed for
writing. Use it for multi-month backtests during calibration.

**Discovery JSON** (`data/{month}_{year}_new_modules.json`): one object per candidate and per
pool member, included and excluded alike. Document it in `data/SCHEMA.md`.

```json
{
  "window": {"start": "2026-11-01", "end": "2026-11-30"},
  "series_start": "2026-01-01",
  "catch_up_window": {"start": "2026-01-01", "end": "2026-10-31"},
  "generated_at": "…",
  "filters_config_sha": "…",
  "featured_count": 0,
  "out_of_scope_count": 0,
  "modules": [{
    "slug": "datajt-proxmox_virtual_environment",
    "owner": "datajt",
    "author_name": "Data JT",          // display_name, or username if blank
    "name": "proxmox_virtual_environment",
    "decision": "include",             // include | exclude
    "kind": "debut",                   // debut | catch_up
    "rule_hits": [],
    "signals": [],
    "override": null,
    "first_release_at": "2026-11-06T14:02:11Z",   // UTC; the sort key
    "first_release_date": "2026-11-06",
    "debut_month": "2026-11",
    "debut_version": "0.1.0",
    "window_version": "0.1.2", "window_version_date": "2026-11-20",
    "latest_version": "0.1.2",
    "releases_in_window": 3,
    "forge_url": "https://forge.puppet.com/modules/datajt/proxmox_virtual_environment",
    "owner_url": "https://forge.puppet.com/modules/datajt",
    "source_url": "https://github.com/…",
    "summary": "Manages Proxmox Virtual Environment resources declaratively via the PVE REST API.",
    "license": "Apache-2.0",
    "operatingsystems": ["Debian", "Ubuntu"],
    "puppet_requirement": ">= 7.0.0 < 9.0.0",
    "endorsement": null,
    "eligible_via": "puppet_requirement",   // puppet_requirement | validated | supported
    "dependencies": ["puppetlabs/stdlib"],
    "task_count": 0, "plan_count": 0,
    "pdk": true,
    "readme_path": "data/new_modules_readmes/datajt-proxmox_virtual_environment.md",
    "readme_chars": 18234
  }]
}
```

A record excluded by Q4 also carries `"unreachable_source": {"url": "https://github.com/…", "http_status": 404}`,
which the report and the summary use for the review list.

For `kind: catch_up`, `window_version` fields are null and `latest_version` is shown. The
"Published earlier" sentence is not stored: the generator builds it from `first_release_date`
(see [What a catch-up entry shows](#what-a-catch-up-entry-shows)).

READMEs are saved as separate files rather than inlined in the JSON. Some run to hundreds of
KB, and the content step needs to read them selectively.

**Filter report** (`data/{month}_{year}_new_modules_filter_report.md`). It's Markdown
because a person reads it.

```markdown
# New modules filter report — November 2026
Resolved range: 2026-11-01 to 2026-11-30 · Candidates: 23 · Included: 18 · Excluded: 5 · Out of scope (puppetlabs): 0
Catch-up pool: 2026-01-01 to 2026-10-31 (series start 2026-01-01) · Catch-up modules: 41

## Excluded (5)
| Module | Debut | Rule | Evidence |
|---|---|---|---|
| arakmar/clamav | 3.0.0 | T4_mature_debut | debut major 3; 7 older same-name modules (simp/clamav 2016, …) |
| arakmar/etckeeper | 3.0.0 | T2_continues_version_line | changelog shares 7 versions with bodgit/etckeeper |
| bwitt/unspamify | 0.1.0 | E3_no_puppet_compat | requirements list has no puppet entry; endorsement none |
| freepenguins/omsa | 4.0.0 | T2_continues_version_line | changelog shares 1 version (3.0.1) with vpgrp/omsa |
| icann/debian | 0.1.1 | Q2_readme_too_short | README 284 chars < 500 |

## Excluded for unreachable source: review (n)
A 404 can mean a private repository, a vendor or organisation publishing with a private repository, or a deleted one. Look at the ones where the publisher might be a legitimate vendor.
| Module | Forge owner | First release | Source | Status |
|---|---|---|---|---|
| example/mod | example (Example Inc) | 2026-03-26 | https://github.com/example/mod | HTTP 404 |

## Included with signals — check these for missed forks (n)
| Module | Debut | Signals |
...

## Included, no signals (n)
(names only)

## Catch-up pool (n)
| Module | Debut | Status |
|---|---|---|
| example/mod | 2026-09 | still ineligible: E3_no_puppet_compat, endorsement none |
| example/other | 2026-10 | already featured in 2026-10 post |

## Overrides applied (n)
## Label disagreements (n)
```

Each excluded row links the module's Forge page so you can check it in one click.

### Content YAML (`data/{month}_{year}_new_modules_content.yaml`)

Claude writes this file from the discovery JSON and the saved READMEs. The spec for it
belongs in the skill's `references/content-yaml.md`. Catch-up modules get the same `modules`
entries as debut modules, so the file has exactly one entry per included slug of either kind.

```yaml
month: November
year: 2026
spotlights: []                   # empty unless the operator named modules to spotlight;
                                 # each slug must also appear in modules
# spotlights:
#   - slug: datajt-proxmox_virtual_environment
#     title: "Declarative Proxmox, end to end"
#     write_up: |
#       Two short paragraphs: the problem it solves, how it approaches it, who it's for.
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

**Plain prose only.** A spotlight has no code snippet: the `usage` field was dropped, and a content
YAML that still supplies one is rejected. The optional `intro_hook` was dropped too (the intro comes
from the template), and a content YAML that still has the key, even empty, is rejected with a message
saying so. Descriptions, highlights, spotlight titles and write-ups are plain prose, enforced as a character allowlist. After Unicode NFKC normalisation only
letters, numbers, spaces and combining marks are allowed, plus a short punctuation list set in
`content_allowed_punctuation` (`. , ; : ! ? ' " - ( ) / & % + $` and the typographic ’ “ ” – —). Anything
else is refused, never stripped, so no link, image, Liquid tag, HTML, heading, emphasis, code span or fence
can be written in any Markdown dialect. Web addresses, character entities, list-marker lines and
over-length text are refused too, and the template supplies every link. Per-field length limits live in
`content_limits`. The generator publishes the normalised text, and `--validate` also fails on a Liquid
marker (`{%`) anywhere, on a link target that isn't a Forge URL or the module's own source, and on code in
the module list or a spotlight.

**Accuracy rule:** every description and highlight must be supported by the README or
metadata. First releases rarely have meaningful changelogs, so the README is the main source.
Never infer features from the module name.

### `scripts/new_modules_generate.py`

```
Usage:
    python scripts/new_modules_generate.py --discovery data/november_2026_new_modules.json \
        --content data/november_2026_new_modules_content.yaml
    python scripts/new_modules_generate.py --validate "posts/new-modules-on-puppet-forge/2026-11 November 2026 New Modules on Puppet Forge.md" \
        --discovery data/november_2026_new_modules.json
```

Generation:

1. Load the template from `templates/new-modules-roundup.md`.
2. Validate the content YAML against the discovery JSON before writing anything:
   - every `include` slug, debut or catch-up, has exactly one `modules` entry
   - no `exclude` slug or unknown slug appears
   - each spotlight slug appears in `modules` (and so is an included module)
   - each description is 1–4 sentences (warn outside 2–3)
   - there are at most 3 highlights per module
3. Fill the template. The template is the source of truth for the post's skeleton: `parse_structure()` reads the
   H1, the `**Tags:**` line, every `##` heading (in order) and the intro's closing line from it, finding each section
   by what it holds (`{{SPOTLIGHT_TITLE_1}}`, `{{OWNER_1}}`, the last `##` being the AI Disclosure) rather than by
   its words, so rewording any of them needs no code change.
   - Debut modules and catch-up modules go in **one list**. Catch-up entries get the
     "Published earlier" line, and the intro gets its sentence about earlier arrivals, only
     when there is at least one. The "This month" sentence counts all modules in the list and
     the distinct owners among them, singular where it is 1 ("1 new module being featured from
     1 publisher"). The earlier-arrivals sentences continue that same paragraph (single space
     between sentences). If there are **no debut modules** but there are catch-ups, the first
     sentence becomes "No new module met the bar this month." and the next starts "The list
     includes" instead of "That includes". "Let's take a look at the list!" is always its own
     final paragraph of the intro, in every variant.
   - Sort the list, and any spotlights, by `first_release_at` **descending** (newest first) with
     ties broken by slug ascending. Order is never decided by name, owner, category or whether a module is a catch-up.
   - If `spotlights` is empty, remove the Spotlight section entirely.
   - The author link is `[{author_name}](https://forge.puppet.com/modules/{owner})`. Facts
     lines are built from discovery JSON fields only, and a fact with no data is omitted
     rather than left as a blank placeholder. A declared requirement is shown under its
     product label from `requirement_labels`. Catch-up entries show the fixed "Published earlier"
     sentence, built from the first-release date.
4. Write to `posts/new-modules-on-puppet-forge/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md`, creating the folder if it is missing.

`--validate` runs the post-polish checks against an edited post:

- no `{{`/`}}` tokens remain
- the title is the template's H1 with the post's month and year (one H1 only), and the tags line is the template's
- every `##` heading the template has appears exactly once and in the template's order (Spotlight is the only
  optional one); all are derived from the template, so rewording a heading needs no code change
- every included module still has a block, and no excluded module appears
- modules are still in first-release order, newest first (hand edits can reorder them)
- every module block has a Forge link and an author link to `forge.puppet.com/modules/{owner}`
- the AI Disclosure section (the template's last `##` heading) is present
- every catch-up module has its "Published earlier" line with exactly the fixed wording for its
  first-release month, no other module does, and the intro's earlier-arrivals sentence is present exactly when at least one catch-up module is
  included
- "Let's take a look at the list!" is the intro's own final paragraph (the last one before the first
  `##` heading) and appears once in the post
- **no module already featured in an earlier post appears**, using `build_featured_set` with
  this post excluded
- every link in the post is read as a whole destination (an inline link up to its unbalanced paren, a
  bare URL up to whitespace, a reference definition even with its target on the next line). In a module
  block a link may only be a strict `https://forge.puppet.com` URL or that module's own checked source
  URL. Elsewhere it may also be a link the template itself carries, or one the person passes with
  `--allow-link URL` (repeatable, for example a related article added by hand). Bare `www.` addresses
  and email addresses count as links

**Unlike Stages 3 and 4 of the roundup, validation failures exit non-zero.** The roundup's
"warnings, exit 0" behaviour is a known trap (see CLAUDE.md), and a new script shouldn't
repeat it.

**AI Disclosure is not duplicated.** The roundup keeps the disclosure text in both its
template and a Python constant, and has to keep the two in sync by hand. Here the generator
emits the template's disclosure section unchanged, with no Python copy.

### Empty months

A month is **empty** only if there are no debut modules **and** no catch-up modules. The
discover step says so plainly, and the skill reports it and asks whether to skip the month. It
never generates an empty post. There's no "fold into the next post" step any more, because
catch-up already carries qualifying modules forward on its own.

A month with **catch-up modules but no debut modules** is not empty. It publishes with the
intro wording described in the generator section, and the list contains only earlier arrivals.
Expect this in months like July, where E3 removes every debut module.

## Calibration and rollout

Calibration is a mode switch in `config/new_modules_filters.yaml`
(`calibration_mode: true` to start).

**Phase 0: backtest, before the first post.**

1. Run `--report-only` over 2026-01-01 → 2026-11-30 and present the full filter report.
2. You label every excluded module and every included-with-signals module, plus anything else
   that looks wrong. Those labels seed `config/new_modules_labels.yaml`.
3. Fix rules until `--check-labels` reports zero disagreements.

These candidates from the measured sample deserve an early look. The rules currently
**include** all of them. Three modules from the earlier review list, `puppet/openproject`,
`puppet/networkmanager` and `davidiss/linux_basics`, are now excluded by E3, so they're not on
the list.

| Module | Debut | Why it's worth a look |
|---|---|---|
| [arakmar/nagios](https://forge.puppet.com/modules/arakmar/nagios) | 1.0.0 | Generic name shared with 14 older modules; no fork phrase or version overlap found |
| [slauger/etckeeper](https://forge.puppet.com/modules/slauger/etckeeper) | 1.0.0 | Generic name shared with 3 older modules; no fork phrase or version overlap found |
| [davidiss/server_configuration_baseline](https://forge.puppet.com/modules/davidiss/server_configuration_baseline) | 1.0.0 | Possibly a personal baseline rather than a reusable community module |
| [jaiganesh6999/seowebchecker](https://forge.puppet.com/modules/jaiganesh6999/seowebchecker) | 1.0.0 | Possibly off-topic: an SEO-auditing tool packaged as a module |

**Phase 1: calibration (live months).** The skill stops after discovery and presents:

- the filter report
- the excluded list, with rule and evidence
- the "Excluded for unreachable source: review" list, so you can say whether any of those
  publishers look like a legitimate vendor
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
                                    #       eligibility (puppet_requirement_names,
                                    #       waive_endorsements), catch_up (lookback_months,
                                    #       series_start), force_include/force_exclude
  new_modules_labels.yaml           # NEW — human-labelled answer key
scripts/
  lib/
    forge_api.py                    # EXTEND — iter_modules_by_latest_release(session, since),
                                    #          get_module(session, slug),
                                    #          find_modules_by_name(session, name),
                                    #          get_user(session, slug)
    new_module_filters.py           # NEW — rule engine, including E3 (pure; no network)
    posts_featured.py               # NEW — build_featured_set(posts_dir, exclude_post)
    date_utils.py                   # REUSE — month → (start, end) window
  new_modules_discover.py           # NEW
  new_modules_generate.py           # NEW
templates/
  new-modules-roundup.md            # NEW — draft template included with this spec
.claude/
  commands/new-modules.md           # NEW — /new-modules [Month] [Year]
  skills/new-modules-roundup/
    SKILL.md                        # NEW
    references/content-yaml.md      # NEW — schema, operator-requested spotlights, accuracy rule
    references/post-polish.md       # NEW — intro/closing rewrite, checklist
tests/
  test_new_module_filters.py        # NEW — unit tests per rule, fixtures from the 2026 sample
  test_posts_featured.py            # NEW — featured-set extraction and exclusion
  test_catch_up.py                  # NEW — pool boundaries, series start, replay
```

**Layout note (as built, original rev).** This spec first kept a flat `posts/` folder, in which
`posts_attribution_cache.build_pr_author_cache()` globbed `posts/*.md` and so also read
new-module posts. That was harmless, because it only matches the exact
`[#N](pull-url) ([login](github-url))` shape that the roundup's changelog enrichment produces.
The layout has since moved to one subfolder per article type (see "Done in this PR" below):
the attribution cache now reads only `posts/puppetlabs-modules-roundup/`, and the featured set
reads only `posts/new-modules-on-puppet-forge/`.

Four places that look up a month's post or "the latest post" matched the **full file name**,
not just the `YYYY-MM` prefix, while each month had two posts side by side. They now look only
in their own article's folder and still match the full file name:

- the roundup skill's "a post for this month already exists" check (`monthly-roundup/SKILL.md`, step 0),
  in `posts/puppetlabs-modules-roundup/`
- `/roundup-verify`, which with no path picks the most recently modified file ending
  `Puppetlabs Modules Roundup.md` in `posts/puppetlabs-modules-roundup/`
- the roundup polish guide, which reads the two most recent *roundup* posts for tone, from
  `posts/puppetlabs-modules-roundup/`
- this feature's own skill, in the same step, in `posts/new-modules-on-puppet-forge/`

### Follow-ups for separate PRs

Both follow-ups that were recorded here were folded into this PR as separate commits.

- **Done in this PR: posts subfolders.** `posts/` is now one subfolder per article type:
  `posts/puppetlabs-modules-roundup/` and `posts/new-modules-on-puppet-forge/`. File names are
  unchanged. This ends the "two posts with the same `YYYY-MM` prefix" collision class that the
  four file-name checks above worked around. Every `--posts-dir` still takes the `posts/`
  root, and each script picks its own subfolder from it. There is no fallback to the old flat
  layout, and a missing folder is an error.
- **Done in this PR: Bridge Crew rigour for the rest of the application.** The existing roundup
  pipeline, `report_module_releases.py` and the older shared libs were reviewed (code and
  security) and every HIGH finding was fixed: stages 1 and 2 fail loudly instead of dropping
  modules, stage 4's order check works and it gains `--validate`, file I/O is explicit UTF-8,
  and roundup text goes through `scripts/lib/roundup_safety.py` so no author-controlled link,
  HTML, Liquid or image reaches the post. Offline tests cover the older code. The MEDIUM and
  LOW findings were reported, not fixed.

**Why the rule engine is pure:** the network-derived inputs (same-name modules, user record,
README, changelog) are fetched once by the discover script and passed in. The rules can then
be unit-tested from saved fixtures, and `--check-labels` can re-run them without re-fetching
when the fixtures are cached.

### Skill outline (`new-modules-roundup`)

0. Resolve the target month. Default to the previous calendar month and state that in one
   line. Check whether `posts/new-modules-on-puppet-forge/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md`
   already exists. Look only in the new-modules folder and match the full name.
1. Run discover and read the summary. If the month is empty, see
   [Empty months](#empty-months).
2. **If `calibration_mode` is true, stop.** Present the filter report, including E3
   exclusions and the catch-up pool, and wait for confirmation or corrections. Apply
   corrections through rules and labels, and re-run discover if the rules changed.
3. Write the content YAML, reading each included module's saved README, debut and catch-up
   alike. Leave `spotlights` empty unless the operator named modules to spotlight, and never
   pick spotlight modules yourself.
4. Generate the post. A non-zero exit means fix the YAML.
5. Review: read the post without editing its prose, and check every description against its README. Wording changes go
   through the content YAML.
   Then run `--validate`.
6. Report:
   - the post path, with debut and catch-up module counts
   - which catch-up modules appeared and why (the badge or metadata that qualified them)
   - which modules were spotlighted, if the operator requested any
   - the filter summary, including how many modules E3 held back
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

1. **Backtest reproduces the baseline.** `--report-only` over 2026-01-01 → 2026-11-26, with
   `series_start` overridden to 2026-01-01, should give about 105 candidates, 19 T-rule
   exclusions, 4 Q-rule exclusions, 23 E3 exclusions and **59 included**. Small drift is
   expected as modules change, but any large delta must be explained.
2. **Unit tests per rule** cover the positive and false-positive cases from
   [finding 5](#verified-findings):
   - "removed from" must not trigger T3
   - a passing mention of an unrelated project's fork must not trigger T3
   - a new `nginx` module with no other signals must be included
3. **E3 unit tests**, with fixtures from real modules such as Validated Vox Pupuli modules like
   `puppet/systemd`:
   - a `puppet` requirement, alone or alongside others, passes
   - requirements without a `puppet` entry fail
   - empty requirements fail
   - `endorsement: validated` and `supported` waive the rule
   - `endorsement: approved` and `partner` don't
4. **Catch-up tests**:
   - a pool member that now qualifies is included, and one that doesn't is reported as still
     ineligible
   - a module already in the featured set is not repeated
   - nothing before `series_start` is ever a catch-up candidate
   - the lookback boundary is exact: a module debuting on the first day of the lookback is in
     the pool, and one a day earlier is not
   - generating month M ignores M's own post, so a re-run gives the same result
   - `build_featured_set` finds module links in main entries, catch-up entries and
     spotlights, and ignores prose mentions
5. **Sequential replay.** Run January through November in order with `series_start` set to
   2026-01-01 and posts written to a temporary folder. Assert that no module appears in two
   posts, and that every module appears at most once overall.
6. **`--check-labels` is clean** once the Phase 0 labels exist.
7. **Launch simulation.** With the launch settings, generate the November 2026 post and
   confirm it has a single list of 59 modules in first-release order, newest first: the 18
   November debuts with no note, followed by the 41 catch-ups, each with its "Published earlier"
   line and all debuting before November. Then generate December and confirm none of the 41 repeats.
8. **Dry-run post for October 2026** (6 debut modules after E3). Generate it, run
   `--validate`, and confirm:
   - blocks are in first-release order, newest first
   - `puppet/victorialogs` is **not** present (no declared Puppet requirement), and the
     modules that are present are credited by display name and link to
     `https://forge.puppet.com/modules/{owner}`
   - `kfrlabs` modules fall back to the username
   - no excluded module appears
9. **No regression in existing tools.** `forge_api.py` gains functions but
   `iter_forge_modules()` is unchanged, so `report_module_releases.py` output for a known
   window should be byte-identical apart from timestamps. The releases report itself isn't
   modified.

## Open questions

Defaults I've assumed, flagged for you to confirm or change:

1. **Lookback window:** 12 months, permanently. It comfortably exceeds the typical wait for a
   Validated badge, which is awarded in monthly batches after a request, and lets the first
   post's pool reach January.
2. **Series start:** 2026-01-01, so this year's modules get a chance. The first post is then
   large (59 modules), and raising the series start is the way to shorten it.
3. **Featured memory:** derived from published posts, not a separate state file.
4. **Thin months:** a month is skipped only when it has no debut and no catch-up modules.

The remaining unknowns are the filter rulings, which the Phase 0 backtest review settles.

## Not in scope

- Any change to the puppetlabs roundup's behaviour or output
- Any change to the releases report (`report_module_releases.py`)
- Moving or reorganising existing posts
- Detecting off-topic uploads by rule. These use `force_exclude` until a pattern emerges.
- Covering forks and transfers in any form. Excluded by decision. Could be revisited as a
  separate "New homes" section later.
- Reading the compatibility harness's results ledger. Badges in the Forge API are the only
  eligibility source until compatibility detail is exposed there.
- Promoting modules that haven't declared Puppet compatibility or earned a badge. They're held
  back until they qualify, and aren't flagged or discussed in the post.

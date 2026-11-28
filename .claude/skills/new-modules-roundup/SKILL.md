---
name: new-modules-roundup
description: Run the "New Modules on Puppet Forge" pipeline end to end — discover modules published to the Forge for the first time by anyone other than puppetlabs, filter out forks and test uploads, add earlier arrivals that now qualify, write the content YAML, generate the post into posts/new-modules-on-puppet-forge/, then review and validate it. Use whenever the user asks for the new-modules article, "new modules on Puppet Forge", "the community modules post", or to regenerate or re-check one of those posts. Not for the puppetlabs roundup (use monthly-roundup).
---

# New Modules on Puppet Forge

Produces one community-focused post per month that introduces modules **published to the
Forge for the first time** by anyone other than `puppetlabs`, and that are ready to try with
Puppet Core or Puppet Enterprise. It is a second pipeline, independent of the `monthly-roundup`
skill: different scripts (`new_modules_*.py`), different data files, a different template,
and a post that lives in its own folder, `posts/new-modules-on-puppet-forge/`, apart from the roundup posts.

Two scripts do the mechanical work. Filtering is done **entirely in code**, with no curator
approval of a module list. You write the content YAML (Step 3) and review and validate the result (Step 5).

Design: [docs/specs/new-modules-roundup.md](../../../docs/specs/new-modules-roundup.md).

## Ground rules

- **Always run from the repo root,** with the project venv: `.venv\Scripts\python.exe`. Fall
  back to `python` only if it's absent.
- **The scripts compute dates, you don't.** Pass `--month`/`--year` through, or omit them and
  let the script resolve the previous month. Quote the `Resolved range:` line it prints to
  stderr rather than restating a range yourself.
- `data/` is gitignored scratch; `posts/` is tracked (new-modules posts in `posts/new-modules-on-puppet-forge/`). Never commit unless asked.
- **Never edit the generated post's prose.** The opening and closing come from the template and the rest
  from the content YAML. To change what the post says, edit the content YAML and regenerate. The user's own hand edits to their copy are free, and `--validate` is the check run on that
  edited copy.
- **Spotlights are operator-requested only.** The user names the modules, for example
  `--spotlight datajt-glpi,albatrossflavour-soundwave`. You never choose spotlight modules,
  and with none named `spotlights` stays empty.
- **Fix the rules, not the list.** If a module slips through or is wrongly held back, change
  `config/new_modules_filters.yaml` and add a label to `config/new_modules_labels.yaml`.
  `force_include` / `force_exclude` are a last resort and each needs a `reason`.
- **Product names:** write "Puppet Core" and "Puppet Enterprise" (Puppet Enterprise includes
  Puppet Core). Never use the bare word "Puppet" for the product. Proper names such as
  "Puppet Forge" and "Puppet Development Kit" are fine, and so is a generic "Puppet" before code, manifest(s), DSL, language, module(s), class(es) and resource(s) (as in
  "Puppet code"). "Compatible with Puppet" and "Puppet 8" are not.
- Unlike the roundup, **generation and `--validate` exit non-zero on any failure.** Read the
  output anyway, since warnings print without failing.
- `{month}` below is the lowercase month name (`november`), `{Month}` the capitalized one.

## Step 0 — Resolve the target and preflight

Determine month and year. If the user didn't say, the target is the **previous calendar
month**. Confirm that inference in one line rather than asking. Pull out any `--spotlight`
slugs they named.

```powershell
.venv\Scripts\python.exe -c "import requests, yaml; print('deps ok')"
```

If that fails, run `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

Check whether `posts/new-modules-on-puppet-forge/{year}-{MM} {Month} {year} New Modules on Puppet Forge.md`
already exists. Look only in the new-modules folder and **match the full file name**: the roundup
posts live in `posts/puppetlabs-modules-roundup/`, so they never appear there.
If the new-modules post exists you are regenerating, so say so and confirm before overwriting,
since it may carry hand edits.

## Step 1 — Discover

```powershell
.venv\Scripts\python.exe scripts\new_modules_discover.py --month {Month} --year {year}
```

Takes a minute or two, because it pages the Forge listing and then fetches each module that
survives the cheap checks, with a short delay between requests. Each module that every other rule
would include also gets one polite request to its own source repository (rule Q4): a definitive 404 or
410 there excludes the module (a private or blocked repository, so the Source link would be dead), and
anything else, such as a timeout or a rate limit, only raises a signal. It writes:

- `data/{month}_{year}_new_modules.json`: the discovery JSON (schema in `data/SCHEMA.md`)
- `data/{month}_{year}_new_modules_filter_report.md`: what was excluded and why
- `data/new_modules_readmes/{slug}.md`: each included module's README

Read the summary it prints. Exit status 2 means some modules could not be fetched. They are
excluded as `X1_fetch_failed` and listed in the report, so re-run to retry them.

**Empty month.** If the summary says `EMPTY MONTH` (no debut modules and no catch-up modules),
tell the user plainly and ask whether to skip the month. Do not generate an empty post. A
month with catch-up modules but no debut modules is **not** empty: it publishes with its own
intro wording.

**Catch-up.** Modules first released earlier (never before the series start, within the
lookback window) that qualify now and were never featured appear in the same list, marked
"Published earlier". There is no cap, and the launch post is large for that reason.

## Step 2 — Calibration gate (stop here while calibrating)

Read `calibration_mode` in `config/new_modules_filters.yaml`. If it is **true, stop** and
present, in this order:

1. the summary line: candidates, included, catch-up modules, excluded by rule (E3 included),
   near-misses
2. the **Excluded** table from the filter report, with rule and evidence
   and, right after it, the **Excluded for unreachable source: review** section (also printed by the discover
   summary). It lists every module Q4 left out because its source link answered 404 or 410, with the
   publisher, the source URL and the status. A 404 can mean a private repository, a vendor or organisation
   publishing with a private repository, or a deleted one, so **show it to the user and ask whether any of
   those publishers look like a legitimate vendor**. The default is to leave them out, and an override
   (`force_include` with a reason) is only for when the user asks for one
3. the **Included with signals** table, which is where a fork that slipped through shows up. A
   `Q4_source_unreachable` signal there means the source link could not be checked (the evidence says
   why), so open that link by hand and say what you found
4. the **Catch-up pool** table, including what is "still ineligible" and why
5. which live month of the six the run is in (the summary prints it)

Then ask the user to confirm or correct. Apply corrections through rules, thresholds and
labels, and re-run discover if the rules changed. When the filters change, check nothing
regressed:

```powershell
.venv\Scripts\python.exe scripts\new_modules_discover.py --check-labels
```

If `calibration_mode` is false, skip the stop. The filter report is still written, and its
summary goes in your hand-off message.

## Step 3 — Write the content YAML

Read each **included** module's saved README, whether it is a debut or a catch-up, and write
`data/{month}_{year}_new_modules_content.yaml`. See
[references/content-yaml.md](references/content-yaml.md) for the schema and the accuracy rule,
and read it before writing. Leave `spotlights` empty unless the user named modules.

## Step 4 — Generate

```powershell
.venv\Scripts\python.exe scripts\new_modules_generate.py --discovery data\{month}_{year}_new_modules.json --content data\{month}_{year}_new_modules_content.yaml
```

Writes `posts/new-modules-on-puppet-forge/{year}-{MM} {Month} {year} New Modules on Puppet Forge.md`
(the script creates the folder if it is missing). A non-zero exit
means fix the **YAML** (a missing entry, an unknown slug, too many sentences or highlights, a character
outside the plain-prose allowlist, a spotlight `usage` field, or an `intro_hook` key, which no longer
exists), not the post. Warnings (a description outside 2-3 sentences, a bare "Puppet" used for the
product) don't fail the run, so read them and fix them.

The post's title, tags line, `##` headings and the intro's closing line come from the template (the H1 reads
"New Open Source Modules on Puppet Forge – {Month} {Year}" today), and `--validate` checks the post against the same
template, so never retype them. The file name keeps "New Modules on Puppet Forge" regardless of the title.

If the script prints a launch-post note, the "This month" sentence needs rewording by the user, since it
comes from the template. Report that; don't edit the post yourself. (Their rewording must keep "Let's take
a look at the list!" as its own final paragraph of the intro; `--validate` checks that.)

## Step 5 — Review and validate (read-only)

The generated file is structurally complete. You don't edit it: its opening and closing come from the
template, so wording changes there are the user's to make by hand.
[references/post-polish.md](references/post-polish.md) covers what you check (descriptions against READMEs,
the metadata-derived text), what `--validate` does and doesn't check, and the pre-ship checklist. Follow it.
Fix problems in the content YAML (or the rules) and regenerate.

Then validate:

```powershell
.venv\Scripts\python.exe scripts\new_modules_generate.py --validate "posts\new-modules-on-puppet-forge\{year}-{MM} {Month} {year} New Modules on Puppet Forge.md" --discovery data\{month}_{year}_new_modules.json
```

A failure exits 1 and lists every problem. Fix the cause at the source and run it again. When the user has
edited their copy, run `--validate` on that copy, adding `--allow-link URL` (repeatable) for any link they
added by hand, such as a related article.

## Step 6 — Report

Tell the user:

- the post path, with the counts of new modules and earlier arrivals
- which earlier arrivals appeared and why: what qualified each one, meaning a declared
  requirement in its metadata, or the Validated or Supported badge. An arrival through a newly
  earned badge is the signal that the compatibility harness's badge loop is working.
- which modules Q4 excluded for a dead source link (the review section), and which source links could not be checked
- which modules were spotlighted, if the user asked for any
- the filter summary, including how many modules E3 held back
- during calibration, every rule, threshold or label change you made this run
- anything unresolved: a description you couldn't support from the README, fetch errors, a
  template wording problem

Leave the post uncommitted.

## Troubleshooting

**Discover prints `ERROR: Forge listing request failed`.** The listing is paged and retried
automatically. If it still fails, wait and re-run. Nothing is written for a failed run.

**A module you expected is missing.** Look it up in the filter report: it is either excluded
(with a rule and evidence), already featured (in the Catch-up pool table), or its first
release isn't in the window. A module whose first release was deleted and republished still
counts from its earliest release.

**A module is wrongly excluded or wrongly included.** Don't hand-edit the module list. Adjust
the rule or threshold in `config/new_modules_filters.yaml`, add a label to
`config/new_modules_labels.yaml`, re-run discover, and run `--check-labels`.

**Generation says a placeholder token remains.** The template and the generator disagree. Check
that `templates/new-modules-roundup.md` still has the sections the generator looks for, and
fix the template or the generator, not the post.

**Validation says a module is already featured.** An earlier post links it. Either that earlier
post is right and the module should have been excluded (re-run discover, which reads the
featured set from `posts/new-modules-on-puppet-forge/`), or someone deleted it from the earlier post. To keep a module out
for good, add it to `force_exclude` with a reason.

## Reference

- [docs/specs/new-modules-roundup.md](../../../docs/specs/new-modules-roundup.md): design spec
- [templates/new-modules-roundup.md](../../../templates/new-modules-roundup.md): post structure
- [AGENTS.md](../../../AGENTS.md): generation rules and checklist for this article
- [data/SCHEMA.md](../../../data/SCHEMA.md): discovery JSON, content YAML and filter report
- [scripts/README.md](../../../scripts/README.md): per-script detail
- [config/new_modules_filters.yaml](../../../config/new_modules_filters.yaml): rules, thresholds, eligibility, catch-up
- [config/new_modules_labels.yaml](../../../config/new_modules_labels.yaml): the answer key

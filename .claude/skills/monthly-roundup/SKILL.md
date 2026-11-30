---
name: monthly-roundup
description: Run the monthly Puppetlabs Modules Roundup pipeline end to end — discover Forge releases for a target month, fetch and parse changelogs, author the highlights YAML, generate the post into posts/puppetlabs-modules-roundup/, then polish and validate it. Use whenever the user asks to produce, run, generate, or redo a monthly roundup ("run the roundup for July 2026", "do this month's roundup", "regenerate the June post"), or to re-run a single stage of that pipeline.
---

# Monthly Roundup

Produces one blog post summarizing every `puppetlabs` module released on the Puppet Forge
during a target month. Five scripted stages plus two judgment steps that are yours: writing
the highlights YAML (Stage 3) and polishing the generated post (Step 6).

The scripts are deterministic and own all the mechanical work — crawling, parsing,
alphabetizing, template filling, validation. Do not hand-write anything a script produces.

## Ground rules

- **Always run from the repo root.** Every path the scripts take is relative to it.
- **Use the project venv:** `.venv/Scripts/python.exe`. Fall back to `python` only if it's absent.
- `data/` is gitignored scratch; `posts/` is tracked (roundup posts in `posts/puppetlabs-modules-roundup/`). Never commit unless asked.
- **Check every exit code.** Stages 1, 2 and 4 now fail loudly: Stage 1 exits 1 (nothing written) when the
  Forge listing can't be read completely and 2 when an overshoot-recovery lookup failed; Stage 2 exits 2 when any
  discovered module has no entry in its output; Stage 4 exits 1 when its checks fail (the post is still written
  so you can inspect it). Do not carry on past a non-zero exit. Stage 3 is the exception: it prints
  validation problems as **warnings and still exits 0**, so read every line of its output.
- `{month}` below means the lowercase month name (`july`), `{Month}` the capitalized one (`July`).

## Step 0 — Resolve the target and preflight

Determine month and year. If the user didn't say, the target is the **previous calendar
month** (a roundup covers a month that has ended); confirm that inference in one line rather
than asking. Then:

```powershell
.venv\Scripts\python.exe -c "import requests, bs4, yaml; print('deps ok')"
```

If that fails, run `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

Check whether `posts/puppetlabs-modules-roundup/` already holds a roundup post for this month.
Match the **full file name**, `{year}-{MM} {Month} {year} Puppetlabs Modules Roundup.md`, not just
the `{year}-{MM}` prefix. The "New Modules on Puppet Forge" posts live in their own folder
(`posts/new-modules-on-puppet-forge/`), so they never appear here. If the roundup post exists, you're regenerating — say so and confirm before
overwriting, since the existing file may carry hand edits.

## Step 1 — Discover modules

```powershell
.venv\Scripts\python.exe scripts\01_discover_modules.py --month {Month} --year {year}
```

Writes `data/{month}_{year}_modules_discovered.json`.

Sanity-check the count before moving on. Recent months have landed in the ~15–25 module
range. A failed or empty listing is now fatal (exit 1, nothing written), so you should not see a
silent "0 modules" any more; if you do, treat it as a failed crawl, not a quiet month — see
Troubleshooting. **Exit 2** means the file was written but the `INCOMPLETE` summary names modules whose
release history couldn't be checked (a release of theirs may be missing): re-run, or look at each
module's `/releases` page, before going on.

The script already recovers modules whose current Forge release postdates the target month
but which also shipped inside it (`recover_overshot_releases()`), so month-boundary
double-releases need no manual patching. If a module you'd expect is still missing, verify
against `https://forge.puppet.com/modules/puppetlabs/{slug}/releases` before touching the
JSON by hand.

## Step 2 — Fetch and parse release notes

```powershell
.venv\Scripts\python.exe scripts\02_fetch_release_notes.py --input data\{month}_{year}_modules_discovered.json
```

Writes `data/{month}_{year}_release_notes_raw.json` and HTML snapshots to `data/raw_html/`.

Fetches are retried a few times. **Exit 2** means one or more discovered modules have no entry
(the `INCOMPLETE` summary names each and why; `metadata.modules_missing` records them). The
stage never invents a stub for them. Fix the cause and re-run, or add the entry to the JSON by
hand; Stage 4 will not call the post clean while a listed module is still absent.

Then inspect the result for modules that came back with **no `parsed_bullets`** or that are
mapped to `manual_review` in `config/release_notes_sources.yaml`. Every module in the post
needs at least one concrete bullet, so resolve these now: read the saved HTML in
`data/raw_html/`, or fetch the module's Forge changelog / help.puppet.com release notes
directly, and fill the bullets into the JSON. If a module uses a non-Forge docs URL that
isn't mapped yet, add it to `config/release_notes_sources.yaml` so next month works
unattended — that config is the durable fix, the JSON edit is not.

## Step 3 — Author the highlights YAML

The script for this stage only validates and installs the YAML (`--from-file` is required): you do the analysis.

Read `data/{month}_{year}_release_notes_raw.json`, analyze `parsed_bullets` across all
modules, and write `data/{month}_{year}_highlights_candidates.yaml` yourself.

See [references/highlights-yaml.md](references/highlights-yaml.md) for the required schema
and the rules on what does and doesn't earn a slot. Read it before writing the file.

Validate:

```powershell
.venv\Scripts\python.exe scripts\03_extract_highlights.py --input data\{month}_{year}_release_notes_raw.json --from-file data\{month}_{year}_highlights_candidates.yaml
```

Warnings here do not fail the command. Read them and fix the YAML.

## Step 4 — Curator gate (stop here)

The highlights are an editorial choice, so the user makes it. Summarize what you selected —
theme titles and the modules each spans, plus counts for breaking changes, security updates,
major features, and one-offs — and ask whether to keep, cut, or reword anything.

Do not run Stage 4 until they've answered. Apply their edits to the YAML, then continue.

## Step 5 — Generate the post

```powershell
.venv\Scripts\python.exe scripts\04_generate_roundup.py --highlights data\{month}_{year}_highlights_candidates.yaml --release-notes data\{month}_{year}_release_notes_raw.json
```

Writes `posts/puppetlabs-modules-roundup/{year}-{MM} {Month} {year} Puppetlabs Modules Roundup.md`
(the script creates the folder if it is missing), where `MM` is the
**target** month. That's the current convention; posts before April 2026 used the publication
month instead, so ignore the older filenames as precedent.

Stage 4 sanitises all untrusted text on the way in (changelog bullets, external-docs text, and
every field of your highlights YAML) and then checks the finished post. **It exits 1 if any check
fails** (structure, a module missing or out of order, or an injection-style problem), still
writing the post so you can see it. Read the `FAIL` list, fix the input (not the output), and
re-run.

## Step 6 — Polish and validate

The generated file is structurally complete but reads like a template. It is not shippable
as-is: rewrite the intro and closing, and add the cross-release context the changelogs don't
carry. [references/post-polish.md](references/post-polish.md) covers what to change, the
recurring copy errors to fix, and the full pre-ship checklist. Follow it.

Then re-validate the polished post. Polishing edits the file by hand, which is exactly where a new link,
tag or stray marker can arrive:

```powershell
.venv\Scripts\python.exe scripts\04_generate_roundup.py --validate "posts\puppetlabs-modules-roundup\{year}-{MM} {Month} {year} Puppetlabs Modules Roundup.md" --release-notes data\{month}_{year}_release_notes_raw.json
```

It must exit 0. For a link you added on purpose (a related article, the community Slack), repeat
`--allow-link URL` for it; otherwise remove the link. A literal `<` that starts a word, such as
`<number>`, must be written `\<number>` (also inside backticks, where it is better to leave the
backticks off). Never weaken the allowlist to make the check pass.

Then count contributions:

```powershell
.venv\Scripts\python.exe scripts\05_count_contributions.py --post "posts\puppetlabs-modules-roundup\{year}-{MM} {Month} {year} Puppetlabs Modules Roundup.md"
```

Any handle reported as **Unknown** needs classifying into
`config/perforce_contributors.yaml`. That map is hand-maintained and only stays accurate if you
extend it each month. Its header lists what counts as evidence that a handle belongs to a Perforce
Puppet employee; ask the user when the affiliation isn't clear.

## Step 7 — Report

Tell the user: the post path, module count, Perforce vs. community contribution split, what
you polished by hand, and anything still unresolved (missing bullets, unknown handles,
modules you couldn't source). Leave the file uncommitted unless they ask.

## Troubleshooting

**Stage 1 exits 1** — the Forge listing couldn't be read completely (the first page or a later
page failed after retries) or its first page held no modules, so the listing markup or a header
check probably changed. Nothing was written. Re-run; if it persists, fetch
`https://forge.puppet.com/modules/puppetlabs` and compare against the parser before assuming no
releases shipped. As a last resort the discovery JSON can be populated by hand (schema in
`data/SCHEMA.md`); Stages 2–5 work fine on a hand-built file.

**Stage 1 exits 2** — the output exists but a hidden-release lookup failed for the modules the
summary names. Re-run, or check each `/releases` page by hand.

**Stage 2 exits 2** — modules are missing from the release-notes file (see Step 2). Never
generate the post from it as it stands.

**Stage 4 exits 1** — see Step 5. A module missing from the post means its release-notes entry
was skipped (no name, slug or version) or never fetched; fix the JSON and regenerate.

**`--validate` flags a link you didn't write** — the generator only emits links to GitHub, the
Forge and help.puppet.com. Anything else in the post is hand-added or an attack that got past
the sanitiser; investigate before allowing it.

**A module's bullets are empty** — see Step 2. Check `data/raw_html/` first to see what was
actually parsed.

**Stage 4 reports unresolved `{{PLACEHOLDER}}` tokens** — the highlights YAML is short a
section the template expects, or a module lacks bullets. Fix the input, don't edit the output.

**External docs 404** — help.puppet.com URL patterns are version-derived
(`2.6.0` → `260`, with an optional `v` prefix). Confirm the pattern in
`config/release_notes_sources.yaml` against the live docs URL.

## Reference

- [AGENTS.md](../../../AGENTS.md) — canonical generation ruleset and validation checklist
- [templates/monthly-roundup.md](../../../templates/monthly-roundup.md) — post structure
- [data/SCHEMA.md](../../../data/SCHEMA.md) — intermediate file schemas
- [scripts/README.md](../../../scripts/README.md) — per-stage script detail
- `posts/puppetlabs-modules-roundup/` — prior roundup posts (`... Puppetlabs Modules Roundup.md`); match their tone

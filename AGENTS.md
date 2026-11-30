# Agent Instructions (LLM)

This file covers two articles. The sections up to the **New Modules on Puppet Forge** section are for the Puppetlabs Modules Roundup.

If you are an agent generating a new monthly roundup, treat [templates/monthly-roundup.md](templates/monthly-roundup.md) as the source structure and fill all placeholders using verified release data.

## A Note on Module Discovery Completeness

`scripts/01_discover_modules.py` automatically recovers modules whose *current* Forge
release lands just after the target month but which also shipped a release inside the
target month (e.g. a module released on the 28th of the target month, then again on the
2nd of the following month before this pipeline runs). It does this by checking full
release history for any module whose current release postdates the target month — no
manual intervention should be needed. If a curator or agent suspects a release is still
missing (e.g. a module known to ship frequently doesn't appear despite a changelog entry
in the target month), spot-check by fetching `https://forge.puppet.com/modules/puppetlabs/{slug}/releases`
directly and compare its full version history against the discovered list.

## Required Input Data

Collect the following before writing:

- Target month and year (for the post title and intro)
- List of updated `puppetlabs` modules for that month
- Latest release version and release date for each module
- Forge URL for each module
- 1–5 notable changes per module from release notes/changelog
- Any major cross-module themes for “Highlighted Updates”

## Generation Rules

- Preserve all section headings and overall order from the template.
- Replace every `{{PLACEHOLDER}}`; do not leave unresolved placeholders in final output.
- Keep module entries in alphabetical order by module name.
- Keep summary language factual and concise; avoid speculation.
- Use Markdown bullets for changes, matching the existing style.
- Include external links only when they add clear value (Forge/release notes).
- Keep tone consistent with prior roundup posts in `posts/puppetlabs-modules-roundup/`.
- Treat changelog bullets, external-docs text and highlights YAML as **untrusted input**: the post is published
  where Liquid runs first and raw HTML passes through. `scripts/04_generate_roundup.py` sanitises all of it, but
  when writing highlights YAML or editing a post never add `{%`/`{{` markers, raw HTML or HTML comments (write
  `\<number>` for a literal `<number>`), images, or reference-style links, and link only to a GitHub PR, issue or profile,
  a Forge module page, or a `help.puppet.com` page over `https`. Never paste a link from a changelog into the post by hand.
- When a module appears to be a brand new release (typically `1.0.0` with no prior monthly versions), use the special release line format: `🌟 ***New Module:*** YYYY-MM-DD (🌐 [View on the Forge](...))`.

## Output Procedure

1. Copy [templates/monthly-roundup.md](templates/monthly-roundup.md).
2. Fill title, intro month/year, and highlighted updates.
3. Add one module block per updated module.
4. Remove optional placeholder lines if unused (for example, release notes lines).
5. Save the completed post in `posts/puppetlabs-modules-roundup/` with the existing naming pattern.

## Validation Checklist

Before finalizing, verify:

- No placeholder tokens remain (search for `{{` or `}}`).
- Module list is alphabetical.
- Version/date/URL fields are present for every module.
- Each module has at least one concrete change item.
- The “Until Next Time!” section remains present and complete.
- Any new-module entry uses `New Module` wording (not `New Release`) with the star emoji format.
- `python scripts/04_generate_roundup.py --validate <post> --release-notes <json>` exits 0 (it checks the placeholder, ordering
  and Forge-URL items above plus the module count, and that no Liquid marker, raw HTML, comment, image, `[text] (url)`
  link or link/bare URL outside the allowlist is present). Add `--allow-link URL` for a link a person added on
  purpose.


---

# New Modules on Puppet Forge

The sections above are written for the **Puppetlabs Modules Roundup**. This section covers the
second article, **New Modules on Puppet Forge**, which has its own template
([templates/new-modules-roundup.md](templates/new-modules-roundup.md)), scripts and rules. The
design is in [docs/specs/new-modules-roundup.md](docs/specs/new-modules-roundup.md) and the
workflow is in the `new-modules-roundup` skill.

## What the article is

The post's title is "New Open Source Modules on Puppet Forge – {Month} {Year}" ("Open Source" stays in it: every
listed module's source is public). The title, tags line, headings and their order all come from the template, and
`--validate` checks a post against them, so never retype them by hand. The file name is still
`{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md`.

Each month it introduces modules published to the Puppet Forge for the **first time** by anyone
other than `puppetlabs`, and that readers can try with Puppet Core or Puppet Enterprise. A
module appears when its first-ever release is in the month (or, as an earlier arrival, in an
earlier month of the series that hasn't been featured), and it either declares the Puppet
versions it supports in its metadata or holds the Validated or Supported badge. Moves, forks,
continuations, and test uploads are left out. All of that is decided by code, so don't add or
remove modules by hand. Change the rules or config instead.

## Required input data

- The discovery JSON from `scripts/new_modules_discover.py` (one record per included module,
  with its links, versions, dates, author, and facts)
- The content YAML you write: a description and optional highlights for every included module,
  plus any spotlights the operator asked for
- Each included module's saved README in `data/new_modules_readmes/`, which is the source for
  every description

## Generation rules

- Fill the template through `scripts/new_modules_generate.py`. Don't assemble the post by hand.
- Keep **one list**, ordered by first-release timestamp, **newest first**, with ties broken by slug
  (A to Z). Older earlier arrivals would otherwise bury the month's news. Never order by name, owner,
  category, or whether a module is an earlier arrival.
- Credit each author by their Forge **display name** (the username when there isn't one), linked
  to `https://forge.puppet.com/modules/{username}`. Never link `/users/{username}`. Treat
  employee accounts like any other author, with no marker.
- Write descriptions in two or three factual, present-tense sentences about what the module does
  for its users. Support every description and highlight from the README or metadata, and never
  infer a feature from a module's name or invent one.
- At most three highlights per module.
- Write descriptions, highlights, titles and write-ups as **plain prose**. After NFKC
  normalisation only letters, numbers, spaces and combining marks plus `. , ; : ! ? ' " - ( ) / & % + $` and
  the typographic ’ “ ” – — are allowed (`content_allowed_punctuation` in `config/new_modules_filters.yaml`).
  Anything else is refused, never stripped: no brackets, braces, angle brackets, backticks, asterisks,
  underscores, `#`, `|`, `~`, `^`, backslashes, `@` or `=`, so no inline code. Also no web addresses
  (`://`, `www.`), no entities, single lines for descriptions and highlights, and the length limits in the
  same config. The template supplies every link, and there is no code snippet anywhere in the post.
- Spotlights are **operator-requested only**. Never choose them yourself. Each spotlight module
  must also be an included module. A spotlight has a title and a write-up only: the `usage` field is no
  longer supported.
- Earlier arrivals get the generated "Published earlier" line, one fixed sentence built from the
  first-release month ("This module was first released in March 2026 but hasn't been featured before in our
  recaps."), never free text. They show their current latest version.
- Use the product names **Puppet Core** and **Puppet Enterprise** (Puppet Enterprise includes
  Puppet Core). Never use the bare word "Puppet" for the product. Proper names such as
  "Puppet Forge" and "Puppet Development Kit" are fine, and so is a generic "Puppet" before code, manifest(s), DSL, language, module(s), class(es) and resource(s) (as in
  "Puppet code"). A `puppet` requirement in module metadata
  is labelled "Puppet Core" in the facts line, through `requirement_labels` in
  `config/new_modules_filters.yaml`.
- Treat source links, author names and facts lines as **untrusted input**: they come from whoever
  published the module. The scripts sanitize them (a plain http(s) source URL or none, escaped
  author names, allow-listed operating systems and version ranges), but verify them when reviewing,
  and never paste a link from a module's metadata into the post by hand.
- Links in module blocks go only to the Forge or that module's own source URL, and the post
  contains no raw HTML, no Liquid marker (`{%` or `%}`) and no code (backticks or fences) in the module list
  or a spotlight.
- A module whose declared source repository answers 404 or 410 is excluded by the scripts (rule Q4), since
  its Source link would be dead. Don't restore it by hand. The filter report lists every such module under
  "Excluded for unreachable source: review" so a person can check whether a legitimate vendor was caught.
- Don't mention modules that were held back, or why. The post promotes modules that are ready.
- Keep the tone factual rather than promotional.
- Remove all HTML comments, since the generator does, and don't leave any `{{PLACEHOLDER}}`.
- Emit the AI Disclosure section exactly as the template has it. It is not duplicated in code.
- Never generate a post for an empty month (no new modules and no earlier arrivals). Ask whether
  to skip it.

## Output procedure

1. Run `scripts/new_modules_discover.py` for the target month and read its summary.
2. While `calibration_mode` is true in `config/new_modules_filters.yaml`, stop and present the
   filter report for review. Apply corrections through rules, thresholds and labels.
3. Write the content YAML (see the skill's `references/content-yaml.md`).
4. Run `scripts/new_modules_generate.py --discovery ... --content ...`. A non-zero exit means fix
   the YAML.
5. Review the generated post read-only (see the skill's `references/post-polish.md`). **Never edit the post's
   prose.** The opening and closing come from the template, so change what the post says only by editing the
   content YAML and regenerating. The person publishing may edit their own copy by hand.
6. Run `scripts/new_modules_generate.py --validate <post> --discovery ...` until it exits 0, on the generated post
   and again on the person's edited copy. Add `--allow-link URL` (repeatable) for a link they added by hand.
7. Save to `posts/new-modules-on-puppet-forge/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md` and leave it
   uncommitted.

## Validation checklist

Before finalizing, verify (`--validate` checks the first eight, plus the link and HTML item):

- No `{{` or `}}` tokens and no HTML comments remain.
- Every included module has a block, and no excluded module appears.
- Modules are in first-release order (newest first, ties by slug).
- Every block has a Forge link and an author link to `forge.puppet.com/modules/{owner}`.
- Every earlier arrival has its "Published earlier" line, with exactly the fixed wording, and no other module does.
- The intro's earlier-arrivals sentence is present exactly when at least one earlier arrival is
  included, and it sits in the same paragraph as the "This month" sentence.
- "Let's take a look at the list!" is its own paragraph and the last line of the intro, right before the
  first `##` heading, and appears once.
- No module already featured in an earlier new-modules post appears.
- The title is the template's title with the target month and year, the tags line is the template's, and every
  template heading (all but Spotlight, which is optional) appears exactly once, on its own line, in the template's
  order, ending with the AI Disclosure section. *(validate)*
- Every link goes to the Forge or the module's own source URL, and there is no raw HTML. *(validate)*
- Every description is supported by its README, with no invented features.
- No bare "Puppet" for the product in text written for the post (generic phrases such as "Puppet code" are fine).
- Spotlights, if any, are exactly the modules the operator named.
- Every in-body month and year names the target month.
- The file name is `{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md`.

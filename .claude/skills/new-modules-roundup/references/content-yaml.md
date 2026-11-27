# Authoring the content YAML (Step 3)

Write `data/{month}_{year}_new_modules_content.yaml` from the discovery JSON and the saved
READMEs. `new_modules_generate.py` turns it into the post's descriptions, bullets and optional
spotlights. Everything else in a module's entry (links, version, dates, author, facts line,
the "Published earlier" note) is built from the discovery JSON, so don't write those.

Read the README for each module you describe: `data/new_modules_readmes/{slug}.md`. They can
be long, so read selectively (the opening, the feature list, parameters) rather than loading
hundreds of KB. The README is only your source of facts. Nothing is copied from it into the post.

## Schema

```yaml
month: November
year: 2026
spotlights: []                   # empty unless the operator named modules to spotlight
# spotlights:
#   - slug: datajt-proxmox_virtual_environment
#     title: "Declarative Proxmox, end to end"
#     write_up: |
#       Two short paragraphs: the problem it solves, how it approaches it, who it's for.
modules:                         # exactly one entry per included slug, debut or catch-up
  - slug: datajt-proxmox_virtual_environment
    description: "2-3 sentences, present tense, describing what the module does."
    highlights:                  # 0-3 bullets of notable capabilities from the README
      - "..."
```

`month` and `year` must match the discovery window. `slug` is copied exactly from the
`slug` field in the discovery JSON. Take it from the JSON rather than retyping it, since Forge
slugs can contain capitals.

There is no `intro_hook`: the intro comes from the template, and a content YAML that still has the key
(even an empty one) is refused ("intro_hook is no longer supported").

A spotlight has a `slug`, a `title` and a `write_up`, and nothing else. **A spotlight `usage` snippet is
no longer supported**, and the generator refuses one ("spotlight usage is no longer supported; describe
the module in prose"). Describe what the module does in words instead.

## One entry per included module

- The file has **exactly one `modules` entry for every module whose `decision` is `include`**,
  catch-up modules as well as debuts. Catch-up modules get the same entry as any other.
- No entry for an excluded module, and no unknown slug. The generator fails the run for either.
- Order in the YAML doesn't matter. The generator sorts the post newest first (by first-release time,
  ties by slug).

## Writing a description

Describe **what the module does for the people who use it**, in factual, neutral terms.

- Two or three sentences, in the present tense. The generator fails the run past four and
  warns outside two to three.
- Lead with what it manages or provides, then what that lets a user do, then (if useful) how
  it does it. "Manages Proxmox VE virtual machines declaratively through the PVE API, so a
  catalog run can create, resize and remove them" is the shape. Don't open with the module's name
  or "This module".
- Keep to facts: no "powerful", "seamless", "robust", "easy" or "game-changing". Say what it does
  and let the reader decide.
- Don't describe who published it, how old it is, its version, or its compatibility. The post
  already shows those, built from data.
- Don't discuss forks, adoptions or how the module relates to other modules.

### Accuracy rule

**Every description and highlight must be supported by the README or the module's metadata.**

- First releases rarely have meaningful changelogs, so the README is the main source. The
  `summary` field in the discovery JSON is a hint, and may be thin or stale.
- **Never infer features from the module's name.** A module called `backup` is not described as
  encrypting anything unless the README says so.
- Don't invent features, supported platforms, parameters or integrations. If the README is
  vague, write a shorter, safer description rather than filling the gap.
- If you can't support two sentences honestly, write one. A single sentence only gives a
  warning, whereas an invented claim ends up in the post.
- When the README and the metadata disagree, say less, and mention the conflict in your report.

## Highlights

Up to three bullets per module (the generator fails past three), and zero is fine. Each is
one short, concrete capability taken from the README: "Manages both the server and client
sides", "Supports SELinux contexts". Don't pad to three, don't repeat the description, and
don't restate platforms or Puppet versions, since the facts line already shows them.

## Spotlights (operator-requested only)

- **You never choose spotlights.** The operator names the modules, for example
  `/new-modules November 2026 --spotlight datajt-glpi,albatrossflavour-soundwave`.
- Only the named slugs go in `spotlights`. Each must also have a `modules` entry, so it must be
  an included module. If the operator names an excluded or unknown module, **stop and tell
  them** rather than skipping it.
- A spotlight may name a catch-up module.
- `title` is a short single-line heading, and `write_up` is two short paragraphs (what problem the
  module solves and how it approaches it, then who it's for). The accuracy rule applies here as well.
- There is no code snippet. Don't add a `usage` field.
- List order doesn't matter. The generator renders spotlights in first-release order.
- With none named, leave `spotlights: []`.

## What you can write: plain prose only (the generator enforces this)

Every description, highlight, spotlight `title` and spotlight `write_up` is **plain prose**.
The template supplies every link, heading and list in the post, so written text never needs any markup.

The generator first normalises the text (Unicode NFKC: an ellipsis character becomes three dots, fullwidth
letters and brackets become ordinary ones). It then allows **only**:

- letters, digits and ordinary spaces, in any script (accents, Cyrillic, Chinese, Japanese and so on)
- combining marks (the accent on an "e" written as two characters)
- these punctuation marks: `. , ; : ! ? ' " - ( ) / & % + $` and the typographic characters ’ “ ” – —

**Anything else is refused with an error that names the field and lists the offending characters. It is
never silently removed.** That rules out, among other things: square brackets, curly braces, angle brackets,
backticks, asterisks, underscores, `#`, `|`, `~`, `^`, backslashes, `@`, `=`, line and paragraph
separators, zero-width and bidi control characters, tabs, and symbols such as `€`, `©`, `→` or `•`.
So there are no links, images, tags, headings, emphasis, inline code or code blocks, in any form.
Chinese or Japanese full stops (。) are not in the list either, so end sentences with a plain `.`.

Also refused, because they are made only of allowed characters:

- `://` or `www.` anywhere: a bare web address turns into a link on its own. The entry already links
  the module's Forge page and source repository, so say what the module does instead.
- HTML character entities such as `&amp;` or `&#104;`. Write the character itself (`R&D` is fine).
- a line that starts with a list marker (`-`, `+`, `1.`, `12)`), a line made only of dashes or plusses (even
  spaced out, as in `- - -`),
  or a line indented four or more spaces.
- a template heading's text after a `#` (the `#` is refused anyway).

Layout rules:

- A description, a highlight and a title are **single lines**. Use a quoted YAML string
  (`"..."`). Don't use a multi-line `|` block for them.
- A `write_up` may have several paragraphs separated by a blank line, and each line has to follow the
  rules above.
- Length limits (from `content_limits` in `config/new_modules_filters.yaml`): description 600
  characters, highlight 200, write_up 3000, title 120.

**Underscores:** `_` is never allowed, so a module name such as `proxmox_virtual_environment` can't be written as
it is. Use the module's plain name (`proxmox`) or the name with spaces (`proxmox virtual environment`).

Examples:

| Instead of | Write |
|---|---|
| ``Sets `ensure => present` for each service`` | "Makes sure each service is present" |
| `Reads the <name> option` | "Reads the name option" |
| `Works with Puppet >= 7.0.0` | "Works with version 7.0.0 or later" (and the facts line already shows this) |
| `Supports puppet_class and defined_type` | "Supports a class and a defined type" |
| `Manages proxmox_virtual_environment` | "Manages proxmox virtual environment" (or "Manages proxmox") |
| `See [the docs](https://...)` | say what it does; the links are already in the entry |

Fine as written: `Zoë’s café-friendly setup — it’s quick.`, `Handles 100+ modules and 50% of the load.`,
`It uses $HOME and TCP/IP (v4 and v6).`, `R&D teams: version 2.4.1 or later.`

## Wording rules

- Product names: **Puppet Core** and **Puppet Enterprise**. Never the bare word "Puppet" for the
  product. The generator warns about a bare "Puppet" in any description, bullet or write-up, unless
  the next word makes it a proper name or a generic phrase:
  - proper names: Core, Enterprise, Forge, Development (Puppet Development Kit), Bolt, Server, Labs,
    Module, Community, agent
  - generic nouns, in any case: code, manifest(s), DSL, language, module(s), class(es), resource(s),
    as in "Puppet code" or "Puppet modules"

  So "compatible with Puppet", "tested against Puppet", "works with Puppet 8" and "for Puppet" all warn:
  name the product (Puppet Core or Puppet Enterprise). The warning is a prompt to look, not a failure.
- Quote strings that contain `: ` or start with a special character, or the YAML won't parse.

## Check before generating

- Every included slug has one entry, and nothing else does.
- Each description is supported by its README, and two to three sentences long.
- At most three highlights per module.
- Spotlights are exactly the modules the operator named, or the list is empty, with no `usage` field.
- No bare "Puppet" used for the product (the generic phrases above are fine).
- No `intro_hook` key.
- Plain prose only: nothing outside the allowed characters, no web addresses, single-line descriptions,
  highlights and titles, and everything within the length limits.

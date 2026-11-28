# Reviewing and validating the generated post (Step 5)

**Claude never edits the post's prose.** The generated file in `posts/new-modules-on-puppet-forge/` is read-only for you. The opening
and the closing come from the template, and every module description comes from the content YAML.
So the only way to change what the post says is to **edit the content YAML and
regenerate**. The person publishing the post is free to edit their own copy by hand, and
`--validate` is the check run on that edited copy.

Why: text added to the post by hand skips the plain-prose rules that the content YAML has to pass, so
anything Claude typed straight into the post could carry a link or markup that no check would catch.

## What you do

1. **Read the generated post** (don't edit it) and check every description and highlight against the
   module's README (`data/new_modules_readmes/{slug}.md`), per the accuracy rule in
   [content-yaml.md](content-yaml.md). If one is wrong, fix it **in the content YAML** and regenerate.
2. **Check the metadata-derived text by eye.** Forge metadata is written by whoever published the
   module, so treat the source link, the author name and the facts line as untrusted:
   - Each "Source" link should be the module's own repository, with nothing extra around it.
   - Each author name should look like a name, with no stray brackets, URLs or markup.
   - Each facts line should hold only operating systems, a version range, task and plan counts and a
     release count.

   If anything looks off, fix the cause (the rule, the config or the discovery JSON) and regenerate.
   Don't paste in a link from a module's metadata by hand.
3. **Run `--validate` on the generated post** (below) and fix what it reports at the source.
4. **Hand the post to the user** and say what is theirs to change by hand: the opening paragraph, the
   "This month" sentence and the closing all come from the template. For a **launch post** (the
   generator prints a launch note) the "This month" sentence needs rewording by the user so it says the
   list covers the earlier months as well. Say so in your report. The earlier-arrivals sentences share
   the "This month" paragraph, and "Let's take a look at the list!" stays its own final paragraph of the
   intro (`--validate` fails otherwise).
5. **When the user has edited their copy,** run `--validate` on that copy. If they added a link of their
   own, such as a related article, pass it with `--allow-link` (repeatable).

## Leave alone

These are generated from verified data. If one looks wrong, fix the cause upstream (the rules, the
config or the discovery JSON) and regenerate:

- module order (first release, newest first, ties by slug)
- version numbers and first-release dates
- Forge, source and author links, and the author's display name
- the facts line
- the "Published earlier" lines and their wording (one fixed sentence built from the first-release month)
- the **AI Disclosure** section, which is emitted verbatim from `templates/new-modules-roundup.md`.
  If it needs to change, change the template, and say so.
- the criteria and publishing sections ("How Modules Make This List" and "How to Publish Your Own Module" at the
  moment; their names come from the template). They state the eligibility
  rules, so change them in the template when the rules change, not in a single post.

## Wording rules

- **Puppet Core** and **Puppet Enterprise** for the products (Puppet Enterprise includes Puppet
  Core). Never the bare word "Puppet" for the product in anything you write. Proper names such as
  "Puppet Forge" and "Puppet Development Kit" are fine, and so is a generic "Puppet code", "Puppet modules"
  or "Puppet manifests" (see the allowlist in [content-yaml.md](content-yaml.md)).
- If the template's own boilerplate uses a bare "Puppet" for the product, don't work around it in
  one post. Flag it to the user so the template can be fixed once.
- Factual, not promotional: no superlatives, no "must-have", and nothing about quality, popularity
  or who is "best".
- Everyone is credited the same way. No special handling for anyone's employer.
- Don't mention modules that were held back, or discuss why. The post only promotes modules that
  are ready.

## What `--validate` checks, and what it doesn't

```powershell
.venv\Scripts\python.exe scripts\new_modules_generate.py --validate "posts\new-modules-on-puppet-forge\{year}-{MM} {Month} {year} New Modules on Puppet Forge.md" --discovery data\{month}_{year}_new_modules.json
```

It exits 0 on success and 1 with the list of problems otherwise. Add `--allow-link URL` (repeatable) for
each link the user added by hand.

**It checks:**

- no `{{` or `}}` tokens and no HTML comments
- no Liquid marker (`{%` or `%}`) anywhere in the post, code or not
- the title is the template's H1 with the target month and year (the H1 reads "New Open Source Modules on Puppet
  Forge – {Month} {Year}" today; it comes from the template, so don't retype it), and there is only one H1
- the `**Tags:**` line is the template's own
- every template `##` heading appears exactly once, on its own line, in the template's order, and each one is
  present (only Spotlight is optional)
- every included module has a block, no excluded module appears, and the blocks are in first-release
  order
- every block has its Forge link and author link, and a "Published earlier" line only on the earlier
  arrivals, each with exactly the fixed wording for its first-release month, with the matching intro sentence
  (in the "This month" paragraph), and "Let's take a look at the list!" as the intro's own final paragraph
- no module already featured in another post appears
- **every link in the post that is outside inline code** (see the known gap below). In a module's block a link may only go to the Forge or to
  that module's own checked source URL. Everywhere else it may go to the Forge, to a link that the
  template itself carries, or to a link passed with `--allow-link`. A link written with a space
  between `]` and `(`, an image, a reference definition, a bare URL, a bare `www.` address and an
  email address all count as links. Reference and footnote definitions are checked wherever they sit,
  even inside code, because a renderer collects them from the raw text
- no tab, control character or non-ASCII whitespace anywhere (only spaces and newlines), because
  renderers and scripts disagree about where a URL ends when one is present
- no raw HTML tag outside code, no code fence that is never closed, no fence indented four or more spaces
  or inside a list item or quote, and no backtick or `~~~` fence in the module list or a spotlight
- no bare word "Puppet" used as the product in a facts line

**It does not check:**

- that any description or highlight is true. Only a read against the README does that.
- the prose in the opening, "This month" sentence, closing or anywhere else outside the module list. It
  checks links, HTML, Liquid markers and code there, but not which characters or words are used, so text
  added by hand there is not held to the plain-prose rules.
- that a link passed with `--allow-link` is a good one. It only allows it.
- **links hidden inside code spans, by design a known gap.** `--validate` is a best-effort backstop, not a
  renderer. It masks code before it looks for links, and its idea of where a code span ends follows
  CommonMark, while dev.to's renderer (Redcarpet) can end one earlier. A hand-edited line such as
  ``` ``a```b` https://example.invalid/x `` ``` in the opening or closing can therefore hide a live link
  from the check. This needs someone to paste hostile text into the post by hand, since nothing the
  pipeline generates can do it. The real control is the human review: read the opening and closing for
  any link or backtick you did not write, and do not paste text from an untrusted README into them.
- tone, accuracy of the facts line against the README, or whether the post reads well.

## Pre-ship checklist

- [ ] `--validate` passes on the copy being published. *(validate)*
- [ ] Every description matches its README, and no feature is invented.
- [ ] No bare "Puppet" for the product in text you wrote, in the content YAML.
- [ ] Source links, author names and facts lines look right, as above.
- [ ] The opening and closing read acceptably. The user changes them by hand if not. For a launch post
      the "This month" sentence is reworded by the user, and "Let's take a look at the list!" stays last.
- [ ] The title is the template's, and it and every in-body month and year name the target month. *(validate
      checks the title; read the body)*
- [ ] Spotlights, if any, are exactly the modules the user named.
- [ ] File name is `{year}-{MM} {Month} {year} New Modules on Puppet Forge.md`, with the target
      month's `MM`.

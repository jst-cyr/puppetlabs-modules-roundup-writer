# New Modules on Puppet Forge – {{MONTH_NAME}} {{YEAR}}

**Tags:** #puppet #community

Welcome to the {{MONTH_NAME}} {{YEAR}} recap of new modules, where we shine a light on the brand-new modules the Puppet community published for the first time to the [Puppet Forge](https://forge.puppet.com) over the past month. Every one of these modules is the result of someone deciding to share their work with the rest of us.

{{INTRO_HOOK}}

<!-- CONDITIONAL: emitted only when at least one module this month has compat_notice = true. Remove this whole block otherwise.
Keep it short: it's a callout with no heading, so the "This month" lead-in below stays part of the intro. The detail lives in the "What the Compatibility Warning Means" section further down, which is emitted together with this callout. -->
> **⚠️ Puppet compatibility:** {{COMPAT_NOTICE_COUNT}} of this month's {{NEW_MODULE_COUNT}} new modules are marked with ⚠️ below because they don't list a compatible Puppet version and haven't earned the Validated badge yet. They may work fine, but nobody has confirmed it. Try them out and tell the authors how it goes! [Read more about what the warning means](#what-the-compatibility-warning-means) at the end of this post.

This month, **{{NEW_MODULE_COUNT}} new modules** arrived from **{{PUBLISHER_COUNT}} publishers**. Let's take a look at the list!

## Spotlight

<!-- OPTIONAL, OPERATOR-REQUESTED ONLY. Spotlights are never chosen automatically: remove this whole section unless the operator named modules to spotlight. Blocks are in first-release order (same as the listing below).
AUTHOR is the owner's Forge display name (falls back to username); OWNER_URL is https://forge.puppet.com/modules/{username}. -->


### {{SPOTLIGHT_TITLE_1}}

**[{{SPOTLIGHT_MODULE_1}}]({{SPOTLIGHT_FORGE_URL_1}})** by [{{SPOTLIGHT_AUTHOR_1}}]({{SPOTLIGHT_OWNER_URL_1}})

{{SPOTLIGHT_WRITE_UP_1}}

<!-- CONDITIONAL: if this module has compat_notice = true, repeat its ⚠️ notice line here, exactly as in its listing entry below. A spotlight must never promote a module without the notice. -->

<!-- Optional: usage snippet copied verbatim from the module's README. Remove if unused. -->
```puppet
{{SPOTLIGHT_USAGE_1}}
```

### {{SPOTLIGHT_TITLE_2}}

**[{{SPOTLIGHT_MODULE_2}}]({{SPOTLIGHT_FORGE_URL_2}})** by [{{SPOTLIGHT_AUTHOR_2}}]({{SPOTLIGHT_OWNER_URL_2}})

{{SPOTLIGHT_WRITE_UP_2}}

## New Puppet Forge Modules from {{MONTH_NAME}} {{YEAR}}

The following lists every module that made its first Puppet Forge release in {{MONTH_NAME}} {{YEAR}}, in the order they were first published. If a module shipped more than one release during the month, we show the latest version from that month.

---

### {{OWNER_1}}/{{MODULE_NAME_1}} {{VERSION_1}}

🌟 ***First release:*** {{FIRST_RELEASE_DATE_1}} · 👤 [{{AUTHOR_1}}]({{OWNER_URL_1}}) · 🌐 [View on the Forge]({{FORGE_URL_1}}) · 💻 [Source]({{SOURCE_URL_1}})

{{MODULE_DESCRIPTION_1}}

- {{MODULE_HIGHLIGHT_1A}}
- {{MODULE_HIGHLIGHT_1B}}

🧩 {{FACTS_LINE_1}}

<!-- FACTS_LINE is generated from metadata, omitting anything without data, e.g.:
"Supports: RHEL, Debian, Ubuntu · Puppet >= 7.0.0 < 9.0.0 · 3 Bolt tasks, 1 plan · 4 releases this month"
The Puppet requirement is shown only when the module declares one; otherwise it is omitted.
-->

<!-- CONDITIONAL: emit the next line only for modules with compat_notice = true. Remove it for every other module.
COMPAT_NOTICE_TEXT is generated from fixed sentences, e.g.:
"No Puppet version is listed in its metadata. It hasn't earned the Validated badge yet."
FEEDBACK_URL is the module's issue tracker, falling back to its source repository. Omit the link if neither exists. -->
⚠️ ***Puppet compatibility not yet confirmed:*** {{COMPAT_NOTICE_TEXT_1}} Try it in your environment and [let the author know how it goes]({{FEEDBACK_URL_1}}).

---

### {{OWNER_2}}/{{MODULE_NAME_2}} {{VERSION_2}}

🌟 ***First release:*** {{FIRST_RELEASE_DATE_2}} · 👤 [{{AUTHOR_2}}]({{OWNER_URL_2}}) · 🌐 [View on the Forge]({{FORGE_URL_2}}) · 💻 [Source]({{SOURCE_URL_2}})

{{MODULE_DESCRIPTION_2}}

🧩 {{FACTS_LINE_2}}

<!-- Repeat module blocks as needed. Order is by first-release timestamp, oldest first (ties broken by slug), and never by name, owner, or category. Highlights are optional (0–3). -->

---

## How Modules Make This List

This roundup includes every module whose **first-ever Puppet Forge release** happened during the month, listed in the order they were published, with a few exceptions:

- **`puppetlabs` modules** are covered in the monthly [Puppetlabs Modules Roundup](https://dev.to/jasonstcyr/series/34389) instead.
- **Moves, forks, and continuations** of modules that already existed on the Forge are left out, even when they're new to their namespace. We want this list to be about new work.
- **Test and placeholder uploads** that don't have enough documentation to describe aren't included.

Modules are included whether or not they've been confirmed to work with Puppet. See below for how we flag the ones that haven't.

The filtering is automated, so it won't always get it right. If we missed your module or listed something that doesn't belong, let us know!

## What the Compatibility Warning Means

<!-- CONDITIONAL: emitted together with the compatibility callout in the intro, and only when at least one module has compat_notice = true. Remove this whole section otherwise, so the callout's link never dangles.
The heading text must stay exactly as written: the callout links to its generated anchor, #what-the-compatibility-warning-means. -->

Modules marked with ⚠️ may not be compatible with Puppet Core or Puppet Enterprise. A module is marked when it doesn't list a compatible Puppet version in its metadata and hasn't been given the Forge's 'Validated' badge, which shows it has been tested for compatibility.

That doesn't mean they won't work with Puppet Core or Puppet Enterprise. It means nobody has confirmed it yet, and the metadata hasn't been updated with that information. That's where you come in! If one of these catches your eye, try it in your environment and tell the author how it went, whether it works or whether you hit a problem. Each marked entry links to where to share feedback. If you're an author and you've tested your module on Puppet, listing the Puppet versions in your module's `metadata.json` removes the warning.

## Publish Your Own

Have a module that solves a problem for you? It might solve it for someone else too. The [Puppet Development Kit (PDK)](https://help.puppet.com/pdk/current/topics/pdk.htm) will scaffold, validate, and build a module for you, and the [module publishing guide](https://help.puppet.com/core/current/Content/PuppetCore/modules_publishing.htm) walks through getting it live. Listing the Puppet versions you've tested against in your module's `metadata.json` helps readers know where it works. Your module could be in next month's post.

## Until Next Time!

A huge thank you to every author who published a new module this month. Sharing your code takes effort, and the whole community benefits from it.

Got feedback, or a new module you'd like to see featured? Add a comment here or join the conversation in the [Perforce Community Slack](https://slack.puppet.com/).

See you next month!

## 🤖 AI Disclosure

<!-- Static text — emitted verbatim by scripts/new_modules_generate.py, which reads it from this template. There is no second copy to keep in sync. -->

This post is produced by a mostly-automated pipeline, with some AI sprinkled in for writing and orchestration, followed by a human review before publishing.

The automation is part of an [open-source project](https://github.com/jst-cyr/puppetlabs-modules-roundup-writer). Deterministic Python scripts query the Forge for modules whose first release landed during the month and apply a documented set of filter rules to leave out moves, forks, and test uploads. AI then drafts the module descriptions from each module's README and metadata. I review the result and adjust anything that doesn't seem right.

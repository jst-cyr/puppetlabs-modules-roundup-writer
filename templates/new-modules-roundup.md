# New Open Source Modules on Puppet Forge – {{MONTH_NAME}} {{YEAR}}

**Tags:** #puppet #opensource

Welcome to the {{MONTH_NAME}} {{YEAR}} recap of new modules, where we shine a light on the open source modules the Puppet community published for the first time to the [Puppet Forge](https://forge.puppet.com). Every one of these modules is the result of someone deciding to share their work with the rest of us.

This month we have **{{NEW_MODULE_COUNT}} new modules** being featured from **{{PUBLISHER_COUNT}} publishers**. That includes **{{CATCH_UP_COUNT}} earlier arrivals** that are now ready to try. Look for the "Published earlier" note on their entries.

Let's take a look at the list!

<!-- The counts cover every module in the list: debuts and earlier arrivals together, and the publishers are the distinct owners among them.
CONDITIONAL: the "That includes ..." sentences stay in the SAME paragraph as the "This month" sentence, and are emitted only when at least one entry below carries a "Published earlier" note. Remove them otherwise.
If there are NO debut modules this month but there are earlier arrivals, replace the "This month" sentence with "No new module met the bar this month." and start the next sentence with "The list includes" instead of "That includes".
"Let's take a look at the list!" is always its own paragraph and the last line before the next heading, in every variant. -->

## Spotlight

<!-- OPTIONAL, OPERATOR-REQUESTED ONLY. Spotlights are never chosen automatically: remove this whole section unless the operator named modules to spotlight. Blocks are in first-release order, newest first (same as the listing below).
AUTHOR is the owner's Forge display name (falls back to username); OWNER_URL is https://forge.puppet.com/modules/{username}. -->


### {{SPOTLIGHT_TITLE_1}}

**[{{SPOTLIGHT_MODULE_1}}]({{SPOTLIGHT_FORGE_URL_1}})** by [{{SPOTLIGHT_AUTHOR_1}}]({{SPOTLIGHT_OWNER_URL_1}})

{{SPOTLIGHT_WRITE_UP_1}}

### {{SPOTLIGHT_TITLE_2}}

**[{{SPOTLIGHT_MODULE_2}}]({{SPOTLIGHT_FORGE_URL_2}})** by [{{SPOTLIGHT_AUTHOR_2}}]({{SPOTLIGHT_OWNER_URL_2}})

{{SPOTLIGHT_WRITE_UP_2}}

## New Puppet Forge Modules for {{MONTH_NAME}} {{YEAR}}

The following lists new modules that have not been featured yet in our monthly recaps and are ready to try with Puppet Core, or Puppet Enterprise, in the order they were first published (newest first).

---

### {{OWNER_1}}/{{MODULE_NAME_1}} {{VERSION_1}}

🌟 ***First release:*** {{FIRST_RELEASE_DATE_1}} · 👤 [{{AUTHOR_1}}]({{OWNER_URL_1}}) · 🌐 [View on the Forge]({{FORGE_URL_1}}) · 💻 [Source]({{SOURCE_URL_1}})

<!-- CONDITIONAL: emit the next line only for earlier arrivals (modules first released before this month). Remove it for every other module.
CATCH_UP_NOTE is one fixed sentence built by code from the module's first-release month, never free text:
"This module was first released in October 2026 but hasn't been featured before in our recaps."
Earlier arrivals show their CURRENT latest version, since they have no release this month. -->
⏪ ***Published earlier:*** {{CATCH_UP_NOTE_1}}

{{MODULE_DESCRIPTION_1}}

- {{MODULE_HIGHLIGHT_1A}}
- {{MODULE_HIGHLIGHT_1B}}

🧩 {{FACTS_LINE_1}}

<!-- FACTS_LINE is generated from metadata, omitting anything without data, e.g.:
"Supports: RHEL, Debian, Ubuntu · Puppet Core >= 7.0.0 < 9.0.0 · 3 Bolt tasks, 1 plan · 4 releases this month"
The compatibility requirement is shown only when the module declares one, under the product label set in config (a module can instead be eligible through the Validated badge); otherwise it is omitted.
-->

---

### {{OWNER_2}}/{{MODULE_NAME_2}} {{VERSION_2}}

🌟 ***First release:*** {{FIRST_RELEASE_DATE_2}} · 👤 [{{AUTHOR_2}}]({{OWNER_URL_2}}) · 🌐 [View on the Forge]({{FORGE_URL_2}}) · 💻 [Source]({{SOURCE_URL_2}})

{{MODULE_DESCRIPTION_2}}

🧩 {{FACTS_LINE_2}}

<!-- Repeat module blocks as needed. Order is by first-release timestamp, newest first (ties broken by slug, A to Z), and never by name, owner, or category. Earlier arrivals therefore appear after this month's new modules. Highlights are optional (0–3). -->

---

## How Modules Make This List

The main criteria for inclusion is that the module has had its **first-ever Puppet Forge release** during the month being recapped. There are a few other criteria as well:

- **`puppetlabs` modules** are excluded, and covered in the monthly [Puppetlabs Modules Roundup](https://dev.to/jasonstcyr/series/34389) instead.
- **Moves, forks, and continuations** of modules that already existed on the Forge are left out, even when they're new to their namespace. We want this list to be about new work.
- **Test and placeholder uploads** that don't have enough documentation to describe aren't included.
- **Modules whose source can't be opened** are left out. For the purpose of this series, we're highlighting open source contributions so the source needs to be publicly reachable so readers can look at the code. If the linked source can't be opened, for example because the repository is private or has been removed, the module is excluded.
- **Modules must be compatible with Puppet Core or Puppet Enterprise**. A module must list the Puppet Core versions it supports in its metadata, or have the `Validated` badge which shows compatibility.

A module that doesn't meet these criteria during its release month isn't dismissed. That module can appear in a later post if the module meets the criteria within {{CATCH_UP_LOOKBACK_MONTHS}} months of its debut. If the module later earns the Validated badge, or lists the Puppet Core versions it supports, or adds a public source project, or expands its documentation, the article will include the module with a "Published earlier" note.

The filtering is automated, so it won't always get it right. If we missed your module or listed something that doesn't belong, let us know!

## How to Publish Your Own Module

Have a module that solves a problem for you? It might solve it for someone else too! The [Puppet Development Kit (PDK)](https://help.puppet.com/pdk/current/topics/pdk.htm) will scaffold, validate, and build a module for you, and the [module publishing guide](https://help.puppet.com/core/current/Content/PuppetCore/modules_publishing.htm) walks through getting it live.

Remember to make sure your module meets all the criteria for inclusion in the post if you'd like to be featured. Most of them are simple enough to do in your project yourself, but if you can't test against Puppet Core, the [Puppet Module Compatibility Harness](https://github.com/puppetlabs/puppet-module-compat-harness) can do it for you. You can [request your module](https://github.com/puppetlabs/puppet-module-compat-harness/issues/new?template=module-request.yml) to be added to the harness and it will be tested against Puppet Core 8 and Puppet Core 9. Validated badges are added to the Forge in a monthly batch, so there is a lag between your module achieving compatibility and the badge being earned.

## Until Next Time!

A huge thank you to every author who published a new module this month. Sharing your code takes effort, and the whole community benefits from it.

Got feedback, or a new module you'd like to see featured? Add a comment here or join the conversation in the [Perforce Community Slack](https://slack.puppet.com/).

See you next month!

## 🤖 AI Disclosure

<!-- Static text — emitted verbatim by scripts/new_modules_generate.py, which reads it from this template. There is no second copy to keep in sync. -->

This post is produced by a mostly-automated pipeline, with some AI sprinkled in for writing and orchestration, followed by a human review before publishing.

The automation is part of an [open-source project](https://github.com/jst-cyr/puppetlabs-modules-roundup-writer). Deterministic Python scripts query the Forge for modules whose first release landed during the month and apply a documented set of filter rules to leave out moves, forks, and test uploads. AI then drafts the module descriptions from each module's README and metadata. I review the result and adjust anything that doesn't seem right.

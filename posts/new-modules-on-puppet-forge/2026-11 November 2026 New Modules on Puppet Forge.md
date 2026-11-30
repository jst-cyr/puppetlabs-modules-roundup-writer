# New Open Source Modules on Puppet Forge – November 2026

**Tags:** #puppet #opensource

Welcome to the November 2026 recap of new modules, where we shine a light on the open source modules the Puppet community published for the first time to the [Puppet Forge](https://forge.puppet.com). Every one of these modules is the result of someone deciding to share their work with the rest of us.

This month we have **18 new modules** being featured from **9 publishers**.

Let's take a look at the list!

## New Puppet Forge Modules for November 2026

The following lists new modules that have not been featured yet in our monthly recaps and are ready to try with Puppet Core, or Puppet Enterprise, in the order they were first published (newest first).

---

### noderings/noderings 0.3.0

🌟 ***First release:*** 2026-11-26 · 👤 [NodeRings](https://forge.puppet.com/modules/noderings) · 🌐 [View on the Forge](https://forge.puppet.com/modules/noderings/noderings) · 💻 [Source](https://github.com/noderings/puppet-noderings)

Manages NodeRings resources: virtual machines ordered from the NodeRings marketplace, DNS zones and records with DNSSEC, firewall rulesets and SSH keys. The module is also a Bolt inventory plugin that turns your NodeRings VMs into Bolt targets.

🧩 Supports: AlmaLinux, Debian, RedHat, Rocky, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0 · 1 Bolt task · 3 releases this month

---

### priley/extended_support_agent 1.0.1

🌟 ***First release:*** 2026-11-25 · 👤 [Paul Riley](https://forge.puppet.com/modules/priley) · 🌐 [View on the Forge](https://forge.puppet.com/modules/priley/extended_support_agent) · 💻 [Source](https://github.com/paul-riley/extended_support_agent)

Publishes an extended support agent repository on Puppet Enterprise 2026 through a plan that takes the path to an EL7 x86-64 agent RPM as its required input. The task reads the build information from the RPM, and it can target a primary server or a compiler.

🧩 Supports: AlmaLinux, Amazon, OracleLinux, RedHat, Rocky, SLES, Ubuntu · Puppet Core >= 9.0.0 < 10.0.0 · 1 Bolt task · 2 releases this month

---

### albatrossflavour/seamstress 0.5.0

🌟 ***First release:*** 2026-11-23 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/seamstress) · 💻 [Source](https://github.com/albatrossflavour/seamstress)

Builds and serves a documentation site for a control repository, in two sections. The module documentation is a searchable reference for every module in every environment, including Forge modules, git modules and the roles and profiles in the control repository. The optional Hiera Explorer shows what a node gets from each environment's Hiera data and from which level.

🧩 Supports: RedHat, Rocky, AlmaLinux, OracleLinux, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### fraenki/fbsd 1.1.0

🌟 ***First release:*** 2026-11-18 · 👤 [Frank Wall](https://forge.puppet.com/modules/fraenki) · 🌐 [View on the Forge](https://forge.puppet.com/modules/fraenki/fbsd) · 💻 [Source](https://github.com/fraenki/puppet-fbsd)

Manages the configuration of the FreeBSD base system, with providers for rc.conf variables, service settings in rc.conf.d, kernel modules, sysctl variables, loader.conf and periodic.conf settings, network interfaces and static routes. It is the FreeBSD counterpart to the systemd module, and leaves packages, users, groups and service state to the built-in types.

🧩 Supports: FreeBSD · Puppet Core >= 8.0 < 10.0.0 · 2 releases this month

---

### fraenki/zettarepl 1.0.1

🌟 ***First release:*** 2026-11-17 · 👤 [Frank Wall](https://forge.puppet.com/modules/fraenki) · 🌐 [View on the Forge](https://forge.puppet.com/modules/fraenki/zettarepl) · 💻 [Source](https://github.com/fraenki/puppet-zettarepl)

Installs and configures zettarepl, the ZFS snapshot and replication solution used by TrueNAS, on FreeBSD, managing the package, the service and the definition file. Each periodic snapshot task, replication task and transport is a separate resource rather than a rendered template, and the config hash of a resource is written to the definition file as is, so new zettarepl options work without code changes.

🧩 Supports: FreeBSD · Puppet Core >= 8.0 < 10.0.0 · 2 releases this month

---

### joernott/manage_opensearch 0.1.0

🌟 ***First release:*** 2026-11-17 · 👤 [Jörn Ott](https://forge.puppet.com/modules/joernott) · 🌐 [View on the Forge](https://forge.puppet.com/modules/joernott/manage_opensearch) · 💻 [Source](https://github.com/joernott/puppet-manage_opensearch)

Manages objects inside an existing OpenSearch cluster through its REST API. Its resource types cover security roles, role mappings, action groups, internal users, composable index templates, Index State Management policies and data streams.

🧩 Supports: Debian, Ubuntu, RedHat, Rocky · Puppet Core >= 8.0.0 < 10.0.0

---

### freepenguins/bigcouch 1.2.0

🌟 ***First release:*** 2026-11-13 · 👤 [J P](https://forge.puppet.com/modules/freepenguins) · 🌐 [View on the Forge](https://forge.puppet.com/modules/freepenguins/bigcouch) · 💻 [Source](https://github.com/freepenguins/puppet-bigcouch)

Installs and configures BigCouch 0.4, Cloudant's clustered CouchDB, as one node. BigCouch has been unmaintained since 2013, so the class can add an APT repository holding packages built for current Debian releases, since the original packages were for Ubuntu releases long out of support.

🧩 Supports: Debian · Puppet Core >= 7.0.0 < 9.0.0 · 3 releases this month

---

### albatrossflavour/pe_snapshot 0.1.1

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/pe_snapshot) · 💻 [Source](https://github.com/albatrossflavour/pe_snapshot)

Takes hypervisor and cloud snapshots for Puppet Enterprise plans, for example before patching, and afterwards deletes them or lets them expire. It runs from the PE orchestrator, from the command line or as steps in your own plans, and only lists, sweeps or deletes snapshots it created itself.

🧩 Supports: RedHat, AlmaLinux, Rocky, OracleLinux, Debian, Ubuntu, windows · Puppet Core >= 8.0.0 < 10.0.0 · 5 Bolt tasks · 2 releases this month

---

### albatrossflavour/soundwave 0.4.0

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/soundwave) · 💻 [Source](https://github.com/albatrossflavour/soundwave)

Gathers findings from any number of vulnerability scanners, merges them and pushes one set into Vulnerability Remediation in Puppet Enterprise Advanced, which takes findings from only one integration. Each scanner plugs in as a cassette that writes a scanner-neutral findings file, and the module ships with cassettes for Greenbone and Vuls.

🧩 Supports: Ubuntu, Debian, RedHat, AlmaLinux · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 4 releases this month

---

### albatrossflavour/vuls 0.1.1

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/vuls) · 💻 [Source](https://github.com/albatrossflavour/vuls)

Runs Vuls, the agentless vulnerability scanner, against every node in your estate, with the scan list kept in step with PuppetDB. It checks installed packages against vendor advisories, reaching Linux nodes over SSH with an account that needs no sudo, and Windows nodes from what PuppetDB knows about them, without logging in. It works on its own and writes a JSON result per node.

🧩 Supports: Ubuntu, AlmaLinux · Puppet Core >= 8.0.0 < 9.0.0 · 2 releases this month

---

### albatrossflavour/openvas 0.2.0

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/openvas) · 💻 [Source](https://github.com/albatrossflavour/openvas)

Runs Greenbone Community Edition (OpenVAS) as a docker compose stack against every node in your estate, keeping the scan list in step with PuppetDB so that a new node is scanned without anyone editing Greenbone. It works on its own with the Greenbone web interface for reports, and its findings can be pushed into Vulnerability Remediation in Puppet Enterprise Advanced through the soundwave module.

🧩 Supports: Ubuntu, AlmaLinux · Puppet Core >= 8.0.0 < 9.0.0 · 3 releases this month

---

### souldo/ai_bridge 0.1.6

🌟 ***First release:*** 2026-11-11 · 👤 [Matthew Stone](https://forge.puppet.com/modules/souldo) · 🌐 [View on the Forge](https://forge.puppet.com/modules/souldo/ai_bridge) · 💻 [Source](https://github.com/matthewrstone/puppet-ai_bridge)

Deploys an OpenAI-compatible bridge, LiteLLM in a container, so that the Puppet Enterprise Infra Assistant can be answered by the cloud or local model that fits your business, such as Claude, OpenAI or Ollama. Puppet Enterprise is configured with a URL and an API key, and the bridge forwards its requests to the provider you choose. It is an experimental community module.

🧩 Supports: Ubuntu · Puppet Core >= 7.0.0 < 9.0.0 · 1 Bolt task · 3 releases this month

---

### datajt/proxmox_datacenter_manager 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_datacenter_manager) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_datacenter_manager)

Lets you describe a Proxmox Datacenter Manager instance in code or Hiera, and changes only what differs from the live configuration. It manages 8 kinds of PDM objects as native resource types, including the PVE and PBS remotes, users, API tokens, permissions, authentication realms and resource views.

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 3 releases this month

---

### datajt/proxmox_backup_server 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_backup_server) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_backup_server)

Lets you describe a Proxmox Backup Server node in code or Hiera, and changes only what differs from the live configuration. It manages 13 kinds of PBS objects as native resource types, including datastores, users, permissions, and sync, prune and verification jobs.

- Detects and enforces drift in secrets such as remote passwords

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 3 releases this month

---

### datajt/proxmox_virtual_environment 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_virtual_environment) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_virtual_environment)

Lets you describe a Proxmox Virtual Environment cluster in code or Hiera, and changes only what differs from the live configuration. It manages 21 kinds of PVE objects as native resource types, including storage, backup jobs, users, roles, authentication realms, pools, HA resources and software-defined networking.

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 Bolt tasks · 3 releases this month

---

### datajt/greenbone 0.1.1

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/greenbone) · 💻 [Source](https://github.com/Data-JT/puppet-greenbone)

Lets you describe the configuration of a Greenbone Community Edition vulnerability scanner in code or Hiera, and changes only what differs from what the scanner stores. It covers scan schedules, targets, tasks and tuned scan configs, users, groups and permissions, saved filters, severity overrides and the LDAP authentication connection.

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 releases this month

---

### datajt/glpi 0.1.1

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/glpi) · 💻 [Source](https://github.com/Data-JT/puppet-glpi)

Lets you describe the objects of a GLPI 11 instance in code or Hiera, and changes only what differs from what GLPI stores. It manages 10 kinds of GLPI objects as native resource types over the GLPI REST API v2, including rules, clusters, appliances, custom assets, certificates, domains and locations.

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 releases this month

---

### overlookinfra/mcollective_agent_file_transfer 1.0.0

🌟 ***First release:*** 2026-11-05 · 👤 [Overlook InfraTech](https://forge.puppet.com/modules/overlookinfra) · 🌐 [View on the Forge](https://forge.puppet.com/modules/overlookinfra/mcollective_agent_file_transfer) · 💻 [Source](https://github.com/overlookinfra/file_transfer-agent)

A Choria external agent that moves files to and from nodes in chunks over standard Choria RPC, with whole-file SHA-256 verification. Any Choria client can use it to put files on nodes or fetch files from them. Every chunk is a signed RPC round trip, so it is meant for smaller files rather than gigabytes.

🧩 Puppet Core >= 8.0.0 < 10.0.0

---

## How Modules Make This List

The main criteria for inclusion is that the module has had its **first-ever Puppet Forge release** during the month being recapped. There are a few other criteria as well:

- **`puppetlabs` modules** are excluded, and covered in the monthly [Puppetlabs Modules Roundup](https://dev.to/jasonstcyr/series/34389) instead.
- **Moves, forks, and continuations** of modules that already existed on the Forge are left out, even when they're new to their namespace. We want this list to be about new work.
- **Test and placeholder uploads** that don't have enough documentation to describe aren't included.
- **Modules whose source can't be opened** are left out. For the purpose of this series, we're highlighting open source contributions so the source needs to be publicly reachable so readers can look at the code. If the linked source can't be opened, for example because the repository is private or has been removed, the module is excluded.
- **Modules must be compatible with Puppet Core or Puppet Enterprise**. A module must list the Puppet Core versions it supports in its metadata, or have the `Validated` badge which shows compatibility.

A module that doesn't meet these criteria during its release month isn't dismissed. That module can appear in a later post if the module meets the criteria within 12 months of its debut. If the module later earns the Validated badge, or lists the Puppet Core versions it supports, or adds a public source project, or expands its documentation, the article will include the module with a "Published earlier" note.

The filtering is automated, so it won't always get it right. If we missed your module or listed something that doesn't belong, let us know!

## How to Publish Your Own Module

Have a module that solves a problem for you? It might solve it for someone else too! The [Puppet Development Kit (PDK)](https://help.puppet.com/pdk/current/topics/pdk.htm) will scaffold, validate, and build a module for you, and the [module publishing guide](https://help.puppet.com/core/current/Content/PuppetCore/modules_publishing.htm) walks through getting it live.

Remember to make sure your module meets all the criteria for inclusion in the post if you'd like to be featured. Most of them are simple enough to do in your project yourself, but if you can't test against Puppet Core, the [Puppet Module Compatibility Harness](https://github.com/puppetlabs/puppet-module-compat-harness) can do it for you. You can [request your module](https://github.com/puppetlabs/puppet-module-compat-harness/issues/new?template=module-request.yml) to be added to the harness and it will be tested against Puppet Core 8 and Puppet Core 9. Validated badges are added to the Forge in a monthly batch, so there is a lag between your module achieving compatibility and the badge being earned.

## Until Next Time!

A huge thank you to every author who published a new module this month. Sharing your code takes effort, and the whole community benefits from it.

Got feedback, or a new module you'd like to see featured? Add a comment here or join the conversation in the [Perforce Community Slack](https://slack.puppet.com/).

See you next month!

## 🤖 AI Disclosure

This post is produced by a mostly-automated pipeline, with some AI sprinkled in for writing and orchestration, followed by a human review before publishing.

The automation is part of an [open-source project](https://github.com/jst-cyr/puppetlabs-modules-roundup-writer). Deterministic Python scripts query the Forge for modules whose first release landed during the month and apply a documented set of filter rules to leave out moves, forks, and test uploads. AI then drafts the module descriptions from each module's README and metadata. I review the result and adjust anything that doesn't seem right.

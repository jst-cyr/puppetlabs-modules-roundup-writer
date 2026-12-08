# New Open Source Modules on Puppet Forge – November 2026

**Tags:** #puppet #opensource

Welcome to the November 2026 recap of new modules, where we shine a light on the open source modules the Puppet community published for the first time to the [Puppet Forge](https://forge.puppet.com). Every one of these modules is the result of someone deciding to share their work with the rest of us.

This month we have **21 new modules** being featured from **10 publishers**.

Let's take a look at the list!

## New Puppet Forge Modules for November 2026

The following lists new modules that have not been featured yet in our monthly recaps and are ready to try with Puppet Core, or Puppet Enterprise, in the order they were first published (newest first).

---

### libredevops/azure_arc 1.0.0

🌟 ***First release:*** 2026-11-30 · 👤 [libredevops](https://forge.puppet.com/modules/libredevops) · 🌐 [View on the Forge](https://forge.puppet.com/modules/libredevops/azure_arc) · 💻 [Source](https://github.com/libre-devops/puppet-azure-arc)

Installs and locks down the Azure Connected Machine agent on Linux servers, and connects them to Azure Arc and disconnects them, from Microsoft's signed repository. The agent signs in on the server itself, so nothing is needed on the server that compiles catalogs beyond the module.

- Tenant, subscription and resource group are class data, so Hiera can onboard servers to several subscriptions
- Can lock down the agent before anyone connects it, as in a golden image

🧩 Supports: RedHat, AlmaLinux, Rocky, OracleLinux, Amazon, Debian, Ubuntu, SLES · Puppet Core >= 8.0.0 < 10.0.0

---

### libredevops/mde_linux 1.0.0

🌟 ***First release:*** 2026-11-30 · 👤 [libredevops](https://forge.puppet.com/modules/libredevops) · 🌐 [View on the Forge](https://forge.puppet.com/modules/libredevops/mde_linux) · 💻 [Source](https://github.com/libre-devops/puppet-mde-linux)

Installs, configures, onboards and offboards Microsoft Defender for Endpoint on Linux from Microsoft's signed repository. It writes the managed configuration profile you provide, starts the agent and onboards the device with the package from the Defender portal, then checks that it is licensed, healthy and in the right organization.

- Offboards a device with the offboarding package, and can keep or remove the agent
- Provides a fact that reports what the agent's health command shows

🧩 Supports: RedHat, AlmaLinux, Rocky, OracleLinux, Amazon, Debian, Ubuntu, SLES · Puppet Core >= 8.0.0 < 10.0.0

---

### libredevops/packages_microsoft_com 1.0.0

🌟 ***First release:*** 2026-11-30 · 👤 [libredevops](https://forge.puppet.com/modules/libredevops) · 🌐 [View on the Forge](https://forge.puppet.com/modules/libredevops/packages_microsoft_com) · 💻 [Source](https://github.com/libre-devops/puppet-packages-microsoft-com)

Manages Microsoft's signed packages.microsoft.com repository and its signing keys, shared by the modules that install Microsoft's Linux agents. It writes the same files as Microsoft's own packages-microsoft-prod package, so a node with several of Microsoft's agents has one definition of the repository instead of conflicting ones.

- Checks the signing keys by fingerprint
- Offers the prod, insiders-slow and insiders-fast release channels
- Declares each channel as a virtual resource so several modules can share it

🧩 Supports: RedHat, AlmaLinux, Rocky, OracleLinux, Amazon, Debian, Ubuntu, SLES · Puppet Core >= 8.0.0 < 10.0.0

---

### onegtmlab/gtm_tool_finder 1.0.0

🌟 ***First release:*** 2026-11-28 · 👤 [OneGTMLab](https://forge.puppet.com/modules/onegtmlab) · 🌐 [View on the Forge](https://forge.puppet.com/modules/onegtmlab/gtm_tool_finder) · 💻 [Source](https://github.com/jaizendra-netizen/puppet-gtm_tool_finder)

Provides two functions for use in manifests that search the OneGTMLab GTM tool directory through its free, read-only GTM Tool Finder API, which serves reviews of sales and marketing tools, comparisons and glossary terms. The functions run on the server that compiles the catalog, and the API needs no key.

- Searches tools, categories, comparisons and glossary entries, with an optional limit
- Fetches a single entry by its id

🧩 Supports: RedHat, Debian, Ubuntu · Puppet Core >= 7.0.0 < 9.0.0

---

### noderings/noderings 0.3.0

🌟 ***First release:*** 2026-11-26 · 👤 [NodeRings](https://forge.puppet.com/modules/noderings) · 🌐 [View on the Forge](https://forge.puppet.com/modules/noderings/noderings) · 💻 [Source](https://github.com/noderings/puppet-noderings)

Manages NodeRings virtual machines, DNS zones and records with DNSSEC, firewall rulesets and SSH keys through the NodeRings API. It can also list your NodeRings virtual machines as Bolt targets.

- The types call the API, so they can run on any node and need no packages
- Ordering a virtual machine is billed, so it needs a payment method or credit on the organization

🧩 Supports: AlmaLinux, Debian, RedHat, Rocky, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0 · 1 Bolt task · 3 releases this month

---

### priley/extended_support_agent 1.0.1

🌟 ***First release:*** 2026-11-25 · 👤 [Paul Riley](https://forge.puppet.com/modules/priley) · 🌐 [View on the Forge](https://forge.puppet.com/modules/priley/extended_support_agent) · 💻 [Source](https://github.com/paul-riley/extended_support_agent)

Provides a plan for Puppet Enterprise 2026 that publishes an extended support agent package for EL7 as a repository on a Puppet Enterprise server. You supply the path to the EL7 x86-64 agent RPM, and the task reads the build information from it. Signature verification is on by default.

- Can target a primary or a compiler, or find the single Puppet Enterprise 2026 server through PuppetDB
- Generates the yum repository metadata with the Python standard library

🧩 Supports: AlmaLinux, Amazon, OracleLinux, RedHat, Rocky, SLES, Ubuntu · Puppet Core >= 9.0.0 < 10.0.0 · 1 Bolt task · 2 releases this month

---

### albatrossflavour/seamstress 0.5.0

🌟 ***First release:*** 2026-11-23 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/seamstress) · 💻 [Source](https://github.com/albatrossflavour/seamstress)

Builds and serves a documentation site for a control repo, with a searchable reference for every module in every environment, including Forge modules, git modules and the roles and profiles in the control repo itself. An optional Hiera Explorer shows what a node gets from each environment's Hiera data and from which level.

- Compares any two environments, listing the modules whose version, commit, ref or source differ
- Serves a static site that loads nothing from elsewhere, so it works without internet access
- Rebuilds only the environments where something changed, every five minutes by default

🧩 Supports: RedHat, Rocky, AlmaLinux, OracleLinux, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### fraenki/fbsd 1.1.0

🌟 ***First release:*** 2026-11-18 · 👤 [Frank Wall](https://forge.puppet.com/modules/fraenki) · 🌐 [View on the Forge](https://forge.puppet.com/modules/fraenki/fbsd) · 💻 [Source](https://github.com/fraenki/puppet-fbsd)

Manages the configuration of the FreeBSD base system, including rc.conf variables, service settings, kernel modules, sysctl variables, loader.conf and periodic.conf settings, network interfaces and static routes. It covers parts of the base system that the built-in types do not handle, and leaves packages, users, groups and service state to those types.

- Provides defined types for link aggregation, VLAN and bridge interfaces
- Manages rc.conf style variables with sysrc

🧩 Supports: FreeBSD · Puppet Core >= 8.0 < 10.0.0 · 2 releases this month

---

### fraenki/zettarepl 1.1.0

🌟 ***First release:*** 2026-11-17 · 👤 [Frank Wall](https://forge.puppet.com/modules/fraenki) · 🌐 [View on the Forge](https://forge.puppet.com/modules/fraenki/zettarepl) · 💻 [Source](https://github.com/fraenki/puppet-zettarepl)

Installs and configures zettarepl, the ZFS snapshot and replication solution used by TrueNAS, on FreeBSD. It manages the package, the service and the definition file, with each periodic snapshot task and replication task as its own resource. The config of each resource is written through as it is, so new zettarepl options work without code changes.

- Writes the definition file atomically with sorted keys
- Restarts the service after configuration changes, because zettarepl reads its definition only on startup
- Leaves validation to zettarepl itself

🧩 Supports: FreeBSD · Puppet Core >= 8.0 < 10.0.0 · 3 releases this month

---

### joernott/manage_opensearch 0.1.0

🌟 ***First release:*** 2026-11-17 · 👤 [Jörn Ott](https://forge.puppet.com/modules/joernott) · 🌐 [View on the Forge](https://forge.puppet.com/modules/joernott/manage_opensearch) · 💻 [Source](https://github.com/joernott/puppet-manage_opensearch)

Manages objects inside an existing OpenSearch cluster through its REST API, including security roles, role mappings, action groups, internal users, index templates, Index State Management policies and data streams. It also provides a structured fact describing the cluster. Installing OpenSearch itself is left to other modules.

- Writes connection settings to a root-only file
- Supports basic authentication or a client certificate
- Tested with OpenSearch 2.19 and 3.9

🧩 Supports: Debian, Ubuntu, RedHat, Rocky · Puppet Core >= 8.0.0 < 10.0.0

---

### freepenguins/bigcouch 1.2.0

🌟 ***First release:*** 2026-11-13 · 👤 [J P](https://forge.puppet.com/modules/freepenguins) · 🌐 [View on the Forge](https://forge.puppet.com/modules/freepenguins/bigcouch) · 💻 [Source](https://github.com/freepenguins/puppet-bigcouch)

Installs and configures BigCouch 0.4, Cloudant's clustered CouchDB, as a single node from an APT repository. It writes the configuration files before installing the package, because the package starts BigCouch as soon as it is installed. It can optionally create an admin account.

- Can add your APT repository or install from the sources already on the server
- Stores the admin password already hashed in the BigCouch format, so BigCouch does not rewrite it

🧩 Supports: Debian · Puppet Core >= 7.0.0 < 9.0.0 · 3 releases this month

---

### albatrossflavour/pe_snapshot 0.1.1

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/pe_snapshot) · 💻 [Source](https://github.com/albatrossflavour/pe_snapshot)

Takes hypervisor and cloud snapshots of nodes from Puppet Enterprise plans before risky work such as patching, then deletes them afterwards or lets them expire. It only lists, sweeps or deletes snapshots it created itself. Plans run from the Puppet Enterprise orchestrator, with a plan run command, or as steps in your own plans.

- Tested on Proxmox VE and GCE, with vSphere and AWS EC2 so far tested only against simulators
- Each snapshot carries its tag and expiry in its description

🧩 Supports: RedHat, AlmaLinux, Rocky, OracleLinux, Debian, Ubuntu, windows · Puppet Core >= 8.0.0 < 10.0.0 · 5 Bolt tasks · 2 releases this month

---

### albatrossflavour/soundwave 0.4.0

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/soundwave) · 💻 [Source](https://github.com/albatrossflavour/soundwave)

Merges vulnerability findings from any number of scanners and pushes one set into Vulnerability Remediation in Puppet Enterprise Advanced, which otherwise takes findings from a single integration. Each scanner plugs in as a cassette that writes scanner-neutral findings, and the module ships with cassettes for two scanners.

- Adding a scanner means adding a cassette, with no change to the module or to Puppet Enterprise
- Authenticates with a PE RBAC token, either supplied directly or minted by the node itself

🧩 Supports: Ubuntu, Debian, RedHat, AlmaLinux · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 4 releases this month

---

### albatrossflavour/vuls 0.1.1

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/vuls) · 💻 [Source](https://github.com/albatrossflavour/vuls)

Runs Vuls, the agentless vulnerability scanner, against every node in your estate, with the scan list kept in step with PuppetDB. It checks installed packages against vendor advisories, reaching Linux nodes over SSH and Windows nodes from what PuppetDB knows about them, without logging in. It writes a JSON result for each node.

- The account Vuls logs in with on Linux nodes needs no sudo
- Downloads a pinned Vuls release and checks its SHA-256
- Schedules nothing until you run a scan or turn the schedule on

🧩 Supports: Ubuntu, AlmaLinux · Puppet Core >= 8.0.0 < 9.0.0 · 2 releases this month

---

### albatrossflavour/openvas 0.2.0

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/openvas) · 💻 [Source](https://github.com/albatrossflavour/openvas)

Runs Greenbone Community Edition, also known as OpenVAS, as a Docker Compose stack and keeps its scan list in step with PuppetDB, so a new node is scanned without anyone editing Greenbone. With credentials it logs in to nodes to check installed packages as well. Findings can be forwarded to Vulnerability Remediation in Puppet Enterprise Advanced through a companion module.

- Creates one scan target and one task per OS family from the active nodes in PuppetDB
- Pulls feed updates daily and stack images weekly, skipping either while a scan is running
- Schedules no scans until you start a task or turn the schedule on

🧩 Supports: Ubuntu, AlmaLinux · Puppet Core >= 8.0.0 < 9.0.0 · 3 releases this month

---

### souldo/ai_bridge 0.1.6

🌟 ***First release:*** 2026-11-11 · 👤 [Matthew Stone](https://forge.puppet.com/modules/souldo) · 🌐 [View on the Forge](https://forge.puppet.com/modules/souldo/ai_bridge) · 💻 [Source](https://github.com/matthewrstone/puppet-ai_bridge)

Deploys an OpenAI-compatible bridge, LiteLLM in a container, so the Puppet Enterprise Infra Assistant can be answered by the cloud or local model you choose, such as Claude, OpenAI or Ollama. Puppet Enterprise is configured with a URL and an API key, and the bridge forwards its requests to your chosen provider. The README describes it as an experimental community module.

- Switching providers means changing three Hiera keys
- Serves the fixed model names that Puppet Enterprise 2025 and 2026 request

🧩 Supports: Ubuntu · Puppet Core >= 7.0.0 < 9.0.0 · 1 Bolt task · 3 releases this month

---

### datajt/proxmox_datacenter_manager 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_datacenter_manager) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_datacenter_manager)

Manages Proxmox Datacenter Manager configuration through its REST API, including the PVE and PBS remotes it manages, users, API tokens, permissions, authentication realms and resource views. The agent compares your description with the live configuration and changes only what differs.

- Manages eight kinds of objects as native resource types
- Detects and enforces drift in secrets and keeps them out of logs and reports
- Includes a Bolt task for ad-hoc API calls and a utility that imports an existing instance into Hiera data

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 3 releases this month

---

### datajt/proxmox_backup_server 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_backup_server) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_backup_server)

Manages the configuration of a Proxmox Backup Server node through its REST API, including datastores, users, permissions, sync, prune and verification jobs, authentication realms and notifications. The agent on the node compares your description with the live configuration and changes only what differs.

- Manages 13 kinds of objects as native resource types
- Detects and enforces drift in secrets and keeps them out of logs and reports
- Includes a Bolt task for ad-hoc API calls and a utility that imports an existing node into Hiera data

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 3 releases this month

---

### datajt/proxmox_virtual_environment 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_virtual_environment) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_virtual_environment)

Manages the configuration of a Proxmox Virtual Environment cluster through the PVE REST API, including storage, backup jobs, users, roles, permissions, authentication realms, pools, high availability resources and software-defined networking. The agent on a PVE node compares your description with the live configuration and changes only what differs.

- Manages 21 kinds of objects as native resource types
- Detects and enforces drift in secrets and keeps them out of logs and reports
- Restricts every write to one named cluster manager node

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 Bolt tasks · 3 releases this month

---

### datajt/greenbone 0.1.1

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/greenbone) · 💻 [Source](https://github.com/Data-JT/puppet-greenbone)

Manages the configuration of Greenbone Community Edition, also known as OpenVAS, through the Greenbone Management Protocol, including scan schedules, targets, tasks, scan configs, users, groups and permissions. The agent on the Greenbone host changes only what differs from your description. It can also install and configure a native Greenbone stack.

- Manages 11 kinds of objects as native resource types
- References are resolved by name, so no UUIDs appear in the data
- The Docker install method is the tested production path

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 releases this month

---

### datajt/glpi 0.1.1

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/glpi) · 💻 [Source](https://github.com/Data-JT/puppet-glpi)

Manages GLPI inventory objects declaratively through the GLPI REST API version 2, covering ten kinds of objects such as rules, clusters, appliances, certificates, domains and locations. The agent compares what you describe with what GLPI stores and changes only what differs. References are resolved by name, so the data needs no GLPI ids.

- Declares every object from Hiera through one class
- Marks the objects it creates and deletes only marked objects
- Can set up the OAuth client, service user and profile that the API needs on the GLPI server

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 releases this month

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

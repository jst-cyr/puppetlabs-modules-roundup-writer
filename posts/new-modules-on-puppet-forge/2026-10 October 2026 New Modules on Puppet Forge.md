# New Open Source Modules on Puppet Forge – January to October 2026

**Tags:** #puppet #opensource

It has been just under a year since I launched the [Puppetlabs Modules Roundup](https://dev.to/jasonstcyr/series/34389) series and to celebrate that anniversary I'm introducing a new series that will also be coming out every month or so!

While the monthly roundup helps our community know what is being published by Perforce onto the Forge, this monthly roundup is going to be all about the contributions from the community. Every month, I'll shine a light on the new modules the Puppet community published to the [Puppet Forge](https://forge.puppet.com). Every one of these modules is the result of someone deciding to share their work with the rest of us!

Similar to how we launched the Puppetlabs modules roundup with a [big recap post](https://dev.to/puppet/puppetlabs-modules-roundup-july-to-november-2025-4m02), we're going to kick off this series with a big recap of 2026 so far and the new modules that have made the year.

In this kickoff article, we have **36 new modules** being featured from **28 publishers**. That includes 6 modules just in the month of October, and another 30 from earlier in the year. 

## How Modules Make This List

Since this is a new series, I thought it might be good to cover how modules get into this list. I'll make sure that every month this criteria is included at the bottom of the article as well so new readers will find it, but pulling it up front for the first one!

The main criteria for inclusion is that the module has had its **first-ever Puppet Forge release** during the month being recapped. 

_(This post is a special case where we are covering multiple months!)_

There are a few other criteria as well:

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

## New Puppet Forge Modules for October 2026

Okay, that's enough preamble about this list! The following are the recap of 2026 modules, up to and including October 2026, in the order they were first published (newest first).

---

### jaiganesh6999/seowebchecker 1.0.0

🌟 ***First release:*** 2026-10-23 · 👤 [SEO Audit Automation](https://forge.puppet.com/modules/jaiganesh6999) · 🌐 [View on the Forge](https://forge.puppet.com/modules/jaiganesh6999/seowebchecker) · 💻 [Source](https://github.com/jaiganesh6999/seowebchecker-seoaudit-sdk)

Runs technical SEO audits of websites from the nodes that serve them, such as Apache, Nginx or Kubernetes edge nodes. It can enforce minimum SEO score thresholds as a quality gate before traffic is served, and Bolt tasks run ad hoc audits on Linux and Windows targets.

🧩 Supports: RedHat, CentOS, Ubuntu, Debian · Puppet Core >= 6.0.0 < 9.0.0 · 1 Bolt task

---

### kfrlabs/winget 1.1.0

🌟 ***First release:*** 2026-10-20 · 👤 [kfrlabs](https://forge.puppet.com/modules/kfrlabs) · 🌐 [View on the Forge](https://forge.puppet.com/modules/kfrlabs/winget) · 💻 [Source](https://github.com/kfrlabs/winget)

Provides a winget provider for the built-in package type, so that Windows packages can be managed with the Windows Package Manager. It also bootstraps winget where it is missing, and covers package lists from Hiera, bulk upgrades, private sources, pinning packages and client settings.

- Includes Bolt tasks for on-demand upgrades

🧩 Supports: windows · Puppet Core >= 7.0.0 < 9.0.0 · 2 Bolt tasks

---

### freepenguins/homer 0.1.0

🌟 ***First release:*** 2026-10-15 · 👤 [J P](https://forge.puppet.com/modules/freepenguins) · 🌐 [View on the Forge](https://forge.puppet.com/modules/freepenguins/homer) · 💻 [Source](https://github.com/freepenguins/puppet-homer)

Installs HOMER 7, the VoIP capture and troubleshooting platform, from the QXIP SIPCAPTURE package repository. Its three parts are switched on separately: the heplify-server collector, the homer-app web interface and API, and the heplify capture agent.

🧩 Supports: Debian · Puppet Core >= 7.0.0 < 9.0.0

---

### arakmar/borgmatic 1.0.0

🌟 ***First release:*** 2026-10-13 · 👤 [Yoann Laissus](https://forge.puppet.com/modules/arakmar) · 🌐 [View on the Forge](https://forge.puppet.com/modules/arakmar/borgmatic) · 💻 [Source](https://github.com/Arakmar/puppet-borgmatic)

Manages borgmatic on the hosts being backed up, and the Borg repositories they back up to on the backup servers. On a client it installs borgmatic, writes configuration files that borgmatic validates and runs them from systemd timers. On a server it installs Borg and manages the directory that holds the repositories.

🧩 Supports: RedHat, CentOS, Rocky, AlmaLinux, Debian, Ubuntu, Archlinux · Puppet Core >= 8.0.0 < 9.0.0

---

### kfrlabs/windowspowershell 3.0.0

🌟 ***First release:*** 2026-10-09 · 👤 [kfrlabs](https://forge.puppet.com/modules/kfrlabs) · 🌐 [View on the Forge](https://forge.puppet.com/modules/kfrlabs/windowspowershell) · 💻 [Source](https://github.com/kfrlabs/windowspowershell)

Builds custom per-node PowerShell modules on Windows nodes from scripts that the catalog deploys, regenerating the module manifest automatically. It also manages the machine-wide profiles for Windows PowerShell 5.1 and PowerShell 7, and installs third-party modules from the PowerShell Gallery or another repository.

🧩 Supports: windows · Puppet Core >= 8.0.0 < 9.0.0 · 7 releases this month

---

### freepenguins/heplify 0.3.0

🌟 ***First release:*** 2026-10-08 · 👤 [J P](https://forge.puppet.com/modules/freepenguins) · 🌐 [View on the Forge](https://forge.puppet.com/modules/freepenguins/heplify) · 💻 [Source](https://github.com/freepenguins/puppet-heplify)

Installs and runs two server-side pieces of the HOMER VoIP monitoring platform. The heplify capture agent sniffs SIP, and optionally other protocols, and forwards it as HEP, while the server class installs the collector that receives HEP and stores it in PostgreSQL for the HOMER web interface.

🧩 Supports: Debian, Ubuntu, RedHat, Rocky, AlmaLinux · Puppet Core >= 7.0.0 < 9.0.0 · 3 releases this month

---

### theurw101/cloudflared 1.1.0

🌟 ***First release:*** 2026-09-30 · 👤 [ab](https://forge.puppet.com/modules/theurw101) · 🌐 [View on the Forge](https://forge.puppet.com/modules/theurw101/cloudflared) · 💻 [Source](https://github.com/theurw101/puppet-cloudflared)

Installs and configures the Cloudflare Tunnel daemon and manages its configuration file and system service. It supports declarative ingress configuration with multiple ingress rules, and can create locally configured tunnels through the API without a browser.

- Does not manage interactive tunnel login, domain registration or API token creation

🧩 Supports: Debian, Ubuntu, RedHat, AlmaLinux, SLES · Puppet Core >= 8.0.0 < 9.0.0

---

### samuraiii/networkmanager 1.1.1

🌟 ***First release:*** 2026-09-29 · 👤 [samuraiii](https://forge.puppet.com/modules/samuraiii) · 🌐 [View on the Forge](https://forge.puppet.com/modules/samuraiii/networkmanager) · 💻 [Source](https://github.com/samuraiii/PuppetNetworkManagerModule)

Installs NetworkManager, configures its config file, starts the service and creates keyfiles that it pushes into NetworkManager with nmcli. Defined resources create keyfiles for connections (DHCP, static, IPv4 and IPv6), bridges, bonds and VLANs, with a fallback resource for a user-defined keyfile.

🧩 Supports: AlmaLinux, Amazon, Archlinux, CentOS, Debian, Fedora, Gentoo, Manjaro, OracleLinux, RedHat, Rocky, Scientific, Ubuntu · Puppet Core >= 4.9.2 < 9.0.0

---

### miharp/headscale 0.1.1

🌟 ***First release:*** 2026-09-15 · 👤 [Michael Harp](https://forge.puppet.com/modules/miharp) · 🌐 [View on the Forge](https://forge.puppet.com/modules/miharp/headscale) · 💻 [Source](https://github.com/miharp/puppet-headscale)

Installs and configures headscale, the self-hosted implementation of the Tailscale control server. On Debian and Ubuntu it installs the official package, and on the RedHat family and other Linux systems it downloads the release binary and manages the system user and a hardened systemd unit.

🧩 Supports: Debian, Ubuntu, RedHat, Rocky, AlmaLinux, OracleLinux, CentOS, Archlinux · Puppet Core >= 8.0.0 < 9.0.0

---

### arakmar/nagios 1.0.2

🌟 ***First release:*** 2026-09-14 · 👤 [Yoann Laissus](https://forge.puppet.com/modules/arakmar) · 🌐 [View on the Forge](https://forge.puppet.com/modules/arakmar/nagios) · 💻 [Source](https://github.com/Arakmar/puppet-nagios)

Manages a Nagios 4 server and builds its object configuration from resources declared across the infrastructure. Monitored nodes export host, service, service dependency and host extended info resources, and the server collects them through the concat module. Several servers can coexist, each collecting only its own objects.

🧩 Supports: RedHat, CentOS, Rocky, AlmaLinux, Debian, Ubuntu, Archlinux · Puppet Core >= 7.0.0 < 9.0.0

---

### pheeef/nextcloud 0.1.0

🌟 ***First release:*** 2026-09-07 · 👤 [pheeef](https://forge.puppet.com/modules/pheeef) · 🌐 [View on the Forge](https://forge.puppet.com/modules/pheeef/nextcloud) · 💻 [Source](https://github.com/pheeef/pheeef-nextcloud)

Configures the web server, database, PHP and Redis for a Nextcloud installation. The minimal example sets only the URL of the site.

🧩 Supports: CentOS, OracleLinux, RedHat, Scientific, Rocky, AlmaLinux, Debian, Ubuntu · Puppet Core >= 7.24 < 9.0.0

---

### deric/pgbackrest 1.0.0

🌟 ***First release:*** 2026-08-21 · 👤 [deric](https://forge.puppet.com/modules/deric) · 🌐 [View on the Forge](https://forge.puppet.com/modules/deric/pgbackrest) · 💻 [Source](https://github.com/deric/puppet-pgbackrest)

Manages PostgreSQL backups with pgBackRest. Backup schedules are declared on the database server, while a separate repository class sets up the storage server that holds the backups.

🧩 Supports: CentOS, OracleLinux, RedHat, Scientific, Debian, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### miharp/mattermost 0.2.0

🌟 ***First release:*** 2026-08-13 · 👤 [Michael Harp](https://forge.puppet.com/modules/miharp) · 🌐 [View on the Forge](https://forge.puppet.com/modules/miharp/mattermost) · 💻 [Source](https://github.com/miharp/puppet-mattermost)

Installs and configures a Mattermost server on Ubuntu and RHEL-family systems, following the official Linux deployment guide. On Ubuntu it uses the Mattermost apt repository, and on the RHEL family it installs from the release tarball and manages the system user and systemd unit. It also manages Mattermost settings, and raising the version upgrades in place.

🧩 Supports: Ubuntu, RedHat, Rocky, AlmaLinux, OracleLinux · Puppet Core >= 8.0.0 < 9.0.0

---

### pdemon/duplicacy 1.2.0

🌟 ***First release:*** 2026-06-21 · 👤 [Phil DeMonaco](https://forge.puppet.com/modules/pdemon) · 🌐 [View on the Forge](https://forge.puppet.com/modules/pdemon/duplicacy) · 💻 [Source](https://github.com/pdemonaco-iac/pdemon-duplicacy)

Installs, configures and manages duplicacy backups. Duplicacy is a backup application written by Gilbert Chen that supports a wide variety of storage backends, and a configured backup or prune schedule results in crontab entries.

🧩 Supports: RedHat, Gentoo · Puppet Core >= 6.21.0 < 9.0.0

---

### rfbennett/windows_features 0.2.0

🌟 ***First release:*** 2026-06-02 · 👤 [R Bennett](https://forge.puppet.com/modules/rfbennett) · 🌐 [View on the Forge](https://forge.puppet.com/modules/rfbennett/windows_features) · 💻 [Source](https://gitlab.com/rfbennett-puppet/windows_features)

Manages Windows features from an array of feature definitions, with support for network-based source locations that some features require. Each feature can be present or absent, and can request a restart.

🧩 Supports: windows · Puppet Core >= 7.10.0 < 99.0.0

---

### Kotty666/crowdsec 1.1.0

🌟 ***First release:*** 2026-05-22 · 👤 [Kotty](https://forge.puppet.com/modules/Kotty666) · 🌐 [View on the Forge](https://forge.puppet.com/modules/Kotty666/crowdsec) · 💻 [Source](https://github.com/Kotty666/Kotty666-crowdsec)

Installs and manages CrowdSec as a modular framework, covering the engine, the local API, collections, acquisition files, an application security component and allowlists. Bouncers are available for nginx, OpenResty and firewalls, and a central local API can serve remote bouncers through Hiera.

🧩 Supports: Debian, Ubuntu, RedHat, CentOS, Rocky, AlmaLinux · Puppet Core >= 8.0.0 < 9.0.0

---

### Kotty666/podman_compose 1.0.12

🌟 ***First release:*** 2026-05-22 · 👤 [Kotty](https://forge.puppet.com/modules/Kotty666) · 🌐 [View on the Forge](https://forge.puppet.com/modules/Kotty666/podman_compose) · 💻 [Source](https://github.com/Kotty666/Kotty666-podman_compose)

Installs podman-compose, builds compose files from Hiera data and manages them as systemd services, for both rootless and rootful operation. Each project gets its own systemd service, and changes to a compose file or an environment file recreate only the services that actually changed.

🧩 Supports: Debian, Ubuntu, RedHat · Puppet Core >= 7.0.0 < 9.0.0

---

### ffquintella/baseapp 0.3.0

🌟 ***First release:*** 2026-05-20 · 👤 [Felipe Quintella](https://forge.puppet.com/modules/ffquintella) · 🌐 [View on the Forge](https://forge.puppet.com/modules/ffquintella/baseapp) · 💻 [Source](https://github.com/ffquintella/puppet-baseapp)

Creates the standard application directory layout under /srv so that other modules can rely on a consistent on-disk structure for their apps, and manages ownership and mode on those directories. It also centralises the subordinate UID and GID ranges that rootless containers need.

🧩 Supports: RedHat, CentOS, Rocky, AlmaLinux, Debian, Ubuntu · Puppet Core >= 6.0.0 < 9.0.0

---

### albatrossflavour/copy_fail 1.0.0

🌟 ***First release:*** 2026-05-11 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/copy_fail) · 💻 [Source](https://github.com/albatrossflavour/copy_fail)

Detects and mitigates the Copy Fail Linux kernel vulnerability, which allows local privilege escalation through the kernel's AEAD interface. The mitigation depends on whether the affected module is built into the kernel or loadable. Built-in modules need a boot parameter and a reboot, while loadable ones can be blocked through modprobe configuration.

🧩 Supports: RedHat, CentOS, Ubuntu, Debian, SLES · Puppet Core >= 7.0.0 < 9.0.0 · 1 Bolt task

---

### albatrossflavour/dirty_frag 1.0.1

🌟 ***First release:*** 2026-05-11 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/dirty_frag) · 💻 [Source](https://github.com/albatrossflavour/dirty_frag)

Detects and mitigates the dirty frag Linux kernel vulnerability, which affects IP fragment reassembly, across a fleet. A structured fact reports the vulnerability status, the state of each module and whether a reboot is needed, and the primary mitigation is to prevent the affected kernel modules from loading.

🧩 Supports: RedHat, CentOS, Ubuntu, Debian, SLES · Puppet Core >= 7.0.0 < 9.0.0 · 1 Bolt task

---

### anderslarsson/dnscrypt_proxy 0.1.1

🌟 ***First release:*** 2026-05-09 · 👤 [Anders Larsson](https://forge.puppet.com/modules/anderslarsson) · 🌐 [View on the Forge](https://forge.puppet.com/modules/anderslarsson/dnscrypt_proxy) · 💻 [Source](https://github.com/anders-larsson/puppet-dnscrypt_proxy)

Installs, configures and manages the dnscrypt-proxy service, which protects DNS queries from being sent in the clear over the Internet. With no parameters set, it applies the default configuration shipped with dnscrypt-proxy.

🧩 Supports: Gentoo · Puppet Core >= 8.0 < 9.0.0

---

### jackdpeterson/codedeploy 1.0.0

🌟 ***First release:*** 2026-05-05 · 👤 [Jack Peterson](https://forge.puppet.com/modules/jackdpeterson) · 🌐 [View on the Forge](https://forge.puppet.com/modules/jackdpeterson/codedeploy)

Installs and enables the AWS CodeDeploy agent, which deploys applications to AWS instances from S3 or GitHub. The module downloads the agent package from the regional S3 bucket, configures it and makes sure the service is running.

- Takes the AWS region as a parameter

🧩 Supports: Debian, RedHat, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### psreed/ollama 2.0.0

🌟 ***First release:*** 2026-05-05 · 👤 [psreed](https://forge.puppet.com/modules/psreed) · 🌐 [View on the Forge](https://forge.puppet.com/modules/psreed/ollama) · 💻 [Source](https://github.com/psreed/ollama)

Installs and manages Ollama, the local LLM runtime. It manages the service, can expose Ollama on all network interfaces or a custom port, and keeps a defined set of models in place by pulling and removing them.

- Supports pinning a specific version

🧩 Supports: Debian, Ubuntu, windows · Puppet Core >= 7.24 < 10.0.0

---

### ULHPC/warewulf 1.1.1

🌟 ***First release:*** 2026-04-27 · 👤 [ULHPC DevOps Team](https://forge.puppet.com/modules/ULHPC) · 🌐 [View on the Forge](https://forge.puppet.com/modules/ULHPC/warewulf)

Manages Warewulf, a stateless and diskless container operating system provisioning system for large clusters of bare metal and virtual systems. The module is designed to be configured with Hiera.

🧩 Supports: CentOS, OracleLinux, RedHat, Scientific, Rocky, AlmaLinux · Puppet Core >= 8.0 < 9.0.0

---

### jcpunk/otel_collector 0.1.1

🌟 ***First release:*** 2026-04-21 · 👤 [Pat Riehecky](https://forge.puppet.com/modules/jcpunk) · 🌐 [View on the Forge](https://forge.puppet.com/modules/jcpunk/otel_collector) · 💻 [Source](https://github.com/jcpunk/puppet-otel_collector)

Deploys the OpenTelemetry Collector, assembling its configuration from ordered YAML fragments so that several Hiera layers or other modules can contribute pipeline components without replacing each other. The collector can optionally run as a rootful podman quadlet container that is tied to the configuration file.

🧩 Supports: Fedora, RedHat, AlmaLinux, Debian, Ubuntu, SLES · Puppet Core >= 8.0 < 9.0.0

---

### onepam/onepam 1.0.0

🌟 ***First release:*** 2026-04-08 · 👤 [OnePAM.com](https://forge.puppet.com/modules/onepam) · 🌐 [View on the Forge](https://forge.puppet.com/modules/onepam/onepam) · 💻 [Source](https://github.com/onepamcom/onepam-puppet)

Deploys the OnePAM agent on Linux servers. OnePAM is a unified Zero Trust privileged access management platform, and the module configures the agent with a tenant ID, a server URL and an optional group and log level.

🧩 Supports: Ubuntu, Debian, CentOS, RedHat, Rocky, AlmaLinux · Puppet Core >= 6.0.0 < 9.0.0

---

### klabsystems/dead_code_detector 2.0.1

🌟 ***First release:*** 2026-04-08 · 👤 [Kevin](https://forge.puppet.com/modules/klabsystems) · 🌐 [View on the Forge](https://forge.puppet.com/modules/klabsystems/dead_code_detector) · 💻 [Source](https://github.com/klab-systems/dead_code_detector)

Identifies unused classes, types, functions, templates and static files in your manifests and modules. A full audit plan produces one dead code report in a single run, and seven individual tasks allow more targeted analysis. It runs through the Puppet Enterprise orchestrator, or through Bolt with Puppet Core.

🧩 Supports: OracleLinux, RedHat, Rocky, AlmaLinux, Ubuntu · Puppet Core >= 8.0.0 < 10.0.0 · 7 Bolt tasks

---

### joy/homebrew 0.1.0

🌟 ***First release:*** 2026-03-20 · 👤 [Joyful Lee](https://forge.puppet.com/modules/joy) · 🌐 [View on the Forge](https://forge.puppet.com/modules/joy/homebrew) · 💻 [Source](https://github.com/puppetjoy/puppet-homebrew.git)

Manages Homebrew on macOS, installing or removing it through the supported macOS package. It adds a package provider for formulae and casks, a defined type for taps and a service provider that manages formula services. The module is intentionally narrow, covering macOS on arm64 with Homebrew under /opt/homebrew.

🧩 Supports: Darwin · Puppet Core >= 7.24 < 9.0.0

---

### pdemon/kea_dhcp 0.11.2

🌟 ***First release:*** 2026-03-20 · 👤 [Phil DeMonaco](https://forge.puppet.com/modules/pdemon) · 🌐 [View on the Forge](https://forge.puppet.com/modules/pdemon/kea_dhcp) · 💻 [Source](https://github.com/pdemonaco/puppet-kea_dhcp)

Installs and configures the ISC Kea DHCP server, including its PostgreSQL backend. It covers global options, subnets, host reservations, interface settings and dynamic DNS.

- Can use a dedicated PostgreSQL instance, an existing one or an externally managed database

🧩 Supports: RedHat, Rocky · Puppet Core >= 7.24 < 9.0.0

---

### markt/opn 1.1.0

🌟 ***First release:*** 2026-03-11 · 👤 [markt.de](https://forge.puppet.com/modules/markt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/markt/opn) · 💻 [Source](https://github.com/markt-de/puppet-opn)

Manages OPNsense firewalls through their API, with resource types for a long list of features. These include firewall rules, aliases and gateways, IPsec and OpenVPN, HAProxy, KEA DHCP, users, trust certificates and cron jobs. Several devices can be managed from one setup.

🧩 Supports: FreeBSD, RedHat, CentOS, Debian, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### slauger/etckeeper 1.0.0

🌟 ***First release:*** 2026-03-06 · 👤 [Simon Lauger](https://forge.puppet.com/modules/slauger) · 🌐 [View on the Forge](https://forge.puppet.com/modules/slauger/etckeeper) · 💻 [Source](https://github.com/slauger/puppet-etckeeper)

Installs and configures etckeeper with git as the version control backend, which keeps /etc under version control. It commits changes to /etc when packages are installed, and a daily cron job takes care of changes that are still uncommitted.

🧩 Supports: RedHat, CentOS, Rocky, AlmaLinux, OracleLinux, Debian, Ubuntu, SLES, Archlinux · Puppet Core >= 8.0.0 < 9.0.0

---

### example42/pabawi 1.0.0

🌟 ***First release:*** 2026-02-23 · 👤 [Example42](https://forge.puppet.com/modules/example42) · 🌐 [View on the Forge](https://forge.puppet.com/modules/example42/pabawi) · 💻 [Source](https://github.com/example42/puppet-pabawi)

Installs and configures Pabawi, a unified web interface for infrastructure tools including Bolt, PuppetDB, Puppet Server, Hiera, Ansible, SSH, Proxmox and AWS. The module handles package management, SSL certificates, proxy settings and the configuration of each integration.

🧩 Supports: Ubuntu, Debian, CentOS, RedHat · Puppet Core >= 6.0.0 < 9.0.0

---

### raman12368/azure_vm_tags 0.1.0

🌟 ***First release:*** 2026-02-16 · 👤 [Raman Vasikarla](https://forge.puppet.com/modules/raman12368) · 🌐 [View on the Forge](https://forge.puppet.com/modules/raman12368/azure_vm_tags) · 💻 [Source](https://github.com/raman1236/azure_vm_tags)

Manages tags on Azure virtual machines through the Azure REST API, using a custom type and provider that run from within the machine itself. It authenticates with Azure Managed Identity.

- Supports using facts in tag values
- Supports removing tags

🧩 Supports: RedHat, CentOS, Ubuntu, Debian, Windows · Puppet Core >= 6.0.0 < 9.0.0

---

### tobixen/inventory_md 0.2.1

🌟 ***First release:*** 2026-02-12 · 👤 [Tobias Brox](https://forge.puppet.com/modules/tobixen) · 🌐 [View on the Forge](https://forge.puppet.com/modules/tobixen/inventory_md) · 💻 [Source](https://github.com/tobixen/puppet-inventory-md)

Deploys the inventory-md application, a Python tool for keeping a home inventory, and creates systemd services for its API endpoints. Several inventory instances can run on the same host, and an Anthropic API key can optionally be supplied to enable AI-powered chat.

🧩 Supports: Ubuntu, Debian, RedHat, CentOS, Rocky, AlmaLinux, Fedora, Archlinux · Puppet Core >= 7.0.0 < 9.0.0

---

### simp/compliance_engine 1.2.0

🌟 ***First release:*** 2026-01-15 · 👤 [SIMP](https://forge.puppet.com/modules/simp) · 🌐 [View on the Forge](https://forge.puppet.com/modules/simp/compliance_engine) · 💻 [Source](https://github.com/simp/rubygem-simp-compliance_engine.git)

Works with Sicura Compliance Engine data and exposes it as a Hiera backend. It also provides a command line tool that can dump the compliance data, dump it as Hiera data and open an interactive shell for inspecting it.

🧩 Supports: AlmaLinux, CentOS, OracleLinux, RedHat, Rocky · Puppet Core >= 8.0.0 < 10.0.0

---

### tobixen/aur_yay 0.1.3

🌟 ***First release:*** 2026-01-09 · 👤 [Tobias Brox](https://forge.puppet.com/modules/tobixen) · 🌐 [View on the Forge](https://forge.puppet.com/modules/tobixen/aur_yay) · 💻 [Source](https://github.com/tobixen/puppet-aur-yay)

Provides a yay package provider so that packages from both the official Arch Linux repositories and the Arch User Repository can be managed. It sets up the dedicated user and sudoers rules that yay needs, since yay cannot run as root, and makes yay the default package provider.

- Requires yay to be installed on the system before the provider is used

🧩 Supports: Archlinux · Puppet Core >= 7.0.0 < 9.0.0

---


## Until Next Time!

A huge thank you to every author who published a new module! Sharing your code takes effort, and the whole community benefits from it.

Got feedback, or a new module you'd like to see featured? Add a comment here or join the conversation in the [Perforce Community Slack](https://slack.puppet.com/).

See you next month!

## 🤖 AI Disclosure

This post is produced by a mostly-automated pipeline, with some AI sprinkled in for writing and orchestration, followed by a human review before publishing.

The automation is part of an [open-source project](https://github.com/jst-cyr/puppetlabs-modules-roundup-writer). Deterministic Python scripts query the Forge for modules whose first release landed during the month and apply a documented set of filter rules to leave out moves, forks, and test uploads. AI then drafts the module descriptions from each module's README and metadata. I review the result and adjust anything that doesn't seem right.

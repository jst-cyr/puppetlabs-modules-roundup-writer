# New Modules on Puppet Forge – November 2026

**Tags:** #puppet #community

Welcome to the November 2026 recap of new modules, where we shine a light on the brand-new modules the Puppet community published for the first time to the [Puppet Forge](https://forge.puppet.com) over the past month. Every one of these modules is the result of someone deciding to share their work with the rest of us.

Five modules from one author describe GLPI, Greenbone and the Proxmox family declaratively, and several others arrive in related families from a single author.

This month, **18 new modules** arrived from **9 publishers**. Let's take a look at the list!

The list also includes **41 earlier arrivals** that are now ready to try. Look for the "Published earlier" note on their entries.

## New Puppet Forge Modules for November 2026

The following lists every module that made its first Puppet Forge release in November 2026 and is ready to try with Puppet Core or Puppet Enterprise, in the order they were first published. If a module shipped more than one release during the month, we show the latest version from that month. Entries with a **Published earlier** note first appeared in a previous month and haven't been featured here before. They're included now because they now have confirmation of compatibility with Puppet Core and Puppet Enterprise.

---

### tobixen/aur_yay 0.1.3

🌟 ***First release:*** 2026-01-09 · 👤 [Tobias Brox](https://forge.puppet.com/modules/tobixen) · 🌐 [View on the Forge](https://forge.puppet.com/modules/tobixen/aur_yay) · 💻 [Source](https://github.com/tobixen/puppet-aur-yay)

⏪ ***Published earlier:*** This module was first released in January 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Provides a yay package provider so that packages from both the official Arch Linux repositories and the Arch User Repository can be managed. It sets up the dedicated user and sudoers rules that yay needs, since yay cannot run as root, and makes yay the default package provider.

- Requires yay to be installed on the system before the provider is used

🧩 Supports: Archlinux · Puppet Core >= 7.0.0 < 9.0.0

---

### simp/compliance_engine 1.2.0

🌟 ***First release:*** 2026-01-15 · 👤 [SIMP](https://forge.puppet.com/modules/simp) · 🌐 [View on the Forge](https://forge.puppet.com/modules/simp/compliance_engine) · 💻 [Source](https://github.com/simp/rubygem-simp-compliance_engine.git)

⏪ ***Published earlier:*** This module was first released in January 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Works with Sicura Compliance Engine data and exposes it as a Hiera backend. It also provides a command line tool that can dump the compliance data, dump it as Hiera data and open an interactive shell for inspecting it.

🧩 Supports: AlmaLinux, CentOS, OracleLinux, RedHat, Rocky · Puppet Core >= 8.0.0 < 10.0.0

---

### tobixen/inventory_md 0.2.1

🌟 ***First release:*** 2026-02-12 · 👤 [Tobias Brox](https://forge.puppet.com/modules/tobixen) · 🌐 [View on the Forge](https://forge.puppet.com/modules/tobixen/inventory_md) · 💻 [Source](https://github.com/tobixen/puppet-inventory-md)

⏪ ***Published earlier:*** This module was first released in February 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Deploys the inventory-md application, a Python tool for keeping a home inventory, and creates systemd services for its API endpoints. Several inventory instances can run on the same host, and an Anthropic API key can optionally be supplied to enable AI-powered chat.

🧩 Supports: Ubuntu, Debian, RedHat, CentOS, Rocky, AlmaLinux, Fedora, Archlinux · Puppet Core >= 7.0.0 < 9.0.0

---

### raman12368/azure_vm_tags 0.1.0

🌟 ***First release:*** 2026-02-16 · 👤 [Raman Vasikarla](https://forge.puppet.com/modules/raman12368) · 🌐 [View on the Forge](https://forge.puppet.com/modules/raman12368/azure_vm_tags) · 💻 [Source](https://github.com/raman1236/azure_vm_tags)

⏪ ***Published earlier:*** This module was first released in February 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Manages tags on Azure virtual machines through the Azure REST API, using a custom type and provider that run from within the machine itself. It authenticates with Azure Managed Identity.

- Supports using facts in tag values
- Supports removing tags

🧩 Supports: RedHat, CentOS, Ubuntu, Debian, Windows · Puppet Core >= 6.0.0 < 9.0.0

---

### example42/pabawi 1.0.0

🌟 ***First release:*** 2026-02-23 · 👤 [Example42](https://forge.puppet.com/modules/example42) · 🌐 [View on the Forge](https://forge.puppet.com/modules/example42/pabawi) · 💻 [Source](https://github.com/example42/puppet-pabawi)

⏪ ***Published earlier:*** This module was first released in February 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and configures Pabawi, a unified web interface for infrastructure tools including Bolt, PuppetDB, Puppet Server, Hiera, Ansible, SSH, Proxmox and AWS. The module handles package management, SSL certificates, proxy settings and the configuration of each integration.

🧩 Supports: Ubuntu, Debian, CentOS, RedHat · Puppet Core >= 6.0.0 < 9.0.0

---

### slauger/etckeeper 1.0.0

🌟 ***First release:*** 2026-03-06 · 👤 [Simon Lauger](https://forge.puppet.com/modules/slauger) · 🌐 [View on the Forge](https://forge.puppet.com/modules/slauger/etckeeper) · 💻 [Source](https://github.com/slauger/puppet-etckeeper)

⏪ ***Published earlier:*** This module was first released in March 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and configures etckeeper with git as the version control backend, which keeps /etc under version control. It commits changes to /etc when packages are installed, and a daily cron job takes care of changes that are still uncommitted.

🧩 Supports: RedHat, CentOS, Rocky, AlmaLinux, OracleLinux, Debian, Ubuntu, SLES, Archlinux · Puppet Core >= 8.0.0 < 9.0.0

---

### markt/opn 1.1.0

🌟 ***First release:*** 2026-03-11 · 👤 [markt.de](https://forge.puppet.com/modules/markt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/markt/opn) · 💻 [Source](https://github.com/markt-de/puppet-opn)

⏪ ***Published earlier:*** This module was first released in March 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Manages OPNsense firewalls through their API, with resource types for a long list of features. These include firewall rules, aliases and gateways, IPsec and OpenVPN, HAProxy, KEA DHCP, users, trust certificates and cron jobs. Several devices can be managed from one setup.

🧩 Supports: FreeBSD, RedHat, CentOS, Debian, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### dnsrobot/dnsrobot 0.1.0

🌟 ***First release:*** 2026-03-13 · 👤 [DNS Robot](https://forge.puppet.com/modules/dnsrobot) · 🌐 [View on the Forge](https://forge.puppet.com/modules/dnsrobot/dnsrobot) · 💻 [Source](https://github.com/dnsrobot/puppet-dnsrobot)

⏪ ***Published earlier:*** This module was first released in March 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and manages the DNS Robot command line tool through npm, and manages Node.js by default. The tool offers more than 50 DNS and network checks, such as DNS lookups, WHOIS, SSL checks and SPF, DKIM and DMARC validation.

- Can pin a specific version or leave Node.js unmanaged

🧩 Supports: Ubuntu, Debian, CentOS, RedHat · Puppet Core >= 7.0.0 < 9.0.0

---

### tobixen/scaip_proxy 0.2.0

🌟 ***First release:*** 2026-03-14 · 👤 [Tobias Brox](https://forge.puppet.com/modules/tobixen) · 🌐 [View on the Forge](https://forge.puppet.com/modules/tobixen/scaip_proxy) · 💻 [Source](https://github.com/tobixen/sip-proxy)

⏪ ***Published earlier:*** This module was first released in March 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and configures Kamailio as a transparent SIP proxy for SCAIP alarm devices on isolated RFC1918 networks. The proxy forwards alarm traffic to an upstream SCAIP server over TLS, handles NAT traversal and exposes health, readiness and Prometheus metrics endpoints.

🧩 Supports: Debian, Ubuntu · Puppet Core >= 7.0.0 < 9.0.0

---

### pdemon/kea_dhcp 0.11.2

🌟 ***First release:*** 2026-03-20 · 👤 [Phil DeMonaco](https://forge.puppet.com/modules/pdemon) · 🌐 [View on the Forge](https://forge.puppet.com/modules/pdemon/kea_dhcp) · 💻 [Source](https://github.com/pdemonaco/puppet-kea_dhcp)

⏪ ***Published earlier:*** This module was first released in March 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and configures the ISC Kea DHCP server, including its PostgreSQL backend. It covers global options, subnets, host reservations, interface settings and dynamic DNS.

- Can use a dedicated PostgreSQL instance, an existing one or an externally managed database

🧩 Supports: RedHat, Rocky · Puppet Core >= 7.24 < 9.0.0

---

### joy/homebrew 0.1.0

🌟 ***First release:*** 2026-03-20 · 👤 [Joyful Lee](https://forge.puppet.com/modules/joy) · 🌐 [View on the Forge](https://forge.puppet.com/modules/joy/homebrew) · 💻 [Source](https://github.com/puppetjoy/puppet-homebrew.git)

⏪ ***Published earlier:*** This module was first released in March 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Manages Homebrew on macOS, installing or removing it through the supported macOS package. It adds a package provider for formulae and casks, a defined type for taps and a service provider that manages formula services. The module is intentionally narrow, covering macOS on arm64 with Homebrew under /opt/homebrew.

🧩 Supports: Darwin · Puppet Core >= 7.24 < 9.0.0

---

### beyondtrust/passwordsafe 1.0.0

🌟 ***First release:*** 2026-03-26 · 👤 [BeyondTrust](https://forge.puppet.com/modules/beyondtrust) · 🌐 [View on the Forge](https://forge.puppet.com/modules/beyondtrust/passwordsafe) · 💻 [Source](https://github.com/BeyondTrust/ps-integration-puppet-module)

⏪ ***Published earlier:*** This module was first released in March 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Retrieves secrets and managed account credentials from a BeyondTrust Password Safe instance, using the BeyondTrust Ruby SDK. Its two Deferred functions run on the agent when the catalog is applied, so sensitive values never pass through the Puppet Server.

🧩 Supports: CentOS, OracleLinux, RedHat, Scientific, Rocky, AlmaLinux, Debian, Ubuntu, Solaris, windows · Puppet Core >= 7.24 < 9.0.0

---

### saksham/nginx 0.1.0

🌟 ***First release:*** 2026-03-26 · 👤 [saksham](https://forge.puppet.com/modules/saksham) · 🌐 [View on the Forge](https://forge.puppet.com/modules/saksham/nginx) · 💻 [Source](https://github.com/saksham/puppet-nginx)

⏪ ***Published earlier:*** This module was first released in March 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and manages the nginx web server.

🧩 Supports: CentOS, OracleLinux, RedHat, Scientific, Rocky, AlmaLinux, Debian, Ubuntu, windows · Puppet Core >= 7.24 < 9.0.0

---

### klabsystems/dead_code_detector 2.0.1

🌟 ***First release:*** 2026-04-08 · 👤 [Kevin](https://forge.puppet.com/modules/klabsystems) · 🌐 [View on the Forge](https://forge.puppet.com/modules/klabsystems/dead_code_detector) · 💻 [Source](https://github.com/klab-systems/dead_code_detector)

⏪ ***Published earlier:*** This module was first released in April 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Identifies unused classes, types, functions, templates and static files in your manifests and modules. A full audit plan produces one dead code report in a single run, and seven individual tasks allow more targeted analysis. It runs through the Puppet Enterprise orchestrator, or through Bolt with Puppet Core.

🧩 Supports: OracleLinux, RedHat, Rocky, AlmaLinux, Ubuntu · Puppet Core >= 8.0.0 < 10.0.0 · 7 Bolt tasks

---

### onepam/onepam 1.0.0

🌟 ***First release:*** 2026-04-08 · 👤 [OnePAM.com](https://forge.puppet.com/modules/onepam) · 🌐 [View on the Forge](https://forge.puppet.com/modules/onepam/onepam) · 💻 [Source](https://github.com/onepamcom/onepam-puppet)

⏪ ***Published earlier:*** This module was first released in April 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Deploys the OnePAM agent on Linux servers. OnePAM is a unified Zero Trust privileged access management platform, and the module configures the agent with a tenant ID, a server URL and an optional group and log level.

🧩 Supports: Ubuntu, Debian, CentOS, RedHat, Rocky, AlmaLinux · Puppet Core >= 6.0.0 < 9.0.0

---

### jcpunk/otel_collector 0.1.1

🌟 ***First release:*** 2026-04-21 · 👤 [Pat Riehecky](https://forge.puppet.com/modules/jcpunk) · 🌐 [View on the Forge](https://forge.puppet.com/modules/jcpunk/otel_collector) · 💻 [Source](https://github.com/jcpunk/puppet-otel_collector)

⏪ ***Published earlier:*** This module was first released in April 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Deploys the OpenTelemetry Collector, assembling its configuration from ordered YAML fragments so that several Hiera layers or other modules can contribute pipeline components without replacing each other. The collector can optionally run as a rootful podman quadlet container that is tied to the configuration file.

🧩 Supports: Fedora, RedHat, AlmaLinux, Debian, Ubuntu, SLES · Puppet Core >= 8.0 < 9.0.0

---

### ULHPC/warewulf 1.1.1

🌟 ***First release:*** 2026-04-27 · 👤 [ULHPC DevOps Team](https://forge.puppet.com/modules/ULHPC) · 🌐 [View on the Forge](https://forge.puppet.com/modules/ULHPC/warewulf)

⏪ ***Published earlier:*** This module was first released in April 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Manages Warewulf, a stateless and diskless container operating system provisioning system for large clusters of bare metal and virtual systems. The module is designed to be configured with Hiera.

🧩 Supports: CentOS, OracleLinux, RedHat, Scientific, Rocky, AlmaLinux · Puppet Core >= 8.0 < 9.0.0

---

### psreed/ollama 2.0.0

🌟 ***First release:*** 2026-05-05 · 👤 [psreed](https://forge.puppet.com/modules/psreed) · 🌐 [View on the Forge](https://forge.puppet.com/modules/psreed/ollama) · 💻 [Source](https://github.com/psreed/ollama)

⏪ ***Published earlier:*** This module was first released in May 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and manages Ollama, the local LLM runtime. It manages the service, can expose Ollama on all network interfaces or a custom port, and keeps a defined set of models in place by pulling and removing them.

- Supports pinning a specific version

🧩 Supports: Debian, Ubuntu, windows · Puppet Core >= 7.24 < 10.0.0

---

### jackdpeterson/codedeploy 1.0.0

🌟 ***First release:*** 2026-05-05 · 👤 [Jack Peterson](https://forge.puppet.com/modules/jackdpeterson) · 🌐 [View on the Forge](https://forge.puppet.com/modules/jackdpeterson/codedeploy)

⏪ ***Published earlier:*** This module was first released in May 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and enables the AWS CodeDeploy agent, which deploys applications to AWS instances from S3 or GitHub. The module downloads the agent package from the regional S3 bucket, configures it and makes sure the service is running.

- Takes the AWS region as a parameter

🧩 Supports: Debian, RedHat, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### anderslarsson/dnscrypt_proxy 0.1.1

🌟 ***First release:*** 2026-05-09 · 👤 [Anders Larsson](https://forge.puppet.com/modules/anderslarsson) · 🌐 [View on the Forge](https://forge.puppet.com/modules/anderslarsson/dnscrypt_proxy) · 💻 [Source](https://github.com/anders-larsson/puppet-dnscrypt_proxy)

⏪ ***Published earlier:*** This module was first released in May 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs, configures and manages the dnscrypt-proxy service, which protects DNS queries from being sent in the clear over the Internet. With no parameters set, it applies the default configuration shipped with dnscrypt-proxy.

🧩 Supports: Gentoo · Puppet Core >= 8.0 < 9.0.0

---

### albatrossflavour/dirty_frag 1.0.1

🌟 ***First release:*** 2026-05-11 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/dirty_frag) · 💻 [Source](https://github.com/albatrossflavour/dirty_frag)

⏪ ***Published earlier:*** This module was first released in May 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Detects and mitigates the dirty frag Linux kernel vulnerability, which affects IP fragment reassembly, across a fleet. A structured fact reports the vulnerability status, the state of each module and whether a reboot is needed, and the primary mitigation is to prevent the affected kernel modules from loading.

🧩 Supports: RedHat, CentOS, Ubuntu, Debian, SLES · Puppet Core >= 7.0.0 < 9.0.0 · 1 Bolt task

---

### albatrossflavour/copy_fail 1.0.0

🌟 ***First release:*** 2026-05-11 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/copy_fail) · 💻 [Source](https://github.com/albatrossflavour/copy_fail)

⏪ ***Published earlier:*** This module was first released in May 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Detects and mitigates the Copy Fail Linux kernel vulnerability, which allows local privilege escalation through the kernel's AEAD interface. The mitigation depends on whether the affected module is built into the kernel or loadable. Built-in modules need a boot parameter and a reboot, while loadable ones can be blocked through modprobe configuration.

🧩 Supports: RedHat, CentOS, Ubuntu, Debian, SLES · Puppet Core >= 7.0.0 < 9.0.0 · 1 Bolt task

---

### ffquintella/baseapp 0.3.0

🌟 ***First release:*** 2026-05-20 · 👤 [Felipe Quintella](https://forge.puppet.com/modules/ffquintella) · 🌐 [View on the Forge](https://forge.puppet.com/modules/ffquintella/baseapp) · 💻 [Source](https://github.com/ffquintella/puppet-baseapp)

⏪ ***Published earlier:*** This module was first released in May 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Creates the standard application directory layout under /srv so that other modules can rely on a consistent on-disk structure for their apps, and manages ownership and mode on those directories. It also centralises the subordinate UID and GID ranges that rootless containers need.

🧩 Supports: RedHat, CentOS, Rocky, AlmaLinux, Debian, Ubuntu · Puppet Core >= 6.0.0 < 9.0.0

---

### Kotty666/podman_compose 1.0.12

🌟 ***First release:*** 2026-05-22 · 👤 [Kotty](https://forge.puppet.com/modules/Kotty666) · 🌐 [View on the Forge](https://forge.puppet.com/modules/Kotty666/podman_compose) · 💻 [Source](https://github.com/Kotty666/Kotty666-podman_compose)

⏪ ***Published earlier:*** This module was first released in May 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs podman-compose, builds compose files from Hiera data and manages them as systemd services, for both rootless and rootful operation. Each project gets its own systemd service, and changes to a compose file or an environment file recreate only the services that actually changed.

🧩 Supports: Debian, Ubuntu, RedHat · Puppet Core >= 7.0.0 < 9.0.0

---

### Kotty666/crowdsec 1.1.0

🌟 ***First release:*** 2026-05-22 · 👤 [Kotty](https://forge.puppet.com/modules/Kotty666) · 🌐 [View on the Forge](https://forge.puppet.com/modules/Kotty666/crowdsec) · 💻 [Source](https://github.com/Kotty666/Kotty666-crowdsec)

⏪ ***Published earlier:*** This module was first released in May 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and manages CrowdSec as a modular framework, covering the engine, the local API, collections, acquisition files, an application security component and allowlists. Bouncers are available for nginx, OpenResty and firewalls, and a central local API can serve remote bouncers through Hiera.

🧩 Supports: Debian, Ubuntu, RedHat, CentOS, Rocky, AlmaLinux · Puppet Core >= 8.0.0 < 9.0.0

---

### rfbennett/windows_features 0.2.0

🌟 ***First release:*** 2026-06-02 · 👤 [R Bennett](https://forge.puppet.com/modules/rfbennett) · 🌐 [View on the Forge](https://forge.puppet.com/modules/rfbennett/windows_features) · 💻 [Source](https://gitlab.com/rfbennett-puppet/windows_features)

⏪ ***Published earlier:*** This module was first released in June 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Manages Windows features from an array of feature definitions, with support for network-based source locations that some features require. Each feature can be present or absent, and can request a restart.

🧩 Supports: windows · Puppet Core >= 7.10.0 < 99.0.0

---

### pdemon/duplicacy 1.2.0

🌟 ***First release:*** 2026-06-21 · 👤 [Phil DeMonaco](https://forge.puppet.com/modules/pdemon) · 🌐 [View on the Forge](https://forge.puppet.com/modules/pdemon/duplicacy) · 💻 [Source](https://github.com/pdemonaco-iac/pdemon-duplicacy)

⏪ ***Published earlier:*** This module was first released in June 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs, configures and manages duplicacy backups. Duplicacy is a backup application written by Gilbert Chen that supports a wide variety of storage backends, and a configured backup or prune schedule results in crontab entries.

🧩 Supports: RedHat, Gentoo · Puppet Core >= 6.21.0 < 9.0.0

---

### miharp/mattermost 0.2.0

🌟 ***First release:*** 2026-08-13 · 👤 [Michael Harp](https://forge.puppet.com/modules/miharp) · 🌐 [View on the Forge](https://forge.puppet.com/modules/miharp/mattermost) · 💻 [Source](https://github.com/miharp/puppet-mattermost)

⏪ ***Published earlier:*** This module was first released in August 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and configures a Mattermost server on Ubuntu and RHEL-family systems, following the official Linux deployment guide. On Ubuntu it uses the Mattermost apt repository, and on the RHEL family it installs from the release tarball and manages the system user and systemd unit. It also manages Mattermost settings, and raising the version upgrades in place.

🧩 Supports: Ubuntu, RedHat, Rocky, AlmaLinux, OracleLinux · Puppet Core >= 8.0.0 < 9.0.0

---

### deric/pgbackrest 1.0.0

🌟 ***First release:*** 2026-08-21 · 👤 [deric](https://forge.puppet.com/modules/deric) · 🌐 [View on the Forge](https://forge.puppet.com/modules/deric/pgbackrest) · 💻 [Source](https://github.com/deric/puppet-pgbackrest)

⏪ ***Published earlier:*** This module was first released in August 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Manages PostgreSQL backups with pgBackRest. Backup schedules are declared on the database server, while a separate repository class sets up the storage server that holds the backups.

🧩 Supports: CentOS, OracleLinux, RedHat, Scientific, Debian, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### pheeef/nextcloud 0.1.0

🌟 ***First release:*** 2026-09-07 · 👤 [pheeef](https://forge.puppet.com/modules/pheeef) · 🌐 [View on the Forge](https://forge.puppet.com/modules/pheeef/nextcloud) · 💻 [Source](https://github.com/pheeef/pheeef-nextcloud)

⏪ ***Published earlier:*** This module was first released in September 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Configures the web server, database, PHP and Redis for a Nextcloud installation. The minimal example sets only the URL of the site.

🧩 Supports: CentOS, OracleLinux, RedHat, Scientific, Rocky, AlmaLinux, Debian, Ubuntu · Puppet Core >= 7.24 < 9.0.0

---

### arakmar/nagios 1.0.2

🌟 ***First release:*** 2026-09-14 · 👤 [Yoann Laissus](https://forge.puppet.com/modules/arakmar) · 🌐 [View on the Forge](https://forge.puppet.com/modules/arakmar/nagios) · 💻 [Source](https://github.com/Arakmar/puppet-nagios)

⏪ ***Published earlier:*** This module was first released in September 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Manages a Nagios 4 server and builds its object configuration from resources declared across the infrastructure. Monitored nodes export host, service, service dependency and host extended info resources, and the server collects them through the concat module. Several servers can coexist, each collecting only its own objects.

🧩 Supports: RedHat, CentOS, Rocky, AlmaLinux, Debian, Ubuntu, Archlinux · Puppet Core >= 7.0.0 < 9.0.0

---

### miharp/headscale 0.1.1

🌟 ***First release:*** 2026-09-15 · 👤 [Michael Harp](https://forge.puppet.com/modules/miharp) · 🌐 [View on the Forge](https://forge.puppet.com/modules/miharp/headscale) · 💻 [Source](https://github.com/miharp/puppet-headscale)

⏪ ***Published earlier:*** This module was first released in September 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and configures headscale, the self-hosted implementation of the Tailscale control server. On Debian and Ubuntu it installs the official package, and on the RedHat family and other Linux systems it downloads the release binary and manages the system user and a hardened systemd unit.

🧩 Supports: Debian, Ubuntu, RedHat, Rocky, AlmaLinux, OracleLinux, CentOS, Archlinux · Puppet Core >= 8.0.0 < 9.0.0

---

### davidiss/server_configuration_baseline 1.0.0

🌟 ***First release:*** 2026-09-15 · 👤 [David B](https://forge.puppet.com/modules/davidiss) · 🌐 [View on the Forge](https://forge.puppet.com/modules/davidiss/server_configuration_baseline) · 💻 [Source](https://github.com/iadminiserversupport/puppet-linux-baseline)

⏪ ***Published earlier:*** This module was first released in September 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Applies a small, predictable baseline configuration to Linux servers. It installs curl, vim and unzip, keeps the cron service running, and manages a sysctl configuration that disables IPv4 forwarding and the acceptance of IPv4 ICMP redirects.

🧩 Supports: Ubuntu, Debian, RedHat, Rocky, AlmaLinux · Puppet Core >= 7.24 < 9.0.0

---

### samuraiii/networkmanager 1.1.1

🌟 ***First release:*** 2026-09-29 · 👤 [samuraiii](https://forge.puppet.com/modules/samuraiii) · 🌐 [View on the Forge](https://forge.puppet.com/modules/samuraiii/networkmanager) · 💻 [Source](https://github.com/samuraiii/PuppetNetworkManagerModule)

⏪ ***Published earlier:*** This module was first released in September 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs NetworkManager, configures its config file, starts the service and creates keyfiles that it pushes into NetworkManager with nmcli. Defined resources create keyfiles for connections (DHCP, static, IPv4 and IPv6), bridges, bonds and VLANs, with a fallback resource for a user-defined keyfile.

🧩 Supports: AlmaLinux, Amazon, Archlinux, CentOS, Debian, Fedora, Gentoo, Manjaro, OracleLinux, RedHat, Rocky, Scientific, Ubuntu · Puppet Core >= 4.9.2 < 9.0.0

---

### theurw101/cloudflared 1.1.0

🌟 ***First release:*** 2026-09-30 · 👤 [ab](https://forge.puppet.com/modules/theurw101) · 🌐 [View on the Forge](https://forge.puppet.com/modules/theurw101/cloudflared) · 💻 [Source](https://github.com/theurw101/puppet-cloudflared)

⏪ ***Published earlier:*** This module was first released in September 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and configures the Cloudflare Tunnel daemon and manages its configuration file and system service. It supports declarative ingress configuration with multiple ingress rules, and can create locally configured tunnels through the API without a browser.

- Does not manage interactive tunnel login, domain registration or API token creation

🧩 Supports: Debian, Ubuntu, RedHat, AlmaLinux, SLES · Puppet Core >= 8.0.0 < 9.0.0

---

### freepenguins/heplify 0.3.0

🌟 ***First release:*** 2026-10-08 · 👤 [J P](https://forge.puppet.com/modules/freepenguins) · 🌐 [View on the Forge](https://forge.puppet.com/modules/freepenguins/heplify) · 💻 [Source](https://github.com/freepenguins/puppet-heplify)

⏪ ***Published earlier:*** This module was first released in October 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs and runs two server-side pieces of the HOMER VoIP monitoring platform. The heplify capture agent sniffs SIP, and optionally other protocols, and forwards it as HEP, while the server class installs the collector that receives HEP and stores it in PostgreSQL for the HOMER web interface.

🧩 Supports: Debian, Ubuntu, RedHat, Rocky, AlmaLinux · Puppet Core >= 7.0.0 < 9.0.0

---

### kfrlabs/windowspowershell 3.0.0

🌟 ***First release:*** 2026-10-09 · 👤 [kfrlabs](https://forge.puppet.com/modules/kfrlabs) · 🌐 [View on the Forge](https://forge.puppet.com/modules/kfrlabs/windowspowershell) · 💻 [Source](https://github.com/kfrlabs/windowspowershell)

⏪ ***Published earlier:*** This module was first released in October 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Builds custom per-node PowerShell modules on Windows nodes from scripts that the catalog deploys, regenerating the module manifest automatically. It also manages the machine-wide profiles for Windows PowerShell 5.1 and PowerShell 7, and installs third-party modules from the PowerShell Gallery or another repository.

🧩 Supports: windows · Puppet Core >= 8.0.0 < 9.0.0

---

### arakmar/borgmatic 1.0.0

🌟 ***First release:*** 2026-10-13 · 👤 [Yoann Laissus](https://forge.puppet.com/modules/arakmar) · 🌐 [View on the Forge](https://forge.puppet.com/modules/arakmar/borgmatic) · 💻 [Source](https://github.com/Arakmar/puppet-borgmatic)

⏪ ***Published earlier:*** This module was first released in October 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Manages borgmatic on the hosts being backed up, and the Borg repositories they back up to on the backup servers. On a client it installs borgmatic, writes configuration files that borgmatic validates and runs them from systemd timers. On a server it installs Borg and manages the directory that holds the repositories.

🧩 Supports: RedHat, CentOS, Rocky, AlmaLinux, Debian, Ubuntu, Archlinux · Puppet Core >= 8.0.0 < 9.0.0

---

### freepenguins/homer 0.1.0

🌟 ***First release:*** 2026-10-15 · 👤 [J P](https://forge.puppet.com/modules/freepenguins) · 🌐 [View on the Forge](https://forge.puppet.com/modules/freepenguins/homer) · 💻 [Source](https://github.com/freepenguins/puppet-homer)

⏪ ***Published earlier:*** This module was first released in October 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Installs HOMER 7, the VoIP capture and troubleshooting platform, from the QXIP SIPCAPTURE package repository. Its three parts are switched on separately: the heplify-server collector, the homer-app web interface and API, and the heplify capture agent.

🧩 Supports: Debian · Puppet Core >= 7.0.0 < 9.0.0

---

### kfrlabs/winget 1.1.0

🌟 ***First release:*** 2026-10-20 · 👤 [kfrlabs](https://forge.puppet.com/modules/kfrlabs) · 🌐 [View on the Forge](https://forge.puppet.com/modules/kfrlabs/winget) · 💻 [Source](https://github.com/kfrlabs/winget)

⏪ ***Published earlier:*** This module was first released in October 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Provides a winget provider for the built-in package type, so that Windows packages can be managed with the Windows Package Manager. It also bootstraps winget where it is missing, and covers package lists from Hiera, bulk upgrades, private sources, pinning packages and client settings.

- Includes Bolt tasks for on-demand upgrades

🧩 Supports: windows · Puppet Core >= 7.0.0 < 9.0.0 · 2 Bolt tasks

---

### jaiganesh6999/seowebchecker 1.0.0

🌟 ***First release:*** 2026-10-23 · 👤 [SEO Audit Automation](https://forge.puppet.com/modules/jaiganesh6999) · 🌐 [View on the Forge](https://forge.puppet.com/modules/jaiganesh6999/seowebchecker) · 💻 [Source](https://github.com/jaiganesh6999/seowebchecker-seoaudit-sdk)

⏪ ***Published earlier:*** This module was first released in October 2026. We haven't featured it before, and it lists the Puppet Core versions it supports in its metadata.

Runs technical SEO audits of websites from the nodes that serve them, such as Apache, Nginx or Kubernetes edge nodes. It can enforce minimum SEO score thresholds as a quality gate before traffic is served, and Bolt tasks run ad hoc audits on Linux and Windows targets.

🧩 Supports: RedHat, CentOS, Ubuntu, Debian · Puppet Core >= 6.0.0 < 9.0.0 · 1 Bolt task

---

### overlookinfra/mcollective_agent_file_transfer 1.0.0

🌟 ***First release:*** 2026-11-05 · 👤 [Overlook InfraTech](https://forge.puppet.com/modules/overlookinfra) · 🌐 [View on the Forge](https://forge.puppet.com/modules/overlookinfra/mcollective_agent_file_transfer) · 💻 [Source](https://github.com/overlookinfra/file_transfer-agent)

A Choria external agent that moves files to and from nodes in chunks over standard Choria RPC, with whole-file SHA-256 verification. Any Choria client can use it to put files on nodes or fetch files from them. Every chunk is a signed RPC round trip, so it is meant for smaller files rather than gigabytes.

🧩 Puppet Core >= 8.0.0 < 10.0.0

---

### datajt/glpi 0.1.1

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/glpi) · 💻 [Source](https://github.com/Data-JT/puppet-glpi)

Lets you describe the objects of a GLPI 11 instance in code or Hiera, and changes only what differs from what GLPI stores. It manages 10 kinds of GLPI objects as native resource types over the GLPI REST API v2, including rules, clusters, appliances, custom assets, certificates, domains and locations.

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 releases this month

---

### datajt/greenbone 0.1.1

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/greenbone) · 💻 [Source](https://github.com/Data-JT/puppet-greenbone)

Lets you describe the configuration of a Greenbone Community Edition vulnerability scanner in code or Hiera, and changes only what differs from what the scanner stores. It covers scan schedules, targets, tasks and tuned scan configs, users, groups and permissions, saved filters, severity overrides and the LDAP authentication connection.

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 releases this month

---

### datajt/proxmox_virtual_environment 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_virtual_environment) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_virtual_environment)

Lets you describe a Proxmox Virtual Environment cluster in code or Hiera, and changes only what differs from the live configuration. It manages 21 kinds of PVE objects as native resource types, including storage, backup jobs, users, roles, authentication realms, pools, HA resources and software-defined networking.

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 2 Bolt tasks · 3 releases this month

---

### datajt/proxmox_backup_server 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_backup_server) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_backup_server)

Lets you describe a Proxmox Backup Server node in code or Hiera, and changes only what differs from the live configuration. It manages 13 kinds of PBS objects as native resource types, including datastores, users, permissions, and sync, prune and verification jobs.

- Detects and enforces drift in secrets such as remote passwords

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 3 releases this month

---

### datajt/proxmox_datacenter_manager 0.1.2

🌟 ***First release:*** 2026-11-06 · 👤 [Data JT](https://forge.puppet.com/modules/datajt) · 🌐 [View on the Forge](https://forge.puppet.com/modules/datajt/proxmox_datacenter_manager) · 💻 [Source](https://github.com/Data-JT/puppet-proxmox_datacenter_manager)

Lets you describe a Proxmox Datacenter Manager instance in code or Hiera, and changes only what differs from the live configuration. It manages 8 kinds of PDM objects as native resource types, including the PVE and PBS remotes, users, API tokens, permissions, authentication realms and resource views.

🧩 Supports: Debian · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 3 releases this month

---

### souldo/ai_bridge 0.1.6

🌟 ***First release:*** 2026-11-11 · 👤 [Matthew Stone](https://forge.puppet.com/modules/souldo) · 🌐 [View on the Forge](https://forge.puppet.com/modules/souldo/ai_bridge) · 💻 [Source](https://github.com/matthewrstone/puppet-ai_bridge)

Deploys an OpenAI-compatible bridge, LiteLLM in a container, so that the Puppet Enterprise Infra Assistant can be answered by the cloud or local model that fits your business, such as Claude, OpenAI or Ollama. Puppet Enterprise is configured with a URL and an API key, and the bridge forwards its requests to the provider you choose. It is an experimental community module.

🧩 Supports: Ubuntu · Puppet Core >= 7.0.0 < 9.0.0 · 1 Bolt task · 3 releases this month

---

### albatrossflavour/openvas 0.2.0

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/openvas) · 💻 [Source](https://github.com/albatrossflavour/openvas)

Runs Greenbone Community Edition (OpenVAS) as a docker compose stack against every node in your estate, keeping the scan list in step with PuppetDB so that a new node is scanned without anyone editing Greenbone. It works on its own with the Greenbone web interface for reports, and its findings can be pushed into Vulnerability Remediation in Puppet Enterprise Advanced through the soundwave module.

🧩 Supports: Ubuntu, AlmaLinux · Puppet Core >= 8.0.0 < 9.0.0 · 3 releases this month

---

### albatrossflavour/vuls 0.1.1

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/vuls) · 💻 [Source](https://github.com/albatrossflavour/vuls)

Runs Vuls, the agentless vulnerability scanner, against every node in your estate, with the scan list kept in step with PuppetDB. It checks installed packages against vendor advisories, reaching Linux nodes over SSH with an account that needs no sudo, and Windows nodes from what PuppetDB knows about them, without logging in. It works on its own and writes a JSON result per node.

🧩 Supports: Ubuntu, AlmaLinux · Puppet Core >= 8.0.0 < 9.0.0 · 2 releases this month

---

### albatrossflavour/soundwave 0.4.0

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/soundwave) · 💻 [Source](https://github.com/albatrossflavour/soundwave)

Gathers findings from any number of vulnerability scanners, merges them and pushes one set into Vulnerability Remediation in Puppet Enterprise Advanced, which takes findings from only one integration. Each scanner plugs in as a cassette that writes a scanner-neutral findings file, and the module ships with cassettes for Greenbone and Vuls.

🧩 Supports: Ubuntu, Debian, RedHat, AlmaLinux · Puppet Core >= 8.0.0 < 10.0.0 · 1 Bolt task · 4 releases this month

---

### albatrossflavour/pe_snapshot 0.1.1

🌟 ***First release:*** 2026-11-12 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/pe_snapshot) · 💻 [Source](https://github.com/albatrossflavour/pe_snapshot)

Takes hypervisor and cloud snapshots for Puppet Enterprise plans, for example before patching, and afterwards deletes them or lets them expire. It runs from the PE orchestrator, from the command line or as steps in your own plans, and only lists, sweeps or deletes snapshots it created itself.

🧩 Supports: RedHat, AlmaLinux, Rocky, OracleLinux, Debian, Ubuntu, windows · Puppet Core >= 8.0.0 < 10.0.0 · 5 Bolt tasks · 2 releases this month

---

### freepenguins/bigcouch 1.2.0

🌟 ***First release:*** 2026-11-13 · 👤 [J P](https://forge.puppet.com/modules/freepenguins) · 🌐 [View on the Forge](https://forge.puppet.com/modules/freepenguins/bigcouch) · 💻 [Source](https://github.com/freepenguins/puppet-bigcouch)

Installs and configures BigCouch 0.4, Cloudant's clustered CouchDB, as one node. BigCouch has been unmaintained since 2013, so the class can add an APT repository holding packages built for current Debian releases, since the original packages were for Ubuntu releases long out of support.

🧩 Supports: Debian · Puppet Core >= 7.0.0 < 9.0.0 · 3 releases this month

---

### joernott/manage_opensearch 0.1.0

🌟 ***First release:*** 2026-11-17 · 👤 [Jörn Ott](https://forge.puppet.com/modules/joernott) · 🌐 [View on the Forge](https://forge.puppet.com/modules/joernott/manage_opensearch) · 💻 [Source](https://github.com/joernott/puppet-manage_opensearch)

Manages objects inside an existing OpenSearch cluster through its REST API. Its resource types cover security roles, role mappings, action groups, internal users, composable index templates, Index State Management policies and data streams.

🧩 Supports: Debian, Ubuntu, RedHat, Rocky · Puppet Core >= 8.0.0 < 10.0.0

---

### fraenki/zettarepl 1.0.1

🌟 ***First release:*** 2026-11-17 · 👤 [Frank Wall](https://forge.puppet.com/modules/fraenki) · 🌐 [View on the Forge](https://forge.puppet.com/modules/fraenki/zettarepl) · 💻 [Source](https://github.com/fraenki/puppet-zettarepl)

Installs and configures zettarepl, the ZFS snapshot and replication solution used by TrueNAS, on FreeBSD, managing the package, the service and the definition file. Each periodic snapshot task, replication task and transport is a separate resource rather than a rendered template, and the config hash of a resource is written to the definition file as is, so new zettarepl options work without code changes.

🧩 Supports: FreeBSD · Puppet Core >= 8.0 < 10.0.0 · 2 releases this month

---

### fraenki/fbsd 1.1.0

🌟 ***First release:*** 2026-11-18 · 👤 [Frank Wall](https://forge.puppet.com/modules/fraenki) · 🌐 [View on the Forge](https://forge.puppet.com/modules/fraenki/fbsd) · 💻 [Source](https://github.com/fraenki/puppet-fbsd)

Manages the configuration of the FreeBSD base system, with providers for rc.conf variables, service settings in rc.conf.d, kernel modules, sysctl variables, loader.conf and periodic.conf settings, network interfaces and static routes. It is the FreeBSD counterpart to the systemd module, and leaves packages, users, groups and service state to the built-in types.

🧩 Supports: FreeBSD · Puppet Core >= 8.0 < 10.0.0 · 2 releases this month

---

### albatrossflavour/seamstress 0.5.0

🌟 ***First release:*** 2026-11-23 · 👤 [Tony Green](https://forge.puppet.com/modules/albatrossflavour) · 🌐 [View on the Forge](https://forge.puppet.com/modules/albatrossflavour/seamstress) · 💻 [Source](https://github.com/albatrossflavour/seamstress)

Builds and serves a documentation site for a control repository, in two sections. The module documentation is a searchable reference for every module in every environment, including Forge modules, git modules and the roles and profiles in the control repository. The optional Hiera Explorer shows what a node gets from each environment's Hiera data and from which level.

🧩 Supports: RedHat, Rocky, AlmaLinux, OracleLinux, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0

---

### priley/extended_support_agent 1.0.1

🌟 ***First release:*** 2026-11-25 · 👤 [Paul Riley](https://forge.puppet.com/modules/priley) · 🌐 [View on the Forge](https://forge.puppet.com/modules/priley/extended_support_agent) · 💻 [Source](https://github.com/paul-riley/extended_support_agent)

Publishes an extended support agent repository on Puppet Enterprise 2026 through a plan that takes the path to an EL7 x86-64 agent RPM as its required input. The task reads the build information from the RPM, and it can target a primary server or a compiler.

🧩 Supports: AlmaLinux, Amazon, OracleLinux, RedHat, Rocky, SLES, Ubuntu · Puppet Core >= 9.0.0 < 10.0.0 · 1 Bolt task · 2 releases this month

---

### noderings/noderings 0.3.0

🌟 ***First release:*** 2026-11-26 · 👤 [NodeRings](https://forge.puppet.com/modules/noderings) · 🌐 [View on the Forge](https://forge.puppet.com/modules/noderings/noderings) · 💻 [Source](https://github.com/noderings/puppet-noderings)

Manages NodeRings resources: virtual machines ordered from the NodeRings marketplace, DNS zones and records with DNSSEC, firewall rulesets and SSH keys. The module is also a Bolt inventory plugin that turns your NodeRings VMs into Bolt targets.

🧩 Supports: AlmaLinux, Debian, RedHat, Rocky, Ubuntu · Puppet Core >= 8.0.0 < 9.0.0 · 1 Bolt task · 3 releases this month

---

## How Modules Make This List

This roundup includes modules whose **first-ever Puppet Forge release** happened during the month, listed in the order they were published, as long as they're ready to try with Puppet Core or Puppet Enterprise. A module is ready when it lists the Puppet Core versions it supports in its metadata, or when it has earned the Forge's Validated badge, which shows compatibility with Perforce Puppet. There are a few other exceptions:

- **`puppetlabs` modules** are covered in the monthly [Puppetlabs Modules Roundup](https://dev.to/jasonstcyr/series/34389) instead.
- **Moves, forks, and continuations** of modules that already existed on the Forge are left out, even when they're new to their namespace. We want this list to be about new work.
- **Test and placeholder uploads** that don't have enough documentation to describe aren't included.

A module that doesn't show compatibility with Puppet Core yet isn't dismissed. If it earns the Validated badge, or lists the Puppet Core versions it supports, within 12 months of its debut, it appears in a later post, once, with a "Published earlier" note.

The filtering is automated, so it won't always get it right. If we missed your module or listed something that doesn't belong, let us know!

## Publish Your Own

Have a module that solves a problem for you? It might solve it for someone else too. The [Puppet Development Kit (PDK)](https://help.puppet.com/pdk/current/topics/pdk.htm) will scaffold, validate, and build a module for you, and the [module publishing guide](https://help.puppet.com/core/current/Content/PuppetCore/modules_publishing.htm) walks through getting it live.

To appear in this post, your module needs to show it works with Puppet Core, and so with the matching version of Puppet Enterprise. You can list the Puppet Core versions you've tested against in your module's `metadata.json`, or you can earn the Validated badge. If you can't test against Puppet Core yourself, the [Puppet Module Compatibility Harness](https://github.com/puppetlabs/puppet-module-compat-harness) can do it for you. Just [request your module](https://github.com/puppetlabs/puppet-module-compat-harness/issues/new?template=module-request.yml) and it will be tested against Puppet Core, so you can find out whether there's a problem. Validated badges are added in a monthly batch, so allow some time. Once your module has earned one, it can appear in a later post.

## Until Next Time!

A huge thank you to every author who published a new module this month. Sharing your code takes effort, and the whole community benefits from it.

Got feedback, or a new module you'd like to see featured? Add a comment here or join the conversation in the [Perforce Community Slack](https://slack.puppet.com/).

See you next month!

## 🤖 AI Disclosure

This post is produced by a mostly-automated pipeline, with some AI sprinkled in for writing and orchestration, followed by a human review before publishing.

The automation is part of an [open-source project](https://github.com/jst-cyr/puppetlabs-modules-roundup-writer). Deterministic Python scripts query the Forge for modules whose first release landed during the month and apply a documented set of filter rules to leave out moves, forks, and test uploads. AI then drafts the module descriptions from each module's README and metadata. I review the result and adjust anything that doesn't seem right.

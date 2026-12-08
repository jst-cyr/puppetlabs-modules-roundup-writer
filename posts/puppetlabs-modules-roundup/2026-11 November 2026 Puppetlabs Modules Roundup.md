# Puppetlabs Modules Roundup – November 2026

**Tags:** #puppet

November 2026 brought releases from 19 Puppetlabs modules (mysql, pe_databases and peadm each shipped more than once). The biggest story is platform support: Ubuntu 24.04 and 26.04 support reached six core modules within two days, while Puppet 9 readiness moved forward in puppet_agent, pe_databases and Continuous Delivery for Puppet Enterprise. Two major-version releases, three removals or deprecations in minor releases, and a credentials-in-logs fix for Continuous Delivery are worth a closer look before you upgrade.

## Highlighted Updates

### Ubuntu 24.04 and 26.04 Support Lands in Six Core Modules

Ubuntu 26.04 support arrived in apt, postgresql and stdlib, and Ubuntu 24.04 support in apache, docker and facter_task, all on November 25 and 26. apt also deprecated `apt_key` as part of its 26.04 work, so check any manifests that still use it. Around the edges, the puppet_agent install task picked up Ubuntu 26.04 on aarch64, and pe_databases now lists Ubuntu 22.04, 24.04 and 26.04 as supported.

- Affected modules: apache, apt, docker, facter_task, postgresql, stdlib.

### Puppet 9 Readiness Continues

The Puppet 9 work from earlier months reached three more modules. puppet_agent 4.29.0 adds `puppetcore9` install support and is marked compatible with Puppet 9. pe_databases 5.0.0 adds Puppet 9 support (and drops Puppet 7). Continuous Delivery for Puppet Enterprise 5.19.1 lets you select the `puppet-dev-tools:puppet9` image as a custom job image to test Puppet 9 code; the default image is unchanged.

- Affected modules: puppet_agent, pe_databases, cd4peadm.

### Breaking Changes and Removals

Five releases carry changes that can affect an upgrade. Two are major versions; the other three removed or deprecated something in a minor release, so don't rely on the version number alone to spot them.

- mysql 18.0.0: removes the SSL settings from `default_options`, so any configuration that relied on those defaults needs to set them explicitly after upgrading.
- pe_databases 5.0.0: requires Puppet 8.0.0 or later (Puppet 9 is now supported) and removes RedHat 7, CentOS 7, OracleLinux 7, Scientific 7, Ubuntu 18.04 and 20.04, and SLES 12.
- puppet_agent 4.29.0: removes support for macOS 11, 12 and 13.
- apt 11.5.0: deprecates `apt_key` and fails with a clear message when `apt-key` is not available.
- apache 13.6.0: removes the `apache::fastcgi::server` defined type, which the changelog describes as broken.

### Security-Related Updates

Continuous Delivery for Puppet Enterprise is the one to act on; the other two are smaller fixes.

- cd4peadm: Continuous Delivery for Puppet Enterprise 5.19.1 stops writing root administrator and database passwords in plaintext to logs, a problem in versions 5.0.0 through 5.19.0. Upgrading does not remove passwords that were already logged, so rotate the credentials and clean up the logs afterward. The same release updates NGINX to 1.30.7 to address five security vulnerabilities.
- apache: apache 13.6.0 stops `apache::mod::php` from adding an end-of-life openSUSE repository with auto-trusted keys on SLES nodes.
- stdlib: stdlib 10.2.0 makes `pw_hash` check the requested algorithm instead of MD5.

### Other Features Worth a Look

- Security Compliance Management (comply and complyadm 3.10.0) can be upgraded in air-gapped environments from image archives, adds an authenticated version endpoint, and adds a Windows-only `priority_class` setting to lower the priority of compliance scan processes.
- peadm 3.41.0 improves `peadm::migrate` (download mode and installer sources, and the PE license now carries over to the new primary) and adds a task that lists compiler ICAs and their state, alongside support for PE 2023.8.14, 2025.12.2 and 2026.0.2.
- pwshlib 2.1.2 speeds up DSC calls and fixes comparison of embedded CIM instances and empty strings.
- docker 10.6.0: `docker::registry` now accepts a Sensitive password.

## What Updates Happened to Puppetlabs Modules in November 2026?

The following is an alphabetical listing of modules which received updates in November 2026. If a module had multiple versions released, the updates are collected together, numbered with the "latest" version available.

---

### apache 13.6.0

📅 Latest release: 2026-11-26 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/apache))

This release adds Ubuntu 24.04 support, stops `apache::mod::php` from adding an end-of-life openSUSE repository with auto-trusted keys on SLES nodes, and removes the broken `apache::fastcgi::server`.

- Add support for Ubuntu 24.04 [#2585](https://github.com/puppetlabs/puppetlabs-apache/pull/2585) ([fetzerms](https://github.com/fetzerms))
- (MODULES-12075) apache::mod::php adds an EOL openSUSE repo with auto-trusted keys on customer SLES nodes [#2663](https://github.com/puppetlabs/puppetlabs-apache/pull/2663) ([imaqsood](https://github.com/imaqsood))
- (MODULES-12060) Remove broken apache::fastcgi::server [#2660](https://github.com/puppetlabs/puppetlabs-apache/pull/2660) ([jst-cyr](https://github.com/jst-cyr))

---

### apt 11.5.0

📅 Latest release: 2026-11-25 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/apt))

This release adds Ubuntu 26.04 support, which comes with the deprecation of `apt_key`, and adds support for Debian 13 "trixie".

- (MODULES-12068) Ubuntu 26.04 support: deprecate apt_key and fail clearly without apt-key [#1337](https://github.com/puppetlabs/puppetlabs-apt/pull/1337) ([SugatD](https://github.com/SugatD))
- Add support for Debian 13 "trixie" [#1272](https://github.com/puppetlabs/puppetlabs-apt/pull/1272) ([kenyon](https://github.com/kenyon))

---

### ca_extend 3.6.0

📅 Latest release: 2026-11-30 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/ca_extend))

This release re-signs filesystem CA certificates with a Ruby helper that preserves certificate extensions.

- \(PE-48316\) Re-sign filesystem CA certificates with a Ruby helper that preserves extensions [#98](https://github.com/puppetlabs/ca_extend/pull/98) ([jonathannewman](https://github.com/jonathannewman))

---

### cd4peadm 5.19.1

📅 Latest release: 2026-11-24 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/cd4peadm))

A few highlights from this release:
- Fixed an issue where CD versions 5.0.0 through 5.19.0 wrote root administrator and database passwords in plaintext to log files during installations, upgrades, and configuration runs. These files included the Bolt debug log ( bolt-debug.log ), PostgreSQL log ( postgresql.log ), and, in some configurations, CD host system and audit logs. Support bundles also collect bolt-debug.log, postgresql.log, and systemd journal ( journald ) logs. For more details, see Database and root admin passwords can appear in plaintext in logs. CD 5.19.1 no longer writes these passwords, but upgrading does not remove passwords already written. After you upgrade, rotate the root administrator and database passwords and clean up the affected logs. For steps, see Rotate credentials and remove logs that may contain passwords.
- You can select the puppet-dev-tools:puppet9 image as a custom job image to test Puppet 9 code. The default image is unchanged, and CD does not include this image in the product tarball.
- Fixed an issue where CD could run database configuration before its managed PostgreSQL container was ready, causing the operation to fail.
- Updated NGINX to version 1.30.7 to address five security vulnerabilities. The update applies to the CD web interface and webhook services.

Check the official [release notes for cd4peadm 5.19.1](https://help.puppet.com/cdpe/current/Content/UserGuide/CDPE/ReleaseNotes/cd_release_notes.htm#Version5191) for the full details.

---

### comply 3.10.0

📅 Latest release: 2026-11-19 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/comply))

A few highlights from this release:
- Added the authenticated /api/public/v1/version endpoint. It returns the SCM server version and configured Assessor version. For details, see the REST API.
- The Comply module's limits parameter now supports the Windows-only priority_class control, allowing you to lower the priority of compliance scan processes on Windows nodes.
- Fixed an issue where an invalid Puppet Enterprise server value caused a connection failure and JSON parsing error. Invalid server values now produce a validation error.
- You can upgrade Security Compliance Management in an air-gapped environment using image archives downloaded in advance when both internet access and a private registry are unavailable.
- **CIS-CAT Pro Assessor v4.68.0.** Security Compliance Management 3.10.0 contains the CIS-CAT Pro Assessor v4.68.0.

Check the official [release notes for comply 3.10.0](https://help.puppet.com/scm/current/Content/UserGuide/SCM/Release_notes/release_notes.htm#SecurityComplianceManagement3100) for the full details.

---

### complyadm 3.10.0

📅 Latest release: 2026-11-19 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/complyadm))

A few highlights from this release:
- Added the authenticated /api/public/v1/version endpoint. It returns the SCM server version and configured Assessor version. For details, see the REST API.
- The Comply module's limits parameter now supports the Windows-only priority_class control, allowing you to lower the priority of compliance scan processes on Windows nodes.
- Fixed an issue where an invalid Puppet Enterprise server value caused a connection failure and JSON parsing error. Invalid server values now produce a validation error.
- You can upgrade Security Compliance Management in an air-gapped environment using image archives downloaded in advance when both internet access and a private registry are unavailable.
- **CIS-CAT Pro Assessor v4.68.0.** Security Compliance Management 3.10.0 contains the CIS-CAT Pro Assessor v4.68.0.

Check the official [release notes for complyadm 3.10.0](https://help.puppet.com/scm/current/Content/UserGuide/SCM/Release_notes/release_notes.htm#SecurityComplianceManagement3100) for the full details.

---

### docker 10.6.0

📅 Latest release: 2026-11-25 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/docker))

This release adds Ubuntu 24 support and lets `docker::registry` accept a Sensitive password.

- (CAT-2124) Add support for Ubuntu 24 [#1002](https://github.com/puppetlabs/puppetlabs-docker/pull/1002) ([skyamgarp](https://github.com/skyamgarp))
- docker::registry: accept Sensitive password [#1066](https://github.com/puppetlabs/puppetlabs-docker/pull/1066) ([Scholdan](https://github.com/Scholdan))

---

### facter_task 3.1.0

📅 Latest release: 2026-11-25 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/facter_task))

This release adds Ubuntu 24.04 support.

- (CAT-2125) Add Ubuntu 24.04 support [#238](https://github.com/puppetlabs/puppetlabs-facter_task/pull/238) ([shubhamshinde360](https://github.com/shubhamshinde360))

---

### inifile 6.6.1

📅 Latest release: 2026-11-25 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/inifile))

This release makes `set_config` honor the default separator.

- Honor default separator in set_config [#545](https://github.com/puppetlabs/puppetlabs-inifile/pull/545) ([kajinamit](https://github.com/kajinamit))

---

### lvm 4.1.1

📅 Latest release: 2026-11-17 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/lvm))

This release replaces deprecated `Facter::Util` calls.

- Replace deprecated Facter::Util calls [#403](https://github.com/puppetlabs/puppetlabs-lvm/pull/403) ([bastelfreak](https://github.com/bastelfreak))

---

### mysql 18.0.0

📅 Latest release: 2026-11-05 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/mysql))

This major release removes the SSL settings from `default_options` and adds support for the ALL grant on MySQL 8.0.33 and later.

Includes monthly releases: 18.0.0 (2026-11-05), 17.4.1 (2026-11-04).

- Remove SSL settings from default_options [#1714](https://github.com/puppetlabs/puppetlabs-mysql/pull/1714) ([cruelsmith](https://github.com/cruelsmith))
- Add support for ALL grant on mysql >= 8.0.33 (add the new TELEMETRY_L… [#1760](https://github.com/puppetlabs/puppetlabs-mysql/pull/1760) ([bronachfalls](https://github.com/bronachfalls))

---

### pe_databases 5.0.0

📅 Latest release: 2026-11-20 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/pe_databases))

This major release raises the minimum Puppet version to 8.0.0, adds Puppet 9 support, and aligns the supported operating systems with what Puppet Enterprise supports and what CI tests.

Includes monthly releases: 5.0.0 (2026-11-20), 4.2.0 (2026-11-13).

- **Breaking:** Minimum supported Puppet is now 8.0.0 (was 7.18.0), and Puppet 9 is supported (>= 8.0.0 \< 10.0.0). Puppet 7 is no longer supported. [#130](https://github.com/puppetlabs/puppetlabs-pe_databases/pull/130) ([klab-systems](https://github.com/klab-systems))
- **Breaking:** Supported operating systems now match what Puppet Enterprise supports and what is tested in CI. [#130](https://github.com/puppetlabs/puppetlabs-pe_databases/pull/130) ([klab-systems](https://github.com/klab-systems))
- Removed: RedHat 7, CentOS 7, OracleLinux 7, Scientific 7, Ubuntu 18.04 and 20.04, SLES 12.
- Added: RedHat 9 and 10, OracleLinux 8 and 9, AlmaLinux 9, Rocky 9, Ubuntu 22.04, 24.04 and 26.04.
- Retained: RedHat 8, AlmaLinux 8, Rocky 8, SLES 15.
- The CI test matrix now covers Puppet 8 and Puppet 9 (Ruby 4.0.7), plus the latest PE and the previous PE release. [#130](https://github.com/puppetlabs/puppetlabs-pe_databases/pull/130) ([klab-systems](https://github.com/klab-systems))
- Updated to PDK 4.0.1 templates, including gem installation from Puppet Core. [#130](https://github.com/puppetlabs/puppetlabs-pe_databases/pull/130) ([klab-systems](https://github.com/klab-systems))
- Acceptance tests use SSH keepalive and larger VMs, and work around SLES 15 provisioning issues. [#132](https://github.com/puppetlabs/puppetlabs-pe_databases/pull/132) ([isaac-jha](https://github.com/isaac-jha))
- Replaced the unmaintained `auto_release` workflow with the shared `release_prep` and `release` workflows. [#135](https://github.com/puppetlabs/puppetlabs-pe_databases/pull/135) ([klab-systems](https://github.com/klab-systems))
- `pe_databases::collect`: `command`, `on_cal` and `tables` are now `Optional` so that their `undef` defaults are valid types. [#130](https://github.com/puppetlabs/puppetlabs-pe_databases/pull/130) ([klab-systems](https://github.com/klab-systems))
- \(PE-47317\) pe_databases: stop pg_repack jobs from running away [#133](https://github.com/puppetlabs/puppetlabs-pe_databases/pull/133) ([coreymbe](https://github.com/coreymbe))

---

### pe_status_check 4.6.1

📅 Latest release: 2026-11-10 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/pe_status_check))

This release uses TCP-only `ss` and inode matching for the S0041 and S0042 checks.

- \(PE-47146\) Use TCP-only ss and inode matching for S0041/S0042 [#254](https://github.com/puppetlabs/puppetlabs-pe_status_check/pull/254) ([beechtom](https://github.com/beechtom))

---

### peadm 3.41.0

📅 Latest release: 2026-11-23 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/peadm))

This release adds support for PE 2023.8.14, 2025.12.2 and 2026.0.2, and extends `peadm::migrate` and recovery backups, alongside a long list of install, upgrade and test-coverage fixes.

Includes monthly releases: 3.41.0 (2026-11-23), 3.40.0 (2026-11-05), 3.39.0 (2026-11-03).

- Adding support for PE 2023.8.14, 2025.12.2, and 2026.0.2 [#762](https://github.com/puppetlabs/puppetlabs-peadm/pull/762) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-47680) Decide which failures may end a run with warnings [#756](https://github.com/puppetlabs/puppetlabs-peadm/pull/756) ([mehul-jain1](https://github.com/mehul-jain1))
- (PE-47661) Add download_mode and installer sources to peadm::migrate [#753](https://github.com/puppetlabs/puppetlabs-peadm/pull/753) ([amitkarsale](https://github.com/amitkarsale))
- (PE-48201) Stop read_file running its path as code or printing broken JSON [#760](https://github.com/puppetlabs/puppetlabs-peadm/pull/760) ([amitkarsale](https://github.com/amitkarsale))
- (PE-47521) Make code_manager fail when file-sync or cache-flush calls fail [#759](https://github.com/puppetlabs/puppetlabs-peadm/pull/759) ([mehul-jain1](https://github.com/mehul-jain1))
- (PE-48037) Use bigger VM for FIPS 2023.8.13 standard-with-dr [#758](https://github.com/puppetlabs/puppetlabs-peadm/pull/758) ([Jade2153](https://github.com/Jade2153))
- (PE-47662) Carry the PE license to the new primary in peadm::migrate [#757](https://github.com/puppetlabs/puppetlabs-peadm/pull/757) ([Jade2153](https://github.com/Jade2153))
- (PE-47864) Assert the migrated primary's certificate is registered and not revoked [#738](https://github.com/puppetlabs/puppetlabs-peadm/pull/738) ([jonathannewman](https://github.com/jonathannewman))
- (PE-47489) Back up and restore service secret keys in recovery backups [#733](https://github.com/puppetlabs/puppetlabs-peadm/pull/733) ([amitkarsale](https://github.com/amitkarsale))
- (PE-47488) Count status per node so DR replicas can't mask primary failures [#732](https://github.com/puppetlabs/puppetlabs-peadm/pull/732) ([amitkarsale](https://github.com/amitkarsale))
- Adding support for PE 2023.8.13, 2025.12.1, and 2026.0.1 [#752](https://github.com/puppetlabs/puppetlabs-peadm/pull/752) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- Adding support for PE 2023.8.12, 2025.12.0, and 2026.0.0 [#718](https://github.com/puppetlabs/puppetlabs-peadm/pull/718) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-46104) Add peadm task to list all compiler ICAs and their state [#709](https://github.com/puppetlabs/puppetlabs-peadm/pull/709) ([coreymbe](https://github.com/coreymbe))
- (PE-47384) Keep console databases on the primary for extra-large installs [#730](https://github.com/puppetlabs/puppetlabs-peadm/pull/730) ([mehul-jain1](https://github.com/mehul-jain1))
- (PE-47200) Re-assert PE Infrastructure Agent classification at upgrade finalize [#728](https://github.com/puppetlabs/puppetlabs-peadm/pull/728) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-46879) Fix 3 real bugs surfaced by PEADM coverage work [#726](https://github.com/puppetlabs/puppetlabs-peadm/pull/726) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-47009) Fail fast on permanent rbac_token failures in install and restore [#725](https://github.com/puppetlabs/puppetlabs-peadm/pull/725) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-47024) Fix stale 2023.5.0 version fallback in test-backup-restore.yaml [#723](https://github.com/puppetlabs/puppetlabs-peadm/pull/723) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-46917) Widen rbac_token retry margin and sanitize logged error text [#719](https://github.com/puppetlabs/puppetlabs-peadm/pull/719) ([Jade2153](https://github.com/Jade2153))
- (PE-46870) Fix pe_installer_dir to strip bare .tar, not just .tar.gz [#713](https://github.com/puppetlabs/puppetlabs-peadm/pull/713) ([Jade2153](https://github.com/Jade2153))
- (PE-46689) Retry rbac_token in subplans::install after the puppetdb bounce [#705](https://github.com/puppetlabs/puppetlabs-peadm/pull/705) ([jonathannewman](https://github.com/jonathannewman))
- (PE-46685) Fix ca_storage_import probe to resolve through Bolt's modulepath [#704](https://github.com/puppetlabs/puppetlabs-peadm/pull/704) ([jonathannewman](https://github.com/jonathannewman))
- (PE-46576) Set database_host for primary on split-DB installs [#700](https://github.com/puppetlabs/puppetlabs-peadm/pull/700) ([Jade2153](https://github.com/Jade2153))
- (PE-43987) Preserve availability group identity in convert after a role swap [#684](https://github.com/puppetlabs/puppetlabs-peadm/pull/684) ([Jade2153](https://github.com/Jade2153))
- fix url to AL2023 installer [#683](https://github.com/puppetlabs/puppetlabs-peadm/pull/683) ([vchepkov](https://github.com/vchepkov))
- (PE-44017) Update PE Master rules before compilers' first Puppet run in convert [#682](https://github.com/puppetlabs/puppetlabs-peadm/pull/682) ([Jade2153](https://github.com/Jade2153))
- (PE-42816) Mitigate provision_replica race on XL+DR installs [#681](https://github.com/puppetlabs/puppetlabs-peadm/pull/681) ([Jade2153](https://github.com/Jade2153))
- (PE-43373) Give a targeted error for malformed pe_installer_source tarball names [#680](https://github.com/puppetlabs/puppetlabs-peadm/pull/680) ([Jade2153](https://github.com/Jade2153))
- (PE-46877) Add unit specs for 6 remaining untested PEADM tasks [#729](https://github.com/puppetlabs/puppetlabs-peadm/pull/729) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-44999) Verify replica PostgreSQL host in verify_replica for extra-large-with-dr [#727](https://github.com/puppetlabs/puppetlabs-peadm/pull/727) ([Jade2153](https://github.com/Jade2153))
- Fix stale forge token in Puppet 9 / Ruby 4.0 experimental spec job [#722](https://github.com/puppetlabs/puppetlabs-peadm/pull/722) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-47082) Exclude '$' from install_test_cluster's random console password [#721](https://github.com/puppetlabs/puppetlabs-peadm/pull/721) ([Jade2153](https://github.com/Jade2153))
- (PE-46918) Forward compiler_pool_address through install_test_cluster [#720](https://github.com/puppetlabs/puppetlabs-peadm/pull/720) ([Jade2153](https://github.com/Jade2153))
- (PE-46429) Clean disk cache before PE migration tests to fix classifier-api race [#712](https://github.com/puppetlabs/puppetlabs-peadm/pull/712) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-46427) tasks/sign_csr.rb: SigningError has no Exception superclass, making its retry loop dead code [#711](https://github.com/puppetlabs/puppetlabs-peadm/pull/711) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-44793) Note CA-proxy mode and opt-in ICA promotion in add_compilers output [#707](https://github.com/puppetlabs/puppetlabs-peadm/pull/707) ([Jade2153](https://github.com/Jade2153))
- (PE-46426) PEADM test coverage: SimpleCov line coverage follow-up [#701](https://github.com/puppetlabs/puppetlabs-peadm/pull/701) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-45737) PEADM test coverage: close remaining gaps toward 90% [#697](https://github.com/puppetlabs/puppetlabs-peadm/pull/697) ([CharithaDunuwille](https://github.com/CharithaDunuwille))
- (PE-45655) Wire up SimpleCov and add DR/XL spec coverage to configure.pp [#689](https://github.com/puppetlabs/puppetlabs-peadm/pull/689) ([CharithaDunuwille](https://github.com/CharithaDunuwille))

---

### postgresql 10.9.0

📅 Latest release: 2026-11-25 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/postgresql))

This release adds Ubuntu 26.04 support.

- feat: add support ubuntu26.04 [#1688](https://github.com/puppetlabs/puppetlabs-postgresql/pull/1688) ([Tonguechaude](https://github.com/Tonguechaude))

---

### puppet_agent 4.29.0

📅 Latest release: 2026-11-11 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/puppet_agent))

This release adds `puppetcore9` install support, marks the module compatible with Puppet 9, allows stdlib 10.x, and removes macOS 11, 12 and 13 support.

- (PA-7783) Recognize Raspbian as a Debian platform in install task [#855](https://github.com/puppetlabs/puppetlabs-puppet_agent/pull/855) ([span786](https://github.com/span786))
- Add puppetcore9 install support [#850](https://github.com/puppetlabs/puppetlabs-puppet_agent/pull/850) ([cthorn42](https://github.com/cthorn42))
- (PA-8337) Mark module compatible with puppet9 [#849](https://github.com/puppetlabs/puppetlabs-puppet_agent/pull/849) ([mhashizume](https://github.com/mhashizume))
- (PA-8275) Add ubuntu-26-aarch64 support to install task [#841](https://github.com/puppetlabs/puppetlabs-puppet_agent/pull/841) ([shubhamshinde360](https://github.com/shubhamshinde360))
- (MODULES-11840) Allow puppetlabs/stdlib 10.x [#839](https://github.com/puppetlabs/puppetlabs-puppet_agent/pull/839) ([imaqsood](https://github.com/imaqsood))
- (PA-9471) Use the AIX 7.2 package for puppet8 and later collections [#858](https://github.com/puppetlabs/puppetlabs-puppet_agent/pull/858) ([cthorn42](https://github.com/cthorn42))
- (PA-8924) Remove macOS 11, 12, and 13 support [#842](https://github.com/puppetlabs/puppetlabs-puppet_agent/pull/842) ([mhashizume](https://github.com/mhashizume))

---

### pwshlib 2.1.2

📅 Latest release: 2026-11-30 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/pwshlib))

This release speeds up DSC calls and fixes how embedded CIM instances and empty strings are compared.

- Speed up DSC calls: pipe drain, environment reset, Test first in resource mode [#400](https://github.com/puppetlabs/ruby-pwsh/pull/400) ([Clebam](https://github.com/Clebam))
- fix: ignore unmanaged fields when comparing embedded CIM instances [#397](https://github.com/puppetlabs/ruby-pwsh/pull/397) ([Clebam](https://github.com/Clebam))
- fix: allow empty string comparison [#384](https://github.com/puppetlabs/ruby-pwsh/pull/384) ([Clebam](https://github.com/Clebam))

---

### stdlib 10.2.0

📅 Latest release: 2026-11-25 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/stdlib))

This release adds Ubuntu 26.04 support and makes `pw_hash` check the requested algorithm instead of MD5.

- feat: add support for ubuntu2604 [#1484](https://github.com/puppetlabs/puppetlabs-stdlib/pull/1484) ([Tonguechaude](https://github.com/Tonguechaude))
- (maint) Check the requested algorithm in pw_hash instead of MD5 [#1505](https://github.com/puppetlabs/puppetlabs-stdlib/pull/1505) ([span786](https://github.com/span786))

---

### yaml 0.3.1

📅 Latest release: 2026-11-16 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/yaml))

This release removes a duplicate `description` entry from metadata.json.

- Remove duplicate 'description' in metadata.json [#13](https://github.com/puppetlabs/puppetlabs-yaml/pull/13) ([gavindidrichsen](https://github.com/gavindidrichsen))

## Until Next Time!

That closes out November 2026. If you run Continuous Delivery for Puppet Enterprise, the credentials fix in 5.19.1 deserves the closest look, since upgrading does not clean up passwords already in your logs. mysql 18.0.0 and pe_databases 5.0.0 are the other upgrades to test before you roll them out, and it is worth a quick check for `apt_key` usage now that apt has deprecated it.

If you have feedback on the roundup format or want a deeper look at a specific module area, the Perforce Community Slack is still the best place to continue the conversation.

The next roundup will pick up with December 2026 releases.

## 🤖 AI Disclosure

This roundup is produced by a mostly-automated pipeline, with some AI sprinkled in for orchestration and enrichment (or 'Combobulating' and 'Finagling'), followed by a human review (that would be me) before publishing.

The automation is an [open-source project](https://github.com/jst-cyr/puppetlabs-modules-roundup-writer) with deterministic python scripts to crawl the Forge and determine which `puppetlabs` modules were released during a specific month (and catching when a module gets more than one release in a month). By combining a template, automation scripts, and some AI orchestration the content all gets pulled together for a structured markdown document. I then jump in to double-check the content and update any wording that seems repetitive or irrelevant (and sometimes I need to add some extra context that isn't in the changelog notes).

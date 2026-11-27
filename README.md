# Puppetlabs Modules Roundup Writer
This repository helps automate some of the writing for the Puppetlabs module roundups posts.

Each post highlights the module releases of the last month, providing an overview of the changes that happened in each module.

## Templates

Post templates live in [templates/](templates/):

- [templates/monthly-roundup.md](templates/monthly-roundup.md) is the base input for each month's Puppetlabs Modules Roundup.
- [templates/new-modules-roundup.md](templates/new-modules-roundup.md) is a first-pass template for the planned community "New Modules on Puppet Forge" article (see its [spec](docs/specs/new-modules-roundup.md)).

## Published posts

Finished posts are tracked in [posts/](posts/), one folder per article type: `posts/puppetlabs-modules-roundup/` for the monthly roundup and `posts/new-modules-on-puppet-forge/` for the "New Modules on Puppet Forge" article.

## Documentation

- [docs/quickstart.md](docs/quickstart.md) walks through the roundup pipeline stage by stage.
- [docs/specs/](docs/specs/) holds feature design specs. [docs/README.md](docs/README.md) explains the layout and spec conventions.

## Agent Instructions (LLM)

See [AGENTS.md](AGENTS.md) for agent-specific instructions on generating monthly roundup posts.

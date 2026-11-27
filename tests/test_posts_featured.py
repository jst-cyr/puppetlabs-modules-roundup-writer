"""posts_featured: which modules earlier new-modules posts already featured."""

from lib import posts_featured

POST_A = """# New Modules on Puppet Forge - January 2026

### alice/widget 1.0.0

[Alice](https://forge.puppet.com/modules/alice) [View on the Forge](https://forge.puppet.com/modules/alice/widget)

Published earlier: A catch-up entry.

### bob/gadget 0.2.0

[View on the Forge](https://forge.puppet.com/modules/bob/gadget)
"""

POST_B = """# New Modules on Puppet Forge - February 2026

**[carol/spotlit](https://forge.puppet.com/modules/carol/spotlit)** by [Carol](https://forge.puppet.com/modules/carol)

Prose mention of dave/prose_only and of https://forge.puppet.com/modules/erin/bare_url_in_prose in a sentence.
A link to a sub-page counts as a module link: [readme](https://forge.puppet.com/modules/frank/subpage/readme).
Autolink: <https://forge.puppet.com/modules/gina/autolinked>

<!-- [hidden](https://forge.puppet.com/modules/hank/in_a_comment) -->
"""
JAN = "2026-01 January 2026 New Modules on Puppet Forge.md"
FEB = "2026-02 February 2026 New Modules on Puppet Forge.md"


def write_posts(tmp_path):
    (tmp_path / JAN).write_text(POST_A, encoding="utf-8")
    (tmp_path / FEB).write_text(POST_B, encoding="utf-8")
    return tmp_path


def test_module_links_count_in_blocks_catch_ups_spotlights_sub_pages_and_autolinks_but_prose_and_comments_do_not(tmp_path):
    featured = posts_featured.build_featured_set(write_posts(tmp_path))
    assert {"alice-widget", "bob-gadget", "carol-spotlit", "frank-subpage", "gina-autolinked"} <= featured
    assert not featured & {"dave-prose_only", "erin-bare_url_in_prose", "hank-in_a_comment", "alice", "carol", "bob"}


def test_the_current_post_can_be_excluded_as_a_path_or_a_string(tmp_path):
    write_posts(tmp_path)
    without_feb = posts_featured.build_featured_set(tmp_path, exclude_post=tmp_path / FEB)
    assert "alice-widget" in without_feb and "carol-spotlit" not in without_feb
    without_jan = posts_featured.build_featured_set(str(tmp_path), exclude_post=str(tmp_path / JAN))
    assert "alice-widget" not in without_jan and "carol-spotlit" in without_jan


def test_roundup_posts_are_not_read_and_a_missing_directory_gives_an_empty_set(tmp_path):
    (tmp_path / "2026-01 January 2026 Puppetlabs Modules Roundup.md").write_text(
        "[stdlib](https://forge.puppet.com/modules/puppetlabs/stdlib)", encoding="utf-8")
    assert posts_featured.build_featured_set(tmp_path) == set()
    assert posts_featured.build_featured_set(tmp_path / "nope") == set()


def test_the_index_names_every_post_that_features_a_module_and_slugs_are_lowercased_and_deduplicated(tmp_path):
    write_posts(tmp_path)
    march = "2026-03 March 2026 New Modules on Puppet Forge.md"
    (tmp_path / march).write_text("[again](https://forge.puppet.com/modules/alice/widget)", encoding="utf-8")
    assert posts_featured.build_featured_index(tmp_path)["alice-widget"] == [JAN, march]
    text = "[a](https://forge.puppet.com/modules/Alice/Widget) [b](https://forge.puppet.com/modules/alice/widget)"
    assert posts_featured.extract_module_slugs(text) == ["alice-widget"]

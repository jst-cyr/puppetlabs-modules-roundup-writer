"""posts_featured: which modules earlier new-modules posts already featured."""

import pytest

from helpers import new_modules_posts
from lib import posts_attribution_cache, posts_featured, posts_layout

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
    """Write the two posts into the new-modules folder of a posts root (tmp_path) and return the root."""
    folder = new_modules_posts(tmp_path)
    (folder / JAN).write_text(POST_A, encoding="utf-8")
    (folder / FEB).write_text(POST_B, encoding="utf-8")
    return tmp_path


def test_module_links_count_in_blocks_catch_ups_spotlights_sub_pages_and_autolinks_but_prose_and_comments_do_not(tmp_path):
    featured = posts_featured.build_featured_set(write_posts(tmp_path))
    assert {"alice-widget", "bob-gadget", "carol-spotlit", "frank-subpage", "gina-autolinked"} <= featured
    assert not featured & {"dave-prose_only", "erin-bare_url_in_prose", "hank-in_a_comment", "alice", "carol", "bob"}


def test_the_current_post_can_be_excluded_as_a_path_or_a_string(tmp_path):
    write_posts(tmp_path)
    without_feb = posts_featured.build_featured_set(tmp_path, exclude_post=new_modules_posts(tmp_path) / FEB)
    assert "alice-widget" in without_feb and "carol-spotlit" not in without_feb
    without_jan = posts_featured.build_featured_set(str(tmp_path), exclude_post=str(new_modules_posts(tmp_path) / JAN))
    assert "alice-widget" not in without_jan and "carol-spotlit" in without_jan


def test_each_reader_reads_only_its_own_article_folder_and_a_missing_folder_is_an_error(tmp_path):
    roundup = "2026-01 January 2026 Puppetlabs Modules Roundup.md"
    credited = "[#7](https://github.com/o/r/pull/7) ([alice](https://github.com/alice))"
    link = "[stdlib](https://forge.puppet.com/modules/puppetlabs/stdlib)"
    roundup_dir = posts_layout.roundup_posts_dir(tmp_path)
    roundup_dir.mkdir(parents=True)
    (roundup_dir / roundup).write_text(f"{link} {credited}", encoding="utf-8")
    (tmp_path / roundup).write_text(link, encoding="utf-8")           # loose in posts/: read by nobody
    (tmp_path / JAN).write_text(POST_A, encoding="utf-8")             # likewise, there is no flat-layout fallback
    with pytest.raises(posts_layout.PostsFolderError, match="new-modules-on-puppet-forge"):
        posts_featured.build_featured_set(tmp_path)                   # no new-modules folder yet
    new_modules_posts(tmp_path)
    assert posts_featured.build_featured_set(tmp_path) == set()      # the roundup's Forge link is not a feature
    assert posts_attribution_cache.build_pr_author_cache(tmp_path) == {"https://github.com/o/r/pull/7": "alice"}
    with pytest.raises(posts_layout.PostsFolderError, match="puppetlabs-modules-roundup"):
        posts_attribution_cache.build_pr_author_cache(tmp_path / "nope")


def test_the_index_names_every_post_that_features_a_module_and_slugs_are_lowercased_and_deduplicated(tmp_path):
    write_posts(tmp_path)
    march = "2026-03 March 2026 New Modules on Puppet Forge.md"
    (new_modules_posts(tmp_path) / march).write_text("[again](https://forge.puppet.com/modules/alice/widget)", encoding="utf-8")
    assert posts_featured.build_featured_index(tmp_path)["alice-widget"] == [JAN, march]
    text = "[a](https://forge.puppet.com/modules/Alice/Widget) [b](https://forge.puppet.com/modules/alice/widget)"
    assert posts_featured.extract_module_slugs(text) == ["alice-widget"]


def test_the_featured_set_comes_from_file_names_and_links_so_any_post_title_counts(tmp_path):
    folder = new_modules_posts(tmp_path)
    link = "[View on the Forge](https://forge.puppet.com/modules/{}/{})"
    titles = {
        "2026-01 January 2026 New Modules on Puppet Forge.md": "# New Modules on Puppet Forge – January 2026",
        "2026-02 February 2026 New Modules on Puppet Forge.md": "# New Open Source Modules on Puppet Forge – February 2026",
        "2026-03 March 2026 New Modules on Puppet Forge.md": "# New Open Source Modules on Puppet Forge – January to March 2026",
    }
    for index, (name, title) in enumerate(titles.items()):
        (folder / name).write_text(f"{title}\n\n**Tags:** #puppet\n\n### owner{index}/mod\n\n{link.format(f'owner{index}', 'mod')}\n",
                                   encoding="utf-8")
    (folder / "2026-04 April 2026 Something Else.md").write_text(link.format("ignored", "mod"), encoding="utf-8")
    assert posts_featured.build_featured_set(tmp_path) == {"owner0-mod", "owner1-mod", "owner2-mod"}
    assert posts_featured.build_featured_index(tmp_path)["owner1-mod"] == ["2026-02 February 2026 New Modules on Puppet Forge.md"]

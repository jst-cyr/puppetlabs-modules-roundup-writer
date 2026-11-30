"""Hostile Forge metadata must not reach the published Markdown.

The attacker is anyone who can publish a module that passes the filters: they control metadata.source, the
owner's display name, operating-system names and version ranges. The strings live in
tests/data/hostile_strings.yaml; everything here is synthetic and offline.
"""

import pytest

import new_modules_discover as ndisc
import new_modules_generate as ngen
from helpers import (CFG, NOV, TEMPLATE, TWO, FakeForge, content_errors, corpus, discovery_for, entry, failures, generate, hostile,
                     make_content, make_module, post_for, release)
from lib import new_module_safety as safety

CORPUS = corpus()
SOURCE = "https://github.com/mallory/trap"


def external_links(post):
    """Non-Forge link targets in the module list (the template's own header and footer links are excluded)."""
    return [t for t in ngen.link_targets(ngen._list_section(post)) if not t.startswith("https://forge.puppet.com")]


def test_source_urls_must_be_plain_http_urls_with_no_way_to_close_or_open_markup():
    for source in CORPUS["source_urls_reject"]:
        assert safety.safe_url(source) is None, source
    for source in CORPUS["source_urls_accept"]:
        assert safety.safe_url(source) == source, source


def test_a_hostile_source_url_is_dropped_and_never_reaches_the_post(tmp_path):
    for source in CORPUS["source_urls_reject"]:
        record = discovery_for(hostile(source=source))["modules"][0]
        assert record["decision"] == "exclude" and record["rule_hits"][0]["rule"] == "Q3_no_source", source   # no usable link
        discovery = discovery_for(hostile(source=source, project_page=SOURCE))      # a clean project page takes over
        record = discovery["modules"][0]
        assert record["decision"] == "include" and record["source_url"] == SOURCE, source
        post = post_for(discovery)
        assert not any(bad in post for bad in ("phish.example", "evil.example", "<img")), source
        assert f"[Source]({SOURCE})" in post, source
        assert "[View on the Forge]" in post and failures(post, discovery, tmp_path) == [], source


def test_a_display_name_is_escaped_text_and_never_a_link_a_tag_a_heading_or_a_token(tmp_path):
    for name in CORPUS["display_names_hostile"]:
        discovery = discovery_for(hostile(source=SOURCE), users={"mallory": {"display_name": name}})
        post = post_for(discovery, spotlights=[{"slug": "mallory-trap", "title": "T", "write_up": "W."}])
        assert failures(post, discovery, tmp_path) == [], name
        assert external_links(post) == [SOURCE], name
        assert not safety.has_html_tag(post) and "{%" not in post and "\n## Hi" not in post, name
        assert "phish.example" not in post and "{{" not in post.replace("\\{\\{", ""), name
    discovery = discovery_for(hostile(), users={"mallory": {"display_name": "Alice](x) and [y"}})
    assert "[Alice\\]\\(x\\) and \\[y](https://forge.puppet.com/modules/mallory)" in post_for(discovery)
    discovery = discovery_for(hostile(), users={"mallory": {"display_name": "Alice](https://phish.example) and [x"}})
    assert "\U0001F464 [mallory](https://forge.puppet.com/modules/mallory)" in post_for(discovery)   # URL: username


def test_ordinary_display_names_stay_readable_and_an_empty_one_uses_the_username():
    for name in CORPUS["display_names_ordinary"]:
        assert safety.md_escape(safety.safe_author_name(name, "user")) == name
    assert safety.safe_author_name("  \n\t ", "user") == "user" and safety.safe_author_name("", "user") == "user"


def test_a_publisher_name_cannot_smuggle_a_liquid_marker():
    for name in ("Al{%ice%}", "{{%%}}", "{%{% x %}%}", "%}{%", "Al{{%%ice"):
        escaped = safety.md_escape(name)
        assert "{%" not in escaped and "%}" not in escaped, (name, escaped)
    assert safety.md_escape("Alice {% user x %} Smith") == "Alice user x Smith"


def test_operating_system_names_and_version_ranges_are_checked_and_hostile_ones_dropped(tmp_path):
    for name in CORPUS["os_names_reject"]:
        assert safety.safe_os_name(name) is None, name
    for name in CORPUS["os_names_accept"]:
        assert safety.safe_os_name(name) == name
    for value in CORPUS["version_ranges_reject"]:
        assert safety.safe_version_requirement(value) is None, value
    for value in CORPUS["version_ranges_accept"]:
        assert safety.safe_version_requirement(value) == value
    module = hostile(operatingsystems=["Debian", "Ubuntu](https://phish.example)", "<img src=x>"],
                     requirements=[{"name": "puppet", "version_requirement": ">= 7 [x](https://phish.example)"}])
    discovery = discovery_for(module)
    assert discovery["modules"][0]["puppet_requirement"] is None
    post = post_for(discovery)
    assert "phish.example" not in post and "<img" not in post and "\U0001F9E9 Supports: Debian" in post
    assert failures(post, discovery, tmp_path) == []


def test_the_generator_rechecks_every_hand_edited_discovery_value():
    def edited(**changes):
        discovery = discovery_for(hostile())
        discovery["modules"][0].update(changes)
        return discovery

    assert "phish.example" not in post_for(edited(source_url="https://github.com/x/y) and [x](https://phish.example"))
    assert "phish.example" not in post_for(edited(author_name="x](https://phish.example/login) [y"))
    post = post_for(edited(operatingsystems=["Debian](https://phish.example)"], puppet_requirement="<img src=x>"))
    assert "phish.example" not in post and "<img" not in post
    post = post_for(edited(window_version="1.0.0 <img src=x>"))
    assert "<img" not in post and "### mallory/trap unknown" in post
    with pytest.raises(ngen.GenerationError, match="first_release_date"):
        post_for(edited(first_release_date="2026-11-05 [x](https://phish.example)"))
    with pytest.raises(ngen.GenerationError, match="unexpected characters"):
        post_for(edited(owner="mallory](https://phish.example"))


def test_discovery_skips_a_module_whose_owner_or_name_is_not_a_plain_identifier():
    odd = make_module(owner="mallory", name="trap", releases=[release("1.0.0", "2026-11-05")])
    odd["name"] = "trap](https://phish.example"
    result = ndisc.run_discovery(FakeForge([odd]), CFG, NOV, {}, progress=lambda m: None)
    assert result.records == [] and any("unexpected characters" in w for w in result.warnings)


def test_placeholder_tokens_in_untrusted_values_or_text_are_never_expanded():
    assert ngen._fill("{{A}} {{B}}", {"A": "{{B}}", "B": "x"}) == "{{B}} x"
    assert ngen._fill("{{A}} {{MISSING}}", {"A": "1"}) == "1 {{MISSING}}"
    discovery = discovery_for(hostile())
    token_text = "Uses {{FORGE_URL_1}} here. Really."
    assert any("U+007B" in e for e in content_errors(entry(description=token_text)))
    for content in ({"modules": [{"slug": "mallory-trap", "description": token_text}]},
                    {"modules": [{"slug": "mallory-trap", "description": TWO, "highlights": ["Look at {{FORGE_URL_1}}"]}]}):
        with pytest.raises(ngen.GenerationError, match="unfilled placeholder"):
            ngen.generate_post(TEMPLATE, discovery, content, "November", 2026)


def test_the_requirement_is_always_labelled_and_never_printed_as_the_bare_word(tmp_path):
    labels = {"puppet": "Puppet Core"}
    for name in ("puppet", "Puppet", "PUPPET", "pUpPeT", None):
        module = {"puppet_requirement": ">= 7", "kind": "debut", **({"puppet_requirement_name": name} if name else {})}
        assert ngen.facts_line(module, labels) == "Puppet Core >= 7", name
    assert ngen.facts_line({"puppet_requirement": ">= 7", "puppet_requirement_name": "Puppet", "kind": "debut"}, {}) \
        == "Declared requirement >= 7"                                  # no labels configured: never the raw name
    assert ngen.facts_line({"puppet_requirement": ">= 1", "puppet_requirement_name": "some-other-tool",
                            "kind": "debut"}, labels) == "Declared requirement >= 1"
    assert ngen.requirement_label("puppet", {"Puppet": "Puppet Core"}) == "Puppet Core"
    module = hostile(requirements=[{"name": "Puppet", "version_requirement": ">= 7"}], operatingsystems=["Debian"])
    discovery = discovery_for(module)
    assert discovery["modules"][0]["puppet_requirement_name"] == "puppet"       # recorded lowercased
    post = generate(discovery)
    assert "\U0001F9E9 Supports: Debian \u00b7 Puppet Core >= 7" in post and failures(post, discovery, tmp_path) == []


def test_a_version_range_with_no_space_after_the_less_than_sign_is_spaced_and_the_post_still_validates(tmp_path):
    assert safety.safe_version_requirement(">=7.0.0 <9.0.0") == ">=7.0.0 < 9.0.0"
    assert safety.safe_version_requirement(">= 7.0.0 < 9.0.0") == ">= 7.0.0 < 9.0.0"      # spaced ranges are unchanged
    assert safety.safe_version_requirement("<=9") == "<=9" and safety.safe_version_requirement("<a>") is None
    discovery = discovery_for(hostile(requirements=[{"name": "puppet", "version_requirement": ">=7.0.0 <9.0.0"}]))
    post = generate(discovery)
    assert "Puppet Core >=7.0.0 < 9.0.0" in post.replace(chr(92) + "<", "<") and failures(post, discovery, tmp_path) == []

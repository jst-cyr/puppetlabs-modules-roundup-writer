"""Core pure behaviour of the older roundup libraries (scripts/lib): changelog parsing, release sources,
external-docs parsing, contributor classification, date ranges and the posts attribution cache.

Offline. Every changelog, page and handle below is invented; only config/release_notes_sources.yaml is real.
"""

from datetime import date
from pathlib import Path

import pytest
import requests
import yaml

from lib import (changelog_parse, contributor_classification, date_utils, external_docs, posts_attribution_cache,
                 posts_layout, release_sources)
from roundup_fixtures import FakeResponse, FakeSession

ROOT = Path(__file__).resolve().parent.parent
PR = "https://github.com/o/r/pull/12"
CREDITED = f"Add support for foo [#12]({PR}) ([octocat](https://github.com/octocat))"


# --- changelog_parse ----------------------------------------------------------------------------------

CHANGELOG = f"""# Changelog

## [v3.0.0](https://github.com/o/r/tree/v3.0.0) (2026-03-20)

### Added
- {CREDITED}
- Second change for the module
  that wraps onto a second line
- Fix
- Version 3 notes are elsewhere
  - nested detail line stays attached

## Unreleased

- Something not yet released here

## 2.0.0
- Dateless release bullet here

## [v1.0.0] - 2026-02-01
- Old bullet from february
"""


def test_release_sections_come_from_version_headings_newest_first_and_dateless_last():
    sections = changelog_parse.extract_release_sections(CHANGELOG)
    assert [(s["version"], s["release_date"]) for s in sections] == [
        ("3.0.0", "2026-03-20"), ("1.0.0", "2026-02-01"), ("2.0.0", "")]           # "Unreleased" has no version: dropped
    assert sections[0]["bullets"] == [                                             # "Fix" is too short; "Version ..." is noise
        CREDITED, "Second change for the module that wraps onto a second line", "nested detail line stays attached"]

    flat = changelog_parse.extract_release_sections(CHANGELOG, top_level_only=True)[0]["bullets"]
    assert len(flat) == 2                                                          # the nested line folds into its parent
    shouted = changelog_parse.extract_release_sections(CHANGELOG, bullet_transform=str.upper)[1]["bullets"]
    assert shouted == ["OLD BULLET FROM FEBRUARY"]


@pytest.mark.parametrize("text, expected", [
    ("  Fix   the   spacing  here ", "Fix the spacing here"),
    ("Short", ""),                                                                 # under 8 characters
    ("Version 5 is out now", ""),
])
def test_clean_text_normalises_or_drops_a_bullet(text, expected):
    assert changelog_parse.clean_text(text) == expected


def test_dedupe_and_limit_ignores_case_keeps_order_and_caps():
    assert changelog_parse.dedupe_and_limit(["B one", "a two", "b ONE", "c three", "d four"], limit=3) == ["B one", "a two", "c three"]


def test_range_filter_is_inclusive_and_skips_dateless_or_malformed_sections():
    sections = [{"version": v, "release_date": d} for v, d in [
        ("1", "2026-02-28"), ("2", "2026-03-01"), ("3", "2026-03-31"), ("4", "2026-04-01"), ("5", ""), ("6", "garbage")]]
    kept = changelog_parse.filter_sections_by_range(sections, date(2026, 3, 1), date(2026, 3, 31))
    assert [s["version"] for s in kept] == ["2", "3"]
    assert changelog_parse.filter_sections_by_range(sections, None, None) == sections


def github(status, login=None):
    data = {"user": {"login": login}} if login else {}
    return FakeSession({"api.github.com": FakeResponse(status, data=data)})


@pytest.mark.parametrize("session, expected_credit", [
    (github(200, "octocat"), " ([octocat](https://github.com/octocat))"),
    (github(404), ""),                                                             # unknown PR: bullet left alone
    (github(403), ""),                                                             # rate limited: left alone, no exception
    (FakeSession({"api.github.com": requests.exceptions.ConnectionError("down")}), ""),
])
def test_enrichment_adds_the_pr_author_only_when_the_lookup_succeeds(session, expected_credit):
    bullet = f"Add support for foo [#12]({PR})"
    assert changelog_parse.enrich_bullet_attribution(bullet, session, {}) == bullet + expected_credit


def test_enrichment_skips_credited_or_pr_less_bullets_and_asks_github_once_per_pr():
    session, cache = github(200, "octocat"), {}
    plain = f"Add support for foo [#12]({PR})"
    for untouched in (CREDITED, "A bullet that mentions no pull request at all"):
        assert changelog_parse.enrich_bullet_attribution(untouched, session, cache) == untouched
    assert session.calls == []
    for _ in range(3):
        changelog_parse.enrich_bullet_attribution(plain, session, cache)
    assert len(session.calls) == 1


# --- release_sources, with the real config -------------------------------------------------------------

@pytest.fixture(scope="module")
def sources_config():
    return yaml.safe_load((ROOT / "config" / "release_notes_sources.yaml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("module, version, expected", [
    ("sce_linux", "2.6.0", "https://help.puppet.com/sce/current/linux/scel_relnotes_260.htm"),
    ("sce_windows", "2.2.1", "https://help.puppet.com/sce/current/windows/scew_relnotes_v221.htm"),    # the configured 'v' prefix
    ("cd4peadm", "5.15.0", "https://help.puppet.com/cdpe/current/Content/UserGuide/CDPE/ReleaseNotes/cd_release_notes.htm#Version5150"),
    ("comply", "3.7.1", "https://help.puppet.com/scm/current/Content/UserGuide/SCM/Release_notes/release_notes.htm#SecurityComplianceManagement371"),
    ("sce_linux", "", ""),
])
def test_external_docs_urls_are_built_from_the_real_config(sources_config, module, version, expected):
    source = release_sources.get_release_notes_source(module, sources_config)
    assert source["source"] == "external_docs"
    assert release_sources.build_external_docs_url(module, version, source["config"]) == expected


def test_a_module_gets_forge_changelog_unless_configured_otherwise(sources_config):
    assert release_sources.get_release_notes_source("stdlib", sources_config) == {"source": "forge_changelog"}
    assert release_sources.get_release_notes_source("anything_new", sources_config) == {"source": "forge_changelog"}
    manual = {"manual_review": ["tricky"], "external_docs": {"tricky": {}}, "default_source": "forge_changelog"}
    assert release_sources.get_release_notes_source("tricky", manual) == {"source": "manual_review"}   # manual review wins


def test_external_docs_try_the_other_v_prefix_when_the_first_url_404s(sources_config):
    config = sources_config["external_docs"]["sce_linux"]
    first, second = release_sources.build_external_docs_url_candidates("2.9.0", config)
    assert first.endswith("scel_relnotes_290.htm") and second.endswith("scel_relnotes_v290.htm")
    assert len(release_sources.build_external_docs_url_candidates("5.1.0", sources_config["external_docs"]["cd4peadm"])) == 1

    session = FakeSession({"scel_relnotes_v290": FakeResponse(200, "<p>page</p>")})
    assert release_sources.fetch_external_docs_html(session, "2.9.0", config) == ("<p>page</p>", second)
    assert release_sources.fetch_external_docs_html(FakeSession(), "2.9.0", config) == (None, None)


# --- external_docs (MadCap Flare) ----------------------------------------------------------------------

MADCAP = """<html><div data-mc-content-body="True">
<h1>Release notes</h1>
<ul><li>Security Compliance Management 3.9.0</li></ul>
<h2 id="Version2100">Version 2.10.0</h2><p>Released 3 March 2026.</p>
<ul><li><p><b>New:</b> Added support for widgets</p></li><li>Fixed the gadget crash on startup</li><li>Top</li></ul>
<h2>Version 2.9.0</h2><p>Released 2 February 2026.</p>
<ul><li>Old thing that was fixed long ago</li></ul>
</div></html>"""
NEWEST = ["**New:** Added support for widgets", "Fixed the gadget crash on startup"]


def test_madcap_page_is_split_into_dated_version_sections_without_navigation_items():
    assert external_docs.extract_madcap_release_sections(MADCAP) == [
        {"version": "2.10.0", "release_date": "2026-03-03", "bullets": NEWEST},
        {"version": "2.9.0", "release_date": "2026-02-02", "bullets": ["Old thing that was fixed long ago"]}]
    assert external_docs.parse_madcap_flare(MADCAP, anchor="Version2100") == NEWEST


def test_madcap_version_scoping_finds_a_version_heading():
    assert external_docs.parse_madcap_flare(MADCAP, version="2.10.0") == NEWEST


def test_generic_external_docs_keep_main_list_items_deduped_and_drop_short_ones():
    html = "<li>outside the main element</li><main><li>Added a thing worth noting</li><li>Added a thing worth noting</li><li>short</li></main>"
    assert external_docs.parse_external_docs(html) == ["Added a thing worth noting"]


# --- contributor_classification -----------------------------------------------------------------------

def test_handles_classify_case_insensitively_and_unlisted_handles_are_unknown(tmp_path):
    config = tmp_path / "people.yaml"
    config.write_text("perforce:\n  - QuillFeather\ncommunity:\n  - octocat\nbots:\n  - Github-Actions\n", encoding="utf-8")
    perforce, community, bots = contributor_classification.load_classification(config)
    assert (perforce, community, bots) == ({"quillfeather"}, {"octocat"}, {"github-actions"})
    assert [contributor_classification.classify_handle(h, perforce, community, bots)
            for h in ("QUILLFEATHER", "OctoCat", "stranger", "GITHUB-ACTIONS")] == ["perforce", "community", "unknown", "bot"]
    config.write_text("", encoding="utf-8")
    assert contributor_classification.load_classification(config) == (set(), set(), set())


def test_the_old_internal_key_is_refused_rather_than_read_as_an_empty_list(tmp_path):
    config = tmp_path / "people.yaml"
    config.write_text("internal:\n  - QuillFeather\ncommunity:\n  - octocat\n", encoding="utf-8")
    with pytest.raises(ValueError, match="renamed 'perforce'"):
        contributor_classification.load_classification(config)


def test_the_committed_contributor_map_loads_and_has_no_overlap():
    perforce, community, bots = contributor_classification.load_classification(
        Path(__file__).resolve().parent.parent / "config" / "perforce_contributors.yaml")
    assert perforce and community and bots and not (perforce & community or perforce & bots or community & bots)


# --- date_utils ---------------------------------------------------------------------------------------

TODAY = date(2026, 8, 17)


@pytest.mark.parametrize("start, end, expected", [
    (None, None, (date(2026, 1, 1), TODAY)),
    ("2026-03-01", None, (date(2026, 3, 1), TODAY)),
    (None, "2026-02-01", (date(2026, 1, 1), date(2026, 2, 1))),
    ("2026-03-01", "2026-03-01", (date(2026, 3, 1), date(2026, 3, 1))),
])
def test_date_range_defaults_fill_in_the_missing_side(start, end, expected):
    assert date_utils.resolve_date_range(start, end, today=TODAY) == expected


@pytest.mark.parametrize("start, end", [("03/01/2026", None), ("2026-02-30", None), ("2026-04-01", "2026-03-01")])
def test_a_malformed_or_reversed_date_range_is_rejected(start, end):
    with pytest.raises(ValueError):
        date_utils.resolve_date_range(start, end, today=TODAY)


@pytest.mark.parametrize("stamp, expected", [
    ("2026-03-31 20:00:00 -0800", "2026-04-01T04:00:00+00:00"),                    # the Pacific evening is already next month in UTC
    ("2026-04-01 00:30:00 +0100", "2026-03-31T23:30:00+00:00"),
    ("2026-03-31T10:00:00Z", "2026-03-31T10:00:00+00:00"),
])
def test_forge_timestamps_are_read_as_utc(stamp, expected):
    assert date_utils.parse_forge_timestamp(stamp).isoformat() == expected


# --- posts_attribution_cache --------------------------------------------------------------------------

def test_the_attribution_cache_holds_only_credited_prs_and_needs_the_roundup_folder(tmp_path):
    folder = tmp_path / posts_layout.ROUNDUP_DIRNAME
    folder.mkdir()
    (folder / "a.md").write_text(
        f"- one [#1](https://github.com/o/r/pull/1) ([alice](https://github.com/alice))\n"
        f"- two [#2](https://github.com/o/r/pull/2) with no credit\n", encoding="utf-8")
    (folder / "b.md").write_text("- three [#3](https://github.com/o/r/pull/3) ([bob](https://github.com/bob))\n", encoding="utf-8")
    assert posts_attribution_cache.build_pr_author_cache(tmp_path) == {
        "https://github.com/o/r/pull/1": "alice", "https://github.com/o/r/pull/3": "bob"}
    with pytest.raises(posts_layout.PostsFolderError):
        posts_attribution_cache.build_pr_author_cache(tmp_path / "nowhere")

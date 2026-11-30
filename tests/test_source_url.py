"""derive_source_url: the one place a module's https Source link is worked out. Offline."""

import pytest

from helpers import debut, discover, make_module
from lib import new_module_filters as nmf
from lib import new_module_safety as safety
from lib import new_module_source_check as sc

CFG = nmf.normalize_config({})
REPO = "https://github.com/alice/widget"


def derive(**kwargs):
    return safety.derive_source_url(make_module(**kwargs))


def test_an_https_source_passes_through():
    assert derive(source=REPO) == REPO
    assert derive(source=REPO, project_page="https://example.org/other") == REPO       # source wins


@pytest.mark.parametrize("declared", [
    "git@github.com:alice/widget.git",
    "git@github.com:alice/widget",
    "github.com:alice/widget.git",
    "ssh://git@github.com/alice/widget.git",
    "ssh://git@github.com:22/alice/widget.git",
    "git://github.com/alice/widget.git",
    "git+https://github.com/alice/widget.git",
])
def test_ssh_and_git_addresses_become_https(declared):
    assert derive(source=declared) == REPO


def test_a_trailing_dot_git_and_slash_are_stripped():
    assert derive(source=REPO + ".git") == REPO
    assert derive(source=REPO + "/") == REPO
    assert derive(source=REPO + ".git/") == REPO


def test_project_page_is_the_fallback_when_the_source_is_unusable():
    assert derive(source="git@github.com:alice/widget.git", project_page="https://github.com/alice/other/") == REPO
    assert derive(source="javascript:alert(1)", project_page="https://github.com/alice/other/") == "https://github.com/alice/other"
    assert derive(source=None, project_page=REPO + "/") == REPO


def test_homepage_url_is_the_last_fallback():
    assert derive(source=None, homepage_url=REPO) == REPO
    assert derive(source="", project_page="not a url", homepage_url="git@github.com:alice/widget.git") == REPO


def test_an_http_url_is_used_only_when_nothing_gives_https():
    assert derive(source="http://example.org/a/b", project_page=REPO) == REPO
    assert derive(source="http://example.org/a/b") == "http://example.org/a/b"


@pytest.mark.parametrize("kwargs", [
    {"source": None},
    {"source": ""},
    {"source": "ftp://example.org/x", "project_page": "mailto:a@example.org", "homepage_url": "just text"},
    {"source": "https://github.com/x/y) [Docs](https://phish.example"},
    {"source": "git@github.com:/abs/path.git"},
])
def test_nothing_usable_gives_none(kwargs):
    assert derive(**kwargs) is None


def test_a_module_with_no_current_release_gives_none():
    assert safety.derive_source_url(make_module(releases=[])) is None
    assert safety.derive_source_url(None) is None


def test_q3_excludes_when_no_https_source_can_be_derived_and_keeps_an_ssh_source():
    inputs = lambda **kw: nmf.ModuleInputs(module=make_module(**kw))
    result = nmf.rule_q3(inputs(source="javascript:alert(1)"), CFG)
    assert result.rule == "Q3_no_source" and "no usable https source URL" in result.evidence
    assert nmf.rule_q3(inputs(source=None), CFG).rule == "Q3_no_source"
    assert nmf.rule_q3(inputs(source="git@github.com:alice/widget.git"), CFG) is None
    assert nmf.rule_q3(inputs(source=None, project_page=REPO), CFG) is None


def test_the_post_link_is_the_url_q4_checks():
    module = debut("alice", "widget", "2026-11-05", source="git@github.com:alice/widget.git")
    assert sc.module_source_url(module) == REPO
    result, forge = discover([module])
    record = result.records[0]
    assert record["decision"] == "include" and record["source_url"] == REPO
    assert [c for c in forge.calls if c.startswith("check_source")] == [f"check_source {REPO}"]


def test_discovery_drops_a_dot_git_from_the_source_link():
    result, _ = discover([debut("alice", "widget", "2026-11-05", source=REPO + ".git")])
    assert result.records[0]["source_url"] == REPO

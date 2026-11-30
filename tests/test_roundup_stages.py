"""Core behaviour of the roundup stage scripts (01, 02, 04, 05) and of scripts/report_module_releases.py.

Offline: a fake session stands in for the Forge and GitHub, and every module, post and handle is invented.
The failure paths of the stages are in test_roundup_pipeline.py.
"""

import csv
import json
import re
from datetime import date
from pathlib import Path

import pytest

from helpers import make_module, release
from lib import forge_api
from roundup_fixtures import FakeResponse, FakeSession, listing_html, load_script, next_data_html, run_main

discover = load_script("01_discover_modules.py")
fetch_notes = load_script("02_fetch_release_notes.py")
extract = load_script("03_extract_highlights.py")
generate = load_script("04_generate_roundup.py")
count = load_script("05_count_contributions.py")
report = load_script("report_module_releases.py")

ROOT = Path(__file__).resolve().parent.parent
PR1, PR2 = "https://github.com/puppetlabs/puppetlabs-apache/pull/1", "https://github.com/puppetlabs/puppetlabs-apache/pull/2"


# --- Stage 1 -------------------------------------------------------------------------------------------

def forge_listing(*items):
    """items: (slug, owner, version, created_at); version or created_at may be None."""
    results = []
    for slug, owner, version, created_at in items:
        current = {k: v for k, v in (("version", version), ("created_at", created_at)) if v}
        results.append({"slug": f"{owner}-{slug}", "name": slug, "owner": {"slug": owner}, "current_release": current})
    return next_data_html({"props": {"pageProps": {"initialData": {"results": results}}}})


def test_listing_keeps_only_complete_puppetlabs_entries_and_dates_them_in_utc(tmp_path):
    html = forge_listing(("apache", "puppetlabs", "2.0.0", "2026-03-31 20:00:00 -0800"),     # 04:00 UTC on 1 April
                         ("forked", "someone", "1.0.0", "2026-03-10 12:00:00 +0000"),
                         ("noversion", "puppetlabs", None, "2026-03-10 12:00:00 +0000"),
                         ("nodate", "puppetlabs", "1.0.0", None))
    found = discover.ModuleDiscovery(tmp_path / "none.yaml").discover_from_html(html)
    assert found == [{"name": "apache", "slug": "apache", "forge_url": "https://forge.puppet.com/modules/puppetlabs/apache",
                      "latest_version": "2.0.0", "release_date": "2026-04-01", "released_in_target_month": False}]


def test_a_module_whose_current_release_is_next_month_is_recovered_from_its_history(tmp_path):
    history = next_data_html({"props": {"pageProps": {"module": {"releases": [
        {"version": "2.0.0", "created_at": "2026-04-02 09:00:00 +0000"},
        {"version": "1.6.0", "created_at": "2026-03-31 23:30:00 -0800"},                    # 1 April in UTC: not March
        {"version": "1.4.0", "created_at": "2026-03-01 10:00:00 +0000"},
        {"version": "1.5.0", "created_at": "2026-03-15 10:00:00 +0000"}]}}}})
    discovery = discover.ModuleDiscovery(tmp_path / "none.yaml")
    discovery.session = FakeSession({"/late/releases": FakeResponse(200, history)})
    listed = discovery.discover_from_html(listing_html([("late", "2.0.0", "2026-04-02"), ("steady", "1.0.0", "2026-03-10"),
                                                        ("old", "1.0.0", "2026-02-20")]))
    found = discovery.filter_by_month(discovery.recover_overshot_releases({"modules": listed}, 3, 2026), 3, 2026)["modules"]

    assert {m["slug"]: (m["latest_version"], m["release_date"]) for m in found} == {
        "late": ("1.5.0", "2026-03-15"), "steady": ("1.0.0", "2026-03-10")}
    assert [m for m in found if m["slug"] == "late"][0]["recovered_from_overshoot"] is True
    assert len(discovery.session.calls) == 1                                                 # only the overshot module was looked up


# --- Stage 2 -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("metadata, filename, expected", [
    ({"target_month": "march", "target_year": 2026}, "x.json", (3, 2026)),
    ({}, "october_2026_modules_discovered.json", (10, 2026)),
    ({"target_month": "Smarch", "target_year": 2026}, "july_2025_modules_discovered.json", (7, 2025)),
    ({}, "notes.json", (None, None)),
    ({}, "nomonth_2026_modules_discovered.json", (None, None)),
])
def test_stage_2_works_out_its_target_month(metadata, filename, expected):
    assert fetch_notes.infer_target_month_year({"metadata": metadata}, Path(filename)) == expected


# --- Stage 3 -------------------------------------------------------------------------------------------

HIGHLIGHTS = "themes: []\nbreaking_changes: []\nmajor_features:\n  - {title: Big thing, module: apache}\nsecurity_updates: []\n"


def test_stage_3_installs_a_valid_highlights_file_where_stage_4_reads_it(tmp_path, monkeypatch, capsys):
    notes = tmp_path / "march_2026_release_notes_raw.json"
    notes.write_text('{"release_notes": [{"name": "apache"}]}', encoding="utf-8")
    source = tmp_path / "mine.yaml"
    source.write_text(HIGHLIGHTS, encoding="utf-8")

    assert run_main(extract, monkeypatch, ["--input", notes, "--from-file", source]) == 0
    assert (tmp_path / "march_2026_highlights_candidates.yaml").read_text(encoding="utf-8") == HIGHLIGHTS
    assert "Validation warnings" not in capsys.readouterr().err


def test_stage_3_warns_about_an_empty_or_incomplete_file_but_still_installs_it(tmp_path, monkeypatch, capsys):
    notes = tmp_path / "x.json"
    notes.write_text("{}", encoding="utf-8")
    source = tmp_path / "mine.yaml"
    source.write_text("themes: [{title: T}]\nbreaking_changes: []\nmajor_features: []\nsecurity_updates: []\n", encoding="utf-8")
    assert run_main(extract, monkeypatch, ["--input", notes, "--from-file", source, "--output", tmp_path / "out" / "h.yaml"]) == 0
    assert "Theme 'T' missing affected_modules" in capsys.readouterr().err and (tmp_path / "out" / "h.yaml").exists()


@pytest.mark.parametrize("content", ["", "just a string\n", "themes: []\n"])
def test_stage_3_exits_1_and_installs_nothing_when_the_yaml_is_not_a_highlights_file(tmp_path, monkeypatch, capsys, content):
    notes = tmp_path / "march_2026_release_notes_raw.json"
    notes.write_text("{}", encoding="utf-8")
    source = tmp_path / "mine.yaml"
    source.write_text(content, encoding="utf-8")
    assert run_main(extract, monkeypatch, ["--input", notes, "--from-file", source]) == 1
    assert "missing required keys" in capsys.readouterr().err and not (tmp_path / "march_2026_highlights_candidates.yaml").exists()


@pytest.mark.parametrize("themes", ["[a, b]", "{x: 1}", "5", "null", '"text"'])
@pytest.mark.parametrize("key", ["themes", "major_features"])
def test_stage_3_exits_1_cleanly_when_a_category_is_not_a_list_of_mappings(tmp_path, monkeypatch, capsys, key, themes):
    notes = tmp_path / "march_2026_release_notes_raw.json"
    notes.write_text("{}", encoding="utf-8")
    cats = {"themes": "[]", "breaking_changes": "[]", "major_features": "[]", "security_updates": "[]", key: themes}
    source = tmp_path / "mine.yaml"
    source.write_text("".join(f"{k}: {v}\n" for k, v in cats.items()), encoding="utf-8")
    assert run_main(extract, monkeypatch, ["--input", notes, "--from-file", source]) == 1      # no TypeError / AttributeError
    assert f"'{key}' must be a list of mappings" in capsys.readouterr().err
    assert not (tmp_path / "march_2026_highlights_candidates.yaml").exists()


def test_stage_3_no_longer_has_a_prompt_handoff_mode(tmp_path, monkeypatch, capsys):
    notes = tmp_path / "x.json"
    notes.write_text("{}", encoding="utf-8")
    assert run_main(extract, monkeypatch, ["--input", notes]) == 2                                   # --from-file is required
    assert "--from-file" in capsys.readouterr().err


# --- Stage 4 -------------------------------------------------------------------------------------------

def entry(name, version="2.0.0", bullets=("Fixed a bug that was reported",), **extra):
    return {"name": name, "slug": name, "version": version, "release_date": "2026-03-10", "source": "forge_changelog",
            "parsed_bullets": list(bullets), "releases_in_month": [], **extra}


def post_for(*entries):
    return generate.RoundupGenerator(None).generate({}, {"metadata": {}, "release_notes": list(entries)}, "March", 2026)


def test_a_generated_post_has_the_header_sorted_complete_entries_and_the_disclosure():
    post = post_for(
        entry("zfs", "1.0.0"),                                                               # a first release: "New Module"
        entry("apache", releases_in_month=[{"version": "2.0.0", "release_date": "2026-03-10"},
                                          {"version": "1.9.0", "release_date": "2026-03-01"}]),
        entry("sce_linux", "2.9.0", source="external_docs", source_url="https://help.puppet.com/sce/current/linux/x.htm",
              parsed_bullets=["Fixed a crash on startup", "Added support for new widgets"]))
    generator = generate.RoundupGenerator(None)

    assert post.startswith("# Puppetlabs Modules Roundup – March 2026\n")
    assert re.findall(r"^### (\S+) \S+$", post.split("## What Updates")[1], re.MULTILINE) == ["apache", "sce_linux", "zfs"]
    assert "📅 Latest release: 2026-03-10 (🌐 [View on the Forge](https://forge.puppet.com/modules/puppetlabs/apache))" in post
    assert "🌟 ***New Module:*** 2026-03-10" in post and post.count("🌟") == 1
    assert "Includes monthly releases: 2.0.0 (2026-03-10), 1.9.0 (2026-03-01)." in post
    assert "A few highlights from this release:" in post and "[release notes for sce_linux 2.9.0](https://help.puppet.com" in post
    assert post.rstrip().endswith(generate.AI_DISCLOSURE.rstrip())
    assert generator.validate(post, ["apache", "sce_linux", "zfs"]) == []


def test_a_release_notes_link_off_the_allowed_pages_is_not_linked():
    post = post_for(entry("sce_linux", source="external_docs", source_url="https://evil.example/notes"))
    assert "evil.example" not in post and "Check the official" not in post


@pytest.mark.parametrize("damage, expected", [
    (lambda post: post.replace("# Puppetlabs", "{{MONTH}} Puppetlabs"), "Unresolved placeholders"),
    (lambda post: post.replace("](https://forge.puppet.com/modules/puppetlabs/apache)", "](#)"), "missing Forge URLs"),
    (lambda post: post.replace("## Highlighted Updates", "## Highlights"), "Highlighted Updates section is missing"),
    (lambda post: post.replace("## Until Next Time!", "## Bye"), "Until Next Time section is missing"),
])
def test_validate_reports_each_structural_problem(damage, expected):
    problems = generate.RoundupGenerator(None).validate(damage(post_for(entry("apache"))), ["apache"])
    assert any(expected in p for p in problems)


@pytest.mark.parametrize("placeholder", ["See release notes on Puppet Forge", "See release notes on help.puppet.com",
                                         "Manual curator review required for this module."])
def test_a_stage_2_placeholder_bullet_is_not_presented_as_a_change(placeholder):
    """Older Stage 2 data files hold a placeholder in parsed_bullets; it must not read as 'This release focuses on ...'."""
    post = post_for(entry("mysql", bullets=[placeholder]))
    assert "This release focuses on" not in post and placeholder.lower() not in post.lower()
    assert "mysql 2.0.0 was released this month" in post and "see the release notes on the Forge" in post
    assert generate.RoundupGenerator(None).validate(post, ["mysql"]) == []


def test_a_module_with_no_bullets_reads_the_same_as_one_with_a_placeholder_and_has_no_bullet_list():
    block = post_for(entry("mysql", bullets=[])).split("### mysql 2.0.0")[1].split("## ")[0]
    assert "was released this month" in block and "\n- " not in block
    assert block == post_for(entry("mysql", bullets=["See release notes on Puppet Forge"])).split("### mysql 2.0.0")[1].split("## ")[0]


def test_an_external_docs_module_with_no_bullets_gets_a_plain_pointer_to_the_official_notes():
    post = post_for(entry("sce_linux", "2.9.0", source="external_docs", source_url="https://help.puppet.com/sce/x.htm",
                          bullets=["See release notes on help.puppet.com"]))
    block = post.split("### sce_linux 2.9.0")[1].split("## ")[0]
    assert "A few highlights" not in block and "This release focuses on" not in block
    assert "sce_linux 2.9.0 was released this month" in block
    assert "[release notes for sce_linux 2.9.0](https://help.puppet.com/sce/x.htm)" in block


def test_stage_2_leaves_parsed_bullets_empty_when_nothing_was_found():
    fetcher = fetch_notes.ReleaseNotesFetcher()
    fetcher.session = FakeSession({"/releases": FakeResponse(200, "<html><body>nothing here</body></html>")})
    got = fetcher.fetch_from_forge("mysql", "2.0.0", target_month=3, target_year=2026, fallback_release_date="2026-03-10")
    assert got["parsed_bullets"] == []


def test_stage_2_leaves_parsed_bullets_empty_for_external_docs_with_nothing_parsed():
    fetcher = fetch_notes.ReleaseNotesFetcher()
    fetcher.session = FakeSession({"docs.example": FakeResponse(200, "<html><body><p>nothing here</p></body></html>")})
    got = fetcher.fetch_from_external_docs("mod", "2.0.0", "https://docs.example/notes.htm", fallback_release_date="2026-03-10")
    assert got["parsed_bullets"] == [] and got["parsed_bullets_full"] == []


def test_a_manual_review_module_has_no_bullets_and_stage_4_does_not_claim_a_focus_for_it(tmp_path, monkeypatch):
    discovery = {"metadata": {"target_month": "March", "target_year": 2026}, "modules": [
        {"name": "tricky", "slug": "tricky", "latest_version": "2.0.0", "release_date": "2026-03-02",
         "release_notes_source": "manual_review", "release_notes_url": None}]}
    source = tmp_path / "march_2026_modules_discovered.json"
    source.write_text(json.dumps(discovery), encoding="utf-8")
    config = tmp_path / "sources.yaml"
    config.write_text("default_source: forge_changelog" + chr(10) + "external_docs: {}" + chr(10) + "manual_review: [tricky]" + chr(10), encoding="utf-8")
    assert run_main(fetch_notes, monkeypatch, ["--input", source, "--snapshot-dir", tmp_path / "html", "--config", config]) == 0
    entry_ = json.loads((tmp_path / "march_2026_release_notes_raw.json").read_text(encoding="utf-8"))["release_notes"][0]
    assert entry_["parsed_bullets"] == []
    summary = generate.RoundupGenerator()._summarize_module(entry_)
    assert "see the release notes on the Forge" in summary and "This release focuses on" not in summary


def test_the_ai_disclosure_in_the_template_matches_the_one_the_generator_emits():
    template = (ROOT / "templates" / "monthly-roundup.md").read_text(encoding="utf-8")
    template = re.sub(r"<!--.*?-->", "", template, flags=re.DOTALL)
    assert " ".join(generate.AI_DISCLOSURE.split()) in " ".join(template.split())


# --- Stage 5 -------------------------------------------------------------------------------------------

def test_contributions_are_counted_per_handle_ignoring_links_that_are_not_credits(tmp_path, monkeypatch, capsys):
    post = tmp_path / "post.md"
    post.write_text("- a ([QuillFeather](https://github.com/quillfeather))\n- b ([octocat](https://github.com/OctoCat))\n"
                    "- c ([stranger](https://github.com/stranger))\n- d [docs](https://github.com/octocat)\n", encoding="utf-8")
    people = tmp_path / "people.yaml"
    people.write_text("perforce: [quillfeather]\ncommunity: [OCTOCAT]\n", encoding="utf-8")                # config case differs too

    assert dict(count.count_contributions(post)) == {"QuillFeather": 1, "octocat": 1, "stranger": 1}      # "docs" is no credit
    assert run_main(count, monkeypatch, ["--post", post, "--config", people]) == 0
    out = capsys.readouterr()
    assert "Summary: 1 Perforce / 1 community / 0 bot / 1 unknown = 3 total" in out.out and "Add these 1 handle(s)" in out.err
    assert "Perforce employees (1 contributions, 1 contributors)" in out.out and "Community contributors (1 contributions" in out.out


def test_one_person_credited_in_two_cases_is_one_contributor(tmp_path):
    post = tmp_path / "post.md"
    post.write_text("([Octocat](https://github.com/octocat)) ([octocat](https://github.com/octocat))\n", encoding="utf-8")
    assert dict(count.count_contributions(post)) == {"Octocat": 2}                                  # first spelling wins a tie


def test_the_spelling_used_most_is_the_one_shown_and_the_totals_and_classification_follow_it(tmp_path, monkeypatch, capsys):
    post = tmp_path / "post.md"
    post.write_text("([quillfeather](https://github.com/quillfeather)) ([QuillFeather](https://github.com/QuillFeather)) "
                    "([QuillFeather](https://github.com/quillfeather)) ([OCTOCAT](https://github.com/octocat))\n", encoding="utf-8")
    people = tmp_path / "people.yaml"
    people.write_text("perforce: [QUILLFEATHER]\ncommunity: [OctoCat]\n", encoding="utf-8")
    assert dict(count.count_contributions(post)) == {"QuillFeather": 3, "OCTOCAT": 1}

    assert run_main(count, monkeypatch, ["--post", post, "--config", people]) == 0
    out = capsys.readouterr().out
    assert "Summary: 3 Perforce / 1 community / 0 bot / 0 unknown = 4 total" in out
    assert "3  QuillFeather" in out and "quillfeather" not in out.replace("QuillFeather", "")


def test_a_bot_is_reported_apart_from_the_perforce_and_community_totals(tmp_path, monkeypatch, capsys):
    post = tmp_path / "post.md"
    post.write_text("([github-actions](https://github.com/github-actions)) ([QuillFeather](https://github.com/QuillFeather))\n", encoding="utf-8")
    people = tmp_path / "people.yaml"
    people.write_text("perforce: [quillfeather]\nbots: [GitHub-Actions]\n", encoding="utf-8")
    assert run_main(count, monkeypatch, ["--post", post, "--config", people]) == 0
    out = capsys.readouterr().out
    assert "Summary: 1 Perforce / 0 community / 1 bot / 0 unknown = 2 total" in out
    assert "Automation (bot accounts) (1 contributions, 1 contributors)" in out


def test_stage_5_refuses_a_config_that_still_uses_the_old_internal_key(tmp_path, monkeypatch, capsys):
    post = tmp_path / "post.md"
    post.write_text("([quillfeather](https://github.com/quillfeather))\n", encoding="utf-8")
    people = tmp_path / "people.yaml"
    people.write_text("internal: [quillfeather]\n", encoding="utf-8")
    assert run_main(count, monkeypatch, ["--post", post, "--config", people]) == 1
    assert "renamed 'perforce'" in capsys.readouterr().err


# --- scripts/report_module_releases.py -----------------------------------------------------------------

CHANGELOG = (f"## [v3.0.0](https://github.com/o/r/tree/v3.0.0) (2026-03-10)\n"
             f"- Add a thing [#1]({PR1}) ([octocat](https://github.com/octocat))\n"
             f"- Fix another thing [#2]({PR2}) ([quillfeather](https://github.com/quillfeather))\n"
             f"- A third change with no credit at all\n")
CONFIG = {"default_source": "forge_changelog", "external_docs": {}, "manual_review": []}


def resolver(session=None, posts_cache=None, live=False):
    return report.AttributionResolver(session or FakeSession(), posts_cache or {}, {"quillfeather"}, {"octocat"}, allow_live_lookups=live)


def test_a_bot_credited_bullet_is_counted_as_neither_community_nor_unknown():
    bot = report.AttributionResolver(FakeSession(), {}, {"quillfeather"}, {"octocat"}, allow_live_lookups=False, bots_set={"github-actions"})
    bullets = [f"Bump [#1]({PR1}) ([GitHub-Actions](https://github.com/GitHub-Actions))",
               f"Add [#2]({PR2}) ([octocat](https://github.com/octocat))"]
    assert report._count_attribution(bullets, bot) == (1, 0) and bot.unknown_handles == set()


@pytest.fixture
def forge(monkeypatch):
    """Serve a made-up catalog through forge_api.iter_forge_modules."""
    catalog = [
        make_module("puppetlabs", "apache", source=None, changelog=CHANGELOG, releases=[
            release("3.0.0", "2026-03-10"), release("2.9.0", "2026-03-12", deleted=True), release("2.0.0", "2026-01-05")]),
        make_module("puppetlabs", "ntp", source=None, changelog="", releases=[release("1.0.0", "2026-03-20")]),
        make_module("puppetlabs", "zfs", source=None, releases=[                            # one release either side of the end date, in UTC
            release("1.0.0", "2026-04-01", time_str="00:30:00", offset="+0100"),
            release("1.1.0", "2026-03-31", time_str="20:00:00", offset="-0800")]),
        make_module("puppet", "community", source=None, changelog=CHANGELOG, releases=[release("3.0.0", "2026-03-11")]),
    ]
    monkeypatch.setattr(forge_api, "iter_forge_modules", lambda session, owner=None: iter(catalog))


def test_each_release_in_range_gets_a_row_with_counts_that_say_what_is_knowable(forge):
    rows, manual = report.build_rows(FakeSession(), date(2026, 3, 1), date(2026, 3, 31), CONFIG, resolver(), owner=None)
    got = {(r.publisher, r.module_name, r.version): (r.release_date.isoformat(), r.num_changes,
                                                   r.num_community_contributions, r.num_unknown_contributions) for r in rows}
    assert got == {
        ("puppetlabs", "apache", "3.0.0"): ("2026-03-10", 3, 1, 0),          # 2.9.0 is deleted and 2.0.0 is out of range
        ("puppetlabs", "ntp", "1.0.0"): ("2026-03-20", None, None, None),    # no changelog section: blank, not zero
        ("puppetlabs", "zfs", "1.0.0"): ("2026-03-31", None, None, None),    # 23:30 UTC on 31 March; 1.1.0 is 1 April in UTC
        ("puppet", "community", "3.0.0"): ("2026-03-11", 3, None, None),     # contributions are puppetlabs-only
    }
    assert manual == {"ntp", "zfs"}


def test_the_csv_is_ordered_numerically_has_a_bom_and_keeps_blank_apart_from_zero(tmp_path):
    def row(publisher, name, version, day, changes):
        r = report.ReleaseRow(publisher, name, version, date(2026, 3, day))
        r.num_changes = changes
        return r

    rows = [row("puppetlabs", "b", "1.9.0", 5, 0), row("puppetlabs", "b", "1.10.0", 5, None),
            row("puppetlabs", "a", "1.0.0", 6, 2), row("puppet", "z", "1.0.0", 9, 1)]
    out = tmp_path / "report.csv"
    report.write_csv(rows, out)

    assert out.read_bytes().startswith(b"\xef\xbb\xbfpublisher,")
    table = list(csv.reader(out.read_text(encoding="utf-8-sig").splitlines()))
    assert [r[:4] for r in table[1:]] == [["puppet", "z", "1.0.0", "2026-03-09"], ["puppetlabs", "b", "1.10.0", "2026-03-05"],
                                          ["puppetlabs", "b", "1.9.0", "2026-03-05"], ["puppetlabs", "a", "1.0.0", "2026-03-06"]]
    assert [r[4] for r in table[1:]] == ["1", "", "0", "2"]                                          # blank for None, '0' for zero


def test_the_resolver_prefers_inline_then_the_posts_cache_then_github_and_stops_calling_github_when_rate_limited():
    inline = "Add a thing [#1](" + PR1 + ") ([octocat](https://github.com/octocat))"
    assert resolver().resolve(inline) == "community"
    assert resolver().resolve("No pull request mentioned in this bullet") is None
    stranger = resolver()
    assert stranger.resolve("Fix [#9](" + PR1 + ") ([stranger](https://github.com/stranger))") == "unknown"
    assert stranger.unknown_handles == {"stranger"}
    stranger.resolve("Fix [#9](" + PR1 + ") ([Stranger](https://github.com/Stranger))")
    assert stranger.unknown_handles == {"stranger"}                                                 # one person, listed once
    assert resolver(posts_cache={PR1: "quillfeather"}).resolve(f"Fix [#1]({PR1})") == "perforce"
    assert resolver().resolve(f"Fix [#1]({PR1})") is None                                           # live lookups disabled

    limited = FakeSession({"api.github.com": FakeResponse(403)})
    breaker = resolver(limited, posts_cache={PR2: "octocat"}, live=True)
    assert breaker.resolve(f"Fix [#1]({PR1})") is None and breaker.breaker_tripped
    assert breaker.resolve(f"Fix [#3](https://github.com/o/r/pull/3)") is None
    assert len(limited.calls) == 1                                                                  # the breaker stopped the second lookup
    assert breaker.resolve(f"Fix [#2]({PR2})") == "community"                                       # the cache still answers
    assert breaker.stats == {"inline": 0, "posts_cache": 1, "live": 0, "unresolved": 2}

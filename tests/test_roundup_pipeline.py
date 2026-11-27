"""Focused tests for the roundup pipeline fixes: loud Stage 1/2 failures, the real order check, UTF-8
file handling, and the injection sanitiser plus `--validate` in Stage 4.

Offline: a fake session stands in for the Forge, and every module, changelog and highlight is invented.
"""

import json
import random

import pytest
import requests

from lib import changelog_parse, http_common, posts_attribution_cache, roundup_safety

from roundup_fixtures import FakeResponse, FakeSession, listing_html, load_script, run_main

discover = load_script("01_discover_modules.py")
fetch_notes = load_script("02_fetch_release_notes.py")
extract = load_script("03_extract_highlights.py")
generate = load_script("04_generate_roundup.py")
count = load_script("05_count_contributions.py")


# --- H1: transient failures are retried, and a module that stays missing is loud ----------------------

def test_get_with_retry_retries_transient_failures_but_not_a_404():
    flaky = FakeSession({"/x": FakeResponse(503)})
    with pytest.raises(requests.HTTPError):
        http_common.get_with_retry(flaky, "https://example.invalid/x", max_attempts=3)
    assert len(flaky.calls) == 3                      # bounded: tried three times, then gave up

    answers = iter([FakeResponse(503), requests.exceptions.ConnectionError("reset"), FakeResponse(200, "ok")])

    class Sequence(FakeSession):
        def get(self, url, timeout=None, **kwargs):
            result = next(answers)
            if isinstance(result, Exception):
                raise result
            return result

    assert http_common.get_with_retry(Sequence({}), "https://example.invalid/y").text == "ok"

    hostile_header = FakeResponse(503)
    hostile_header.headers["Retry-After"] = "²"                          # isdigit() is true, int() refuses it
    with pytest.raises(requests.HTTPError):
        http_common.get_with_retry(FakeSession({"/h": hostile_header}), "https://example.invalid/h", max_attempts=2)

    missing = FakeSession({"/z": FakeResponse(404)})
    with pytest.raises(requests.HTTPError):
        http_common.get_with_retry(missing, "https://example.invalid/z")
    assert len(missing.calls) == 1                    # a 404 is not transient


def test_stage2_names_every_module_with_no_entry_and_exits_2(tmp_path, monkeypatch, capsys):
    discovery = {"metadata": {"target_month": "March", "target_year": 2026}, "modules": [
        {"name": "alpha", "slug": "alpha", "latest_version": "1.0.0", "release_date": "2026-03-02",
         "release_notes_source": "forge_changelog", "release_notes_url": "https://forge.puppet.com/modules/puppetlabs/alpha/releases"},
        {"name": "broken", "slug": "broken", "latest_version": "2.0.0", "release_date": "2026-03-03",
         "release_notes_source": "forge_changelog", "release_notes_url": "https://forge.puppet.com/modules/puppetlabs/broken/releases"},
        {"name": "nodocs", "slug": "nodocs", "latest_version": "3.0.0", "release_date": "2026-03-04",
         "release_notes_source": "external_docs", "release_notes_url": None},
    ]}
    source = tmp_path / "march_2026_modules_discovered.json"
    source.write_text(json.dumps(discovery), encoding="utf-8")
    routes = {"alpha": FakeResponse(200, "<html><ul><li>Added support for something new</li></ul></html>"),
              "broken": FakeResponse(404)}
    monkeypatch.setattr(http_common, "make_session", lambda: FakeSession(routes))
    argv = ["--input", source, "--snapshot-dir", tmp_path / "html", "--config", tmp_path / "none.yaml"]

    assert run_main(fetch_notes, monkeypatch, argv) == 2
    err = capsys.readouterr().err
    assert "INCOMPLETE: 2 of 3" in err and "broken 2.0.0" in err and "nodocs 3.0.0" in err
    out = json.loads((tmp_path / "march_2026_release_notes_raw.json").read_text(encoding="utf-8"))
    assert [e["name"] for e in out["release_notes"]] == ["alpha"]          # nothing invented for the others
    assert out["metadata"]["modules_missing"] == ["broken", "nodocs"]

    routes["broken"] = FakeResponse(200, "<html><li>Fixed an old problem properly</li></html>")
    discovery["modules"].pop()                                              # and the no-URL module is dealt with
    source.write_text(json.dumps(discovery), encoding="utf-8")
    assert run_main(fetch_notes, monkeypatch, argv) == 0


# --- H2: a listing that is empty or truncated, or a lost recovery lookup, is fatal --------------------

def stage1_argv(tmp_path):
    return ["--month", "March", "--year", 2026, "--output", tmp_path / "out.json", "--config", tmp_path / "none.yaml"]


def test_stage1_failed_or_empty_listing_writes_nothing_and_exits_1(tmp_path, monkeypatch, capsys):
    broken = FakeSession({"forge.puppet.com/modules/puppetlabs?": requests.exceptions.ConnectionError("down")})
    monkeypatch.setattr(http_common, "make_session", lambda: broken)
    assert run_main(discover, monkeypatch, stage1_argv(tmp_path)) == 1
    assert "first page" in capsys.readouterr().err and not (tmp_path / "out.json").exists()

    monkeypatch.setattr(http_common, "make_session", lambda: FakeSession(
        {"offset=0": FakeResponse(200, listing_html([("a", "1.0.0", "2026-03-05")])),
         "offset=100": FakeResponse(500)}))                                 # page 2 fails: the month is truncated
    assert run_main(discover, monkeypatch, stage1_argv(tmp_path)) == 1
    assert "page 2" in capsys.readouterr().err and not (tmp_path / "out.json").exists()

    monkeypatch.setattr(http_common, "make_session", lambda: FakeSession({"offset=0": FakeResponse(200, "<html></html>")}))
    assert run_main(discover, monkeypatch, stage1_argv(tmp_path)) == 1      # an empty page 1 is not a quiet month
    assert not (tmp_path / "out.json").exists()


def test_stage1_lost_overshoot_recovery_is_reported_and_exits_2(tmp_path, monkeypatch, capsys):
    page = listing_html([("late", "2.0.0", "2026-04-02"), ("steady", "1.0.0", "2026-03-10"), ("old", "1.0.0", "2026-02-20")])
    monkeypatch.setattr(http_common, "make_session", lambda: FakeSession(
        {"offset=0": FakeResponse(200, page), "/late/releases": FakeResponse(200, "<html>no data</html>")}))
    assert run_main(discover, monkeypatch, stage1_argv(tmp_path)) == 2
    err = capsys.readouterr().err
    assert "INCOMPLETE" in err and "late" in err
    out = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert [m["slug"] for m in out["modules"]] == ["steady"]
    assert out["metadata"]["recovery_failures"][0]["slug"] == "late"


# --- H3: the order check can fail, and a dropped module is caught --------------------------------------

def notes(*names):
    return {"metadata": {}, "release_notes": [
        {"name": n, "slug": n, "version": "1.0.0", "release_date": "2026-03-10", "source": "forge_changelog",
         "parsed_bullets": [f"Fixed a bug in {n} that was reported"], "releases_in_month": []} for n in names]}


HIGHLIGHTS = {"themes": [], "breaking_changes": [], "major_features": [], "security_updates": [], "single_important_updates": []}


def build_post(release_notes, highlights=HIGHLIGHTS):
    return generate.RoundupGenerator(None).generate(highlights, release_notes, "March", 2026)


def test_validate_fails_when_modules_are_out_of_order_or_missing(capsys):
    generator = generate.RoundupGenerator(None)
    data = notes("apache", "mysql", "zfs")
    post = build_post(data)
    assert generator.validate(post, ["apache", "mysql", "zfs"]) == []

    blocks = post.split("\n---\n")
    swapped = "\n---\n".join([blocks[0], blocks[2], blocks[1], blocks[3]])
    assert "Module entries not in alphabetical order" in generator.validate(swapped, ["apache", "mysql", "zfs"])

    dropped = "\n---\n".join([blocks[0], blocks[1], blocks[3]])
    problems = generator.validate(dropped, ["apache", "mysql", "zfs"])
    assert any("missing from the post: mysql" in p for p in problems)

    problems = generator.validate(build_post(notes("apache", "mysql", "zfs", "zzz")), ["apache", "mysql", "zfs"])
    assert any("in the post but not in the release notes: zzz" in p for p in problems)

    data["release_notes"][1].pop("version")                                 # skipped at generation, and said so
    skipped = build_post(data)
    assert "WARNING: skipping a release-notes entry" in capsys.readouterr().err
    assert any("2 module entries" in p for p in generator.validate(skipped, ["apache", "mysql", "zfs"]))


# --- H4: every file is read and written as UTF-8 -------------------------------------------------------

def test_a_right_curly_quote_in_the_highlights_yaml_loads_under_a_cp1252_default(tmp_path, cp1252_default, capsys):
    path = tmp_path / "highlights.yaml"
    path.write_bytes('themes: []\nbreaking_changes: []\nmajor_features:\n  - title: "the ”quoted” one"\nsecurity_updates: []\n'.encode("utf-8"))
    assert extract.YAMLResultsParser.parse_from_file(path)["major_features"][0]["title"] == "the ”quoted” one"

    path.write_bytes(b"themes: []\n\xff\xfe")                              # not UTF-8 at all: a clean error, not a traceback
    assert extract.YAMLResultsParser.parse_from_file(path) is None
    assert "not valid UTF-8" in capsys.readouterr().err


def test_stages_2_to_5_read_and_write_utf8_under_a_cp1252_default(tmp_path, cp1252_default, monkeypatch, capsys):
    """Characters whose UTF-8 bytes cp1252 cannot decode (ā is C4 81, ” is E2 80 9D) must survive every hand-off."""
    quoted = "Added support for ”curly” quotes in the ā examples"
    discovery = {"metadata": {"target_month": "March", "target_year": 2026}, "modules": [
        {"name": "alpha", "slug": "alpha", "latest_version": "2.0.0", "release_date": "2026-03-02", "note": "ā",
         "release_notes_source": "forge_changelog", "release_notes_url": "https://forge.puppet.com/modules/puppetlabs/alpha/releases"}]}
    source = tmp_path / "march_2026_modules_discovered.json"
    source.write_text(json.dumps(discovery, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(http_common, "make_session",
                        lambda: FakeSession({"alpha": FakeResponse(200, f"<html><ul><li>{quoted}</li></ul></html>")}))

    raw = tmp_path / "march_2026_release_notes_raw.json"
    assert run_main(fetch_notes, monkeypatch, ["--input", source, "--snapshot-dir", tmp_path / "html", "--config", tmp_path / "none.yaml"]) == 0
    assert quoted in next((tmp_path / "html").iterdir()).read_bytes().decode("utf-8")       # the HTML snapshot is UTF-8
    raw.write_text(json.dumps(json.loads(raw.read_text(encoding="utf-8")), ensure_ascii=False), encoding="utf-8")

    chosen = tmp_path / "chosen.yaml"
    chosen.write_bytes(f'themes: []\nbreaking_changes: []\nmajor_features:\n  - title: "{quoted}"\nsecurity_updates: []\n'.encode("utf-8"))
    installed = tmp_path / "march_2026_highlights_candidates.yaml"
    assert run_main(extract, monkeypatch, ["--input", raw, "--from-file", chosen]) == 0
    assert installed.read_bytes().decode("utf-8").splitlines() == chosen.read_bytes().decode("utf-8").splitlines()

    post = tmp_path / "post.md"
    assert run_main(generate, monkeypatch, ["--highlights", installed, "--release-notes", raw, "--output", post]) == 0
    assert quoted in post.read_bytes().decode("utf-8")
    assert run_main(generate, monkeypatch, ["--validate", post, "--release-notes", raw]) == 0
    assert run_main(count, monkeypatch, ["--post", post, "--config", tmp_path / "none.yaml"]) == 1      # reads the post, then the missing config
    assert "post file not found" not in capsys.readouterr().err


# --- H5: untrusted text cannot become a live link, tag, image or Liquid ------------------------------

PAYLOADS = {
    "spaced link": ("[upgrade notes] (https://evil.example/phish)", "upgrade notes"),
    "liquid embed": ("{% embed https://evil.example %}", "embed"),
    "raw image tag": ("see <img src=x onerror=alert(1)> here", "see"),
    "escaped link": ("read \\[the docs\\]\\(https://evil.example/x\\) first", "the docs"),
    "comment and raw": ("<!-- hidden --> {% raw %}text{% endraw %}", "text"),
    "markdown image": ("[docs](javascript:alert(1)) ![p](https://evil.example/hl.png)", "docs"),
}


@pytest.mark.parametrize("name", sorted(PAYLOADS))
def test_the_sanitiser_neutralises_each_payload_and_keeps_the_readable_text(name):
    payload, readable = PAYLOADS[name]
    out = roundup_safety.sanitize_text(payload)
    assert readable in out
    assert roundup_safety.check_markdown(out) == []
    for live in ("{%", "%}", "![", "](https://evil", "](javascript", "] (", "://"):      # tags and comments: the checker above
        assert live not in out
    assert roundup_safety.sanitize_text(out) == out                          # idempotent: safe to apply twice


def test_payloads_in_bullets_and_in_the_highlights_yaml_do_not_reach_the_post():
    data = notes("apache")
    data["release_notes"][0]["parsed_bullets"] = [p for p, _ in PAYLOADS.values()] + ["Fixed the real bug in apache"]
    highlights = {**HIGHLIGHTS,
                  "themes": [{"title": "Theme {% embed https://evil.example %}", "description": "[x] (https://evil.example)",
                              "modules": ["apache"], "affected_modules": "apache"}],
                  "major_features": [{"module": "apache", "title": "T", "description": "D",
                                      "bullet": "[docs](javascript:alert(1)) ![p](https://evil.example/hl.png)"}]}
    post = build_post(data, highlights)
    assert roundup_safety.check_markdown(post) == []
    assert generate.check_post(generate.RoundupGenerator(None), post, ["apache"]) == []
    assert "://evil" not in post and "](//" not in post and "](javascript" not in post
    assert "Fixed the real bug in apache" in post and "docs" in post


def test_credits_and_allowlisted_links_survive_and_are_still_counted(tmp_path):
    credit = ("Fix the thing [#12](https://github.com/puppetlabs/puppetlabs-apache/pull/12) "
              "([octocat](https://github.com/octocat))")
    older_style = credit.replace("[#12](", "([#12](").replace("pull/12)", "pull/12))")
    assert roundup_safety.sanitize_text(credit) == credit
    assert roundup_safety.sanitize_text(older_style) == older_style
    forge = "[a](https://forge.puppet.com/modules/puppetlabs/a) [b](https://help.puppet.com/x/y.htm#v1)"
    assert roundup_safety.sanitize_text(forge) == forge
    for look_alike in ("https://github.com.evil.example/a", "https://user@github.com/a", "http://github.com/a",
                       "https://github.com:8443/a"):
        assert roundup_safety.sanitize_text(f"[t]({look_alike})") == "t"

    data = notes("apache")
    data["release_notes"][0]["parsed_bullets"] = [credit]
    post = build_post(data)
    posts = tmp_path / "posts" / "puppetlabs-modules-roundup"
    posts.mkdir(parents=True)
    (posts / "x.md").write_text(post, encoding="utf-8")
    assert count.count_contributions(posts / "x.md") == {"octocat": 1}
    assert posts_attribution_cache.build_pr_author_cache(tmp_path / "posts") == {
        "https://github.com/puppetlabs/puppetlabs-apache/pull/12": "octocat"}


def test_clean_text_keeps_bracket_escapes_but_not_the_bullet_count():
    kept = changelog_parse.clean_text(r"Fix \[docs\]\(https://evil.example\) and \#12 and \(PE-1\)")
    assert r"\[docs\]\(" in kept and r"\(PE-1\)" in kept and "#12" in kept and r"\#" not in kept
    assert changelog_parse.clean_text(r"\[a\]\(b\)") == ""                  # still too short once un-escaped (7 chars)
    assert changelog_parse.clean_text(r"\[a\]\(bcd\)") != ""


def test_validate_flags_a_planted_payload_and_passes_a_clean_post(tmp_path, monkeypatch, capsys):
    post_path = tmp_path / "2026-03 March 2026 Puppetlabs Modules Roundup.md"
    release_notes = tmp_path / "notes.json"
    release_notes.write_text(json.dumps(notes("apache", "mysql")), encoding="utf-8")
    clean = build_post(notes("apache", "mysql"))
    post_path.write_text(clean, encoding="utf-8")
    argv = ["--validate", post_path, "--release-notes", release_notes]
    assert run_main(generate, monkeypatch, argv) == 0

    planted = clean.replace("Fixed a bug in apache that was reported",
                            "[upgrade notes] (https://evil.example/phish) {% embed x %} <img src=x> ![i](https://e.example/i.png)")
    post_path.write_text(planted, encoding="utf-8")
    capsys.readouterr()
    assert run_main(generate, monkeypatch, argv) == 1
    err = capsys.readouterr().err
    for expected in ("unverifiable link syntax", "Liquid marker", "raw HTML tag", "image", "outside the allowed shapes"):
        assert expected in err
    post_path.write_text(planted, encoding="utf-8")
    assert run_main(generate, monkeypatch, ["--validate", post_path, "--allow-link", "https://evil.example/phish"]) == 1

    vendor = "https://vendor.example/notes"                                  # a link a person added by hand: flagged until allowed
    post_path.write_text(clean.replace("Fixed a bug in apache", f"Fixed [a bug]({vendor}) in apache"), encoding="utf-8")
    assert run_main(generate, monkeypatch, ["--validate", post_path]) == 1
    assert run_main(generate, monkeypatch, ["--validate", post_path, "--allow-link", vendor]) == 0


def test_generating_exits_1_on_a_failed_check_but_still_writes_the_post(tmp_path, monkeypatch):
    highlights = tmp_path / "march_2026_highlights_candidates.yaml"
    highlights.write_text("themes: []\nbreaking_changes: []\nmajor_features: []\nsecurity_updates: []\n", encoding="utf-8")
    release_notes = tmp_path / "march_2026_release_notes_raw.json"
    data = notes("apache", "mysql")
    data["metadata"] = {"modules_missing": ["zfs"]}                           # Stage 2 said zfs never arrived
    release_notes.write_text(json.dumps(data), encoding="utf-8")
    output = tmp_path / "post.md"
    argv = ["--highlights", highlights, "--release-notes", release_notes, "--output", output]
    assert run_main(generate, monkeypatch, argv) == 1
    assert output.exists()
    data["metadata"] = {}
    release_notes.write_text(json.dumps(data), encoding="utf-8")
    assert run_main(generate, monkeypatch, argv) == 0


def test_the_sanitiser_leaves_nothing_the_checker_flags_for_random_hostile_text():
    pieces = ["[", "]", "(", ")", "![", "](", "] (", "<", ">", "<img src=x>", "<!--", "-->", "{%", "%}", "{{", "}}", "`", "``",
              "\\", "\\\\", "https://evil.example/a", "http://github.com/x", "https://github.com/o/r", "www.evil.example",
              "javascript:alert(1)", "[x]: https://evil.example", "​", "‮", "\x00", "\n", " ", "word", "a_b", "#", "!"]
    rng = random.Random(20261127)
    for _ in range(400):
        text = "".join(rng.choice(pieces) for _ in range(rng.randint(1, 14)))
        out = roundup_safety.sanitize_text(text)
        assert roundup_safety.check_markdown(out) == [], (text, out)
        assert roundup_safety.sanitize_text(out) == out, (text, out)


# --- Worf round 2: no author-controlled link syntax survives, whatever the renderer's bracket matching does ---

BS = "\\"
BRACKET_BYPASSES = {
    "closing bracket after a doubled backslash": f"see [the advisory{BS * 2}]](//evil.example/phish)",
    "javascript target": f"see [the advisory{BS * 2}]](javascript:alert(1))",
    "allowed link then a second link": f"[x{BS * 2}](https://github.com/a) y](https://evil.example)",
    "escaped bang before a link": f"{BS}![logo](https://github.com/attacker/r/raw/main/x.png)",
}


@pytest.mark.parametrize("name", sorted(BRACKET_BYPASSES))
def test_doubled_backslash_and_escaped_bang_payloads_are_neutralised_and_flagged(name):
    payload = BRACKET_BYPASSES[name]
    assert roundup_safety.check_markdown(payload) != []                      # the checker flags the raw text...
    out = roundup_safety.sanitize_text(payload)
    assert roundup_safety.check_markdown(out) == [] and roundup_safety.sanitize_text(out) == out
    assert "://" not in out and "![" not in out and "](//" not in out and "](javascript" not in out
    # ...and the sanitiser got there without pairing brackets: every bracket in the output is escaped
    assert all(out[i - 1] == BS for i, ch in enumerate(out) if ch in "[]" and i > 0)

    data = notes("apache")                                                   # raw changelogs need four backslashes
    data["release_notes"][0]["parsed_bullets"] = [changelog_parse.clean_text(payload.replace(BS * 2, BS * 4) + " and more")]
    assert generate.check_post(generate.RoundupGenerator(None), build_post(data), ["apache"]) == []


def test_a_stray_closing_bracket_and_paren_are_escaped_and_a_bare_digit_tag_is_flagged():
    assert roundup_safety.sanitize_text("oops] (see x)") == "oops" + BS + "] " + BS + "(see x)"
    assert roundup_safety.check_markdown("a <1> b") != []


def test_only_the_exact_link_shapes_are_kept_not_any_path_on_an_allowed_host():
    kept = ["https://github.com/puppetlabs/puppetlabs-apache/pull/12", "https://github.com/octocat",
            "https://forge.puppet.com/modules/puppetlabs/apache/readme",
            "https://help.puppet.com/scm/current/Content/UserGuide/SCM/Release_notes/release_notes.htm#Version5"]
    for url in kept:
        assert roundup_safety.sanitize_text(f"[ok]({url})") == f"[ok]({url})"
    refused = ["https://github.com/o/r/releases/download/v1/fix.exe", "https://github.com/login/oauth/authorize?client_id=1",
               "https://github.com/o/r/pull/1/../../../login", "https://forge.puppet.com/v3/files/x.tgz",
               "http://github.com/o/r/pull/1",
               "https://help.puppet.com/x?redirect=https://evil.example"]
    for url in refused:
        assert roundup_safety.sanitize_text(f"[get it]({url})") == "get it", url
        assert any("allowed shapes" in p for p in roundup_safety.check_markdown(f"[get it]({url})")), url
    assert changelog_parse.PR_LINK_RE.search("[#1](https://github.com/o/r/pull/1/../../../login/oauth)") is None
    assert changelog_parse.AUTHOR_CREDIT_RE.search("([x](https://evil.example/a))") is None


def test_huge_or_deeply_nested_input_finishes_quickly_and_fails_closed(capsys):
    import time
    started = time.time()
    for text in ("[" * 20000, "[" * 3000 + "a" + "](https://github.com/x)" * 3000, "`a" * 10000, BS * 20000 + "<a" * 5000):
        out = roundup_safety.sanitize_text(text)
        assert len(out) < 3 * roundup_safety.MAX_FIELD_CHARS and roundup_safety.check_markdown(out) == []
        roundup_safety.check_markdown(text)                                 # the checker copes with it unsanitised too
    assert time.time() - started < 5
    assert "was cut to" in capsys.readouterr().err                          # an over-long field is cut, loudly


@pytest.mark.parametrize("text", ["1https://evil.example/a", "x_https://evil.example/a", "éhttps://evil.example/a",
                                  "https" + BS + "://www.evil.example/x", ".www.evil.example", "a-www.evil.example", "(www.evil.example)",
                                  "mail user@evil.example now"])
def test_autolink_variants_are_broken_in_the_sanitiser_and_flagged_by_the_checker(text):
    assert roundup_safety.check_markdown(text) != []
    out = roundup_safety.sanitize_text(text)
    assert roundup_safety.check_markdown(out) == [] and "://" not in out
    assert "www." not in out.lower() and "@" not in out
    assert "evil" in out and "&#" in out                                    # still readable, with the autolink trigger entity-encoded


# --- Worf round 3: a renderer starts a raw tag at '<' + digit too, and then copies up to '>' verbatim ----------

@pytest.mark.parametrize("payload", [
    'Fixed TLS handling, see <1 <a href="https://evil.example/phish">the security advisory</a>',
    'Updated logo <9x:y <img src="https://evil.example/pixel.png">',
    'Docs </1 <a href=https://evil.example/x>advisory</a>',
])
def test_a_digit_after_the_angle_bracket_starts_a_tag_so_every_angle_bracket_is_escaped(payload):
    assert roundup_safety.check_markdown(payload) != []                      # the checker flags '<1' as a tag start
    out = roundup_safety.sanitize_text(payload)
    assert "<" not in out.replace(BS + "<", "") and roundup_safety.check_markdown(out) == []
    assert roundup_safety.sanitize_text(out) == out
    assert any(word in out for word in ("advisory", "pixel"))                # the text is still readable

    data = notes("apache")                                                   # the bullet path and the highlights-title path
    data["release_notes"][0]["parsed_bullets"] = [changelog_parse.clean_text(payload)]
    highlights = {**HIGHLIGHTS, "themes": [{"title": payload, "description": "x", "modules": []}]}
    post = build_post(data, highlights)
    assert "<" not in post.replace(BS + "<", "")
    assert generate.check_post(generate.RoundupGenerator(None), post, ["apache"]) == []


def test_a_less_than_sign_that_starts_no_tag_stays_readable_and_a_placeholder_is_shown():
    out = roundup_safety.sanitize_text("needs 5 < 6, a <= b and <number> too (`cd-pe/<name>/stage`)")
    assert "5 " + BS + "< 6" in out and BS + "<number>" in out and "cd-pe/" + BS + "<name>/stage" in out and "`" not in out
    assert roundup_safety.check_markdown(out) == [] and roundup_safety.check_markdown("5 < 6 and a <= b") == []

"""new_modules_generate.py: the post it builds, content validation, and exit codes. Offline."""

import re
import subprocess
import sys

import pytest

import new_modules_generate as ngen
from helpers import (DISCLOSURE_H, LIST_H, ROOT, SPOTLIGHT_H, STRUCTURE, TAIL_H, TEMPLATE, TWO, FakeForge, debut,
                     discovery_from, failures, generate, make_content, make_discovery, make_module, new_modules_posts,
                     release, write_inputs)
from lib import new_module_discovery as nmd
from lib import new_module_filters as nmf
import new_modules_discover as ndisc

BASIC = [debut("alice", "widget", "2026-11-05"), debut("bob", "gadget", "2026-11-06")]
WITH_CATCH_UP = BASIC + [debut("carol", "older", "2026-09-05")]
BARE_PUPPET = re.compile(r"\bPuppet\b(?!\s+(?:Core|Enterprise|Forge|Development|Bolt|Server|Labs|Module|Community))")


def block_slugs(post):
    section = post[post.index(LIST_H):post.index(TAIL_H)]
    return [f"{m.group(1)}-{m.group(2)}" for m in re.finditer(r"^### ([\w-]+)/(\w+)", section, re.MULTILINE)]


# --- the post ---------------------------------------------------------------------------------------

def test_the_title_comes_from_the_template_with_the_month_and_year_filled_in_and_no_token_is_left_over():
    expected_title = STRUCTURE.title.replace("{{MONTH_NAME}}", "November").replace("{{YEAR}}", "2026")
    assert "{{" not in expected_title and expected_title.startswith("# ")
    for modules in (BASIC, WITH_CATCH_UP):
        post = generate(make_discovery(modules))
        assert post.startswith(expected_title + "\n")
        assert post.count("November 2026") >= TEMPLATE.count("{{MONTH_NAME}} {{YEAR}}")     # every use is filled
        assert "{{" not in post and "}}" not in post and "<!--" not in post and "-->" not in post


def test_the_title_keeps_open_source_in_it():
    # The criteria sections explain that every module's source is public; the title has to say so too.
    assert "Open Source" in STRUCTURE.title


def test_the_lookback_token_is_filled_from_the_discovery_json():
    marked = TEMPLATE.replace("{{CATCH_UP_LOOKBACK_MONTHS}}", "LOOKBACK=<{{CATCH_UP_LOOKBACK_MONTHS}}>")
    assert "LOOKBACK=<{{CATCH_UP_LOOKBACK_MONTHS}}>" in marked
    discovery = make_discovery(BASIC)
    assert "LOOKBACK=<12>" in ngen.generate_post(marked, discovery, make_content(discovery), "November", 2026)
    discovery["catch_up_lookback_months"] = 7
    assert "LOOKBACK=<7>" in ngen.generate_post(marked, discovery, make_content(discovery), "November", 2026)


def test_the_ai_disclosure_is_emitted_verbatim_from_the_template_and_has_no_python_copy():
    disclosure = ngen.tidy(ngen.strip_comments(TEMPLATE[TEMPLATE.index(DISCLOSURE_H):])).strip()
    assert disclosure.startswith(DISCLOSURE_H) and len(disclosure.splitlines()) > 2
    post = generate(make_discovery(BASIC))
    assert post.rstrip().endswith(disclosure)                  # the template's last section, word for word
    first_paragraph = disclosure.splitlines()[2]               # heading, blank line, then the first sentence
    assert first_paragraph and first_paragraph not in (ROOT / "scripts" / "new_modules_generate.py").read_text(encoding="utf-8")


def test_a_module_block_has_its_header_dates_author_and_links():
    users = {"alice": {"display_name": "Alice Example"}, "bob": {"display_name": ""}}
    post = generate(make_discovery([debut("alice", "widget", "2026-11-05", operatingsystems=["Debian"], tasks=1),
                                    debut("bob", "gadget", "2026-11-06")], users=users))
    assert "### alice/widget 1.0.0" in post and "\U0001F31F ***First release:*** 2026-11-05" in post
    assert "\U0001F310 [View on the Forge](https://forge.puppet.com/modules/alice/widget)" in post
    assert "\U0001F4BB [Source](https://example.invalid/alice/widget)" in post
    assert "\U0001F464 [Alice Example](https://forge.puppet.com/modules/alice)" in post
    assert "\U0001F464 [bob](https://forge.puppet.com/modules/bob)" in post and "/users/" not in post     # username fallback
    assert "\U0001F9E9 Supports: Debian · Puppet Core >= 7.0.0 < 9.0.0 · 1 Bolt task" in post


def test_the_facts_line_labels_the_requirement_counts_releases_and_omits_what_has_no_data():
    busy = make_module(name="busy", releases=[release("0.1.0", "2026-11-02"), release("0.2.0", "2026-11-09")],
                       operatingsystems=["Debian", "Ubuntu"], tasks=3, plans=1)
    line = ngen.facts_line(make_discovery([busy])["modules"][0], {"puppet": "Puppet Core"})
    assert line == "Supports: Debian, Ubuntu · Puppet Core >= 7.0.0 < 9.0.0 · 3 Bolt tasks, 1 plan · 2 releases this month"
    bare = make_discovery([debut("alice", "bare", "2026-11-05", requirements=[], endorsement="validated")])
    assert ngen.facts_line(bare["modules"][0], bare["requirement_labels"]) == ""
    assert "\U0001F9E9" not in generate(bare)


def test_the_source_link_is_dropped_when_the_module_has_no_source():
    cfg = nmf.normalize_config({"rules": {"Q3_no_source": False}})
    result = ndisc.run_discovery(FakeForge([debut("alice", "nosrc", "2026-11-05", source="")]), cfg, nmd.month_window(2026, 11),
                                 {}, progress=lambda m: None)
    post = generate(discovery_from(result.records))
    assert "\U0001F4BB" not in post and "[View on the Forge]" in post


def test_highlights_become_bullets_and_are_optional():
    discovery = make_discovery(BASIC)
    content = make_content(discovery)
    content["modules"][0]["highlights"] = ["First point", "Second point", "Third point"]
    post = generate(discovery, content)
    assert "- First point\n- Second point\n- Third point\n" in post and "MODULE_HIGHLIGHT" not in post
    assert "- First point" in post.split("### alice/widget")[1]


def test_mixed_case_owner_slugs_generate_and_validate(tmp_path):
    discovery = make_discovery([debut("Alice1", "widget", "2026-11-05"), debut("bob", "gadget", "2026-11-06")])
    post = generate(discovery)
    assert "### Alice1/widget 1.0.0" in post and "(https://forge.puppet.com/modules/Alice1/widget)" in post
    assert failures(post, discovery, tmp_path) == []


def test_generated_wording_never_uses_the_bare_word_puppet_for_the_product():
    discovery = make_discovery([debut("carol", "older", "2026-09-05", requirements=[], endorsement="validated"),
                                debut("dave", "declared", "2026-08-05"),
                                debut("erin", "badge", "2026-07-05", requirements=[], endorsement="supported")])
    assert not BARE_PUPPET.search(ngen.NO_NEW_MODULES_SENTENCE)
    for module in discovery["modules"]:
        assert not BARE_PUPPET.search(ngen.published_earlier_note(module)) and not BARE_PUPPET.search(
            ngen.facts_line(module, discovery["requirement_labels"]))


# --- order ---------------------------------------------------------------------------------------

def test_one_list_newest_first_by_first_release_timestamp_then_slug_breaking_ties():
    by_date = [debut("zed", "late", "2026-11-20"), debut("aaaa", "early", "2026-11-02"), debut("mid", "middle", "2026-11-10")]
    assert block_slugs(generate(make_discovery(by_date))) == ["zed-late", "mid-middle", "aaaa-early"]
    same_day = [debut("alice", "later", "2026-11-05", time_str="18:00:00"), debut("zed", "sooner", "2026-11-05", time_str="09:00:00")]
    assert block_slugs(generate(make_discovery(same_day))) == ["alice-later", "zed-sooner"]
    tied = [debut("zed", "same", "2026-11-05"), debut("alice", "same", "2026-11-05"), debut("bob", "other", "2026-11-05")]
    assert block_slugs(generate(make_discovery(tied))) == ["alice-same", "bob-other", "zed-same"]


def test_catch_ups_sit_in_the_same_list_after_newer_modules_and_spotlights_follow_the_same_order():
    discovery = make_discovery(WITH_CATCH_UP)
    assert block_slugs(generate(discovery)) == ["bob-gadget", "alice-widget", "carol-older"]
    content = make_content(discovery, spotlights=[{"slug": "bob-gadget", "title": "Gadgets", "write_up": "About gadgets."},
                                                  {"slug": "alice-widget", "title": "Widgets", "write_up": "About widgets."}])
    post = generate(discovery, content)
    assert post.index("### Gadgets") < post.index("### Widgets")


def test_the_list_heading_and_lead_in_come_from_the_template_and_the_template_tail_is_emitted_whole():
    post = generate(make_discovery(WITH_CATCH_UP))
    parts = ngen.split_template(TEMPLATE)
    fill = {"MONTH_NAME": "November", "YEAR": "2026", "CATCH_UP_LOOKBACK_MONTHS": "12"}
    lead_in = ngen._fill(ngen.strip_comments(parts["list_intro"]).strip("\n"), fill)
    assert lead_in.startswith(LIST_H + " November 2026") and (lead_in + "\n\n---\n\n### ") in post
    tail = ngen._fill(ngen.strip_comments(parts["tail"]).strip("\n"), fill)
    assert post.rstrip().endswith(ngen.tidy(tail).strip())          # criteria, publish and closing sections, unchanged


# --- conditional pieces ------------------------------------------------------------------------

def test_published_earlier_appears_only_on_catch_up_entries():
    post = generate(make_discovery(WITH_CATCH_UP))
    assert post.count(ngen.PUBLISHED_EARLIER_MARKER) == 1
    block = post[post.index("### carol/older"):post.index(TAIL_H)]
    assert ("⏪ ***Published earlier:*** This module was first released in September 2026 but hasn't been "
            "featured before in our recaps.\n") in block
    stale = make_discovery(WITH_CATCH_UP)
    for record in stale["modules"]:
        record["catch_up_note"] = "An old, wordier note from an earlier discovery run."
    assert "old, wordier note" not in generate(stale)                          # the line is built from the date alone


def test_the_intro_counts_new_modules_publishers_and_earlier_arrivals_with_the_right_wording():
    with_catch_up = generate(make_discovery(WITH_CATCH_UP))
    assert ("This month we have **3 new modules** being featured from **3 publishers**. That includes **1 earlier "
            "arrival** that is now ready to try. Look for the \"Published earlier\" note on its entry.\n\n"
            "Let's take a look at the list!\n\n## New Puppet Forge Modules for") in with_catch_up
    same_owner = generate(make_discovery([debut("alice", "widget", "2026-11-05"), debut("alice", "older", "2026-09-05")]))
    assert "**2 new modules** being featured from **1 publisher**" in same_owner       # publishers are distinct owners
    assert "Look for the \"Published earlier\" note on its entry." in with_catch_up
    plural = generate(make_discovery(BASIC + [debut("carol", "one", "2026-08-05"), debut("dave", "two", "2026-09-05")]))
    assert "**2 earlier arrivals** that are now ready to try" in plural and "on their entries" in plural
    one = generate(make_discovery([debut("alice", "solo", "2026-11-05")]))
    assert "**1 new module** being featured from **1 publisher**" in one and "earlier arrival" not in one.split(LIST_H)[0]
    assert "**1 publisher**.\n\nLet's take a look at the list!\n\n## New Puppet" in one         # no earlier-arrivals sentence
    two = generate(make_discovery([debut("alice", "a_one", "2026-11-05"), debut("alice", "a_two", "2026-11-06"),
                                   debut("bob", "b_one", "2026-11-07")]))
    assert "**3 new modules** being featured from **2 publishers**" in two
    mixed_case = generate(make_discovery([debut("Alice", "a_one", "2026-11-05"), debut("alice", "a_two", "2026-11-06")]))
    assert "**2 new modules** being featured from **1 publisher**" in mixed_case       # owners compare case-insensitively
    only_old = generate(make_discovery([debut("carol", "older", "2026-09-05"), debut("dave", "older_two", "2026-10-05")]))
    intro = only_old.split(LIST_H)[0]
    assert ngen.NO_NEW_MODULES_SENTENCE in intro and "being featured" not in intro
    assert ("No new module met the bar this month. The list includes **2 earlier arrivals** that are now ready to try. "
            "Look for the \"Published earlier\" note on their entries.\n\nLet's take a look at the list!\n\n") in intro
    single = generate(make_discovery([debut("carol", "older", "2026-09-05")])).split(LIST_H)[0]
    assert ngen.NO_NEW_MODULES_SENTENCE in single and "The list includes **1 earlier arrival** that is now ready to try." in single
    assert "on its entry" in single and single.count("Let's take a look") == 1


def test_an_empty_month_is_refused():
    discovery = make_discovery([debut("alice", "no_compat", "2026-11-05", requirements=[])])
    with pytest.raises(ngen.GenerationError, match="empty month"):
        generate(discovery, {"month": "November", "year": 2026, "modules": []})


def test_the_spotlight_section_exists_only_when_requested_and_has_no_code():
    discovery = make_discovery(BASIC)
    plain = generate(discovery)
    assert SPOTLIGHT_H not in plain and "SPOTLIGHT" not in plain
    content = make_content(discovery, spotlights=[{"slug": "alice-widget", "title": "Widgets", "write_up": "About widgets."},
                                                  {"slug": "bob-gadget", "title": "Gadgets", "write_up": "About gadgets."}])
    post = generate(discovery, content)
    assert post.index(SPOTLIGHT_H) < post.index(LIST_H)
    assert "**[alice/widget](https://forge.puppet.com/modules/alice/widget)** by [alice](https://forge.puppet.com/modules/alice)" in post
    spot = post[post.index(SPOTLIGHT_H):post.index(LIST_H)]
    assert "`" not in spot and "### Widgets" in spot and "### Gadgets" in spot


def test_an_intro_hook_in_the_content_yaml_is_rejected_even_when_empty(tmp_path, capsys):
    discovery = make_discovery(BASIC)
    for value in ("A line.", ""):
        content = make_content(discovery, intro_hook=value)
        assert any("intro_hook is no longer supported" in e for e in validate(content, discovery)[0])
        assert ngen.main(write_inputs(tmp_path, discovery, content)) == 1
        assert "intro_hook is no longer supported" in capsys.readouterr().err
    assert not list((tmp_path / "posts").glob("*"))


def test_the_launch_comment_is_stripped_and_a_launch_post_is_flagged(tmp_path, capsys):
    discovery = make_discovery(WITH_CATCH_UP, featured_count=0)
    assert "LAUNCH" not in generate(discovery)
    assert ngen.main(write_inputs(tmp_path, discovery)) == 0
    assert "launch post" in capsys.readouterr().err


# --- content validation --------------------------------------------------------------------------

def validate(content, discovery):
    return ngen.validate_content(content, discovery, "November", 2026)


def test_valid_content_has_no_errors_and_the_month_must_match_the_window():
    discovery = make_discovery(BASIC)
    assert validate(make_content(discovery), discovery) == ([], [])
    assert any("October" in e for e in validate(make_content(discovery, month="October"), discovery)[0])


def test_every_included_slug_needs_exactly_one_entry_and_excluded_or_unknown_slugs_are_errors():
    discovery = make_discovery(BASIC + [debut("carol", "no_compat", "2026-11-07", requirements=[])])
    content = make_content(discovery)
    assert any("bob-gadget" in e and "no modules entry" in e
               for e in validate({**content, "modules": content["modules"][:1]}, discovery)[0])
    assert any("alice-widget" in e and "2 entries" in e
               for e in validate({**content, "modules": content["modules"] + content["modules"][:1]}, discovery)[0])
    extra = {**content, "modules": content["modules"] + [{"slug": "carol-no_compat", "description": TWO},
                                                         {"slug": "ghost-nothing", "description": TWO}]}
    errors = validate(extra, discovery)[0]
    assert any("carol-no_compat" in e and "excluded" in e for e in errors)
    assert any("ghost-nothing" in e and "unknown" in e for e in errors)
    for slug in ("carol-no_compat", "ghost-nothing"):
        spot = make_content(discovery, spotlights=[{"slug": slug, "title": "T", "write_up": "W"}])
        assert any(f"spotlight {slug}" in e for e in validate(spot, discovery)[0])


def test_description_sentence_count_and_highlight_count_limits():
    discovery = make_discovery([debut("alice", "widget", "2026-11-05")])

    def check(text):
        return validate({"month": "November", "year": 2026, "modules": [{"slug": "alice-widget", "description": text}]}, discovery)

    assert check("One sentence only.") == ([], ["alice-widget: description has 1 sentence(s); aim for 2-3"])
    assert check("A. B. C.")[1] == []
    assert "5 sentences" in check("One. Two. Three. Four. Five.")[0][0] and check("")[0]
    content = make_content(discovery)
    content["modules"][0]["highlights"] = ["a", "b", "c", "d"]
    assert any("4 highlights" in e for e in validate(content, discovery)[0])


def test_the_bare_word_puppet_warns_for_the_product_but_not_for_generic_phrases_or_proper_names():
    discovery = make_discovery([debut("alice", "widget", "2026-11-05")])

    def warnings(text):
        content = make_content(discovery)
        content["modules"][0]["description"] = f"{text}. It is tidy."
        errors, found = validate(content, discovery)
        assert errors == []                                                    # a warning, never an error
        return found

    for generic in ("Ships Puppet code", "Uses Puppet manifests", "Uses a Puppet manifest", "The Puppet DSL", "Puppet language rules",
                    "Many Puppet modules", "Puppet classes", "A Puppet class", "Puppet resources", "A PUPPET CODE sample",
                    "Puppet Forge", "Puppet Core", "Puppet Enterprise", "Puppet Development Kit", "Puppet Bolt"):
        assert warnings(generic) == [], generic
    for product in ("It is compatible with Puppet", "Works with Puppet 8", "Puppet is required", "Puppet's agent",
                    "Puppet codex", "Puppet moduleish"):
        assert any("bare word 'Puppet'" in w for w in warnings(product)), product


# --- exit codes, through main() and as a real subprocess ----------------------------------------------

def test_generate_writes_the_post_with_the_conventional_name_and_validate_accepts_it(tmp_path):
    discovery = make_discovery(BASIC)
    assert ngen.main(write_inputs(tmp_path, discovery)) == 0
    post_path = tmp_path / "posts" / "new-modules-on-puppet-forge" / "2026-11 November 2026 New Modules on Puppet Forge.md"
    assert post_path.exists() and not list((tmp_path / "posts").glob("*.md"))    # in its own folder, not loose in posts/
    assert ngen.main(["--validate", str(post_path), "--discovery", str(tmp_path / "discovery.json"),
                      "--posts-dir", str(tmp_path / "posts")]) == 0


def test_bad_content_exits_non_zero_and_writes_nothing(tmp_path, capsys):
    discovery = make_discovery(BASIC)
    content = make_content(discovery)
    content["modules"] = content["modules"][:1]
    assert ngen.main(write_inputs(tmp_path, discovery, content)) == 1
    assert "bob-gadget" in capsys.readouterr().err and not list((tmp_path / "posts").rglob("*.md"))
    content = make_content(discovery)
    content["modules"][0]["description"] = "x" * 700 + ". Two."
    assert ngen.main(write_inputs(tmp_path, discovery, content)) == 1
    assert "character limit" in capsys.readouterr().err
    content["modules"][0]["description"] = "It uses `code` here. Two."
    assert ngen.main(write_inputs(tmp_path, discovery, content)) == 1
    assert "aren't allowed" in capsys.readouterr().err


def test_validate_exits_non_zero_on_a_bad_post_also_as_a_subprocess(tmp_path, capsys):
    discovery = make_discovery(BASIC)
    assert ngen.main(write_inputs(tmp_path, discovery)) == 0
    post_path = next((tmp_path / "posts").rglob("*.md"))
    post_path.write_text(post_path.read_text(encoding="utf-8") + "\n{{LEFT_OVER}}\n", encoding="utf-8")
    args = ["--validate", str(post_path), "--discovery", str(tmp_path / "discovery.json"), "--posts-dir", str(tmp_path / "posts")]
    assert ngen.main(args) == 1 and "placeholder tokens" in capsys.readouterr().err
    completed = subprocess.run([sys.executable, str(ROOT / "scripts" / "new_modules_generate.py"), *args],
                               capture_output=True, text=True, encoding="utf-8")
    assert completed.returncode == 1 and "Validation FAILED" in completed.stderr


def test_a_post_that_does_not_validate_after_generation_exits_non_zero(tmp_path, capsys):
    discovery = make_discovery(BASIC)
    args = write_inputs(tmp_path, discovery)
    (new_modules_posts(tmp_path / "posts") / "2026-10 October 2026 New Modules on Puppet Forge.md").write_text(
        "[x](https://forge.puppet.com/modules/alice/widget)", encoding="utf-8")        # alice/widget is already featured
    assert ngen.main(args) == 1 and "already featured" in capsys.readouterr().err


def test_missing_inputs_and_a_multi_month_window_without_month_exit_non_zero(tmp_path, capsys):
    assert ngen.main(["--discovery", str(tmp_path / "nope.json"), "--content", str(tmp_path / "nope.yaml")]) == 1
    assert ngen.main(["--validate", str(tmp_path / "nope.md"), "--discovery", str(tmp_path / "nope.json")]) == 1
    discovery = make_discovery(BASIC, window=(nmd.month_window(2026, 1)[0], nmd.month_window(2026, 11)[1]))
    assert ngen.main(write_inputs(tmp_path, discovery)) == 1
    assert "--month and --year" in capsys.readouterr().err


def test_template_anchors_are_all_present_and_a_missing_one_fails_clearly():
    parts = ngen.split_template(TEMPLATE)
    assert set(parts) == {"header", "spotlight_block", "list_intro", "module_block", "tail"}
    assert "SPOTLIGHT_USAGE" not in parts["spotlight_block"] and parts["tail"].startswith(TAIL_H)
    assert parts["header"].startswith(STRUCTURE.title) and parts["list_intro"].startswith(LIST_H)
    with pytest.raises(ngen.GenerationError, match="Spotlight"):
        ngen.split_template(TEMPLATE.replace("{{SPOTLIGHT_TITLE_1}}", "{{SOMETHING_ELSE}}"))
    assert "{%" not in TEMPLATE and "%}" not in TEMPLATE

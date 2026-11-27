"""Plain-prose rules for LLM-written fields: a character allowlist plus a few belt-and-braces checks.

Root rule: written text never needs a link, a tag, code or block structure, because the template supplies every
link and heading. validate_content ALLOWS only letters, numbers, spaces, combining marks and a short punctuation
list (after NFKC) and refuses everything else, instead of trying to out-parse a Markdown dialect. The hostile and
look-alike strings live in tests/data/hostile_strings.yaml; these tests drive them.
"""

import re

import pytest

import new_modules_generate as ngen
from helpers import (PHISH, TWO, content_errors, corpus, discovery_for, entry, every_field, generate, hostile,
                     make_content, make_discovery, debut, spotlight, write_inputs, ROOT, TEMPLATE)
from lib import new_module_discovery as nmd
from lib import new_module_filters as nmf
from lib import posts_featured

CORPUS = corpus()
LIMITS = nmf.DEFAULT_CONFIG["content_limits"]
ALLOWED = nmf.DEFAULT_CONFIG["content_allowed_punctuation"]


def test_every_markup_character_is_refused_in_every_field_with_its_code_point():
    for char in CORPUS["markup_chars"]:
        for content in every_field(f"Plain words {char} more words."):
            assert any(f"U+{ord(char):04X}" in e for e in content_errors(content)), (char, content)


def test_control_format_and_symbol_characters_are_refused():
    for char in CORPUS["forbidden_chars"]:
        errors = content_errors(entry(description=f"Plain words{char}more words. Second sentence."))
        assert any("aren't allowed" in e and f"U+{ord(char):04X}" in e for e in errors), repr(char)


def test_hostile_text_is_refused_in_every_field():
    for case in CORPUS["content_reject"]:
        for content in every_field(case["text"]):
            errors = content_errors(content)
            assert errors, (case["text"], content)
            if "expect" in case:
                assert any(case["expect"] in e for e in errors), (case, errors)


def test_block_shaped_lines_are_refused_even_though_made_of_allowed_characters():
    for line in CORPUS["line_shapes"]:
        assert content_errors(spotlight(write_up=f"Fine opener.\n\n{line}\n\nFine closer.")), line
        assert content_errors(entry(description=line)), line
        assert content_errors(entry(highlights=[line])), line


def test_plain_prose_passes_in_every_field():
    for text in CORPUS["content_accept"]:
        for content in every_field(text):
            assert content_errors(content) == [], (text, content)


def test_the_error_names_the_field_and_says_what_is_allowed_and_how_to_write_an_underscore_name():
    message = next(e for e in content_errors(entry(description="Uses <name> and a=b. Fine.")) if "aren't allowed" in e)
    assert message.startswith("mallory-trap description:")
    assert "'<' (U+003C)" in message and "'=' (U+003D)" in message
    assert "Write plain prose" in message and ". , ; : ! ? ' \" - ( ) / & % + $" in message
    errors = content_errors(entry(description="It manages proxmox_virtual_environment. Done."))
    assert any("'_' (U+005F)" in e and "proxmox virtual environment" in e for e in errors)


def test_overlapping_checks_each_name_their_own_reason():
    # The allowlist already refuses these characters; the specific checks give the writer a clearer message.
    for text, reason in {"It does {{TOKEN}} thing. Fine.": "placeholder token", "A thing <!-- note --> here. Fine.": "HTML comment",
                         "A thing <img src=x> here. Fine.": "raw HTML tag"}.items():
        assert any(reason in e for e in content_errors(entry(description=text))), text
    assert any("single line" in e for e in content_errors(entry(description="Two\nlines. Really.")))


def test_nothing_is_stripped_and_nfkc_folds_look_alikes_before_every_check(tmp_path):
    text = "{<x>% github a/b %<y>}"
    assert ngen.normalize_text(text) == text                      # stripping the brackets would build a Liquid tag
    assert ngen.normalize_text("［guide］（//phish.example）") == "[guide](//phish.example)"
    discovery = discovery_for(hostile())
    folded = "Ｆｕｌｌｗｉｄｔｈ text… （aside）. Second one."
    assert content_errors(entry(description=folded)) == []
    post = ngen.generate_post(TEMPLATE, discovery, {"month": "November", "year": 2026, **entry(description=folded)},
                              "November", 2026)
    assert "Fullwidth text... (aside). Second one." in post       # published exactly as validated
    assert ngen.normalize_text(ngen.normalize_text(folded)) == ngen.normalize_text(folded)


def test_newline_rules_single_line_fields_versus_write_up_paragraphs():
    assert content_errors(entry(description="Two\nlines. Really."))
    assert content_errors(entry(highlights=["Two\nlines"]))
    assert content_errors(spotlight(title="Two\nlines"))
    assert content_errors({**entry(), "intro_hook": "Two\nlines"})
    assert content_errors(spotlight(write_up="First paragraph.\n\nSecond paragraph.\nstill second.")) == []
    assert any("indented" in e for e in content_errors(spotlight(write_up="Opener.\n\n    indented words\n\nCloser.")))
    assert content_errors(entry(description=TWO + "\n", highlights=["A point\n"])) == []     # YAML block scalar


def test_over_length_fields_are_rejected_at_the_configured_limit():
    builders = {
        "description": ("description_max_chars", lambda s: entry(description=s)),
        "highlight": ("highlight_max_chars", lambda s: entry(highlights=[s])),
        "write_up": ("write_up_max_chars", lambda s: spotlight(write_up=s)),
        "intro_hook": ("intro_hook_max_chars", lambda s: {**entry(), "intro_hook": s}),
        "title": ("title_max_chars", lambda s: spotlight(title=s)),
    }
    for field, (limit_key, build) in builders.items():
        limit = LIMITS[limit_key]
        at_limit = ("word " * limit)[:limit].strip()
        assert not any("character limit" in e for e in content_errors(build(at_limit))), field
        assert any("character limit" in e and field in e for e in content_errors(build("x" * (limit + 1)))), field


def test_config_supplies_and_validates_the_limits_and_the_allowed_punctuation(tmp_path, capsys):
    shipped = nmf.load_filters_config(ROOT / "config" / "new_modules_filters.yaml")
    assert shipped["content_limits"] == LIMITS and shipped["content_allowed_punctuation"] == ALLOWED
    assert not set(CORPUS["markup_chars"]) & set(ALLOWED)
    with pytest.raises(nmf.ConfigError, match="content_limits"):
        nmf.normalize_config({"content_limits": {"description_max_chars": 0}})
    for bad in ("", ".<", "._", ".\\", ".\n", ".\u200b", 5):
        with pytest.raises(nmf.ConfigError, match="content_allowed_punctuation"):
            nmf.normalize_config({"content_allowed_punctuation": bad})
    # A narrower setting is honoured end to end, through the command line.
    discovery = make_discovery([debut("alice", "widget", "2026-11-05")])
    content = make_content(discovery)
    content["modules"][0]["description"] = "It works (mostly). It is fine."
    args = write_inputs(tmp_path, discovery, content)
    assert ngen.main(args) == 0                                      # parentheses are allowed by default
    narrow = tmp_path / "narrow.yaml"
    narrow.write_text('content_allowed_punctuation: ".,"\n', encoding="utf-8")
    assert ngen.main(args + ["--config", str(narrow)]) == 1
    assert "'(' (U+0028)" in capsys.readouterr().err


def test_a_spotlight_usage_field_is_rejected_with_a_clear_message():
    errors = content_errors(spotlight(usage="include demo"))
    assert any("spotlight mallory-trap: spotlight usage is no longer supported; describe the module in prose" in e
               for e in errors)
    assert "usage_max_chars" not in LIMITS


def test_an_empty_usage_key_is_harmless_and_renders_no_code():
    content = spotlight(usage="")
    assert content_errors(content) == []
    post = generate(discovery_for(hostile(), users={"mallory": {"display_name": "Mallory"}}),
                    {"month": "November", "year": 2026, **content})
    spot = post[post.index("## Spotlight"):post.index(ngen.LIST_HEADING)]
    assert "`" not in spot and "### A title" in spot


def test_a_spotlight_usage_field_makes_the_command_exit_non_zero_and_write_no_file(tmp_path, capsys):
    discovery = make_discovery([debut("alice", "widget", "2026-11-05")])
    content = make_content(discovery, spotlights=[
        {"slug": "alice-widget", "title": "Widgets", "write_up": "About widgets.", "usage": "include widget"}])
    args = write_inputs(tmp_path, discovery, content)
    explicit = tmp_path / "elsewhere" / "post.md"
    assert ngen.main(args) == 1
    assert ngen.main(args + ["--output", str(explicit)]) == 1
    assert "spotlight usage is no longer supported" in capsys.readouterr().err
    assert not list((tmp_path / "posts").glob("*")) and not explicit.exists() and not explicit.parent.exists()


def test_hand_edited_catch_up_notes_and_requirement_labels_get_the_same_rules_as_written_text():
    from helpers import discover
    result, _ = discover([debut("early", "old", "2026-04-10")])
    record = result.records[0]
    discovery = {"window": {"start": "2026-11-01", "end": "2026-11-30"}, "catch_up_lookback_months": 12,
                 "requirement_labels": {"puppet": "Puppet Core"}, "featured_count": 0, "modules": result.records}
    content = {"modules": [{"slug": record["slug"], "description": TWO}]}
    assert ngen.generate_post(TEMPLATE, discovery, content, "November", 2026)
    for bad in (f"First released. [x]({PHISH})", "First released. {% user x %}", "See www.example.invalid",
                "Note with `code`.", "Note\nwith a newline.", "x" * 700):
        record["catch_up_note"] = bad
        with pytest.raises(ngen.GenerationError, match="catch_up_note"):
            ngen.generate_post(TEMPLATE, discovery, content, "November", 2026)
    module = {"puppet_requirement": ">= 7", "puppet_requirement_name": "puppet", "kind": "debut"}
    for bad in ("Puppet_Core", "[Puppet Core](https://x.invalid)", "Puppet Core {% user x %}", "Puppet\nCore"):
        with pytest.raises(ngen.GenerationError, match="requirement label"):
            ngen.facts_line(module, {"puppet": bad})


def test_a_generated_59_module_post_with_41_catch_ups_validates(tmp_path):
    """Launch simulation: 18 November debuts and 41 earlier arrivals, one list in first-release order."""
    from helpers import discover, discovery_from
    modules = [debut(f"owner{i:02d}", f"mod{i:02d}", f"2026-11-{1 + i % 25:02d}") for i in range(18)]
    modules += [debut(f"early{i:02d}", f"old{i:02d}", f"2026-{1 + i % 10:02d}-{5 + i % 20:02d}") for i in range(41)]
    result, _ = discover(modules)
    discovery = discovery_from(result.records)
    slugs = [m["slug"] for m in discovery["modules"] if m["decision"] == "include"]
    assert len(slugs) == 59
    content = {"month": "November", "year": 2026, "intro_hook": "Fifty-nine modules to look at this month.",
               "spotlights": [{"slug": slugs[3], "title": "A tidy module", "write_up": "First paragraph.\n\nSecond one."}],
               "modules": [{"slug": s, "description": CORPUS["content_accept"][i % 6],
                            "highlights": ["Works with Hiera data", "Needs version 2.4.1 or later"]}
                           for i, s in enumerate(slugs)]}
    assert content_errors(content, discovery) == []
    post = ngen.generate_post(TEMPLATE, discovery, content, "November", 2026)
    assert post.count("Published earlier:") == 41
    assert ngen.validate_post(post, discovery, posts_dir=tmp_path) == []
    order = re.findall(r"^### (\w+)/", post, re.MULTILINE)
    assert [o[:5] for o in order[:41]] == ["early"] * 41 and [o[:5] for o in order[41:]] == ["owner"] * 18
    # The next month finds all 59 already featured, so none of the 41 earlier arrivals is repeated.
    (tmp_path / nmd.post_filename(2026, 11)).write_text(post, encoding="utf-8")
    december, _ = discover(modules, nmd.month_window(2026, 12), featured=posts_featured.build_featured_index(tmp_path))
    assert [r for r in december.records if r["decision"] == "include"] == []


def test_the_docs_keep_the_contracts_the_code_relies_on():
    skill = ROOT / ".claude"
    for path in ("skills/new-modules-roundup/SKILL.md", "skills/new-modules-roundup/references/post-polish.md",
                 "commands/new-modules.md"):
        assert "never edit" in (skill / path).read_text(encoding="utf-8").lower(), path
    polish = (skill / "skills/new-modules-roundup/references/post-polish.md").read_text(encoding="utf-8")
    assert "--allow-link" in polish and "--allow-link" in (skill / "commands/new-modules.md").read_text(encoding="utf-8")
    guide = (skill / "skills/new-modules-roundup/references/content-yaml.md").read_text(encoding="utf-8")
    assert "underscore" in guide.lower() and "plain name" in guide

"""validate_post: a generated post validates, and a hand-edited one cannot reintroduce a link, a tag, code,
Liquid or an excluded or repeated module. Hostile edits live in tests/data/hostile_strings.yaml.
"""

import json
import time

import new_modules_generate as ngen
from helpers import (DISCLOSURE_H, OTHER_H, SPOTLIGHT_H, STRUCTURE, TAIL_H, TEMPLATE, corpus, debut, discover, discovery_for, discovery_from, failures, generate,
                     good, hostile, make_content, make_discovery, make_module, new_modules_posts, post_for, release)
from lib import new_module_safety as safety

CORPUS = corpus()
OPENING, CLOSING, BLOCK = "Let's take a look at the list!", "See you next month!", "It manages a made-up service."
SPOTLIGHT = "\nW.\n"
ANCHORS = {"opening": OPENING, "closing": CLOSING, "block": BLOCK, "spotlight": SPOTLIGHT}


def edit(post, old, new):
    assert old in post, old
    return post.replace(old, new, 1)


def inject(post, anchor, payload):
    return edit(post, anchor, anchor + "\n\n" + payload + "\n")


# --- the corpus -----------------------------------------------------------------------------------------

def test_hostile_hand_edits_fail_after_the_opening_the_closing_and_inside_a_block_and_a_spotlight(tmp_path):
    discovery, post = good(tmp_path, spotlight=True)
    for case in CORPUS["post_reject"]:
        for place, anchor in ANCHORS.items():
            assert failures(inject(post, anchor, case["payload"]), discovery, tmp_path), (place, case["payload"])


def test_harmless_hand_edits_still_validate(tmp_path):
    discovery, post = good(tmp_path)
    for case in CORPUS["post_accept"]:
        assert failures(edit(post, BLOCK, case["payload"]), discovery, tmp_path) == [], case
    code_in_tail = edit(post, TAIL_H, TAIL_H + "\n\nUse `code` here.")                # code is only barred from the list
    assert failures(code_in_tail, discovery, tmp_path) == []
    assert failures(post, discovery, tmp_path) == []


def test_code_and_fence_tricks_cannot_hide_a_link_and_are_failures_themselves(tmp_path):
    discovery, post = good(tmp_path, spotlight=True)
    for case in CORPUS["fence_cases"]:
        if case.get("where") == "block":
            edited = edit(post, BLOCK, f"{BLOCK}\n\n{case['text']}\n")
        else:
            edited = edit(post, SPOTLIGHT, "\n" + case["text"] + "\n")
        found = "\n".join(failures(edited, discovery, tmp_path))
        assert found, case["name"]
        assert all(fragment in found for fragment in case.get("must", [])), (case["name"], found)
        assert not case.get("must_any") or any(f in found for f in case["must_any"]), (case["name"], found)
        assert not any(fragment in found for fragment in case.get("must_not", [])), (case["name"], found)


# --- structure ----------------------------------------------------------------------------------------

def test_leftover_tokens_and_comments_are_reported_by_name(tmp_path):
    discovery, post = good(tmp_path)
    assert any("placeholder tokens" in f for f in failures(post + "\n{{LEFT_OVER}}\n", discovery, tmp_path))
    assert any("HTML comment" in f for f in failures(post + "\n<!-- stray -->\n", discovery, tmp_path))


def test_a_missing_block_an_excluded_module_and_reordered_blocks_fail(tmp_path):
    discovery = make_discovery([debut("alice", "widget", "2026-11-05"), debut("bob", "gadget", "2026-11-06"),
                                debut("carol", "no_compat", "2026-11-07", requirements=[])])
    post = generate(discovery)
    assert any("bob-gadget" in f and "no block" in f
               for f in failures(post.replace("### bob/gadget", "### hidden/removed"), discovery, tmp_path))
    assert any("carol-no_compat" in f and "excluded module appears" in f
               for f in failures(post.replace("### bob/gadget", "### carol/no_compat"), discovery, tmp_path))
    swapped = post.replace("### alice/widget", "### TMP").replace("### bob/gadget", "### alice/widget") \
                  .replace("### TMP", "### bob/gadget")
    assert any("first-release order" in f for f in failures(swapped, discovery, tmp_path))


def test_a_block_needs_its_forge_link_and_its_author_link(tmp_path):
    discovery = make_discovery([debut("alice", "widget", "2026-11-05"), debut("bob", "gadget", "2026-11-06")])
    post = generate(discovery)
    no_forge = post.replace("](https://forge.puppet.com/modules/alice/widget)", "](https://example.invalid)")
    assert any("alice-widget" in f and "Forge link" in f for f in failures(no_forge, discovery, tmp_path))
    no_author = post.replace("](https://forge.puppet.com/modules/bob)", "](https://example.invalid)")
    assert any("bob-gadget" in f and "author link" in f for f in failures(no_author, discovery, tmp_path))


def test_a_block_may_link_only_to_the_forge_or_its_own_source(tmp_path):
    discovery, post = good(tmp_path)
    other_source = post.replace("](https://github.com/mallory/trap)", "](https://github.com/someone/else)")
    assert any("neither a Forge URL nor the module's source URL" in f for f in failures(other_source, discovery, tmp_path))


def heading_text(heading):
    """A heading as a post writes it: the list heading carries the month and year after the template's fixed words."""
    return heading.line + (" November 2026" if heading.prefix else "")


def test_every_template_heading_but_spotlight_is_required_once_and_in_the_template_order(tmp_path):
    discovery, post = good(tmp_path, spotlight=True)
    assert [h.line for h in STRUCTURE.headings][0] == SPOTLIGHT_H                    # the template's own order
    for heading in STRUCTURE.headings:
        text = heading_text(heading)
        assert text in post, text                                                     # the generator emitted all of them
        assert any("appears 2 times" in f for f in failures(inject(post, BLOCK, text), discovery, tmp_path)), text
    for heading in STRUCTURE.headings:
        if heading.key == "list":
            continue                                       # its own message, 'the module list section ... is missing'
        gone = post.replace(heading_text(heading) + "\n", "", 1)
        found = failures(gone, discovery, tmp_path)
        assert any(heading.line in f for f in found) == (heading.key != "spotlight"), (heading.line, found)
    assert any(DISCLOSURE_H in f for f in failures(post[:post.index(DISCLOSURE_H)], discovery, tmp_path))
    first, second = STRUCTURE.headings[2].line, STRUCTURE.headings[3].line          # the tail and the section after it
    swapped = post.replace(first, "TMP", 1).replace(second, first, 1).replace("TMP", second, 1)
    assert any("out of order" in f for f in failures(swapped, discovery, tmp_path))
    text = ("intro\n\n" + TAIL_H + "\n\n```\n" + TAIL_H + "\n```\n\nSee " + TAIL_H + ".")
    assert len(ngen.find_headings(ngen.mask_code(text)[0])["tail"]) == 1      # whole lines outside code only


def test_the_title_and_tags_line_are_checked_against_the_template_not_against_the_code(tmp_path):
    discovery, post = good(tmp_path)
    title = STRUCTURE.title.replace("{{MONTH_NAME}}", "November").replace("{{YEAR}}", "2026")
    assert post.startswith(title + "\n")
    assert any("title" in f and "October" in f for f in failures(post.replace(title, title.replace("November", "October"), 1),
                                                                 discovery, tmp_path))
    assert any("title is missing" in f for f in failures(post.replace(title + "\n", "", 1), discovery, tmp_path))
    assert any("2 '# ' title lines" in f for f in failures(inject(post, BLOCK, title), discovery, tmp_path))
    in_code = "```\n" + title + "\n```"
    assert failures(inject(post, BLOCK, in_code), discovery, tmp_path)               # fails for the fence, not the title
    assert not any("title" in f for f in failures(inject(post, BLOCK, in_code), discovery, tmp_path))
    # The same post against a template with another title, other headings and another tags line.
    other = TEMPLATE.replace(STRUCTURE.title, "# Another Series – {{MONTH_NAME}} {{YEAR}}")
    other = other.replace(STRUCTURE.tags, "**Tags:** #something #else").replace(OTHER_H[0], "## A Reworded Heading")
    assert other != TEMPLATE and STRUCTURE.title not in other and OTHER_H[0] not in other
    found = "\n".join(failures(post, discovery, tmp_path, template_text=other))
    assert "Another Series" in found and "#something #else" in found and "A Reworded Heading" in found
    content = make_content(discovery)
    own = ngen.generate_post(other, discovery, content, "November", 2026)
    assert own.startswith("# Another Series – November 2026") and "A Reworded Heading" in own and "#something #else" in own
    assert failures(own, discovery, tmp_path, template_text=other) == []
    assert any("title" in f for f in failures(own, discovery, tmp_path))              # and not against the shipped one


def test_a_window_spanning_months_accepts_any_month_in_the_title_but_still_wants_the_template_wording(tmp_path):
    discovery, post = good(tmp_path)
    title = STRUCTURE.title.replace("{{MONTH_NAME}}", "November").replace("{{YEAR}}", "2026")
    discovery["window"] = {"start": "2026-01-01", "end": "2026-10-31"}
    assert failures(post, discovery, tmp_path) == []
    assert failures(post.replace(title, title.replace("November", "October"), 1), discovery, tmp_path) == []
    assert any("title" in f for f in failures(post.replace(title, "# Something Else – November 2026", 1), discovery, tmp_path))


def test_published_earlier_lines_and_the_intro_sentence_must_match_the_earlier_arrivals(tmp_path):
    import re
    discovery = make_discovery([debut("alice", "widget", "2026-11-05"), debut("carol", "older", "2026-09-05")])
    post = generate(discovery)
    no_line = re.sub(r"^⏪ .*\n", "", post, flags=re.MULTILINE)
    assert any("carol-older" in f and "missing its 'Published earlier'" in f for f in failures(no_line, discovery, tmp_path))
    extra = edit(post, "### alice/widget 1.0.0\n", "### alice/widget 1.0.0\n\n⏪ ***Published earlier:*** nope\n")
    assert any("alice-widget" in f and "not an earlier arrival" in f for f in failures(extra, discovery, tmp_path))
    reworded = edit(post, "was first released in September 2026 but", "was first released in 2026 but")
    assert any("carol-older" in f and "not the fixed wording" in f for f in failures(reworded, discovery, tmp_path))
    no_sentence = re.sub(r" That includes [^\n]*", "", post)
    assert any("earlier-arrivals sentence is missing" in f for f in failures(no_sentence, discovery, tmp_path))
    only_debuts = make_discovery([debut("alice", "widget", "2026-11-05")])
    claimed = inject(generate(only_debuts), OPENING, "It has **1 earlier arrival** in it.")
    assert any("no earlier arrival is included" in f for f in failures(claimed, only_debuts, tmp_path))


def test_the_list_invitation_must_be_the_intros_final_paragraph_and_appear_once(tmp_path):
    discovery, post = good(tmp_path, spotlight=True)
    assert failures(post, discovery, tmp_path) == []
    moved = edit(post, OPENING + "\n\n", "")
    moved = edit(moved, "This month we have", OPENING + "\n\nThis month we have")        # first paragraph, not last
    assert any("final paragraph" in f for f in failures(moved, discovery, tmp_path))
    glued = edit(post, OPENING, "Thanks for reading. " + OPENING)                        # not its own paragraph
    assert any("final paragraph" in f for f in failures(glued, discovery, tmp_path))
    assert any("appears 2 times" in f and "take a look" in f for f in failures(inject(post, BLOCK, OPENING), discovery, tmp_path))


def test_spotlights_must_be_in_first_release_order(tmp_path):
    discovery = make_discovery([debut("alice", "widget", "2026-11-05"), debut("bob", "gadget", "2026-11-06")])
    spots = [{"slug": "alice-widget", "title": "Widgets", "write_up": "About widgets."},
             {"slug": "bob-gadget", "title": "Gadgets", "write_up": "About gadgets."}]
    post = generate(discovery, make_content(discovery, spotlights=spots))
    assert failures(post, discovery, tmp_path) == []
    first = "**[alice/widget](https://forge.puppet.com/modules/alice/widget)** by [alice](https://forge.puppet.com/modules/alice)"
    second = "**[bob/gadget](https://forge.puppet.com/modules/bob/gadget)** by [bob](https://forge.puppet.com/modules/bob)"
    swapped = post.replace(first, "TMP").replace(second, first).replace("TMP", second)
    assert any("spotlights are not in first-release order" in f for f in failures(swapped, discovery, tmp_path))


def test_the_facts_line_may_not_use_the_bare_word_puppet_for_the_product(tmp_path):
    discovery, post = good(tmp_path)
    assert "🧩 Puppet Core >= 7.0.0 < 9.0.0" in post
    for bad in ("🧩 Puppet >= 7.0.0 < 9.0.0", "🧩 Supports: Debian · puppet >= 7", "🧩 PUPPET 7.0.0"):
        edited = post.replace("🧩 Puppet Core >= 7.0.0 < 9.0.0", bad)
        assert any("bare word 'Puppet'" in f for f in failures(edited, discovery, tmp_path)), bad


def test_a_module_already_featured_in_an_earlier_post_fails_unless_it_is_the_posts_own_file(tmp_path):
    discovery = make_discovery([debut("alice", "widget", "2026-11-05")])
    post = generate(discovery)
    earlier = new_modules_posts(tmp_path) / "2026-10 October 2026 New Modules on Puppet Forge.md"
    earlier.write_text("[x](https://forge.puppet.com/modules/Alice/widget)", encoding="utf-8")
    assert any("alice-widget" in f and "already featured in 2026-10 October 2026" in f
               for f in failures(post, discovery, tmp_path))
    earlier.unlink()
    own = new_modules_posts(tmp_path) / "2026-11 November 2026 New Modules on Puppet Forge.md"
    own.write_text(post, encoding="utf-8")
    assert failures(post, discovery, tmp_path, post_path=own) == []
    assert failures(post, discovery, tmp_path) != []                 # without the exclusion it looks featured


def test_a_fence_left_open_in_one_block_runs_into_the_next_and_fails(tmp_path):
    other = make_module(owner="zed", name="second", releases=[release("1.0.0", "2026-11-09")],
                        source="https://github.com/zed/second")
    result, _ = discover([hostile(source="https://github.com/mallory/trap"), other])
    discovery = discovery_from(result.records)
    post = generate(discovery)
    assert failures(post, discovery, tmp_path) == []
    fence = "```\n\n"
    at = post.index("### zed/second")
    assert any("never closed" in f for f in failures(post[:at] + fence + post[at:], discovery, tmp_path))
    both = post[:at] + fence + post[at:]
    marker = both.rindex("\U0001F9E9")
    assert any("zed-second" in f and "no block" in f
               for f in failures(both[:marker] + fence + both[marker:], discovery, tmp_path))


# --- links ---------------------------------------------------------------------------------------------------

def test_template_links_are_derived_from_the_template_and_nothing_else_is_allowed_outside_blocks(tmp_path):
    links = ngen.template_links(TEMPLATE)
    assert "https://forge.puppet.com" in links and "https://slack.puppet.com/" in links
    assert not any("{{" in link for link in links)
    assert ngen.template_links(TEMPLATE + "\n[extra](https://example.invalid/extra)\n") == links | {"https://example.invalid/extra"}
    assert ngen.with_www_forms({"https://www.example.invalid/a"}) == {"https://www.example.invalid/a", "www.example.invalid/a"}


def test_allow_link_admits_a_hand_added_link_only_when_it_is_a_plain_http_url(tmp_path, capsys):
    discovery = discovery_for(hostile(source="https://github.com/mallory/trap"))
    related = "https://dev.to/someone/related-article-123"
    post = edit(post_for(discovery), CLOSING, f"{CLOSING} Related: [an article]({related}).")
    posts = tmp_path / "posts"
    import json
    (tmp_path / "discovery.json").write_text(json.dumps(discovery), encoding="utf-8")
    post_file = new_modules_posts(posts) / "2026-11 November 2026 New Modules on Puppet Forge.md"
    post_file.write_text(post, encoding="utf-8")
    base = ["--validate", str(post_file), "--discovery", str(tmp_path / "discovery.json"), "--posts-dir", str(posts)]
    assert ngen.main(base) == 1 and related in capsys.readouterr().err
    assert ngen.main(base + ["--allow-link", related]) == 0
    assert ngen.main(base + ["--allow-link", "https://other.example/x"]) == 1      # the wrong link does not help
    assert ngen.main(base + ["--allow-link", "javascript:alert(1)"]) == 1
    assert "plain http(s) URL" in capsys.readouterr().err


def test_the_forge_check_matches_the_whole_target_strictly():
    assert ngen._is_forge_url("https://forge.puppet.com")
    assert ngen._is_forge_url("https://forge.puppet.com/modules/Alice1/some_mod-2")
    for bad in ("https://forge.puppet.com>@evil.example", "https://forge.puppet.com @evil.example",
                "http://forge.puppet.com/x", "https://forge.puppet.com:8443/x", "https://user@forge.puppet.com/x",
                "https://forge.puppet.com.evil.example/x", "https://forge.puppet.com?next=//evil.example",
                "https://forge.puppet.com/x'y", "//forge.puppet.com/x"):
        assert not ngen._is_forge_url(bad), bad


def test_link_targets_are_read_whole_as_a_renderer_reads_them():
    assert "https://a.invalid/p(q) r > s" in ngen.link_targets("[x](https://a.invalid/p(q) r > s) after")
    assert ngen.link_targets("see https://forge.puppet.com'@evil.example/x now.") == ["https://forge.puppet.com'@evil.example/x"]
    assert ngen.link_targets("(see https://forge.puppet.com/modules/a/b).") == ["https://forge.puppet.com/modules/a/b"]
    assert ngen.link_targets("[r]:\n//evil.example/login") == ["//evil.example/login"]          # target on the next line
    assert ngen.link_targets("[r]: <https://forge.puppet.com/x>") == ["https://forge.puppet.com/x"]
    assert ngen.link_targets("[x](https://www.example.invalid/a) and https://www.example.invalid/a") == [
        "https://www.example.invalid/a", "www.example.invalid/a"]


def test_www_is_linked_after_any_punctuation_but_not_after_a_letter():
    for text in ("_www.x.invalid", "-www.x.invalid", "(www.x.invalid", ".www.x.invalid", "/www.x.invalid", "www.x.invalid"):
        assert ngen.link_targets(f"see {text} ok"), text
    assert ngen.link_targets("awww.x.invalid and 3www.x.invalid") == []
    for text in ("//www.x.invalid/a", "foo://www.x.invalid/a"):                  # Redcarpet links both
        assert "www.x.invalid/a" in ngen.link_targets(f"Docs at {text}"), text


def test_an_html_tag_is_escaped_only_by_an_odd_number_of_backslashes():
    bs = chr(92)
    assert not safety.has_html_tag(f"a {bs}<img> b") and not safety.has_html_tag(f"a {bs * 3}<img> b")
    assert safety.has_html_tag(f"a {bs * 2}<img> b") and safety.has_html_tag(f"a {bs * 4}<img> b")
    assert safety.has_html_tag("a <img> b") and not safety.has_html_tag("a < b and c > d")
    assert safety.has_html_tag("a <1 b> c") and safety.has_html_tag("a </9 b> c")      # a renderer starts a tag at '<' + digit too


def test_odd_whitespace_and_control_characters_are_reported_with_their_line(tmp_path):
    discovery, post = good(tmp_path)
    assert ngen.odd_characters(post) == []                      # a generated post has only spaces and newlines
    found = ngen.odd_characters(edit(post, BLOCK, "It manages a made-up\u00a0service\tnow."))
    assert [c for _, c in found] == ["'\\xa0'", "'\\t'"] and found[0][0] == found[1][0]


def test_masking_code_keeps_offsets_and_line_numbers():
    text = "a `code` b\n\n```\nfenced\n```\n\n[x](https://y.invalid)\n"
    masked, unclosed = ngen.mask_code(text)
    assert unclosed is None and len(masked) == len(text) and masked.count("\n") == text.count("\n")
    assert masked.index("[x]") == text.index("[x]") and "code" not in masked and "fenced" not in masked


def test_link_scanning_stays_fast_on_pathological_input():
    for text in ("www." * 50000, "](" * 100000, "a" * 200000, "a@" * 50000, "[r]: x\n" * 20000, "https://a" * 20000,
                 "[x](" * 50000):
        started = time.time()
        ngen.link_targets(text)
        assert time.time() - started < 5, text[:12]


def test_a_multi_month_title_wants_a_real_month_name_and_a_four_digit_ascii_year(tmp_path):
    discovery, post = good(tmp_path)
    title = STRUCTURE.title.replace("{{MONTH_NAME}}", "November").replace("{{YEAR}}", "2026")
    discovery["window"] = {"start": "2026-01-01", "end": "2026-10-31"}
    for bad in ("Smarch 2026", "November 26", "November 20266", "November abcd", "2026", "November ٢٠٢٦"):
        wrong = STRUCTURE.title.replace("{{MONTH_NAME} {{YEAR}}", bad) if False else \
            title.replace("November 2026", bad)
        assert wrong != title
        assert any("title" in f for f in failures(post.replace(title, wrong, 1), discovery, tmp_path)), bad


def test_a_heading_inside_a_code_fence_is_not_counted_as_a_template_heading(tmp_path):
    discovery, post = good(tmp_path)
    found = failures(inject(post, BLOCK, "```\n" + TAIL_H + "\n" + DISCLOSURE_H + "\n```"), discovery, tmp_path)
    assert found                                              # the fence itself is a failure ...
    assert not any(" times" in f or "out of order" in f for f in found), found      # ... but not a duplicate heading


def test_the_intro_invitation_comes_from_the_template_not_from_the_code(tmp_path):
    discovery, post = good(tmp_path)
    other = TEMPLATE.replace(STRUCTURE.invitation, "Read on for the full list.")
    assert other != TEMPLATE and STRUCTURE.invitation not in other
    own = ngen.generate_post(other, discovery, make_content(discovery), "November", 2026)
    assert failures(own, discovery, tmp_path, template_text=other) == []
    assert any("Read on for the full list." in f for f in failures(post, discovery, tmp_path, template_text=other))
    assert any(STRUCTURE.invitation in f for f in failures(own, discovery, tmp_path))


def test_a_crlf_saved_post_validates_from_the_command_line_because_the_file_is_read_in_text_mode(tmp_path):
    discovery, post = good(tmp_path)
    assert failures(post, discovery, tmp_path) == []
    # validate_post itself refuses raw CRs (and, as a side effect, no longer recognises '## ...' lines that end
    # in one). That only matters to a library caller; the CLI reads the file with universal newlines.
    crlf = post.replace("\n", "\r\n")
    assert any(r"'\r'" in f for f in failures(crlf, discovery, tmp_path))
    (tmp_path / "discovery.json").write_text(json.dumps(discovery), encoding="utf-8")
    post_path = tmp_path / "crlf post.md"
    post_path.write_bytes(crlf.encode("utf-8"))
    assert ngen.main(["--validate", str(post_path), "--discovery", str(tmp_path / "discovery.json"),
                      "--posts-dir", str(tmp_path)]) == 0

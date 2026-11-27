"""The rule engine (scripts/lib/new_module_filters.py): each rule once, signals, overrides and labels. Offline."""

from datetime import date

import pytest

from helpers import LONG_README, ROOT, make_module, release
from lib import new_module_filters as nmf

CFG = nmf.normalize_config({})
WINDOW = (date(2026, 11, 1), date(2026, 11, 30))
OLDER = make_module(owner="bob", name="widget", releases=[
    release("1.0.0", "2020-01-01"), release("2.0.0", "2021-01-01"), release("3.0.0", "2022-01-01")])


def inputs(module, **kwargs):
    return nmf.ModuleInputs(module=module, **kwargs)


def ids(results):
    return [r.rule for r in results]


def fork_readme(sentence):
    return LONG_README + "\n\n" + sentence + "\n"


def adopted(changelog, debut="3.1.0"):
    return make_module(releases=[release(debut, "2026-11-06")], changelog=changelog)


# --- helpers over the module dict ---------------------------------------------------------------------

def test_first_release_counts_deleted_releases_and_is_dated_in_utc():
    module = make_module(releases=[release("0.1.0", "2025-12-30", deleted=True), release("0.2.0", "2026-11-06")])
    assert nmf.first_release_at(module).date() == date(2025, 12, 30) and nmf.debut_version(module) == "0.1.0"
    # 20:00 at -0800 is 04:00 UTC the next day: the roundup's date basis is UTC.
    zoned = make_module(releases=[release("1.0.0", "2026-10-31", time_str="20:00:00", offset="-0800")])
    assert nmf.first_release_at(zoned).date() == date(2026, 11, 1)
    assert nmf.first_release_at(make_module(releases=[])) is None


# --- one test per rule ------------------------------------------------------------------------------------

def test_s1_excludes_a_configured_owner_only():
    assert nmf.rule_s1(inputs(make_module(owner="puppetlabs")), CFG).rule == "S1_excluded_owner"
    assert nmf.rule_s1(inputs(make_module(owner="alice")), CFG) is None


def test_e1_excludes_a_module_whose_releases_are_all_deleted():
    assert nmf.rule_e1(inputs(make_module(releases=[release("1.0.0", "2026-11-01", deleted=True)])), CFG).rule == "E1_all_releases_deleted"
    some = make_module(releases=[release("1.0.0", "2026-11-01", deleted=True), release("1.0.1", "2026-11-02")])
    assert nmf.rule_e1(inputs(some), CFG) is None


def test_e2_excludes_a_deprecated_module():
    assert nmf.rule_e2(inputs(make_module(deprecated_at="2026-11-10 10:00:00 +0000")), CFG).rule == "E2_deprecated"
    assert nmf.rule_e2(inputs(make_module()), CFG) is None


def test_e3_needs_a_declared_puppet_requirement_or_a_testing_badge():
    def e3(**kwargs):
        return nmf.rule_e3(inputs(make_module(**kwargs)), CFG)

    assert e3(requirements=[{"name": "puppet", "version_requirement": ">= 7.0.0"}]) is None
    assert e3(requirements=[{"name": "some-other-tool", "version_requirement": ">= 1"},
                            {"name": "Puppet", "version_requirement": ">= 7.0.0"}]) is None       # among others, any case
    result = e3(requirements=[{"name": "some-other-tool", "version_requirement": ">= 1.0.0"}])
    assert result.rule == "E3_no_puppet_compat" and "1 other requirement listed" in result.evidence
    assert "some-other-tool" not in result.evidence and "endorsement none" in result.evidence
    assert "empty" in e3(requirements=[]).evidence
    for badge in ("validated", "supported"):
        assert e3(requirements=[], endorsement=badge) is None                    # the badges stand in for a requirement
    for badge in ("approved", "partner"):
        assert e3(requirements=[], endorsement=badge).rule == "E3_no_puppet_compat"
    readme = make_module(requirements=[], readme=LONG_README + "\nTested on Puppet 8.")
    assert nmf.rule_e3(inputs(readme, readme=readme["current_release"]["readme"]), CFG) is not None     # the README is not read


def test_eligibility_helpers_report_how_a_module_qualifies():
    assert nmf.eligible_via(make_module(), CFG) == "puppet_requirement"
    assert nmf.eligible_via(make_module(requirements=[], endorsement="validated"), CFG) == "validated"
    assert nmf.eligible_via(make_module(requirements=[], endorsement="supported"), CFG) == "supported"
    assert nmf.eligible_via(make_module(requirements=[]), CFG) is None
    assert nmf.puppet_requirement(make_module(), CFG) == ("puppet", ">= 7.0.0 < 9.0.0")
    assert nmf.puppet_requirement(make_module(requirements=[]), CFG) is None


def test_q1_excludes_placeholder_names_but_not_names_that_merely_contain_one():
    for name in ("test", "test2", "helloworld", "hello_world", "example", "demo", "sample3", "my_module", "foo", "bar", "tmp", "temp1", "Test"):
        assert nmf.rule_q1(inputs(make_module(name=name)), CFG).rule == "Q1_placeholder_name", name
    for name in ("widget", "testing_tools", "foobar", "examples_of", "nginx"):
        assert nmf.rule_q1(inputs(make_module(name=name)), CFG) is None, name


def test_q2_excludes_a_short_trimmed_readme_at_exactly_the_threshold_and_skips_an_unfetched_one():
    assert nmf.rule_q2(inputs(make_module(), readme="x" * 500), CFG) is None
    assert nmf.rule_q2(inputs(make_module(), readme="x" * 499), CFG).rule == "Q2_readme_too_short"
    assert nmf.rule_q2(inputs(make_module(), readme="  \n" + "x" * 100 + "\n\n  "), CFG) is not None      # whitespace trimmed
    assert "0 chars" in nmf.rule_q2(inputs(make_module(), readme=""), CFG).evidence
    assert nmf.rule_q2(inputs(make_module(), readme=None), CFG) is None


def test_q3_excludes_a_module_with_no_source():
    assert nmf.rule_q3(inputs(make_module(source="")), CFG).rule == "Q3_no_source"
    assert nmf.rule_q3(inputs(make_module(source=None)), CFG).rule == "Q3_no_source"
    assert nmf.rule_q3(inputs(make_module()), CFG) is None


def test_t1_excludes_a_module_that_an_older_same_name_module_names_as_its_successor():
    old = make_module(owner="bob", name="widget", superseded_by={"slug": "alice-widget", "uri": "/v3/modules/alice-widget"})
    result = nmf.rule_t1(inputs(make_module(), same_name=[old]), CFG)
    assert result.rule == "T1_supersedes_existing" and "bob-widget" in result.evidence
    assert nmf.rule_t1(inputs(make_module(), same_name=[make_module(owner="bob", name="widget", deprecated_for="Use alice/widget instead")]), CFG)
    assert nmf.rule_t1(inputs(make_module(), same_name=[make_module(owner="bob", name="widget", superseded_by={"slug": "carol-widget"})]), CFG) is None


def test_t2_excludes_a_module_whose_changelog_shares_versions_with_an_older_same_name_module():
    module = adopted("## 3.1.0\n- new\n\n## 3.0.0\n- old\n\n## 2.0.0\n- older\n")
    result = nmf.rule_t2(inputs(module, changelog=module["current_release"]["changelog"], same_name=[OLDER]), CFG)
    assert result.rule == "T2_continues_version_line" and "2 versions" in result.evidence and "bob-widget" in result.evidence
    gh_only = adopted("## 3.1.0\n- new\n\n## 0.4.0\n- gh only\n\n## 0.3.0\n- gh only\n")
    assert nmf.rule_t2(inputs(gh_only, changelog=gh_only["current_release"]["changelog"], same_name=[OLDER]), CFG) is None
    newer = make_module(owner="bob", name="widget", releases=[release("3.0.0", "2027-01-01")])
    assert nmf.rule_t2(inputs(adopted("## 3.0.0\n- x\n"), changelog="## 3.0.0\n", same_name=[newer]), CFG) is None
    text = "# Changelog\n## [1.2.3] - 2026-01-01\n### v1.2.2\n## Release 1.2.1\n**1.2.0**\n- 9.9.9 mentioned in a bullet\n"
    assert nmf._changelog_versions(text) == ["1.2.3", "1.2.2", "1.2.1", "1.2.0"]


def test_t3_excludes_a_linked_fork_phrase_and_only_signals_a_passing_mention():
    for sentence in ("This module is a fork of [alice/widget](https://forge.puppet.com/modules/alice/widget).",
                     "Forked from [the original project](https://example.invalid/original) in 2026.",
                     "A continuation of https://forge.puppet.com/modules/bob/widget with new features.",
                     "Successor to https://forge.puppet.com/modules/bob/widget, which is no longer maintained.",
                     "This was previously published as [bob-widget](https://example.invalid/bob)."):
        result = nmf.rule_t3(inputs(make_module(), readme=fork_readme(sentence)), CFG)
        assert result is not None and result.rule == "T3_declared_fork", sentence
    for sentence in ("The old option was removed from [the docs](https://example.invalid/docs) last year.",
                     "Agents can be transferred to a new [group](https://example.invalid/group).",
                     "Our reinforce of [x](https://example.invalid) policy.",
                     "This is a fork of an idea.\n\n[Docs](https://example.invalid/docs)",
                     "This is a fork of something we describe at length " + "word " * 40 + " see [docs](https://example.invalid)."):
        assert nmf.rule_t3(inputs(make_module(), readme=fork_readme(sentence)), CFG) is None, sentence
    removed = inputs(make_module(), readme=fork_readme("The old option was removed from [the docs](https://example.invalid/docs)."))
    assert nmf.signal_w3(removed, CFG) is None
    passing = inputs(make_module(), readme=fork_readme("Some people maintain a fork of an unrelated project; this module does not use it."))
    assert nmf.rule_t3(passing, CFG) is None
    assert nmf.signal_w3(passing, CFG).rule == "W3_fork_phrase_unlinked" and nmf.signal_w3(passing, CFG).verdict == nmf.SIGNAL
    backticked = inputs(make_module(), readme=fork_readme(
        "It supports Acme and Rival, the community fork of Acme by Example Group, tested in CI as well). "
        "* The `example/base` module is required."))
    assert nmf.rule_t3(backticked, CFG) is None and nmf.signal_w3(backticked, CFG) is not None


def test_t4_excludes_a_mature_debut_with_corroboration_and_w4_signals_one_without():
    mature = make_module(releases=[release("3.0.0", "2026-11-06")])
    result = nmf.rule_t4(inputs(mature, same_name=[OLDER]), CFG)
    assert result.rule == "T4_mature_debut" and "debut major 3" in result.evidence
    two = make_module(releases=[release("2.0.0", "2026-11-06")])
    assert nmf.rule_t4(inputs(two, changelog="## 2.0.0\n## 1.0.0\n"), CFG) is not None      # pre-debut changelog versions
    alone = inputs(two, changelog="## 2.0.0\n")
    assert nmf.rule_t4(alone, CFG) is None and nmf.signal_w4(alone, CFG).rule == "W4_major_debut_alone"
    below = make_module(releases=[release("1.4.0", "2026-11-06")])
    assert nmf.rule_t4(inputs(below, same_name=[OLDER], changelog="## 1.4.0\n## 1.0.0\n"), CFG) is None


def test_w1_w2_and_w5_are_signals_and_a_generic_name_alone_is_still_included():
    older = [make_module(owner=f"owner{i}", name="nginx", releases=[release("1.0.0", f"201{i}-01-01")]) for i in range(5)]
    module = make_module(name="nginx", releases=[release("1.0.0", "2026-11-06")])
    evaluation = nmf.evaluate(inputs(module, readme=LONG_README, changelog="", same_name=older), CFG)
    assert not evaluation.excluded and ids(evaluation.signals) == ["W1_same_name_exists"]
    debut = make_module(releases=[release("1.0.0", "2026-11-06")])
    assert nmf.signal_w2(inputs(debut, changelog="## 1.0.0\n## 0.2.0\n## 0.1.0\n"), CFG).rule == "W2_pre_forge_history"
    assert nmf.signal_w2(inputs(adopted("## 3.1.0\n## 3.0.0\n"), changelog="## 3.1.0\n## 3.0.0\n", same_name=[OLDER]), CFG) is None
    new_user = {"created_at": "2026-11-03 09:00:00 +0000"}
    assert nmf.signal_w5(inputs(make_module(), user=new_user, window=WINDOW), CFG).rule == "W5_new_account"
    on_first_day = {"created_at": "2026-11-01 00:00:00 +0000"}
    assert nmf.signal_w5(inputs(make_module(), user=on_first_day, window=WINDOW), CFG) is not None
    assert nmf.signal_w5(inputs(make_module(), user={"created_at": "2020-01-01 00:00:00 +0000"}, window=WINDOW), CFG) is None
    assert nmf.signal_w5(inputs(make_module(), user=None, window=WINDOW), CFG) is None
    assert nmf.signal_w5(inputs(make_module(), user=new_user), CFG) is None


# --- engine ----------------------------------------------------------------------------------------------

def test_every_exclusion_is_reported_with_an_id_verdict_and_evidence_and_signals_never_exclude():
    module = make_module(name="test", requirements=[], source="", releases=[release("1.0.0", "2026-11-06")])
    evaluation = nmf.evaluate(inputs(module, readme="", changelog=""), CFG)
    assert evaluation.excluded and {"Q1_placeholder_name", "E3_no_puppet_compat", "Q2_readme_too_short", "Q3_no_source"} <= set(ids(evaluation.hits))
    for hit in evaluation.hits:
        assert hit.rule in nmf.RULE_IDS and hit.verdict == nmf.EXCLUDE and hit.evidence
        assert set(hit.as_dict()) == {"rule", "verdict", "evidence"}
    clean = nmf.evaluate(inputs(make_module(), readme=LONG_README, changelog=""), CFG)
    assert not clean.excluded and clean.signals == []
    signalled = nmf.evaluate(inputs(make_module(releases=[release("2.0.0", "2026-11-06")]), readme=LONG_README, changelog="## 2.0.0\n"), CFG)
    assert signalled.signals and not signalled.excluded


def test_listing_rules_need_no_fetched_data_and_a_rule_can_be_toggled_off():
    module = make_module(requirements=[])
    assert ids(nmf.evaluate_listing(inputs(module), CFG)) == ["E3_no_puppet_compat"]
    off = nmf.normalize_config({"rules": {"E3_no_puppet_compat": False}})
    assert nmf.evaluate_listing(inputs(module), off) == []


# --- config and overrides ---------------------------------------------------------------------------------

def test_config_defaults_fill_in_and_the_shipped_file_loads_to_the_same_values():
    cfg = nmf.normalize_config(None)
    assert cfg["catch_up"]["lookback_months"] == 12 and cfg["catch_up"]["series_start"] == date(2026, 1, 1)
    assert cfg["eligibility"]["requirement_labels"] == {"puppet": "Puppet Core"}
    assert cfg["eligibility"]["waive_endorsements"] == ["validated", "supported"]
    shipped = nmf.load_filters_config(ROOT / "config" / "new_modules_filters.yaml")
    assert shipped["excluded_owners"] == ["puppetlabs"] and shipped["catch_up"]["notes"] == nmf.DEFAULT_CONFIG["catch_up"]["notes"]
    assert shipped["catch_up"]["lookback_months"] == 12 and shipped["force_include"] == [] and shipped["force_exclude"] == []


def test_a_bad_config_is_rejected():
    for entry in ({"slug": "alice-widget"}, {"slug": "alice-widget", "reason": "  "}):
        with pytest.raises(nmf.ConfigError, match="reason"):
            nmf.normalize_config({"force_include": [entry]})
    with pytest.raises(nmf.ConfigError):
        nmf.normalize_config({"rules": {"Z9_nope": True}})
    with pytest.raises(nmf.ConfigError, match="both"):
        nmf.normalize_config({"force_include": [{"slug": "a-b", "reason": "r"}], "force_exclude": [{"slug": "a-b", "reason": "r"}]})


def test_overrides_force_exclude_wins_force_include_rescues_but_never_scope_and_only_reports_a_change():
    exclude = nmf.normalize_config({"force_exclude": [{"slug": "alice-widget", "reason": "off topic"}]})
    decision, override = nmf.decide("alice-widget", [], exclude)
    assert decision == "exclude" and override["reason"] == "off topic"
    include = nmf.normalize_config({"force_include": [{"slug": "alice-widget", "reason": "checked by hand"}]})
    decision, override = nmf.decide("alice-widget", [nmf.RuleResult("T4_mature_debut", nmf.EXCLUDE, "evidence")], include)
    assert decision == "include" and override["overridden_rules"] == ["T4_mature_debut"]
    assert nmf.decide("alice-widget", [], include) == ("include", None)             # it changed nothing, so it is not reported
    scope = nmf.normalize_config({"force_include": [{"slug": "puppetlabs-x", "reason": "no"}]})
    assert nmf.decide("puppetlabs-x", [nmf.RuleResult("S1_excluded_owner", nmf.EXCLUDE, "out of scope")], scope) == ("exclude", None)


# --- labels ----------------------------------------------------------------------------------------------

def test_the_label_check_reports_only_disagreements_ignoring_slug_case_and_flagging_unevaluated_modules():
    labels = nmf.normalize_labels({
        "alice-widget": {"expected": "include", "reason": "new work"},
        "bob-widget": {"expected": "exclude", "reason": "an adoption"},
        "carol-gadget": {"expected": "include", "reason": "new work"},
        "dave-unseen": {"expected": "include", "reason": "not evaluated this run"},
        "alice1-mixed": {"expected": "include", "reason": "case"},
        "erin-broken": {"expected": "include", "reason": "fetch failed"},
    })
    hit = nmf.RuleResult("T2_continues_version_line", nmf.EXCLUDE, "shares versions")
    result = nmf.check_labels(labels, {"alice-widget": ("include", []), "bob-widget": ("include", []),
                                       "carol-gadget": ("exclude", [hit]), "Alice1-mixed": ("exclude", []),
                                       "erin-broken": None})
    assert [d["slug"] for d in result] == ["bob-widget", "carol-gadget", "alice1-mixed", "erin-broken"]
    assert result[1]["rules"] == ["T2_continues_version_line"] and result[3]["actual"] == "unknown"


def test_labels_are_validated_may_be_empty_and_the_shipped_file_loads():
    assert nmf.normalize_labels(None) == {} and nmf.normalize_labels({}) == {}
    with pytest.raises(nmf.ConfigError):
        nmf.normalize_labels({"alice-widget": {"expected": "maybe"}})
    assert isinstance(nmf.load_labels(ROOT / "config" / "new_modules_labels.yaml"), dict)

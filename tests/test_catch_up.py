"""Window and catch-up behaviour: pool boundaries, series start, featured memory, replay, and the discover script.

The discovery flow runs against a FakeForge (tests/helpers.py), so nothing touches the network.
"""

import json
from datetime import date

import new_modules_discover as ndisc
import new_modules_generate as ngen
from helpers import (NOV, TEMPLATE, FakeForge, by_slug, debut, discover, discovery_from, make_module, new_modules_posts,
                     release)
from lib import new_module_discovery as nmd
from lib import new_module_filters as nmf
from lib import posts_featured

CAL_START = nmf.normalize_config({"catch_up": {"lookback_months": 2, "series_start": "2020-01-01"}})


# --- window and pool arithmetic ---------------------------------------------------------------------

def test_calendar_arithmetic_for_months_windows_and_the_default_target():
    assert nmd.month_window(2026, 2) == (date(2026, 2, 1), date(2026, 2, 28))
    assert nmd.month_window(2028, 2)[1] == date(2028, 2, 29)
    assert nmd.previous_month(date(2026, 11, 26)) == (2026, 10) and nmd.previous_month(date(2026, 1, 3)) == (2025, 12)
    assert nmd.add_months(date(2026, 3, 31), -1) == date(2026, 2, 28)          # the day is clamped
    assert nmd.add_months(date(2026, 11, 1), -12) == date(2025, 11, 1)
    assert nmd.add_months(date(2026, 1, 15), -2) == date(2025, 11, 15)


def test_the_pool_runs_from_the_later_of_series_start_and_the_lookback_to_the_day_before_the_window():
    assert nmd.pool_range(date(2026, 11, 1), 12, date(2026, 1, 1)) == (date(2026, 1, 1), date(2026, 10, 31))
    assert nmd.pool_range(date(2026, 11, 1), 12, date(2026, 5, 1))[0] == date(2026, 5, 1)          # never before series start
    assert nmd.pool_range(date(2026, 11, 1), 2, date(2020, 1, 1)) == (date(2026, 9, 1), date(2026, 10, 31))
    assert nmd.pool_range(date(2026, 1, 1), 12, date(2026, 1, 1)) is None                          # empty at series start


def test_a_debut_on_the_first_or_last_day_of_the_window_is_in_it_and_the_next_day_or_the_day_before_is_not():
    modules = [debut("alice", "first_day", "2026-11-01"), debut("alice", "last_day", "2026-11-30"),
               debut("alice", "day_before", "2026-10-31"), debut("alice", "day_after", "2026-12-01")]
    records = by_slug(discover(modules)[0])
    assert records["alice-first_day"]["kind"] == "debut" and records["alice-last_day"]["kind"] == "debut"
    assert records["alice-day_before"]["kind"] == "catch_up"      # the pool ends the day before the window
    assert "alice-day_after" not in records


def test_the_lookback_boundary_is_exact_and_measured_in_utc():
    inside = debut("alice", "first_day", "2026-09-01")
    outside = debut("alice", "day_before", "2026-08-31")
    # 2026-08-31 17:00 at -0800 is 2026-09-01 01:00 UTC, so it is inside the pool.
    zoned = make_module(name="late_evening", releases=[release("1.0.0", "2026-08-31", time_str="17:00:00", offset="-0800")])
    assert set(by_slug(discover([inside, outside, zoned], cfg=CAL_START)[0])) == {"alice-first_day", "alice-late_evening"}


def test_window_debuts_are_candidates_pool_members_are_not_and_out_of_scope_or_duplicate_modules_are_dropped():
    classified = nmd.classify_by_debut(
        [debut("alice", "in_window", "2026-11-05"), debut("alice", "earlier", "2026-10-05")],
        NOV, nmd.pool_range(NOV[0], 12, date(2026, 1, 1)), ["puppetlabs"])
    assert [nmf.module_slug(m) for m, _ in classified.candidates] == ["alice-in_window"]
    assert [nmf.module_slug(m) for m, _ in classified.pool] == ["alice-earlier"]
    owned = debut("puppetlabs", "stdlib_new", "2026-11-05")
    classified = nmd.classify_by_debut([owned, owned, debut("alice", "dup", "2026-11-06"), debut("alice", "dup", "2026-11-06")],
                                       NOV, None, ["puppetlabs"])
    assert classified.out_of_scope == 1 and len(classified.candidates) == 1


# --- catch-up ------------------------------------------------------------------------------------------

def test_a_pool_member_that_now_qualifies_is_a_catch_up_and_records_how():
    modules = [debut("alice", "validated_later", "2026-04-10", requirements=[], endorsement="validated"),
               debut("alice", "declared", "2026-02-10"),
               debut("alice", "supported", "2026-03-10", requirements=[], endorsement="supported")]
    records = by_slug(discover(modules)[0])
    record = records["alice-validated_later"]
    assert record["kind"] == "catch_up" and record["decision"] == "include" and record["eligible_via"] == "validated"
    assert "catch_up_note" not in record                      # the line is built by the generator, one wording for all
    assert record["window_version"] is None and record["latest_version"] == "1.0.0"
    assert record["first_release_date"] == "2026-04-10"
    assert records["alice-declared"]["eligible_via"] == "puppet_requirement"
    assert records["alice-supported"]["eligible_via"] == "supported"


def test_a_pool_member_that_still_does_not_qualify_is_reported_and_not_fetched():
    result, forge = discover([debut("alice", "still_out", "2026-04-10", requirements=[])])
    record = by_slug(result)["alice-still_out"]
    assert record["decision"] == "exclude" and record["kind"] == "catch_up"
    assert record["rule_hits"][0]["rule"] == "E3_no_puppet_compat"
    assert "still ineligible: E3_no_puppet_compat" in nmd.pool_status_text(record)
    assert not any(call.startswith("get_module") for call in forge.calls)       # E3 runs on the listing payload


def test_a_featured_module_is_not_repeated_matched_ignoring_case_and_not_fetched():
    featured = {"alice-already_done": ["2026-05 May 2026 New Modules on Puppet Forge.md"],
                "alice1-mixed": ["2026-05 May 2026 New Modules on Puppet Forge.md"]}
    result, forge = discover([debut("alice", "already_done", "2026-04-10"), debut("Alice1", "mixed", "2026-04-10")],
                             featured=featured)
    records = by_slug(result)
    assert records["alice-already_done"]["decision"] == "exclude" and records["alice-already_done"]["status"] == "already_featured"
    assert records["Alice1-mixed"]["status"] == "already_featured"
    assert "already featured in 2026-05 May 2026" in nmd.pool_status_text(records["alice-already_done"])
    assert not any(call.startswith("get_module") for call in forge.calls)


def test_a_featured_module_that_debuted_in_the_window_is_excluded_so_a_post_cannot_repeat_it():
    featured = {"alice-dup_debut": ["2026-12 December 2026 New Modules on Puppet Forge.md"]}
    result, _ = discover([debut("alice", "dup_debut", "2026-11-05")], featured=featured)
    assert by_slug(result)["alice-dup_debut"]["rule_hits"][0]["rule"] == nmd.RULE_FEATURED


def test_nothing_before_series_start_is_ever_a_catch_up_unless_series_start_moves():
    modules = [debut("alice", "last_year", "2025-12-20")]
    assert by_slug(discover(modules)[0]) == {}
    cfg = nmf.normalize_config({"catch_up": {"series_start": "2025-12-01"}})
    record = by_slug(discover(modules, cfg=cfg)[0])["alice-last_year"]
    assert record["kind"] == "catch_up" and record["decision"] == "include"


def test_there_is_no_cap_on_catch_up_modules():
    modules = [debut("alice", f"mod{i:02d}", f"2026-{1 + i % 10:02d}-05") for i in range(60)]
    assert sum(1 for r in by_slug(discover(modules)[0]).values() if r["decision"] == "include") == 60


def test_overrides_force_exclude_force_include_and_unmatched_entries():
    cfg = nmf.normalize_config({"force_exclude": [{"slug": "alice-held", "reason": "off-topic upload"}],
                                "force_include": [{"slug": "alice-mature", "reason": "reviewed by hand"}]})
    result, _ = discover([debut("alice", "held", "2026-04-10"), debut("alice", "mature", "2026-11-05", requirements=[])], cfg=cfg)
    records = by_slug(result)
    assert records["alice-held"]["decision"] == "exclude" and records["alice-held"]["override"]["type"] == "force_exclude"
    assert "held back by force_exclude: off-topic upload" in nmd.pool_status_text(records["alice-held"])
    assert records["alice-mature"]["decision"] == "include" and records["alice-mature"]["override"]["type"] == "force_include"
    ghost = nmf.normalize_config({"force_exclude": [{"slug": "ghost-module", "reason": "gone"}]})
    assert any("ghost-module" in w for w in discover([debut("alice", "x_mod", "2026-11-05")], cfg=ghost)[0].warnings)


def test_debuts_and_catch_ups_share_one_list_ordered_by_first_release():
    result, _ = discover([debut("alice", "november", "2026-11-05"), debut("bob", "september", "2026-09-05")])
    assert [(r["slug"], r["kind"]) for r in result.records] == [("bob-september", "catch_up"), ("alice-november", "debut")]


def test_puppetlabs_modules_are_out_of_scope_and_not_listed():
    result, _ = discover([debut("puppetlabs", "audit_new", "2026-11-05")])
    assert result.records == [] and result.out_of_scope == 1


def test_the_window_version_is_the_newest_live_release_in_the_window():
    module = make_module(name="busy", releases=[
        release("0.1.0", "2026-11-02"), release("0.2.0", "2026-11-10"),
        release("0.3.0", "2026-11-20", deleted=True), release("0.4.0", "2026-12-02")])
    record = by_slug(discover([module])[0])["alice-busy"]
    assert record["window_version"] == "0.2.0" and record["window_version_date"] == "2026-11-10"
    assert record["releases_in_window"] == 2 and record["latest_version"] == "0.4.0" and record["debut_version"] == "0.1.0"


def test_the_author_name_falls_back_to_the_username_and_each_owner_is_fetched_once():
    modules = [debut("alice", "a_mod", "2026-11-05"), debut("alice", "a_two", "2026-11-06"),
               debut("bob", "b_mod", "2026-11-06"), debut("carol", "c_mod", "2026-11-07")]
    users = {"alice": {"display_name": "Alice Example"}, "bob": {"display_name": ""}}
    result, forge = discover(modules, users=users)
    records = by_slug(result)
    assert records["alice-a_mod"]["author_name"] == "Alice Example" and records["bob-b_mod"]["author_name"] == "bob"
    assert records["carol-c_mod"]["author_name"] == "carol"          # no user record at all
    assert records["alice-a_mod"]["owner_url"] == "https://forge.puppet.com/modules/alice"
    assert sum(1 for c in forge.calls if c == "get_user alice") == 1


def test_a_fetch_failure_is_recorded_without_aborting_the_run():
    result, _ = discover([debut("alice", "ok_mod", "2026-11-05"), debut("alice", "broken", "2026-11-06")], fail_slugs=["alice-broken"])
    records = by_slug(result)
    assert records["alice-ok_mod"]["decision"] == "include"
    assert records["alice-broken"]["rule_hits"][0]["rule"] == nmd.RULE_FETCH_FAILED
    assert len(result.fetch_errors) == 1 and "alice-broken" in result.fetch_errors[0]


# --- featured memory and sequential replay -------------------------------------------------------------

def write_post(posts_dir, window, result):
    """Generate the month's post from a discovery result, as the pipeline would."""
    included = [r for r in result.records if r["decision"] == "include"]
    if not included:
        return None
    month, year = window[0].strftime("%B"), window[0].year
    content = {"month": month, "year": year,
               "modules": [{"slug": r["slug"], "description": "It manages a service. It writes the configuration."} for r in included]}
    path = posts_dir / nmd.post_filename(year, window[0].month)
    path.write_text(ngen.generate_post(TEMPLATE, discovery_from(result.records, window), content, month, year), encoding="utf-8")
    return path


def corpus(month):
    """The Forge as it stands when the post for `month` is prepared. One module earns its badge in February."""
    return [debut("alice", "jan_declared", "2026-01-10"),
            debut("bob", "jan_badge_later", "2026-01-12", requirements=[], endorsement="validated" if month >= 2 else None),
            debut("carol", "feb_declared", "2026-02-09"), debut("dave", "mar_declared", "2026-03-04"),
            debut("erin", "jan_never", "2026-01-20", requirements=[]), debut("frank", "old_news", "2025-12-20")]


def test_sequential_replay_features_each_module_at_most_once_and_regenerating_a_month_ignores_its_own_post(tmp_path):
    posts = tmp_path / "posts"                    # the posts root; the posts themselves sit in its new-modules folder
    folder = new_modules_posts(posts)
    featured_by_month = {}
    for month in (1, 2, 3):
        window = nmd.month_window(2026, month)
        path = folder / nmd.post_filename(2026, month)
        result, _ = discover(corpus(month), window, featured=posts_featured.build_featured_index(posts, exclude_post=path))
        write_post(folder, window, result)
        featured_by_month[month] = [r["slug"] for r in result.records if r["decision"] == "include"]
    assert featured_by_month == {1: ["alice-jan_declared"],
                                 2: ["bob-jan_badge_later", "carol-feb_declared"],      # the badge earner is a catch-up
                                 3: ["dave-mar_declared"]}
    everything = [slug for slugs in featured_by_month.values() for slug in slugs]
    assert len(everything) == len(set(everything))
    assert "frank-old_news" not in everything and "erin-jan_never" not in everything
    # Re-running February with February's post on disk gives the same answer; without the exclusion it vanishes.
    feb, path = nmd.month_window(2026, 2), folder / nmd.post_filename(2026, 2)
    again, _ = discover(corpus(2), feb, featured=posts_featured.build_featured_index(posts, exclude_post=path))
    assert [r["slug"] for r in again.records if r["decision"] == "include"] == featured_by_month[2]
    naive, _ = discover(corpus(2), feb, featured=posts_featured.build_featured_index(posts))
    assert "carol-feb_declared" not in [r["slug"] for r in naive.records if r["decision"] == "include"]


# --- the script end to end, with the Forge faked ---------------------------------------------------------

def run_main(monkeypatch, tmp_path, forge, *argv):
    monkeypatch.setattr(ndisc, "ForgeClient", lambda session: forge)
    monkeypatch.setattr(ndisc.http_common, "make_session", lambda: None)
    posts, data = tmp_path / "posts", tmp_path / "data"
    new_modules_posts(posts)
    code = ndisc.main(["--posts-dir", str(posts), "--data-dir", str(data), "--delay", "0",
                       "--labels", str(tmp_path / "labels.yaml"), *argv])
    return code, data


def load(data, name="november_2026_new_modules.json"):
    return json.loads((data / name).read_text(encoding="utf-8"))


def test_main_writes_json_report_and_readmes(monkeypatch, tmp_path, capsys):
    modules = [debut("alice", "fresh", "2026-11-05"), debut("bob", "older", "2026-10-05"),
               debut("carol", "bad_one", "2026-11-06", requirements=[])]
    code, data = run_main(monkeypatch, tmp_path, FakeForge(modules), "--month", "November", "--year", "2026")
    assert code == 0
    payload = load(data)
    assert payload["window"] == {"start": "2026-11-01", "end": "2026-11-30"}
    assert payload["catch_up_window"] == {"start": "2026-01-01", "end": "2026-10-31"}
    assert payload["series_start"] == "2026-01-01" and payload["catch_up_lookback_months"] == 12
    assert [m["slug"] for m in payload["modules"] if m["decision"] == "include"] == ["bob-older", "alice-fresh"]
    assert (data / "new_modules_readmes" / "alice-fresh.md").exists()
    report = (data / "november_2026_new_modules_filter_report.md").read_text(encoding="utf-8")
    assert "## Catch-up pool (1)" in report and "E3_no_puppet_compat" in report
    out = capsys.readouterr()
    assert "Resolved range: 2026-11-01 to 2026-11-30" in out.err and "Catch-up modules: 1" in out.out


def test_main_report_only_writes_no_json_or_readmes(monkeypatch, tmp_path):
    code, data = run_main(monkeypatch, tmp_path, FakeForge([debut("alice", "fresh", "2026-11-05")]),
                          "--start-date", "2026-11-01", "--end-date", "2026-11-30", "--report-only")
    assert code == 0 and list(data.glob("*.md")) and not list(data.glob("*.json")) and not (data / "new_modules_readmes").exists()


def test_main_exits_2_when_some_fetches_fail(monkeypatch, tmp_path):
    forge = FakeForge([debut("alice", "ok_mod", "2026-11-05"), debut("alice", "broken", "2026-11-06")], fail_slugs=["alice-broken"])
    code, data = run_main(monkeypatch, tmp_path, forge, "--month", "November", "--year", "2026")
    assert code == 2 and "## Fetch errors (1)" in (data / "november_2026_new_modules_filter_report.md").read_text(encoding="utf-8")


def test_main_says_so_for_an_empty_month(monkeypatch, tmp_path, capsys):
    run_main(monkeypatch, tmp_path, FakeForge([debut("alice", "no_compat", "2026-11-05", requirements=[])]),
             "--month", "November", "--year", "2026")
    assert "EMPTY MONTH" in capsys.readouterr().out


def test_main_ignores_the_months_own_post(monkeypatch, tmp_path):
    posts = tmp_path / "posts"
    (new_modules_posts(posts) / nmd.post_filename(2026, 11)).write_text("[x](https://forge.puppet.com/modules/alice/fresh)", encoding="utf-8")
    _, data = run_main(monkeypatch, tmp_path, FakeForge([debut("alice", "fresh", "2026-11-05")]), "--month", "November", "--year", "2026")
    payload = load(data)
    assert payload["modules"][0]["decision"] == "include" and payload["featured_count"] == 0


def test_main_defaults_to_the_previous_month_and_requires_month_with_year(monkeypatch, tmp_path, capsys):
    class Args:
        month = year = start_date = end_date = None

    assert ndisc.resolve_window(Args, today=date(2026, 11, 26)) == (date(2026, 10, 1), date(2026, 10, 31))
    code, _ = run_main(monkeypatch, tmp_path, FakeForge([]), "--month", "November")
    assert code == 1 and "--month and --year" in capsys.readouterr().err


def test_main_series_start_override_lets_older_modules_in(monkeypatch, tmp_path):
    _, data = run_main(monkeypatch, tmp_path, FakeForge([debut("alice", "last_year", "2025-12-20")]), "--month", "November",
                       "--year", "2026", "--series-start", "2025-12-01")
    payload = load(data)
    assert payload["series_start"] == "2025-12-01" and [m["slug"] for m in payload["modules"]] == ["alice-last_year"]


def test_labels_are_checked_in_a_normal_run_and_by_check_labels(monkeypatch, tmp_path, capsys):
    labels = tmp_path / "labels.yaml"
    labels.write_text("alice-fresh: {expected: exclude, reason: 'pretend a person disagreed', labelled: 2026-11-26}\n", encoding="utf-8")
    _, data = run_main(monkeypatch, tmp_path, FakeForge([debut("alice", "fresh", "2026-11-05")]), "--month", "November", "--year", "2026")
    report = (data / "november_2026_new_modules_filter_report.md").read_text(encoding="utf-8")
    assert "## Label disagreements (1)" in report and "alice-fresh" in report
    forge = FakeForge([debut("alice", "fresh", "2026-11-05"), debut("carol", "bad_one", "2026-11-06", requirements=[])])
    labels.write_text("alice-fresh: {expected: include, reason: new work, labelled: 2026-11-26}\n"
                      "carol-bad_one: {expected: include, reason: wrongly labelled, labelled: 2026-11-26}\n", encoding="utf-8")
    capsys.readouterr()
    code, _ = run_main(monkeypatch, tmp_path, forge, "--check-labels")
    out = capsys.readouterr().out
    assert code == 1 and "DISAGREEMENT carol-bad_one: expected include, rules say exclude" in out and out.count("DISAGREEMENT") == 1
    labels.write_text("alice-fresh: {expected: include, reason: new work, labelled: 2026-11-26}\n", encoding="utf-8")
    code, _ = run_main(monkeypatch, tmp_path, FakeForge([debut("alice", "fresh", "2026-11-05")]), "--check-labels")
    assert code == 0 and "No label disagreements" in capsys.readouterr().out

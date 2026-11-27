"""Offline tests for the Forge client additions (fake session; no network, no real sleeping)."""

import inspect
from datetime import date

import pytest
import requests

from helpers import make_module, release
from lib import forge_api


class FakeResponse:
    def __init__(self, payload=None, status=200, headers=None):
        self._payload = payload
        self.status_code = status
        self.headers = headers or {}

    @property
    def ok(self):
        return 200 <= self.status_code < 300

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


class FakeSession:
    """Serves queued responses (or raises queued exceptions) per URL; records requests."""

    def __init__(self, routes):
        self.routes = {url: list(responses) for url, responses in routes.items()}
        self.requests = []

    def get(self, url, timeout=None, headers=None):
        self.requests.append(url)
        queue = self.routes[url]
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(forge_api.time, "sleep", lambda seconds: None)


def listing_module(name, current_date):
    return make_module(name=name, releases=[release("1.0.0", current_date)])


def page(modules, next_path=None):
    return FakeResponse({"pagination": {"next": next_path, "total": 999}, "results": modules})


NEXT = "/v3/modules?limit=100&sort_by=latest_release&offset="
FIRST = forge_api._LATEST_RELEASE_URL
SECOND = forge_api.FORGE_ROOT + NEXT + "100"
THIRD = forge_api.FORGE_ROOT + NEXT + "200"


def names(session, since):
    return [m["name"] for m in forge_api.iter_modules_by_latest_release(session, since)]


def test_the_listing_sends_no_scope_filters_and_the_old_listing_is_unchanged():
    assert "module_groups" not in FIRST and "hide_deprecated" not in FIRST and "hide_contribution" not in FIRST
    assert "sort_by=latest_release" in FIRST
    # The roundup and the releases report depend on the original listing's filters and signature.
    assert "module_groups=base+pe_only" in forge_api._BASE_URL
    assert "hide_deprecated=true" in forge_api._BASE_URL and "hide_contribution=true" in forge_api._BASE_URL
    assert list(inspect.signature(forge_api.iter_forge_modules).parameters) == ["session", "owner"]


def test_paging_stops_after_the_page_whose_oldest_release_predates_since_and_yields_that_whole_page():
    session = FakeSession({
        FIRST: [page([listing_module("a", "2026-11-20"), listing_module("b", "2026-11-10")], NEXT + "100")],
        SECOND: [page([listing_module("c", "2026-11-02"), listing_module("d", "2026-10-25")], NEXT + "200")],
        THIRD: [page([listing_module("e", "2026-01-01")])],
    })
    assert names(session, date(2026, 11, 1)) == ["a", "b", "c", "d"]
    assert session.requests == [FIRST, SECOND]                       # the third page is never fetched


def test_paging_continues_while_every_release_is_in_range_and_ends_without_a_next_link():
    session = FakeSession({FIRST: [page([listing_module("a", "2026-11-20")], NEXT + "100")],
                           SECOND: [page([listing_module("b", "2026-11-05")])]})
    assert names(session, date(2026, 11, 1)) == ["a", "b"]
    assert names(FakeSession({FIRST: [page([listing_module("a", "2026-11-20")])]}), date(2026, 1, 1)) == ["a"]


def test_the_stop_check_uses_the_utc_date_and_is_not_triggered_by_a_release_on_since_itself():
    # 2026-10-31 20:00 at -0800 is already 2026-11-01 UTC: not before `since`, so paging continues.
    late = make_module(name="late", releases=[release("1.0.0", "2026-10-31", time_str="20:00:00", offset="-0800")])
    session = FakeSession({FIRST: [page([late], NEXT + "100")], SECOND: [page([listing_module("b", "2026-11-05")])]})
    assert names(session, date(2026, 11, 1)) == ["late", "b"]
    on_since = FakeSession({FIRST: [page([listing_module("a", "2026-11-01")], NEXT + "100")],
                            SECOND: [page([listing_module("b", "2026-11-01")])]})
    assert names(on_since, date(2026, 11, 1)) == ["a", "b"]


def test_get_module_and_get_user_fetch_the_right_urls_and_handle_missing_or_odd_records():
    root = forge_api.FORGE_ROOT
    session = FakeSession({
        root + "/v3/modules/alice-widget": [FakeResponse({"slug": "alice-widget"})],
        root + "/v3/users/alice": [FakeResponse({"display_name": "Alice"})],
        root + "/v3/users/ghost": [FakeResponse(status=404)],
        root + "/v3/modules/ghost-x": [FakeResponse(status=404)],
        root + "/v3/modules/odd-list": [FakeResponse(["not", "a", "dict"])],
    })
    assert forge_api.get_module(session, "alice-widget")["slug"] == "alice-widget"
    assert forge_api.get_user(session, "alice")["display_name"] == "Alice"
    assert forge_api.get_user(session, "ghost") is None
    with pytest.raises(forge_api.ForgeRequestError, match="404"):
        forge_api.get_module(session, "ghost-x")
    with pytest.raises(forge_api.ForgeRequestError, match="unexpected response"):
        forge_api.get_module(session, "odd-list")


def test_find_modules_by_name_keeps_only_exact_case_insensitive_name_matches():
    url = forge_api.FORGE_ROOT + "/v3/modules?query=nginx&limit=100"
    session = FakeSession({url: [page([make_module(owner="a", name="nginx"), make_module(owner="b", name="NGINX"),
                                       make_module(owner="c", name="nginx_proxy"), make_module(owner="d", name="other")])]})
    assert [m["slug"] for m in forge_api.find_modules_by_name(session, "nginx")] == ["a-nginx", "b-NGINX"]


def test_transient_failures_are_retried_and_then_give_up_with_a_clear_error():
    url = forge_api.FORGE_ROOT + "/v3/modules/alice-widget"
    session = FakeSession({url: [requests.exceptions.ConnectionError("boom"), FakeResponse(status=503),
                                 FakeResponse({"slug": "alice-widget"})]})
    assert forge_api.get_module(session, "alice-widget")["slug"] == "alice-widget" and len(session.requests) == 3
    always = FakeSession({url: [FakeResponse(status=503)]})
    with pytest.raises(forge_api.ForgeRequestError, match="after 3 attempts"):
        forge_api.get_module(always, "alice-widget")
    assert len(always.requests) == 3


def test_non_transient_errors_are_not_retried():
    url = forge_api.FORGE_ROOT + "/v3/modules/alice-widget"
    session = FakeSession({url: [FakeResponse(status=400)]})
    with pytest.raises(forge_api.ForgeRequestError):
        forge_api.get_module(session, "alice-widget")
    assert len(session.requests) == 1

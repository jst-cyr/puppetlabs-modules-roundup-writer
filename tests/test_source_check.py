"""Rule Q4_source_unreachable: the source-link check, its safety limits and its place in discovery. Offline.

The network is faked twice over: a fake session answers the requests and a fake resolver answers DNS, so no
test opens a socket (and a request the code should NOT have made fails loudly).
"""

import http.cookiejar
import socket
import urllib.request

import pytest
import requests

import new_modules_discover as ndisc
from helpers import FakeForge, NOV, CFG, debut, discover, make_module
from lib import new_module_discovery as nmd
from lib import new_module_filters as nmf
from lib import new_module_source_check as sc

SETTINGS = nmf.DEFAULT_CONFIG["source_check"]
URL = "https://example.org/alice/widget"
PUBLIC = "93.184.216.34"


class Resp:
    def __init__(self, status, location=None):
        self.status_code = status
        self.headers = {"Location": location} if location else {}
        self.closed = False

    def close(self):
        self.closed = True


class Session:
    """Answers (method, url) from a queue; any request that wasn't scripted is a test failure."""

    def __init__(self, routes):
        self.routes = {key: list(items) for key, items in routes.items()}
        self.requests = []
        self.responses = []

    def request(self, method, url, **kwargs):
        self.requests.append((method, url, kwargs))
        item = self.routes[(method, url)].pop(0)
        if isinstance(item, Exception):
            raise item
        self.responses.append(item)
        return item


def resolver(mapping=None):
    mapping = mapping or {}

    def resolve(host, port, type=None):
        answer = mapping.get(host, [PUBLIC])
        if isinstance(answer, Exception):
            raise answer
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port)) for ip in answer]
    return resolve


def run(routes, url=URL, mapping=None, settings=SETTINGS):
    session, sleeps = Session(routes), []
    result = sc.check_source_url(url, settings, session=session, resolve=resolver(mapping), sleep=sleeps.append)
    return result, session, sleeps


@pytest.mark.parametrize("head, get, expected", [
    (200, None, sc.REACHABLE),
    (404, 404, sc.NOT_FOUND),
    (410, 410, sc.NOT_FOUND),
    (404, 200, sc.REACHABLE),            # a server that mishandles HEAD must not get a module excluded
    (405, 404, sc.NOT_FOUND),            # no HEAD support (405 or 501): the GET decides
    (501, 404, sc.NOT_FOUND),
    (403, None, sc.INCONCLUSIVE),        # rate limited, blocked or erroring: never an exclusion, whatever the code
    (500, None, sc.INCONCLUSIVE),
    (302, None, sc.INCONCLUSIVE),        # a redirect with no Location
])
def test_status_classification(head, get, expected):
    routes = {("HEAD", URL): [Resp(head)]}
    if get is not None:
        routes[("GET", URL)] = [Resp(get)]
    result, session, _ = run(routes)
    assert result.status == expected
    if expected == sc.NOT_FOUND:
        assert URL in result.evidence and f"HTTP {get}" in result.evidence
    assert all(r.closed for r in session.responses)                    # never left open, never read


@pytest.mark.parametrize("error", [
    requests.exceptions.ConnectTimeout("slow"), requests.exceptions.ConnectionError("refused"),
    requests.exceptions.SSLError("bad cert"), requests.exceptions.TooManyRedirects("loop"), RuntimeError("anything"),
])
def test_network_errors_and_any_exception_are_inconclusive_never_a_crash(error):
    result, _, _ = run({("HEAD", URL): [error]})
    assert result.status == sc.INCONCLUSIVE and URL in result.evidence


@pytest.mark.parametrize("url, why", [
    ("http://example.org/a/b", "not an https"),
    ("https://user:pw@example.org/a/b", "credentials"),
    ("https://example.org:8443/a/b", "non-standard port"),
    ("https://93.184.216.34/a/b", "IP address"),
    ("https://[::1]/a/b", "characters that are not allowed"),
    ("https://intranet/a/b", "not a public domain"),
    ("https://127.1/a/b", "not a public domain"),
    ("https://example.org:abc/a/b", "malformed"),
])
def test_urls_that_fail_the_safety_rules_are_refused_as_inconclusive_without_a_request(url, why):
    result, session, _ = run({}, url=url)
    assert result.status == sc.INCONCLUSIVE and why in result.evidence and session.requests == []


@pytest.mark.parametrize("addresses", [
    ["127.0.0.1"], ["10.1.2.3"], ["169.254.169.254"], ["100.64.0.1"], ["::1"], ["::ffff:127.0.0.1"], [PUBLIC, "10.0.0.5"],
])
def test_a_host_that_resolves_to_a_non_public_address_is_refused_even_when_another_address_is_public(addresses):
    result, session, _ = run({}, mapping={"example.org": addresses})
    assert result.status == sc.INCONCLUSIVE and "non-public address" in result.evidence and session.requests == []


def test_a_failed_dns_lookup_is_inconclusive_not_a_not_found():
    result, session, _ = run({}, mapping={"example.org": socket.gaierror(socket.EAI_NONAME, "no such host")})
    assert result.status == sc.INCONCLUSIVE and "DNS lookup failed" in result.evidence and session.requests == []


def test_redirects_are_followed_by_hand_and_every_hop_is_revalidated():
    hop = "https://example.net/new/place"
    ok, session, _ = run({("HEAD", URL): [Resp(301, hop)], ("HEAD", hop): [Resp(200)]})
    assert ok.status == sc.REACHABLE and [r[1] for r in session.requests] == [URL, hop]

    gone, _, _ = run({("HEAD", URL): [Resp(302, "/moved")], ("HEAD", "https://example.org/moved"): [Resp(404)],
                      ("GET", "https://example.org/moved"): [Resp(404)]})
    assert gone.status == sc.NOT_FOUND and "after 1 redirect to example.org" in gone.evidence

    private, session, _ = run({("HEAD", URL): [Resp(302, "https://internal.example.net/admin")]},
                              mapping={"internal.example.net": ["10.0.0.5"]})
    assert private.status == sc.INCONCLUSIVE and "redirect to internal.example.net refused" in private.evidence
    assert [r[1] for r in session.requests] == [URL]                   # the private host was never requested

    for target in ("http://example.net/plain", "https://127.0.0.1/x", "https://user@example.net/x",
                   "https://example.net:8080/x"):
        result, session, _ = run({("HEAD", URL): [Resp(301, target)]})
        assert result.status == sc.INCONCLUSIVE and len(session.requests) == 1, target

    for target in ("https://127.0.0.1\\.x.example.net/", "https://example.net\\@internal.example/",
                   "https://example.net/a b"):   # the checked host must be the host the library connects to
        result, session, _ = run({("HEAD", URL): [Resp(302, target)]})
        assert result.status == sc.INCONCLUSIVE and len(session.requests) == 1, target

    loop = {("HEAD", URL): [Resp(301, URL)] * 10}
    result, session, _ = run(loop)
    assert result.status == sc.INCONCLUSIVE and "more than 3 redirects" in result.evidence
    assert len(session.requests) == SETTINGS["max_redirects"] + 1


def test_requests_carry_no_cookies_credentials_or_redirect_following_and_are_polite():
    result, session, sleeps = run({("HEAD", URL): [Resp(404)], ("GET", URL): [Resp(404)]})
    assert [r[0] for r in session.requests] == ["HEAD", "GET"] and sleeps == [SETTINGS["delay_seconds"]] * 2
    for _, _, kwargs in session.requests:
        assert kwargs["allow_redirects"] is False and kwargs["stream"] is True and kwargs["verify"] is True      # no body is ever downloaded
        assert kwargs["timeout"] == (SETTINGS["timeout_seconds"],) * 2
        assert set(kwargs["headers"]) == {"Accept"}                                 # no Authorization, Cookie or Referer
        marker = object()
        assert kwargs["auth"](marker) is marker                                      # a no-op: requests adds no netrc credentials
    real = sc._new_session()
    assert real.headers["User-Agent"] == "puppetlabs-roundup-bot/1.0"
    cookie = http.cookiejar.Cookie(0, "k", "v", None, False, "example.org", True, False, "/", True, False, None, False,
                                   None, None, {})
    request = urllib.request.Request(URL)
    assert not real.cookies._policy.set_ok(cookie, request) and not real.cookies._policy.return_ok(cookie, request)


# --- the rule: mapping, and where discovery runs it ---------------------------------------------------

def test_the_rule_excludes_on_not_found_signals_when_inconclusive_and_leaves_the_rest_alone():
    module = make_module(source=URL)
    cache = {}
    gone = sc.SourceCheck(sc.NOT_FOUND, "source returned HTTP 404")
    hit = sc.source_rule_result(module, CFG, lambda url: gone, cache)
    assert (hit.rule, hit.verdict, hit.evidence) == ("Q4_source_unreachable", nmf.EXCLUDE, "source returned HTTP 404")
    assert sc.source_rule_result(module, CFG, lambda url: 1 / 0, cache) == hit                # cached: the URL is asked once
    unsure = sc.SourceCheck(sc.INCONCLUSIVE, "HTTP 503")
    assert sc.source_rule_result(module, CFG, lambda url: unsure).verdict == nmf.SIGNAL
    assert sc.source_rule_result(module, CFG, lambda url: sc.SourceCheck(sc.REACHABLE, "HTTP 200")) is None

    def never(url):
        raise AssertionError("no request expected")

    assert sc.source_rule_result(make_module(source=None), CFG, never) is None                # no source: as before
    assert sc.source_rule_result(make_module(source="  "), CFG, never) is None
    assert sc.source_rule_result(make_module(source="https://x.org/a b"), CFG, never) is None  # not linkable: nothing to check
    off = nmf.normalize_config({"rules": {"Q4_source_unreachable": False}})
    assert sc.source_rule_result(module, off, never) is None


def test_discovery_excludes_a_dead_source_checks_only_survivors_and_signals_inconclusive_results(capsys):
    dead, shaky = "https://example.org/dead/repo", "https://example.org/shaky/repo"
    modules = [
        debut("dead", "mod", "2026-11-05", source=dead),
        debut("shaky", "mod", "2026-11-06", source=shaky),
        debut("fine", "mod", "2026-11-07", source="https://example.org/fine/repo"),
        debut("nosrc", "mod", "2026-11-08", source=None),
        debut("old", "mod", "2026-04-09", source=dead),                                     # a catch-up, same dead URL
        debut("tiny", "mod", "2026-11-09", source="https://example.org/tiny/repo", readme="short"),   # fails Q2 first
        debut("noreq", "mod", "2026-11-10", source="https://example.org/noreq/repo", requirements=[]),  # fails E3 first
    ]
    checks = {dead: sc.SourceCheck(sc.NOT_FOUND, f"source {dead} returned HTTP 404 (confirmed by GET)", 404),
              shaky: sc.SourceCheck(sc.INCONCLUSIVE, f"source {shaky} could not be checked: HTTP 503")}
    result, forge = discover(modules, source_checks=checks)
    records = {r["slug"]: r for r in result.records}

    assert records["dead-mod"]["decision"] == "exclude" and records["old-mod"]["decision"] == "exclude"
    hit = records["dead-mod"]["rule_hits"][0]
    assert hit["rule"] == "Q4_source_unreachable" and dead in hit["evidence"] and "404" in hit["evidence"]
    assert "dead-mod" not in result.readmes
    assert ndisc.rules_decisions(result.records)["dead-mod"][0] == "exclude"                 # --check-labels sees it too

    assert records["shaky-mod"]["decision"] == "include"
    assert "Q4_source_unreachable" in [s["rule"] for s in records["shaky-mod"]["signals"]]
    assert records["fine-mod"]["decision"] == "include"
    assert [h["rule"] for h in records["nosrc-mod"]["rule_hits"]] == ["Q3_no_source"]       # no source: Q3 as before, no request

    asked = [c.split(" ", 1)[1] for c in forge.calls if c.startswith("check_source")]
    assert sorted(asked) == sorted([dead, shaky, "https://example.org/fine/repo"])           # survivors only, dead URL once
    assert {r["slug"] for r in result.records if r["decision"] == "exclude"} >= {"tiny-mod", "noreq-mod"}

    report = nmd.render_filter_report("November 2026", NOV, result.pool, CFG["catch_up"]["series_start"],
                                      result.records, 0, ["puppetlabs"])
    assert "Q4_source_unreachable" in report and "HTTP 404" in report and "HTTP 503" in report
    assert nmd.summarize(result.records)["source_signals"] == 1

    # The human-review list: every Q4 exclusion (debut and catch-up), with owner, source URL and status, in the
    # report and the summary. A source that could only be signalled is not on it.
    section = report.split("## Excluded for unreachable source: review (2)")[1].split("\n## ")[0]
    assert "private repository, a vendor or organisation" in section
    assert f"| [dead/mod](https://forge.puppet.com/modules/dead/mod) | dead | 2026-11-05 | {dead} | HTTP 404 |" in section
    assert "old/mod" in section and "shaky" not in section and "fine/mod" not in section
    ndisc._print_summary(NOV, result, CFG, [], 0, [], False)
    printed = capsys.readouterr().out
    assert "Excluded for unreachable source (Q4), review these: 2" in printed and f"{dead} -> HTTP 404" in printed


def test_labelled_modules_get_the_source_check_too():
    module = debut("saksham", "nginx", "2026-03-26", source=URL)
    forge = FakeForge([module], source_checks={URL: sc.SourceCheck(sc.NOT_FOUND, "HTTP 404")})
    labels = {"saksham-nginx": {"expected": "exclude", "reason": "dead source"}}
    decisions, errors = ndisc.evaluate_labelled(forge, CFG, labels, 0, sleep=lambda s: None, progress=lambda m: None)
    assert errors == [] and nmf.check_labels(labels, decisions) == []
    assert [h.rule for h in decisions["saksham-nginx"][1]] == ["Q4_source_unreachable"]
    forge.source_checks = {}
    decisions, _ = ndisc.evaluate_labelled(forge, CFG, labels, 0, sleep=lambda s: None, progress=lambda m: None)
    assert nmf.check_labels(labels, decisions)[0]["actual"] == "include"                    # a public repo would disagree


def test_source_check_settings_are_validated():
    assert nmf.normalize_config(None)["source_check"] == {"timeout_seconds": 8, "max_redirects": 3, "delay_seconds": 0.5}
    for bad in ({"timeout_seconds": 0}, {"timeout_seconds": 61}, {"max_redirects": -1}, {"max_redirects": 11},
                {"max_redirects": 1.5}, {"delay_seconds": -1}, {"timeout_seconds": "8"}):
        with pytest.raises(nmf.ConfigError, match="source_check"):
            nmf.normalize_config({"source_check": bad})

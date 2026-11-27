"""Rule Q4_source_unreachable: is the module's "Source" link dead?

The post links each module's declared source URL. A private or blocked repository
(GitHub answers 404 to anonymous clients) means the module isn't meant for collaboration
and the link would be dead, so a definitive not-found excludes the module. This is the one
rule that needs the network, so it lives here rather than in the pure rule engine
(new_module_filters.py), and the discover script runs it LAST, only for modules that every
other rule would include.

The URL comes from untrusted Forge metadata, so the check is built to be a poor SSRF tool:
  * https only, standard port, no credentials, no IP-address hosts, no single-label hosts;
  * every address the host resolves to must be public (no loopback, private, link-local,
    reserved, multicast or unspecified address), and the same checks run again on EVERY
    redirect hop, which is followed by hand (at most `max_redirects`);
  * HEAD first, then at most one streamed GET that is closed without reading the body, so no
    response body is ever downloaded; only the status code and the Location header are used;
  * no cookies, no Authorization header (not even from a .netrc file), the project's generic
    User-Agent, a short timeout, and a polite delay before each request;
  * any exception, however odd, is "inconclusive", never a crash.
A DNS rebinding race between the address check and the connection is the one thing not closed
(the check resolves the name, then the HTTP library resolves it again); the impact is bounded
by the points above, since nothing but a status code is ever read from the response.

Classification (the only things that EXCLUDE a module are the 404 and 410 lines):
  2xx                                     reachable
  404 or 410 (HEAD, confirmed by a GET)   NOT FOUND -> exclude
  3xx with a Location                     follow it (every hop is re-validated)
  anything else                           INCONCLUSIVE -> signal only: 401, 403 and 429 (access and
                                          rate limits), other 4xx, 5xx, a 3xx with no Location, too many
                                          redirects, timeouts, connection and TLS errors, a failed DNS
                                          lookup, and any URL the safety checks refuse.
A failed DNS lookup is deliberately not treated as a definitive "not found": a resolver that
is misconfigured, offline or behind a proxy fails the same way for every host, and one such
run would exclude every module.
"""

import ipaddress
import socket
import time
from dataclasses import dataclass
from http.cookiejar import CookiePolicy
from typing import Any, Callable, Dict, Optional
from urllib.parse import urljoin, urlsplit

import requests
from urllib3.util import parse_url

from . import http_common
from . import new_module_filters as nmf
from .new_module_safety import safe_url

RULE_ID = 'Q4_source_unreachable'

REACHABLE = 'reachable'
NOT_FOUND = 'not_found'
INCONCLUSIVE = 'inconclusive'

_NOT_FOUND_STATUSES = (404, 410)
_HEAD_UNRELIABLE_STATUSES = (405, 501)          # the server doesn't do HEAD: ask again with GET
_REDIRECT_STATUSES = (301, 302, 303, 307, 308)
_MAX_LOCATION_LENGTH = 2000


@dataclass(frozen=True)
class SourceCheck:
    status: str                  # REACHABLE, NOT_FOUND or INCONCLUSIVE
    evidence: str                # short text for the filter report
    http_status: Optional[int] = None    # the 404 or 410 behind a NOT_FOUND, else None


class _Inconclusive(Exception):
    """Raised inside the check to end it with an inconclusive result and a reason."""


class _NoCookies(CookiePolicy):
    """Refuses to store or send any cookie."""
    netscape = True
    rfc2965 = False
    hide_cookie2 = False

    def set_ok(self, cookie, request):
        return False

    def return_ok(self, cookie, request):
        return False

    def domain_return_ok(self, domain, request):
        return False

    def path_return_ok(self, path, request):
        return False


def _no_auth(request):
    """Passed as `auth` so requests never adds credentials of its own (it would read ~/.netrc otherwise)."""
    return request


def _new_session() -> requests.Session:
    session = http_common.make_session()          # generic User-Agent, nothing else
    session.cookies.set_policy(_NoCookies())
    session.verify = True                           # TLS certificates are always verified
    return session


def _is_public(address: Any) -> bool:
    ip = ipaddress.ip_address(address)
    mapped = getattr(ip, 'ipv4_mapped', None)
    if mapped is not None:                         # ::ffff:127.0.0.1 is loopback
        ip = mapped
    return (ip.is_global and not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                                  or ip.is_multicast or ip.is_unspecified))


def _refusal(url: str, resolve: Callable) -> Optional[str]:
    """Why this URL may not be requested, or None when it may. Run on the first URL and on every redirect hop."""
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError:
        return "malformed URL"
    if parts.scheme.lower() != 'https':
        return "not an https URL"
    if parts.username is not None or parts.password is not None or '@' in parts.netloc:
        return "URL carries credentials"
    if port not in (None, 443):
        return "non-standard port"
    # Same character rules as the first URL: no backslash, whitespace, control character or quote. This runs on
    # every redirect hop too, because urlsplit keeps a backslash in the host while urllib3 ends the host at it.
    if safe_url(url) is None:
        return "URL has characters that are not allowed"
    if not host or not host.isascii():
        return "host is missing or not plain ASCII"
    try:
        sent_host = parse_url(requests.Request('HEAD', url).prepare().url).host
    except Exception:
        return "URL is read differently by the HTTP library"
    if (sent_host or '').lower() != host.lower():              # the host checked must be the host connected to
        return "URL is read differently by the HTTP library"
    try:
        ipaddress.ip_address(host)
        return "host is an IP address"
    except ValueError:
        pass
    if '.' not in host or host.rsplit('.', 1)[-1].isdigit():
        return "host is not a public domain name"
    try:
        infos = resolve(host, 443, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return "DNS lookup failed"
    addresses = [info[4][0].split('%')[0] for info in infos]
    if not addresses:
        return "DNS lookup returned no address"
    try:
        if not all(_is_public(a) for a in addresses):
            return "host resolves to a non-public address"
    except ValueError:
        return "host resolves to an unreadable address"
    return None


def _host_text(url: str) -> str:
    """A report-safe host name for a URL (the Location header is untrusted text)."""
    try:
        host = urlsplit(url).hostname or '?'
    except ValueError:
        host = '?'
    return ''.join(c if (c.isascii() and (c.isalnum() or c in '.-')) else '?' for c in host)[:80]


def _fetch(session, method: str, url: str, timeout: float):
    """One request. Returns (status code, Location header or None). Never reads the body."""
    response = None
    try:
        response = session.request(
            method, url, allow_redirects=False, stream=True, timeout=(timeout, timeout), auth=_no_auth,
            verify=True, headers={'Accept': '*/*'})
        return int(response.status_code), response.headers.get('Location')
    except requests.exceptions.Timeout:
        raise _Inconclusive("request timed out")
    except requests.exceptions.SSLError:
        raise _Inconclusive("TLS error")
    except requests.exceptions.ConnectionError:
        raise _Inconclusive("connection failed")
    except requests.exceptions.RequestException as e:
        raise _Inconclusive(f"request failed ({type(e).__name__})")
    finally:
        if response is not None:
            response.close()


def _walk(url: str, settings: Dict[str, Any], session, resolve: Callable, sleep: Callable) -> SourceCheck:
    timeout, delay = float(settings['timeout_seconds']), float(settings['delay_seconds'])
    current = url
    for hop in range(int(settings['max_redirects']) + 1):
        reason = _refusal(current, resolve)
        if reason:
            raise _Inconclusive(reason if hop == 0 else f"redirect to {_host_text(current)} refused: {reason}")
        sleep(delay)
        status, location = _fetch(session, 'HEAD', current, timeout)
        if status in _NOT_FOUND_STATUSES or status in _HEAD_UNRELIABLE_STATUSES:
            sleep(delay)
            status, location = _fetch(session, 'GET', current, timeout)    # confirm before excluding anything

        if 200 <= status < 300:
            return SourceCheck(REACHABLE, f"HTTP {status}")
        if status in _NOT_FOUND_STATUSES:
            via = "" if hop == 0 else f" after {hop} redirect{'s' if hop > 1 else ''} to {_host_text(current)}"
            return SourceCheck(NOT_FOUND, f"source {url} returned HTTP {status}{via} (confirmed by GET)", status)
        if status in _REDIRECT_STATUSES and location and len(location) <= _MAX_LOCATION_LENGTH:
            current = urljoin(current, location.strip())
            continue
        raise _Inconclusive(f"HTTP {status}")
    raise _Inconclusive(f"more than {settings['max_redirects']} redirects")


def check_source_url(
    url: str,
    settings: Dict[str, Any],
    session=None,
    resolve: Callable = socket.getaddrinfo,
    sleep: Callable[[float], None] = time.sleep,
) -> SourceCheck:
    """Check one source URL. `settings` is cfg['source_check']. Never raises."""
    try:
        return _walk(url, settings, session or _new_session(), resolve, sleep)
    except _Inconclusive as e:
        return SourceCheck(INCONCLUSIVE, f"source {url} could not be checked: {e}")
    except Exception as e:                                       # a bad URL must never stop the run
        return SourceCheck(INCONCLUSIVE, f"source {url} could not be checked: {type(e).__name__}")


def module_source_url(module: Dict[str, Any]) -> Optional[str]:
    """The source URL the post would link for this module (the same safe_url check), or None."""
    metadata = (module.get('current_release') or {}).get('metadata') or {}
    return safe_url(metadata.get('source'))


def source_rule_result(
    module: Dict[str, Any],
    cfg: Dict[str, Any],
    fetch: Callable[[str], SourceCheck],
    cache: Optional[Dict[str, SourceCheck]] = None,
) -> Optional[nmf.RuleResult]:
    """Run Q4 for one module: an exclude hit on a definitive not-found, a signal when inconclusive, else None.

    A module with no usable source URL is left alone (Q3 and the missing Source link already cover it).
    `cache` shares one result between modules that declare the same URL.
    """
    if not nmf.rule_enabled(cfg, RULE_ID):
        return None
    url = module_source_url(module)
    if not url:
        return None
    cache = cache if cache is not None else {}
    if url not in cache:
        cache[url] = fetch(url)
    check = cache[url]
    if check.status == NOT_FOUND:
        return nmf.RuleResult(RULE_ID, nmf.EXCLUDE, check.evidence)
    if check.status == INCONCLUSIVE:
        return nmf.RuleResult(RULE_ID, nmf.SIGNAL, check.evidence)
    return None

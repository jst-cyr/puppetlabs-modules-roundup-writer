"""Client for Forge's public v3/modules JSON API.

This is a different (and cheaper) data source than the HTML-scraping approach
in 01_discover_modules.py: the v3 API returns every module's full release
history (and, for Forge-hosted changelogs, the full changelog markdown)
inline, in a handful of paged requests. See docs/specs/module-releases-report.md
for how this was verified for the puppetlabs-scoped case.
"""

import sys
import time
from datetime import date, datetime
from typing import Dict, Iterator, List, Optional, Union
from urllib.parse import quote

import requests

from . import date_utils

# Matches the filters 01_discover_modules.py uses for its HTML listing
# (module_groups=base pe_only), plus hide_deprecated / hide_contribution,
# which mirror what the Forge web app itself requests for that same listing
# (confirmed by inspecting its own pagination links). `owner` is appended
# separately since omitting it entirely pages the whole Forge catalog.
_BASE_URL = (
    "https://forge.puppet.com/v3/modules"
    "?limit=100&sort_by=latest_release&module_groups=base+pe_only"
    "&hide_deprecated=true&hide_contribution=true&offset=0"
)


def iter_forge_modules(session, owner: Optional[str] = None) -> Iterator[dict]:
    """Yield every module dict from the v3 API, following pagination.

    Pass `owner` (e.g. 'puppetlabs') to scope to a single publisher; omit it
    to page the entire Forge catalog across all publishers (~1,500 modules,
    ~15 pages as of 2026-08).

    Each dict includes the module's embedded `releases` array (full release
    history: version/created_at/deleted_at), `owner` (with `slug`, the
    publisher's Forge username), and `current_release.changelog` (full
    markdown changelog, when the module hosts one on Forge).
    """
    url = _BASE_URL + (f"&owner={owner}" if owner else "")
    page = 0
    while url:
        response = session.get(url, timeout=60, headers={'Accept': 'application/json'})
        response.raise_for_status()
        payload = response.json()
        page += 1

        results = payload.get('results', [])
        total = (payload.get('pagination') or {}).get('total')
        if owner is None and total:
            print(f"  ...page {page}, {len(results)} modules (total {total})", file=sys.stderr)

        for module in results:
            yield module

        next_path = (payload.get('pagination') or {}).get('next')
        url = f"https://forge.puppet.com{next_path}" if next_path else None


# ---------------------------------------------------------------------------
# Additions for the "New Modules on Puppet Forge" pipeline
# (docs/specs/new-modules-roundup.md). iter_forge_modules() above is unchanged
# and still serves the puppetlabs roundup and the releases report.
#
# These helpers deliberately send NO scope filters (no module_groups,
# hide_deprecated or hide_contribution), so deprecated and otherwise hidden
# modules reach the filter report with a stated reason instead of vanishing
# upstream.
# ---------------------------------------------------------------------------

FORGE_ROOT = "https://forge.puppet.com"
_LATEST_RELEASE_URL = f"{FORGE_ROOT}/v3/modules?limit=100&sort_by=latest_release&offset=0"
_REQUEST_TIMEOUT = 60
_RETRY_STATUSES = (429, 500, 502, 503, 504)
_MAX_ATTEMPTS = 3
_MAX_RETRY_WAIT = 30.0
_PAGE_DELAY_SECONDS = 0.25
_MAX_NAME_SEARCH_PAGES = 5


class ForgeRequestError(RuntimeError):
    """A Forge request failed after retries (network error or non-2xx status)."""


def _get_json(session, url: str, allow_404: bool = False) -> Optional[dict]:
    """GET `url` and return its JSON body, retrying transient failures.

    Retries connection errors, timeouts, 429 and 5xx with a short backoff
    (honouring Retry-After, capped). With allow_404, a 404 returns None.
    Raises ForgeRequestError when attempts are exhausted or on any other
    non-2xx status, so callers can handle one module's failure and carry on.
    """
    last_error = "unknown error"
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        wait = 2.0 * attempt
        try:
            response = session.get(url, timeout=_REQUEST_TIMEOUT, headers={'Accept': 'application/json'})
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
            last_error = f"{type(e).__name__}: {e}"
        else:
            if response.status_code == 404 and allow_404:
                return None
            if response.status_code in _RETRY_STATUSES:
                last_error = f"HTTP {response.status_code}"
                retry_after = response.headers.get('Retry-After', '')
                if retry_after.isdigit():
                    wait = min(float(retry_after), _MAX_RETRY_WAIT)
            elif not response.ok:
                raise ForgeRequestError(f"GET {url} failed: HTTP {response.status_code}")
            else:
                try:
                    return response.json()
                except ValueError as e:
                    raise ForgeRequestError(f"GET {url} returned invalid JSON: {e}")
        if attempt < _MAX_ATTEMPTS:
            time.sleep(wait)
    raise ForgeRequestError(f"GET {url} failed after {_MAX_ATTEMPTS} attempts: {last_error}")


def _current_release_date(module: dict) -> Optional[date]:
    """UTC date of the module's current release, or None when unavailable."""
    created = ((module.get('current_release') or {}).get('created_at'))
    if not created:
        return None
    try:
        return date_utils.parse_forge_timestamp(created).date()
    except ValueError:
        return None


def iter_modules_by_latest_release(session, since: Union[date, datetime]) -> Iterator[dict]:
    """Yield modules newest-release-first, with no scope filters, paging only as far as needed.

    A module first released on or after `since` must have a current release on
    or after `since`, so paging stops after the first page whose OLDEST
    current_release predates `since` (spec finding 1). Every module on the
    pages fetched is yielded, including ones older than `since`; callers
    filter by first-release date. Each dict embeds the module's full
    `releases` history.
    """
    since_date = since.date() if isinstance(since, datetime) else since
    url: Optional[str] = _LATEST_RELEASE_URL
    page = 0
    while url:
        if page:
            time.sleep(_PAGE_DELAY_SECONDS)
        payload = _get_json(session, url) or {}
        page += 1
        results = payload.get('results', [])
        print(f"  ...page {page}, {len(results)} modules", file=sys.stderr)

        dates = [d for d in (_current_release_date(m) for m in results) if d is not None]
        for module in results:
            yield module

        if dates and min(dates) < since_date:
            return
        next_path = (payload.get('pagination') or {}).get('next')
        url = f"{FORGE_ROOT}{next_path}" if next_path else None


def get_module(session, slug: str) -> dict:
    """Fetch one module's full record (README and changelog included) by slug ('owner-name')."""
    payload = _get_json(session, f"{FORGE_ROOT}/v3/modules/{slug}")
    if not isinstance(payload, dict):
        raise ForgeRequestError(f"module {slug}: unexpected response")
    return payload


def find_modules_by_name(session, name: str) -> List[dict]:
    """Return modules whose `name` exactly matches (case-insensitive), across all owners.

    Uses the v3 text query, then filters, since the query also matches
    descriptions and partial names. Follows pagination for a few pages only.
    """
    wanted = name.lower()
    url: Optional[str] = f"{FORGE_ROOT}/v3/modules?query={quote(name)}&limit=100"
    matches: List[dict] = []
    pages = 0
    while url and pages < _MAX_NAME_SEARCH_PAGES:
        if pages:
            time.sleep(_PAGE_DELAY_SECONDS)
        payload = _get_json(session, url) or {}
        pages += 1
        for module in payload.get('results', []):
            if str(module.get('name', '')).lower() == wanted:
                matches.append(module)
        next_path = (payload.get('pagination') or {}).get('next')
        url = f"{FORGE_ROOT}{next_path}" if next_path else None
    return matches


def get_user(session, slug: str) -> Optional[Dict]:
    """Fetch a Forge user record (display_name, module_count, created_at...). None if not found."""
    return _get_json(session, f"{FORGE_ROOT}/v3/users/{slug}", allow_404=True)

"""Shared HTTP session setup and bounded retry for scripts that talk to Forge/GitHub."""

import sys
import time

import requests

USER_AGENT = "puppetlabs-roundup-bot/1.0"

# Statuses worth another try: rate limiting and transient server trouble.
RETRY_STATUSES = (429, 500, 502, 503, 504)
_MAX_RETRY_WAIT = 30.0
_TRANSIENT_ERRORS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
    requests.exceptions.ChunkedEncodingError,
)


def make_session() -> requests.Session:
    """Return a requests.Session with the project's standard User-Agent set."""
    session = requests.Session()
    session.headers.update({'User-Agent': USER_AGENT})
    return session


def get_with_retry(session, url: str, *, timeout: float = 10, max_attempts: int = 3,
                   backoff: float = 2.0, sleep=None, **kwargs) -> requests.Response:
    """GET `url`, retrying transient failures a bounded number of times, and return the response.

    Retries connection errors, timeouts, truncated bodies, 429 and 5xx, waiting `backoff * attempt`
    seconds between tries (a numeric Retry-After header wins, capped at 30 s). Any other non-2xx
    status (404, 403, ...) is not transient and raises at once. Always raises a
    requests.RequestException subclass on failure, so existing `except requests.RequestException`
    handlers keep working; once attempts run out it is the last error seen. This mirrors the retry
    in forge_api._get_json, which is left unchanged.
    """
    pause = sleep or time.sleep
    last_error: Exception = requests.RequestException(f"GET {url} failed")
    for attempt in range(1, max_attempts + 1):
        wait = backoff * attempt
        try:
            response = session.get(url, timeout=timeout, **kwargs)
        except _TRANSIENT_ERRORS as e:
            last_error = e
        else:
            if response.status_code not in RETRY_STATUSES:
                response.raise_for_status()
                return response
            last_error = requests.HTTPError(f"HTTP {response.status_code} for {url}", response=response)
            try:
                wait = min(max(float(int(response.headers.get('Retry-After', ''))), 0.0), _MAX_RETRY_WAIT)
            except (ValueError, OverflowError):      # absent, a date, or digits int() refuses (such as superscripts): use the backoff
                pass
        if attempt < max_attempts:
            print(f"  retrying {url} (attempt {attempt} of {max_attempts} failed: {last_error})", file=sys.stderr)
            pause(wait)
    raise last_error

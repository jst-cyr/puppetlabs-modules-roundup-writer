"""Shared helpers for the roundup pipeline tests: script loader, a fake Forge session, a script runner.

Everything is invented and offline. Nothing here reads data/ or posts/.
"""

import importlib.util
import json
import sys
from pathlib import Path

import requests

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def load_script(filename):
    """Import a numbered script (their names start with a digit, so a plain import won't do)."""
    spec = importlib.util.spec_from_file_location("roundup_" + filename.split(".")[0], SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeResponse:
    def __init__(self, status=200, text="", data=None):
        self.status_code, self.text, self.headers, self._data = status, text, {}, data

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}", response=self)


class FakeSession:
    """`routes` maps a URL substring to a FakeResponse, or to an exception instance to raise. Anything else is a 404."""

    def __init__(self, routes=None):
        self.routes, self.headers, self.calls = routes or {}, {}, []

    def get(self, url, timeout=None, **kwargs):
        self.calls.append(url)
        for fragment, result in self.routes.items():
            if fragment in url:
                if isinstance(result, Exception):
                    raise result
                return result
        return FakeResponse(404)


def next_data_html(payload):
    """A page carrying the Next.js payload the Forge scraper reads."""
    return f'<html><script id="__NEXT_DATA__">{json.dumps(payload)}</script></html>'


def listing_html(modules):
    """A Forge listing page: [(slug, version, 'YYYY-MM-DD')] for puppetlabs modules."""
    results = [{"slug": f"puppetlabs-{slug}", "name": slug, "owner": {"slug": "puppetlabs"},
                "current_release": {"version": version, "created_at": f"{date} 12:00:00 +0000"}}
               for slug, version, date in modules]
    return next_data_html({"props": {"pageProps": {"initialData": {"results": results}}}})


def run_main(module, monkeypatch, argv):
    """Run a script's main(); return its exit code (0 when it simply returns)."""
    monkeypatch.setattr(sys, "argv", ["script"] + [str(a) for a in argv])
    try:
        module.main()
    except SystemExit as e:
        return e.code if e.code is not None else 0
    return 0

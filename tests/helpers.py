"""Builders for synthetic Forge-shaped module dicts, and a fake Forge client.

Everything here is invented: module and owner names are made up, and any
requirement other than `puppet` is called "some-other-tool". The shapes follow
the v3 API fields the pipeline reads (slug, owner, releases, current_release,
endorsement, ...), nothing more.
"""

from typing import Any, Dict, List, Optional

LONG_README = (
    "# Example module\n\n"
    "This module manages a made-up service. It installs the package, writes the configuration "
    "file, and keeps the service running. Parameters are documented below.\n\n"
) + ("Further usage notes about the made-up service and how to configure it. " * 12)


def ts(date_str: str, time_str: str = "12:00:00", offset: str = "+0000") -> str:
    """A Forge-style timestamp: '2026-11-06 12:00:00 +0000'."""
    return f"{date_str} {time_str} {offset}"


def release(version: str, date_str: str, deleted: bool = False, time_str: str = "12:00:00",
            offset: str = "+0000") -> Dict[str, Any]:
    return {
        "version": version,
        "created_at": ts(date_str, time_str, offset),
        "deleted_at": ts(date_str, time_str, offset) if deleted else None,
    }


def make_module(
    owner: str = "alice",
    name: str = "widget",
    releases: Optional[List[Dict[str, Any]]] = None,
    *,
    requirements: Optional[List[Dict[str, str]]] = "default",  # type: ignore[assignment]
    endorsement: Optional[str] = None,
    deprecated_at: Optional[str] = None,
    source: Optional[str] = "https://example.invalid/alice/widget",
    readme: Optional[str] = LONG_README,
    changelog: Optional[str] = None,
    superseded_by: Optional[Dict[str, str]] = None,
    deprecated_for: Optional[str] = None,
    operatingsystems: Optional[List[str]] = None,
    tasks: int = 0,
    plans: int = 0,
    summary: str = "Manages a made-up widget service.",
    project_page: Optional[str] = None,
    homepage_url: Optional[str] = None,
) -> Dict[str, Any]:
    """A module dict shaped like a v3 API record."""
    releases = releases if releases is not None else [release("1.0.0", "2026-11-06")]
    if requirements == "default":
        requirements = [{"name": "puppet", "version_requirement": ">= 7.0.0 < 9.0.0"}]
    live = [r for r in releases if not r.get("deleted_at")]
    latest = (live or releases)[-1] if releases else None
    current = None
    if latest is not None:
        current = {
            "version": latest["version"],
            "created_at": latest["created_at"],
            "deleted_at": latest.get("deleted_at"),
            "metadata": {
                "name": f"{owner}-{name}",
                "requirements": requirements or [],
                "operatingsystem_support": [
                    {"operatingsystem": os_name, "operatingsystemrelease": ["1"]}
                    for os_name in (operatingsystems or [])
                ],
                "dependencies": [{"name": "example/base", "version_requirement": ">= 1.0.0"}],
                "source": source,
                "project_page": project_page,
                "summary": summary,
                "license": "Apache-2.0",
            },
            "readme": readme,
            "changelog": changelog,
            "tasks": [{"name": f"task{i}"} for i in range(tasks)],
            "plans": [{"name": f"plan{i}"} for i in range(plans)],
            "pdk": True,
        }
    return {
        "slug": f"{owner}-{name}",
        "name": name,
        "owner": {"slug": owner, "username": owner, "uri": f"/v3/users/{owner}"},
        "created_at": releases[0]["created_at"] if releases else None,
        "deprecated_at": deprecated_at,
        "deprecated_for": deprecated_for,
        "superseded_by": superseded_by,
        "endorsement": endorsement,
        "homepage_url": homepage_url,
        "supported": endorsement == "supported",
        "releases": releases,
        "current_release": current,
    }


class FakeForge:
    """Stands in for ForgeClient. Serves a fixed corpus; records every call.

    `source_checks` maps a source URL to a SourceCheck (default: reachable), so no test touches the network.
    """

    def __init__(self, modules: List[Dict[str, Any]], users: Optional[Dict[str, Dict[str, Any]]] = None,
                 fail_slugs: Optional[List[str]] = None, source_checks: Optional[Dict[str, Any]] = None):
        self.modules = modules
        self.users = users or {}
        self.fail_slugs = set(fail_slugs or [])
        self.source_checks = source_checks or {}
        self.calls: List[str] = []

    def iter_modules(self, since):
        self.calls.append(f"iter_modules since={since.isoformat()}")
        return iter(list(self.modules))

    def get_module(self, slug: str) -> Dict[str, Any]:
        from lib import forge_api

        self.calls.append(f"get_module {slug}")
        if slug in self.fail_slugs:
            raise forge_api.ForgeRequestError(f"GET {slug} failed: HTTP 500")
        for module in self.modules:
            if module["slug"] == slug:
                return module
        raise forge_api.ForgeRequestError(f"GET {slug} failed: HTTP 404")

    def find_modules(self, name: str) -> List[Dict[str, Any]]:
        self.calls.append(f"find_modules {name}")
        return [m for m in self.modules if m["name"].lower() == name.lower()]

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        self.calls.append(f"get_user {username}")
        return self.users.get(username)

    def check_source(self, url: str, settings: Dict[str, Any]):
        from lib import new_module_source_check as sc

        self.calls.append(f"check_source {url}")
        return self.source_checks.get(url, sc.SourceCheck(sc.REACHABLE, "HTTP 200"))


# ---------------------------------------------------------------------------
# Shared builders for the discovery -> content -> post flow (all synthetic, offline)
# ---------------------------------------------------------------------------

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import yaml  # noqa: E402

import new_modules_discover as ndisc  # noqa: E402
import new_modules_generate as ngen  # noqa: E402
from lib import new_module_discovery as nmd  # noqa: E402
from lib import new_module_filters as nmf  # noqa: E402
from lib import posts_layout  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ngen.DEFAULT_TEMPLATE.read_text(encoding="utf-8")
# The template's skeleton, read the way the generator reads it. Tests take headings and the title from here, so
# rewording one in the template needs no test change.
STRUCTURE = ngen.parse_structure(TEMPLATE)
SPOTLIGHT_H = STRUCTURE.heading("spotlight").line
LIST_H = STRUCTURE.heading("list").line
TAIL_H = STRUCTURE.heading("tail").line
DISCLOSURE_H = STRUCTURE.heading("disclosure").line
OTHER_H = [h.line for h in STRUCTURE.headings if h.key.startswith("section:")]     # between the tail and the disclosure
CFG = nmf.normalize_config({})
NOV = nmd.month_window(2026, 11)
LABELS = {"puppet": "Puppet Core"}
TWO = "It manages a made-up service. It writes the configuration and keeps it running."
PHISH = "https://phish.example/login"
CORPUS_PATH = Path(__file__).resolve().parent / "data" / "hostile_strings.yaml"


def corpus():
    """The one shared corpus of hostile and look-alike strings (tests/data/hostile_strings.yaml)."""
    return yaml.safe_load(CORPUS_PATH.read_text(encoding="utf-8"))


def debut(owner, name, day, time_str="12:00:00", **kwargs):
    """A module whose first (and only) release is on `day` (YYYY-MM-DD)."""
    return make_module(owner=owner, name=name, releases=[release("1.0.0", day, time_str=time_str)], **kwargs)


def discover(modules, window=NOV, featured=None, cfg=None, users=None, fail_slugs=None, source_checks=None):
    forge = FakeForge(modules, users=users, fail_slugs=fail_slugs, source_checks=source_checks)
    result = ndisc.run_discovery(forge, cfg or CFG, window, featured or {}, progress=lambda m: None)
    return result, forge


def by_slug(result):
    return {r["slug"]: r for r in result.records}


def discovery_from(records, window=NOV, featured_count=0):
    return {"window": {"start": window[0].isoformat(), "end": window[1].isoformat()},
            "series_start": "2026-01-01", "catch_up_lookback_months": 12,
            "requirement_labels": dict(LABELS), "featured_count": featured_count, "modules": records}


def make_discovery(modules, users=None, window=NOV, featured_count=0):
    result, _ = discover(modules, window, users=users)
    return discovery_from(result.records, window, featured_count)


def make_content(discovery, **overrides):
    included = [m for m in discovery["modules"] if m["decision"] == "include"]
    content = {"month": "November", "year": 2026, "spotlights": [],
               "modules": [{"slug": m["slug"], "description": TWO, "highlights": []} for m in included]}
    content.update(overrides)
    return content


def generate(discovery, content=None):
    return ngen.generate_post(TEMPLATE, discovery, content or make_content(discovery), "November", 2026)


def new_modules_posts(posts_root):
    """The new-modules folder under a posts root, created if missing."""
    folder = posts_layout.new_modules_posts_dir(posts_root)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def failures(post, discovery, tmp_path, **kwargs):
    new_modules_posts(tmp_path)
    return ngen.validate_post(post, discovery, posts_dir=tmp_path, **kwargs)


def write_inputs(tmp_path, discovery, content=None):
    """Write discovery JSON and content YAML into tmp_path; return the CLI args for the generator."""
    (tmp_path / "posts").mkdir(exist_ok=True)
    (tmp_path / "discovery.json").write_text(json.dumps(discovery), encoding="utf-8")
    (tmp_path / "content.yaml").write_text(
        yaml.safe_dump(content or make_content(discovery), allow_unicode=True), encoding="utf-8")
    return ["--discovery", str(tmp_path / "discovery.json"), "--content", str(tmp_path / "content.yaml"),
            "--posts-dir", str(tmp_path / "posts")]


def hostile(**kwargs):
    """A module by an untrusted publisher, debuting in November 2026."""
    return make_module(owner="mallory", name="trap", releases=[release("1.0.0", "2026-11-05")], **kwargs)


def discovery_for(module, users=None):
    return make_discovery([module], users=users)


def post_for(discovery, **content_overrides):
    return generate(discovery, make_content(discovery, **content_overrides))


def good(tmp_path, spotlight=False):
    """A clean generated post (and its discovery) that validates, to be hand-edited by a test."""
    discovery = discovery_for(hostile(source="https://github.com/mallory/trap"),
                              users={"mallory": {"display_name": "Mallory"}})
    extra = {"spotlights": [{"slug": "mallory-trap", "title": "T", "write_up": "W."}]} if spotlight else {}
    post = post_for(discovery, **extra)
    assert failures(post, discovery, tmp_path) == []
    return discovery, post


def content_errors(content, discovery=None, limits=None, allowed=None):
    """Errors validate_content reports for content fragments (month and year are filled in)."""
    discovery = discovery or discovery_for(hostile())
    errors, _ = ngen.validate_content({"month": "November", "year": 2026, **content}, discovery, "November", 2026,
                                      limits or nmf.DEFAULT_CONFIG["content_limits"],
                                      ngen.template_headings(TEMPLATE),
                                      allowed if allowed is not None else nmf.DEFAULT_CONFIG["content_allowed_punctuation"])
    return errors


def entry(description=TWO, highlights=()):
    return {"modules": [{"slug": "mallory-trap", "description": description, "highlights": list(highlights)}]}


def spotlight(**fields):
    base = {"slug": "mallory-trap", "title": "A title", "write_up": "Some words."}
    base.update(fields)
    return {**entry(), "spotlights": [base]}


def every_field(text):
    """The same text planted in each kind of free-text field, as content fragments."""
    return [entry(description=text), entry(highlights=[text]), spotlight(title=text), spotlight(write_up=text)]

"""Pure helpers for new_modules_discover.py: windows, the catch-up pool, records, report.

No network and no file access. The discover script feeds these from the Forge
API and writes their results to disk, so the pool boundaries, record shapes and
report layout can all be unit-tested offline.

Design: docs/specs/new-modules-roundup.md ("Catch-up", "Discovery JSON",
"Filter report").
"""

import calendar
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

from . import new_module_filters as nmf
from .new_module_safety import (
    derive_source_url, safe_author_name, safe_os_name, safe_version_requirement,
)

KIND_DEBUT = 'debut'
KIND_CATCH_UP = 'catch_up'

STATUS_INCLUDED = 'included'
STATUS_EXCLUDED = 'excluded'
STATUS_FEATURED = 'already_featured'

# Pseudo-rules the discover script itself records (not part of the rule engine).
RULE_FEATURED = 'F1_already_featured'
RULE_FETCH_FAILED = 'X1_fetch_failed'
RULE_SOURCE_UNREACHABLE = 'Q4_source_unreachable'

SOURCE_REVIEW_NOTE = ("A 404 can mean a private repository, a vendor or organisation publishing with a private "
                      "repository, or a deleted one. Look at the ones where the publisher might be a legitimate vendor.")

FORGE_MODULES_URL = 'https://forge.puppet.com/modules'


# ---------------------------------------------------------------------------
# Windows and the catch-up pool
# ---------------------------------------------------------------------------

def month_window(year: int, month: int) -> Tuple[date, date]:
    """(first day, last day) of a calendar month."""
    return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def previous_month(today: date) -> Tuple[int, int]:
    """(year, month) of the calendar month before `today`."""
    first = today.replace(day=1)
    last_of_previous = first - timedelta(days=1)
    return last_of_previous.year, last_of_previous.month


def add_months(d: date, months: int) -> date:
    """`d` shifted by whole calendar months, clamping the day to the target month's length."""
    index = d.year * 12 + (d.month - 1) + months
    year, month = divmod(index, 12)
    month += 1
    return date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


def pool_range(window_start: date, lookback_months: int, series_start: date) -> Optional[Tuple[date, date]]:
    """Inclusive (first, last) debut dates of the catch-up pool, or None when the pool is empty.

    The pool is [max(series_start, window_start - lookback), window_start): the
    target window itself is never part of it, and nothing before series_start
    ever is.
    """
    start = max(series_start, add_months(window_start, -lookback_months))
    end = window_start - timedelta(days=1)
    return (start, end) if start <= end else None


def calibration_live_month(cfg: Dict[str, Any], window_start: date) -> Optional[int]:
    """Which live month of the calibration period a window is in (1-based), or None.

    None when calibration_started isn't set or the window predates it (a backtest).
    """
    started = cfg.get('calibration_started')
    if not started:
        return None
    months = (window_start.year - started.year) * 12 + (window_start.month - started.month)
    return months + 1 if months >= 0 else None


@dataclass
class Classified:
    candidates: List[Tuple[Dict[str, Any], datetime]] = field(default_factory=list)
    pool: List[Tuple[Dict[str, Any], datetime]] = field(default_factory=list)
    out_of_scope: int = 0
    no_releases: List[str] = field(default_factory=list)


def classify_by_debut(
    modules: Iterable[Dict[str, Any]],
    window: Tuple[date, date],
    pool: Optional[Tuple[date, date]],
    excluded_owners: Iterable[str],
) -> Classified:
    """Split listing modules into window candidates and catch-up pool members by UTC debut date.

    Modules by an excluded owner are counted (when they debuted in the window) but
    otherwise dropped. Modules appearing twice (paging can shift between requests)
    are counted once.
    """
    excluded = {o.lower() for o in excluded_owners}
    result = Classified()
    seen = set()
    for module in modules:
        slug = nmf.module_slug(module)
        if slug in seen:
            continue
        seen.add(slug)
        first = nmf.first_release_at(module)
        if first is None:
            result.no_releases.append(slug)
            continue
        debut = first.date()
        in_window = window[0] <= debut <= window[1]
        in_pool = pool is not None and pool[0] <= debut <= pool[1]
        if not (in_window or in_pool):
            continue
        if nmf.owner_slug(module).lower() in excluded:
            if in_window:
                result.out_of_scope += 1
            continue
        (result.candidates if in_window else result.pool).append((module, first))
    return result


# ---------------------------------------------------------------------------
# Record building
# ---------------------------------------------------------------------------

def iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def forge_url(module: Dict[str, Any]) -> str:
    return f"{FORGE_MODULES_URL}/{nmf.owner_slug(module)}/{module.get('name', '')}"


def owner_url(owner: str) -> str:
    """The Forge's namespace page. NOT /users/{owner}, which the Forge routes as a module page."""
    return f"{FORGE_MODULES_URL}/{owner}"


CATCH_UP_NOTE = "This module was first released in {month_year} but hasn't been featured before in our recaps."


def catch_up_note(first_release: date) -> str:
    """The fixed 'Published earlier' sentence, e.g. 'This module was first released in March 2026 but ...'.

    One sentence for every earlier arrival, whatever qualified it; the generator builds the line from
    the first-release date, and --validate checks the line against this same text.
    """
    return CATCH_UP_NOTE.format(month_year=first_release.strftime('%B %Y'))


def _window_releases(module: Dict[str, Any], window: Tuple[date, date]) -> List[Tuple[datetime, Dict[str, Any]]]:
    """Non-deleted releases created inside the window (UTC dates), oldest first."""
    return [
        (created, release) for created, release in nmf.release_times(module)
        if not release.get('deleted_at') and window[0] <= created.date() <= window[1]
    ]


def _operating_systems(metadata: Dict[str, Any]) -> List[str]:
    seen: List[str] = []
    for entry in metadata.get('operatingsystem_support') or []:
        name = entry.get('operatingsystem') if isinstance(entry, dict) else None
        if name and name not in seen:
            seen.append(str(name))
    return seen


def _dependency_names(metadata: Dict[str, Any]) -> List[str]:
    names = []
    for dep in metadata.get('dependencies') or []:
        name = str(dep.get('name', '')) if isinstance(dep, dict) else ''
        if not name:
            continue
        if '/' not in name and '-' in name:
            name = name.replace('-', '/', 1)
        names.append(name)
    return names


def build_record(
    module: Dict[str, Any],
    kind: str,
    window: Tuple[date, date],
    cfg: Dict[str, Any],
    decision: str,
    status: str,
    hits: Iterable[nmf.RuleResult] = (),
    signals: Iterable[nmf.RuleResult] = (),
    override: Optional[Dict[str, Any]] = None,
    author_name: Optional[str] = None,
    readme: Optional[str] = None,
    readme_path: Optional[str] = None,
    featured_in: Optional[List[str]] = None,
    unreachable_source: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """One discovery-JSON record for a candidate or pool member (see data/SCHEMA.md)."""
    owner = nmf.owner_slug(module)
    first = nmf.first_release_at(module)
    assert first is not None, "build_record needs a module with at least one dated release"

    record: Dict[str, Any] = {
        'slug': nmf.module_slug(module),
        'owner': owner,
        'author_name': safe_author_name(author_name, owner),
        'name': module.get('name'),
        'decision': decision,
        'status': status,
        'kind': kind,
        'rule_hits': [h.as_dict() for h in hits],
        'signals': [s.as_dict() for s in signals],
        'override': override,
        'first_release_at': iso_utc(first),
        'first_release_date': first.date().isoformat(),
        'debut_month': first.strftime('%Y-%m'),
        'debut_version': nmf.debut_version(module),
        'forge_url': forge_url(module),
        'owner_url': owner_url(owner),
    }
    if featured_in:
        record['featured_in'] = list(featured_in)
    if decision != 'include':
        if unreachable_source:                       # Q4: kept so the report can list the URL and status
            record['unreachable_source'] = dict(unreachable_source)
        return record

    current = module.get('current_release') or {}
    metadata = current.get('metadata') or {}
    requirement = nmf.puppet_requirement(module, cfg)
    via = nmf.eligible_via(module, cfg)

    window_version = window_version_date = None
    in_window = _window_releases(module, window)
    if kind == KIND_DEBUT and in_window:
        created, release = in_window[-1]
        window_version, window_version_date = str(release.get('version')), created.date().isoformat()

    record.update({
        'window_version': window_version,
        'window_version_date': window_version_date,
        'latest_version': current.get('version'),
        'releases_in_window': len(in_window) if kind == KIND_DEBUT else 0,
        'source_url': derive_source_url(module),
        'summary': metadata.get('summary'),
        'license': metadata.get('license'),
        'operatingsystems': [n for n in map(safe_os_name, _operating_systems(metadata)) if n],
        'puppet_requirement': safe_version_requirement(requirement[1]) if requirement else None,
        'puppet_requirement_name': requirement[0].lower() if requirement else None,
        'endorsement': module.get('endorsement'),
        'eligible_via': via,
        'dependencies': _dependency_names(metadata),
        'task_count': len(current.get('tasks') or []),
        'plan_count': len(current.get('plans') or []),
        'pdk': bool(current.get('pdk')),
        'readme_path': readme_path,
        'readme_chars': len((readme or '').strip()),
    })
    return record


# ---------------------------------------------------------------------------
# Filter report
# ---------------------------------------------------------------------------

def _cell(text: Any) -> str:
    return ' '.join(str(text).split()).replace('|', '\\|')


def _module_link(record: Dict[str, Any]) -> str:
    return f"[{record['owner']}/{record['name']}]({record['forge_url']})"


def _rules_cell(record: Dict[str, Any]) -> str:
    return ', '.join(h['rule'] for h in record['rule_hits'])


def _evidence_cell(record: Dict[str, Any]) -> str:
    return '; '.join(h['evidence'] for h in record['rule_hits'])


def source_owner_text(record: Dict[str, Any]) -> str:
    """The Forge owner as 'username (Display Name)', or just the username when there is no display name."""
    name = record.get('author_name')
    return f"{record['owner']} ({name})" if name and name != record['owner'] else record['owner']


def pool_status_text(record: Dict[str, Any]) -> str:
    if record['status'] == STATUS_FEATURED:
        return "already featured in " + ', '.join(record.get('featured_in') or ['an earlier post'])
    if record['decision'] == 'include':
        via = record.get('eligible_via') or 'override'
        return f"qualifies now (included, via {via})"
    override = record.get('override')
    if override and override['type'] == 'force_exclude':
        return f"held back by force_exclude: {override['reason']}"
    return f"still ineligible: {_rules_cell(record)}, {_evidence_cell(record)}"


def source_exclusions(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Every record Q4 (source link unreachable) excluded, debut and catch-up alike, sorted by slug.

    The human review list: a 404 can be a private repository, a vendor or organisation publishing with a
    private repository, or a deleted one, and only a person can tell a legitimate vendor from a throwaway.
    """
    return sorted((r for r in records if r['decision'] == 'exclude'
                   and any(h['rule'] == RULE_SOURCE_UNREACHABLE for h in r['rule_hits'])), key=lambda r: r['slug'])


def summarize(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Counts used by both the report header and the stdout summary."""
    debuts = [r for r in records if r['kind'] == KIND_DEBUT]
    pool = [r for r in records if r['kind'] == KIND_CATCH_UP]
    excluded_debuts = [r for r in debuts if r['decision'] == 'exclude']
    rule_counts: Counter = Counter()
    for record in excluded_debuts:
        for hit in record['rule_hits']:
            rule_counts[hit['rule']] += 1
    included = [r for r in records if r['decision'] == 'include']
    return {
        'candidates': len(debuts),
        'included_debuts': sum(1 for r in debuts if r['decision'] == 'include'),
        'excluded_debuts': len(excluded_debuts),
        'pool_size': len(pool),
        'catch_up_modules': sum(1 for r in pool if r['decision'] == 'include'),
        'featured_in_pool': sum(1 for r in pool if r['status'] == STATUS_FEATURED),
        'excluded_by_rule': dict(sorted(rule_counts.items())),
        'near_misses': sum(1 for r in included if r['signals']),
        'source_signals': sum(1 for r in included if any(sig['rule'] == RULE_SOURCE_UNREACHABLE for sig in r['signals'])),
        'overrides_applied': sum(1 for r in records if r.get('override')),
        'e3_held_back': sum(1 for r in excluded_debuts + [p for p in pool if p['decision'] == 'exclude']
                            if any(h['rule'] == 'E3_no_puppet_compat' for h in r['rule_hits'])),
    }


def render_filter_report(
    title: str,
    window: Tuple[date, date],
    pool: Optional[Tuple[date, date]],
    series_start: date,
    records: List[Dict[str, Any]],
    out_of_scope: int,
    excluded_owners: Iterable[str],
    label_disagreements: Optional[List[Dict[str, Any]]] = None,
    labels_checked: int = 0,
    fetch_errors: Optional[List[str]] = None,
    calibration_note: Optional[str] = None,
) -> str:
    """Markdown filter report: every excluded module, the rule, and the evidence."""
    s = summarize(records)
    lines: List[str] = [f"# New modules filter report — {title}"]
    lines.append(
        f"Resolved range: {window[0].isoformat()} to {window[1].isoformat()} · "
        f"Candidates: {s['candidates']} · Included: {s['included_debuts']} · "
        f"Excluded: {s['excluded_debuts']} · "
        f"Out of scope ({', '.join(excluded_owners)}): {out_of_scope}"
    )
    if pool:
        lines.append(
            f"Catch-up pool: {pool[0].isoformat()} to {pool[1].isoformat()} "
            f"(series start {series_start.isoformat()}) · Catch-up modules: {s['catch_up_modules']}"
        )
    else:
        lines.append(f"Catch-up pool: empty (series start {series_start.isoformat()}) · Catch-up modules: 0")
    if calibration_note:
        lines.append(calibration_note)
    lines.append("")

    debuts = [r for r in records if r['kind'] == KIND_DEBUT]
    excluded = sorted((r for r in debuts if r['decision'] == 'exclude'), key=lambda r: r['slug'])
    lines.append(f"## Excluded ({len(excluded)})")
    if excluded:
        lines += ["| Module | Debut | Rule | Evidence |", "|---|---|---|---|"]
        for r in excluded:
            lines.append(
                f"| {_module_link(r)} | {r['debut_version']} ({r['first_release_date']}) | "
                f"{_cell(_rules_cell(r) or (r['override'] or {}).get('type', ''))} | "
                f"{_cell(_evidence_cell(r) or (r['override'] or {}).get('reason', ''))} |"
            )
    else:
        lines.append("None.")
    lines.append("")

    unreachable = source_exclusions(records)
    lines.append(f"## Excluded for unreachable source: review ({len(unreachable)})")
    if unreachable:
        lines.append(SOURCE_REVIEW_NOTE)
        lines += ["| Module | Forge owner | First release | Source | Status |", "|---|---|---|---|---|"]
        for r in unreachable:
            found = r.get('unreachable_source') or {}
            lines.append(f"| {_module_link(r)} | {_cell(source_owner_text(r))} | {r['first_release_date']} | "
                         f"{_cell(found.get('url') or '?')} | HTTP {_cell(found.get('http_status') or '?')} |")
    else:
        lines.append("None.")
    lines.append("")

    included = sorted((r for r in records if r['decision'] == 'include'), key=lambda r: r['slug'])
    with_signals = [r for r in included if r['signals']]
    lines.append(f"## Included with signals — check these for missed forks ({len(with_signals)})")
    if with_signals:
        lines += ["| Module | Debut | Signals |", "|---|---|---|"]
        for r in with_signals:
            signals = '; '.join(f"{sig['rule']}: {sig['evidence']}" for sig in r['signals'])
            lines.append(f"| {_module_link(r)} | {r['debut_version']} ({r['first_release_date']}) | {_cell(signals)} |")
    else:
        lines.append("None.")
    lines.append("")

    clean = [r for r in included if not r['signals']]
    lines.append(f"## Included, no signals ({len(clean)})")
    lines.append(', '.join(f"[{r['owner']}/{r['name']}]({r['forge_url']})" for r in clean) if clean else "None.")
    lines.append("")

    pool_records = sorted((r for r in records if r['kind'] == KIND_CATCH_UP), key=lambda r: r['first_release_at'])
    lines.append(f"## Catch-up pool ({len(pool_records)})")
    if pool_records:
        lines += ["| Module | Debut | Status |", "|---|---|---|"]
        for r in pool_records:
            lines.append(f"| {_module_link(r)} | {r['debut_month']} | {_cell(pool_status_text(r))} |")
    else:
        lines.append("Empty: no modules debuted in the pool range.")
    lines.append("")

    overridden = [r for r in records if r.get('override')]
    lines.append(f"## Overrides applied ({len(overridden)})")
    if overridden:
        lines += ["| Module | Override | Reason | Rules it overrode |", "|---|---|---|---|"]
        for r in overridden:
            o = r['override']
            lines.append(f"| {_module_link(r)} | {o['type']} | {_cell(o['reason'])} | "
                         f"{_cell(', '.join(o.get('overridden_rules') or []) or 'none')} |")
    else:
        lines.append("None.")
    lines.append("")

    disagreements = label_disagreements or []
    lines.append(f"## Label disagreements ({len(disagreements)})")
    if disagreements:
        lines += ["| Module | Expected | Rules say | Rules fired | Label reason |", "|---|---|---|---|---|"]
        for d in disagreements:
            lines.append(f"| {d['slug']} | {d['expected']} | {d['actual']} | "
                         f"{_cell(', '.join(d['rules']) or 'none')} | {_cell(d['reason'])} |")
    else:
        lines.append(f"None ({labels_checked} labelled modules checked in this run).")
    lines.append("")

    if fetch_errors:
        lines.append(f"## Fetch errors ({len(fetch_errors)})")
        lines.append("These modules could not be fully evaluated and are excluded as `X1_fetch_failed`. "
                     "Re-run to retry.")
        lines += [f"- {_cell(e)}" for e in fetch_errors]
        lines.append("")

    return '\n'.join(lines).rstrip() + '\n'


# ---------------------------------------------------------------------------
# File names
# ---------------------------------------------------------------------------

def post_filename(year: int, month: int) -> str:
    """File name for a month's new-modules post (it lives in posts/new-modules-on-puppet-forge/)."""
    month_name = date(year, month, 1).strftime('%B')
    return f"{year}-{month:02d} {month_name} {year} New Modules on Puppet Forge.md"

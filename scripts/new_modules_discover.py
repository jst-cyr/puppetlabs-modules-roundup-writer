#!/usr/bin/env python3
"""
New Modules on Puppet Forge: discover, filter and catch-up.

First step of the "New Modules on Puppet Forge" pipeline, a second pipeline that is
independent of the puppetlabs roundup (scripts 01-05). It finds modules published to
the Forge for the first time by anyone other than puppetlabs, runs the filter rules
in config/new_modules_filters.yaml over them (eligibility, quality, transfers and
forks), adds catch-up modules (earlier arrivals that now qualify and have never been
featured), and writes a discovery JSON plus a filter report for review.

Design: docs/specs/new-modules-roundup.md. Schemas: data/SCHEMA.md.

Usage:
    python scripts/new_modules_discover.py --month November --year 2026
    python scripts/new_modules_discover.py                       # previous calendar month
    python scripts/new_modules_discover.py --start-date 2026-01-01 --end-date 2026-11-30 --report-only
    python scripts/new_modules_discover.py --month December --year 2026 --series-start 2026-01-01
    python scripts/new_modules_discover.py --check-labels

The script, not the caller, resolves the window. It prints `Resolved range: <start> to
<end>` to stderr before doing any network work.

Output (data/ is gitignored):
    data/{month}_{year}_new_modules.json                    discovery JSON (not with --report-only)
    data/{month}_{year}_new_modules_filter_report.md        filter report
    data/new_modules_readmes/{slug}.md                      README of each included module
    (a custom date range uses {start}_{end} in place of {month}_{year})

Exit status: 0 on success; 1 for bad arguments, bad config, a failed listing request,
or label disagreements under --check-labels; 2 when the run completed but some modules
could not be fetched (they are excluded as X1_fetch_failed and listed in the report).
"""

import argparse
import hashlib
import json
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from lib import (
    date_utils,
    forge_api,
    http_common,
    new_module_discovery as nmd,
    new_module_filters as nmf,
    new_module_safety,
    new_module_source_check as source_check,
    posts_featured,
    posts_layout,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FILTERS_CONFIG = REPO_ROOT / "config" / "new_modules_filters.yaml"
DEFAULT_LABELS_CONFIG = REPO_ROOT / "config" / "new_modules_labels.yaml"
DEFAULT_POSTS_DIR = REPO_ROOT / "posts"
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_DELAY_SECONDS = 0.3

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_PARTIAL = 2


# ---------------------------------------------------------------------------
# Forge access, behind a small seam so the discovery flow can run offline in tests
# ---------------------------------------------------------------------------

class ForgeClient:
    """The four Forge calls the discovery flow needs, plus the source-link check, over a requests session."""

    def __init__(self, session):
        self.session = session

    def iter_modules(self, since: date):
        return forge_api.iter_modules_by_latest_release(self.session, since)

    def get_module(self, slug: str) -> Dict[str, Any]:
        return forge_api.get_module(self.session, slug)

    def find_modules(self, name: str) -> List[Dict[str, Any]]:
        return forge_api.find_modules_by_name(self.session, name)

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        return forge_api.get_user(self.session, username)

    def check_source(self, url: str, settings: Dict[str, Any]) -> source_check.SourceCheck:
        # Not self.session: the source check builds its own session (no cookies, no credentials).
        return source_check.check_source_url(url, settings)


# ---------------------------------------------------------------------------
# Discovery flow
# ---------------------------------------------------------------------------

class DiscoveryResult:
    def __init__(self):
        self.records: List[Dict[str, Any]] = []
        self.readmes: Dict[str, str] = {}
        self.out_of_scope = 0
        self.fetch_errors: List[str] = []
        self.warnings: List[str] = []
        self.pool: Optional[Tuple[date, date]] = None
        self.no_releases: List[str] = []
        self.listing_count = 0


def display_name(user: Optional[Dict[str, Any]], username: str) -> str:
    """The owner's Forge display name, or the username when there isn't one."""
    name = str((user or {}).get('display_name') or '').strip()
    return name or username


def _full_module(listing_module: Dict[str, Any], fetched: Dict[str, Any]) -> Dict[str, Any]:
    merged = dict(listing_module)
    merged.update(fetched)
    return merged


def run_discovery(
    client,
    cfg: Dict[str, Any],
    window: Tuple[date, date],
    featured_index: Dict[str, List[str]],
    delay: float = 0.0,
    readme_path_for: Optional[Callable[[str], str]] = None,
    sleep: Callable[[float], None] = time.sleep,
    progress: Callable[[str], None] = lambda message: print(message, file=sys.stderr),
) -> DiscoveryResult:
    """Run the whole discover + filter + catch-up flow against `client`.

    E3 and the other listing-only rules run before any per-module fetch, so a module
    that is out (or already featured) costs nothing further. Q4 (the source link is dead) runs
    last, only for modules every other rule would include. Per-module failures are
    recorded and the run carries on.
    """
    result = DiscoveryResult()
    readme_path_for = readme_path_for or (lambda slug: f"data/new_modules_readmes/{slug}.md")
    catch_up = cfg['catch_up']
    result.pool = nmd.pool_range(window[0], catch_up['lookback_months'], catch_up['series_start'])
    since = result.pool[0] if result.pool else window[0]

    progress(f"Paging the Forge listing back to {since.isoformat()}...")
    modules = list(client.iter_modules(since))
    result.listing_count = len(modules)
    classified = nmd.classify_by_debut(modules, window, result.pool, cfg['excluded_owners'])
    result.out_of_scope = classified.out_of_scope
    result.no_releases = classified.no_releases
    for slug in classified.no_releases:
        result.warnings.append(f"{slug}: no dated releases in the listing; skipped")
    progress(
        f"{len(modules)} modules listed; {len(classified.candidates)} debuted in the window, "
        f"{len(classified.pool)} in the catch-up pool, {classified.out_of_scope} out of scope"
    )

    force_include = {e['slug'].lower() for e in cfg['force_include']}
    records: List[Dict[str, Any]] = []
    queue: List[Tuple[Dict[str, Any], str, List[nmf.RuleResult]]] = []

    # Pass 1: everything decidable from the listing alone.
    work = [(m, nmd.KIND_DEBUT) for m, _ in classified.candidates] +            [(m, nmd.KIND_CATCH_UP) for m, _ in classified.pool]
    for module, kind in work:
        slug = nmf.module_slug(module)
        if not (new_module_safety.valid_identifier(nmf.owner_slug(module))
                and new_module_safety.valid_identifier(module.get('name'))):
            result.warnings.append(f"{slug}: owner or module name has unexpected characters; skipped")
            continue

        featured_in = featured_index.get(slug.lower())   # the index is keyed by lowercase slug
        if featured_in:
            if kind == nmd.KIND_CATCH_UP:
                records.append(nmd.build_record(
                    module, kind, window, cfg, 'exclude', nmd.STATUS_FEATURED, featured_in=featured_in))
                continue
            hit = nmf.RuleResult(nmd.RULE_FEATURED, nmf.EXCLUDE, "already featured in " + ', '.join(featured_in))
            records.append(nmd.build_record(
                module, kind, window, cfg, 'exclude', nmd.STATUS_EXCLUDED, hits=[hit], featured_in=featured_in))
            continue

        listing_hits = nmf.evaluate_listing(nmf.ModuleInputs(module=module, window=window), cfg)
        if listing_hits and slug.lower() not in force_include:
            decision, override = nmf.decide(slug, listing_hits, cfg)
            records.append(nmd.build_record(
                module, kind, window, cfg, decision, nmd.STATUS_EXCLUDED,
                hits=listing_hits, override=override))
            continue
        queue.append((module, kind, listing_hits))

    # Pass 2: fetch what the content rules need. Users are fetched once per distinct owner.
    users: Dict[str, Optional[Dict[str, Any]]] = {}
    source_cache: Dict[str, source_check.SourceCheck] = {}
    for position, (listing_module, kind, listing_hits) in enumerate(queue, start=1):
        slug = nmf.module_slug(listing_module)
        name = str(listing_module.get('name', ''))
        owner = nmf.owner_slug(listing_module)
        progress(f"[{position}/{len(queue)}] evaluating {owner}/{name} ({kind})")
        try:
            sleep(delay)
            fetched = client.get_module(slug)
            sleep(delay)
            same_name = [m for m in client.find_modules(name) if nmf.module_slug(m) != slug]
            if owner not in users:
                sleep(delay)
                try:
                    users[owner] = client.get_user(owner)
                except forge_api.ForgeRequestError as e:
                    users[owner] = None
                    result.warnings.append(f"{owner}: user lookup failed ({e}); using the username as the author name")
        except forge_api.ForgeRequestError as e:
            result.fetch_errors.append(f"{slug}: {e}")
            hit = nmf.RuleResult(nmd.RULE_FETCH_FAILED, nmf.EXCLUDE, f"could not fetch module data: {e}")
            records.append(nmd.build_record(
                listing_module, kind, window, cfg, 'exclude', nmd.STATUS_EXCLUDED, hits=[hit]))
            continue

        module = _full_module(listing_module, fetched)
        current = module.get('current_release') or {}
        readme = current.get('readme') or ''
        inputs = nmf.ModuleInputs(
            module=module,
            readme=readme,
            changelog=current.get('changelog') or '',
            same_name=same_name,
            user=users.get(owner),
            window=window,
        )
        content_hits, signals = nmf.evaluate_content(inputs, cfg)
        hits = list(listing_hits) + content_hits
        unreachable = None
        if not hits:
            source_hit = source_check.source_rule_result(
                module, cfg, lambda url: client.check_source(url, cfg['source_check']), source_cache)
            if source_hit is not None and source_hit.verdict == nmf.EXCLUDE:
                hits.append(source_hit)
                url = source_check.module_source_url(module)
                unreachable = {'url': url, 'http_status': source_cache[url].http_status}
            elif source_hit is not None:
                signals.append(source_hit)
        decision, override = nmf.decide(slug, hits, cfg)
        status = nmd.STATUS_INCLUDED if decision == 'include' else nmd.STATUS_EXCLUDED
        path = readme_path_for(slug) if decision == 'include' else None
        records.append(nmd.build_record(
            module, kind, window, cfg, decision, status, hits=hits, signals=signals, override=override,
            author_name=display_name(users.get(owner), owner), readme=readme, readme_path=path,
            unreachable_source=unreachable))
        if decision == 'include':
            result.readmes[slug] = readme

    seen = {r['slug'].lower() for r in records}
    for entry in cfg['force_include'] + cfg['force_exclude']:
        if entry['slug'].lower() not in seen:
            result.warnings.append(
                f"override for {entry['slug']} matched no candidate or pool member in this run")
    for record in records:
        if record['override'] is None and record['slug'].lower() in force_include and record['decision'] == 'include':
            result.warnings.append(f"force_include for {record['slug']} had no effect: the rules include it already")

    result.records = sorted(records, key=lambda r: (r['first_release_at'], r['slug']))
    return result


def rules_decisions(records: List[Dict[str, Any]]) -> Dict[str, Tuple[str, List[nmf.RuleResult]]]:
    """Per-slug rule-engine decisions (overrides ignored) for the label check.

    Skips records the rules never ran on: already-featured modules and fetch failures.
    """
    decisions = {}
    for record in records:
        rules = {h['rule'] for h in record['rule_hits']}
        if record['status'] == nmd.STATUS_FEATURED or rules & {nmd.RULE_FEATURED, nmd.RULE_FETCH_FAILED}:
            continue
        hits = [nmf.RuleResult(h['rule'], h['verdict'], h['evidence']) for h in record['rule_hits']]
        decisions[record['slug']] = ('exclude' if hits else 'include', hits)
    return decisions


def evaluate_labelled(
    client,
    cfg: Dict[str, Any],
    labels: Dict[str, Dict[str, Any]],
    delay: float,
    sleep: Callable[[float], None] = time.sleep,
    progress: Callable[[str], None] = lambda message: print(message, file=sys.stderr),
) -> Tuple[Dict[str, Optional[Tuple[str, List[nmf.RuleResult]]]], List[str]]:
    """Fetch and evaluate every labelled module with the full rule set. Returns (decisions, errors)."""
    decisions: Dict[str, Optional[Tuple[str, List[nmf.RuleResult]]]] = {}
    errors: List[str] = []
    users: Dict[str, Optional[Dict[str, Any]]] = {}
    source_cache: Dict[str, source_check.SourceCheck] = {}
    for position, slug in enumerate(sorted(labels), start=1):
        progress(f"[{position}/{len(labels)}] checking label for {slug}")
        try:
            sleep(delay)
            module = client.get_module(slug)
            sleep(delay)
            same_name = [m for m in client.find_modules(str(module.get('name', ''))) if nmf.module_slug(m) != slug]
            owner = nmf.owner_slug(module)
            if owner not in users:
                sleep(delay)
                users[owner] = client.get_user(owner)
        except forge_api.ForgeRequestError as e:
            errors.append(f"{slug}: {e}")
            decisions[slug] = None
            continue
        current = module.get('current_release') or {}
        inputs = nmf.ModuleInputs(
            module=module, readme=current.get('readme') or '', changelog=current.get('changelog') or '',
            same_name=same_name, user=users.get(owner))
        evaluation = nmf.evaluate(inputs, cfg)
        if not evaluation.hits:                      # Q4 runs last, as in a normal run
            source_hit = source_check.source_rule_result(
                module, cfg, lambda url: client.check_source(url, cfg['source_check']), source_cache)
            if source_hit is not None and source_hit.verdict == nmf.EXCLUDE:
                evaluation.hits.append(source_hit)
        decisions[slug] = ('exclude' if evaluation.hits else 'include', evaluation.hits)
    return decisions, errors


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

def parse_month(text: str) -> int:
    for fmt in ('%B', '%b'):
        try:
            return datetime.strptime(text.strip().capitalize(), fmt).month
        except ValueError:
            continue
    raise ValueError(f"unrecognized month name: {text!r}")


def resolve_window(args, today: Optional[date] = None) -> Tuple[date, date]:
    """The window to scan. --month/--year, or --start-date/--end-date, else the previous calendar month."""
    today = today or datetime.now().date()
    if args.month or args.year:
        if not (args.month and args.year):
            raise ValueError("--month and --year must be given together")
        if args.start_date or args.end_date:
            raise ValueError("use either --month/--year or --start-date/--end-date, not both")
        return nmd.month_window(args.year, parse_month(args.month))
    if args.start_date or args.end_date:
        return date_utils.resolve_date_range(args.start_date, args.end_date, today)
    return nmd.month_window(*nmd.previous_month(today))


def _is_month_window(window: Tuple[date, date]) -> bool:
    return window[0].day == 1 and (window[0].year, window[0].month) == (window[1].year, window[1].month)


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_series_start(text: str) -> date:
    try:
        return datetime.strptime(text, '%Y-%m-%d').date()
    except ValueError:
        raise ValueError(f"--series-start must be YYYY-MM-DD, got {text!r}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Discover new (first-release) Forge modules, filter them, and add catch-up modules')
    parser.add_argument('--month', help='Target month name (e.g. November); needs --year')
    parser.add_argument('--year', type=int, help='Target year (e.g. 2026); needs --month')
    parser.add_argument('--start-date', help='Window start (YYYY-MM-DD); alternative to --month/--year')
    parser.add_argument('--end-date', help='Window end (YYYY-MM-DD); defaults to today')
    parser.add_argument('--report-only', action='store_true',
                        help='Write only the filter report: no discovery JSON, no README files (for backtests)')
    parser.add_argument('--check-labels', action='store_true',
                        help='Re-run the rules over every module in the labels file and report disagreements')
    parser.add_argument('--series-start', help='Override catch_up.series_start (YYYY-MM-DD), for backtests')
    parser.add_argument('--config', default=str(DEFAULT_FILTERS_CONFIG), help='Path to new_modules_filters.yaml')
    parser.add_argument('--labels', default=str(DEFAULT_LABELS_CONFIG), help='Path to new_modules_labels.yaml')
    parser.add_argument('--posts-dir', default=str(DEFAULT_POSTS_DIR),
                        help='posts/ directory; its new-modules-on-puppet-forge/ folder is used to work out which modules were already featured')
    parser.add_argument('--data-dir', default=str(DEFAULT_DATA_DIR), help='Directory for outputs (default: data/)')
    parser.add_argument('--delay', type=float, default=DEFAULT_DELAY_SECONDS,
                        help=f'Seconds to wait between per-module requests (default {DEFAULT_DELAY_SECONDS})')
    return parser


def _calibration_note(cfg: Dict[str, Any], window: Tuple[date, date]) -> str:
    if not cfg.get('calibration_mode'):
        return "Calibration: off (steady state)"
    total = cfg.get('calibration_months') or 6
    live = nmd.calibration_live_month(cfg, window[0])
    if live is None:
        return f"Calibration: ON, backtest or before the first live month (calibration_started {cfg.get('calibration_started')})"
    suffix = "; review corrections before turning calibration off" if live >= total else ""
    return f"Calibration: ON, live month {live} of {total}{suffix}"


def _print_summary(
    window: Tuple[date, date], result: DiscoveryResult, cfg: Dict[str, Any],
    disagreements: List[Dict[str, Any]], labels_checked: int, outputs: List[str], report_only: bool,
) -> None:
    s = nmd.summarize(result.records)
    print("New modules discovery summary")
    print(f"Resolved range: {window[0].isoformat()} to {window[1].isoformat()}")
    if result.pool:
        print(f"Catch-up pool: {result.pool[0].isoformat()} to {result.pool[1].isoformat()} "
              f"(series start {cfg['catch_up']['series_start'].isoformat()}, "
              f"lookback {cfg['catch_up']['lookback_months']} months)")
    else:
        print(f"Catch-up pool: empty (series start {cfg['catch_up']['series_start'].isoformat()})")
    print(_calibration_note(cfg, window))
    print(f"Candidates (first release in the window): {s['candidates']}"
          f" -> included {s['included_debuts']}, excluded {s['excluded_debuts']}"
          f", out of scope ({', '.join(cfg['excluded_owners'])}) {result.out_of_scope}")
    print(f"Catch-up modules: {s['catch_up_modules']} (pool {s['pool_size']}, "
          f"already featured {s['featured_in_pool']})")
    if s['excluded_by_rule']:
        print("Excluded candidates by rule: " + ', '.join(f"{r}={n}" for r, n in s['excluded_by_rule'].items()))
    unreachable = nmd.source_exclusions(result.records)
    print(f"Excluded for unreachable source (Q4), review these: {len(unreachable)}")
    if unreachable:
        print(f"  {nmd.SOURCE_REVIEW_NOTE}")
    for r in unreachable:
        found = r.get('unreachable_source') or {}
        print(f"  - {r['owner']}/{r['name']} ({r['author_name']}): {found.get('url') or '?'} "
              f"-> HTTP {found.get('http_status') or '?'}")
    print(f"Held back for no declared Puppet compatibility (E3): {s['e3_held_back']}")
    print(f"Near-misses (included with signals): {s['near_misses']}")
    print(f"Overrides applied: {s['overrides_applied']}")
    print(f"Label disagreements: {len(disagreements)} ({labels_checked} labelled modules checked)")
    print(f"Fetch errors: {len(result.fetch_errors)}")
    for line in result.fetch_errors:
        print(f"  - {line}")
    if s['included_debuts'] == 0 and s['catch_up_modules'] == 0:
        print("EMPTY MONTH: no debut modules and no catch-up modules qualify. "
              "Do not generate an empty post; ask whether to skip this month.")
    elif s['included_debuts'] == 0:
        print("No debut modules this month, but catch-up modules qualify. The post publishes with "
              "the 'no new module met the bar' intro wording.")
    if s['source_signals']:
        print(f"Source links that could not be checked (Q4 signals, not excluded): {s['source_signals']}. "
              "See the filter report.")
    if report_only:
        print("Report only: no discovery JSON or README files were written.")
    for output in outputs:
        print(f"Wrote {output}")


def run_check_labels(args, cfg: Dict[str, Any]) -> int:
    try:
        labels = nmf.load_labels(Path(args.labels))
    except (nmf.ConfigError, OSError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return EXIT_ERROR
    if not labels:
        print(f"No labels in {args.labels} yet; nothing to check.")
        return EXIT_OK

    client = ForgeClient(http_common.make_session())
    decisions, errors = evaluate_labelled(client, cfg, labels, args.delay)
    disagreements = nmf.check_labels(labels, decisions)
    print(f"Checked {len(labels)} labelled modules against the rules.")
    for d in disagreements:
        fired = ', '.join(d['rules']) or 'no rule fired'
        print(f"DISAGREEMENT {d['slug']}: expected {d['expected']}, rules say {d['actual']} ({fired}). "
              f"Label reason: {d['reason']}")
    for error in errors:
        print(f"ERROR could not evaluate {error}", file=sys.stderr)
    if not disagreements:
        print("No label disagreements." if not errors else "No disagreements among the modules that could be evaluated.")
    return EXIT_ERROR if (disagreements or errors) else EXIT_OK


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        cfg = nmf.load_filters_config(Path(args.config))
        if args.series_start:
            cfg['catch_up']['series_start'] = _parse_series_start(args.series_start)
    except (nmf.ConfigError, ValueError, OSError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return EXIT_ERROR

    if args.check_labels:
        return run_check_labels(args, cfg)

    try:
        window = resolve_window(args)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return EXIT_ERROR
    print(f"Resolved range: {window[0].isoformat()} to {window[1].isoformat()}", file=sys.stderr)
    pool = nmd.pool_range(window[0], cfg['catch_up']['lookback_months'], cfg['catch_up']['series_start'])
    if pool:
        print(f"Catch-up pool: {pool[0].isoformat()} to {pool[1].isoformat()} "
              f"(series start {cfg['catch_up']['series_start'].isoformat()})", file=sys.stderr)
    else:
        print(f"Catch-up pool: empty (series start {cfg['catch_up']['series_start'].isoformat()})", file=sys.stderr)

    data_dir = Path(args.data_dir)
    month_window = _is_month_window(window)
    if month_window:
        stem = f"{window[0].strftime('%B').lower()}_{window[0].year}"
        title = window[0].strftime('%B %Y')
        exclude_post = posts_layout.new_modules_posts_dir(args.posts_dir) / nmd.post_filename(window[0].year, window[0].month)
    else:
        stem = f"{window[0]:%Y%m%d}_{window[1]:%Y%m%d}"
        title = f"{window[0].isoformat()} to {window[1].isoformat()}"
        exclude_post = None

    try:
        featured_index = posts_featured.build_featured_index(Path(args.posts_dir), exclude_post)
    except posts_layout.PostsFolderError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return EXIT_ERROR
    print(f"Already featured in earlier posts: {len(featured_index)} modules", file=sys.stderr)

    readme_dir = data_dir / "new_modules_readmes"
    client = ForgeClient(http_common.make_session())
    try:
        result = run_discovery(
            client, cfg, window, featured_index, delay=args.delay,
            readme_path_for=lambda slug: _display_path(readme_dir / f"{slug}.md"))
    except forge_api.ForgeRequestError as e:
        print(f"ERROR: Forge listing request failed: {e}", file=sys.stderr)
        return EXIT_ERROR

    for warning in result.warnings:
        print(f"WARNING: {warning}", file=sys.stderr)

    labels: Dict[str, Dict[str, Any]] = {}
    try:
        labels = nmf.load_labels(Path(args.labels))
    except (nmf.ConfigError, OSError) as e:
        print(f"WARNING: labels not checked: {e}", file=sys.stderr)
    decisions = rules_decisions(result.records)
    disagreements = nmf.check_labels(labels, decisions)
    evaluated = {slug.lower() for slug in decisions}
    labels_checked = sum(1 for slug in labels if slug.lower() in evaluated)

    report = nmd.render_filter_report(
        title, window, result.pool, cfg['catch_up']['series_start'], result.records,
        result.out_of_scope, cfg['excluded_owners'], disagreements, labels_checked,
        result.fetch_errors, _calibration_note(cfg, window))

    data_dir.mkdir(parents=True, exist_ok=True)
    report_path = data_dir / f"{stem}_new_modules_filter_report.md"
    report_path.write_text(report, encoding='utf-8')
    outputs = [_display_path(report_path)]

    if not args.report_only:
        readme_dir.mkdir(parents=True, exist_ok=True)
        for slug, readme in result.readmes.items():
            (readme_dir / f"{slug}.md").write_text(readme, encoding='utf-8')

        config_bytes = Path(args.config).read_bytes() if Path(args.config).exists() else b''
        payload = {
            'window': {'start': window[0].isoformat(), 'end': window[1].isoformat()},
            'series_start': cfg['catch_up']['series_start'].isoformat(),
            'catch_up_window': ({'start': result.pool[0].isoformat(), 'end': result.pool[1].isoformat()}
                                if result.pool else None),
            'catch_up_lookback_months': cfg['catch_up']['lookback_months'],
            'requirement_labels': cfg['eligibility']['requirement_labels'],
            'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'filters_config_sha': hashlib.sha256(config_bytes).hexdigest(),
            'featured_count': len(featured_index),
            'out_of_scope_count': result.out_of_scope,
            'modules': result.records,
        }
        json_path = data_dir / f"{stem}_new_modules.json"
        json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding='utf-8')
        outputs.append(_display_path(json_path))
        outputs.append(f"{len(result.readmes)} README files in {_display_path(readme_dir)}")

    _print_summary(window, result, cfg, disagreements, labels_checked, outputs, args.report_only)
    return EXIT_PARTIAL if result.fetch_errors else EXIT_OK


if __name__ == '__main__':
    # Module names, READMEs and post text are UTF-8; don't let a Windows code page crash a summary.
    for _stream in (sys.stdout, sys.stderr):
        _stream.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())

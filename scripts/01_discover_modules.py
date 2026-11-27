#!/usr/bin/env python3
"""
Stage 1: Module Discovery
Discover all puppetlabs modules from Forge listing and identify which were released in target month.

Usage:
    python scripts/01_discover_modules.py --month March --year 2026
    python scripts/01_discover_modules.py --month march --year 2026 --output data/march_2026_modules.json

Output:
    - data/{month}_{year}_modules_discovered.json

Exit status:
    0  success
    1  bad input, or the Forge listing could not be read completely (a failed first or later
       page, or a first page with no modules): nothing is written
    2  the listing was read and the output was written, but the release history of one or more
       modules whose current release postdates the target month could not be fetched, so an
       in-month release of theirs may be missing (each is named in the summary at the end)
"""

import argparse
import json
import sys
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
import yaml

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("ERROR: requests and beautifulsoup4 required. Install with: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(1)

from lib import http_common, release_sources


class DiscoveryError(Exception):
    """The Forge listing could not be read completely; the month's module set would be wrong."""


class ReleaseHistoryError(Exception):
    """A module's release history could not be fetched or understood."""


class ModuleDiscovery:
    """Discover modules from Puppet Forge listing."""

    FORGE_OWNER_URL = "https://forge.puppet.com/modules/puppetlabs"
    FORGE_LISTING_BASE_URL = "https://forge.puppet.com/modules/puppetlabs?sort_by=latest_release&module_groups=base%20pe_only"
    PAGE_SIZE = 100  # Forge caps the listing endpoint's limit at 100 regardless of what's requested
    MAX_PAGES = 5  # safety cap: 500 modules of lookback — the whole puppetlabs catalog is ~110
    
    def __init__(self, config_path: Path):
        """Initialize discovery with release notes source config."""
        self.config_path = config_path
        self.release_notes_sources = self._load_config()
        self.session = http_common.make_session()
        # {slug, reason} for each overshoot-recovery lookup that failed; reported loudly by main().
        self.recovery_failures: List[Dict[str, str]] = []

    def _get(self, url: str) -> 'requests.Response':
        """GET with a bounded retry for transient failures; raises requests.RequestException if it still fails."""
        return http_common.get_with_retry(self.session, url, timeout=10)

    def _load_config(self) -> Dict:
        """Load release_notes_sources.yaml config."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f) or {}
                config.setdefault('forge_changelog', [])
                config.setdefault('external_docs', {})
                config.setdefault('manual_review', [])
                config.setdefault('default_source', 'forge_changelog')
                return config
        except FileNotFoundError:
            print(f"WARNING: Config not found at {self.config_path}, using defaults", file=sys.stderr)
            return {
                'forge_changelog': [],
                'external_docs': {},
                'manual_review': [],
                'default_source': 'forge_changelog'
            }
    
    def get_release_notes_source(self, module_name: str) -> Dict:
        """Determine release notes source for a module."""
        return release_sources.get_release_notes_source(module_name, self.release_notes_sources)
    
    def discover_from_html(self, html_content: str) -> List[Dict]:
        """
        Parse Forge listing HTML to extract module info.
        Primary source is Next.js page data in __NEXT_DATA__.
        Falls back to card scraping if needed.
        """
        soup = BeautifulSoup(html_content, 'html.parser')

        # Preferred extraction path: parse embedded Next.js payload.
        next_data = soup.find('script', id='__NEXT_DATA__')
        if next_data and next_data.string:
            try:
                payload = json.loads(next_data.string)
                results = (
                    payload.get('props', {})
                    .get('pageProps', {})
                    .get('initialData', {})
                    .get('results', [])
                )
                modules = []
                for item in results:
                    owner_slug = item.get('owner', {}).get('slug', '')
                    raw_slug = item.get('slug', '')
                    if owner_slug != 'puppetlabs' or not raw_slug:
                        continue

                    short_slug = raw_slug.replace('puppetlabs-', '', 1)
                    release = item.get('current_release', {})
                    version = release.get('version', '')
                    created_at = release.get('created_at', '')

                    if not version or not created_at:
                        continue

                    try:
                        parsed_release = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S %z')
                        release_date = parsed_release.astimezone(timezone.utc).strftime('%Y-%m-%d')
                    except ValueError:
                        continue

                    modules.append({
                        'name': item.get('name', short_slug),
                        'slug': short_slug,
                        'forge_url': f"https://forge.puppet.com/modules/puppetlabs/{short_slug}",
                        'latest_version': version,
                        'release_date': release_date,
                        'released_in_target_month': False,
                    })

                if modules:
                    return modules
            except (json.JSONDecodeError, TypeError):
                pass

        # Fallback extraction from rendered card markup.
        modules = []
        seen_slugs = set()

        module_link_pattern = re.compile(r'^/modules/puppetlabs/[a-z0-9_]+$')
        release_pattern = re.compile(
            r'Version\s+([0-9A-Za-z.\-]+)\s*\|\s*Released\s+([A-Za-z]{3}\s+\d{1,2}(?:st|nd|rd|th)\s+\d{4})'
        )

        for link in soup.find_all('a', href=module_link_pattern):
            href_value = link.get('href', '')
            if isinstance(href_value, list):
                href = href_value[0] if href_value else ''
            else:
                href = href_value or ''

            slug = href.rsplit('/', 1)[-1]
            if not slug or slug in seen_slugs:
                continue

            # Climb card containers until release metadata is found.
            container = link
            card_text = ''
            for _ in range(6):
                if container is None:
                    break
                card_text = container.get_text(' ', strip=True)
                if 'Version' in card_text and 'Released' in card_text:
                    break
                container = container.parent

            match = release_pattern.search(card_text)
            if not match:
                continue

            version = match.group(1)
            release_date_raw = match.group(2)
            release_date_clean = re.sub(r'(\d+)(st|nd|rd|th)', r'\1', release_date_raw)

            try:
                release_date = datetime.strptime(release_date_clean, '%b %d %Y').strftime('%Y-%m-%d')
            except ValueError:
                continue

            name_text = link.get_text(strip=True)
            name = name_text if name_text else slug

            modules.append({
                'name': name,
                'slug': slug,
                'forge_url': f"https://forge.puppet.com/modules/puppetlabs/{slug}",
                'latest_version': version,
                'release_date': release_date,
                'released_in_target_month': False,
            })
            seen_slugs.add(slug)

        return modules
    
    def discover_modules(self, target_year: int, target_month: int) -> Dict:
        """
        Discover puppetlabs modules from the Forge listing, paginating as needed.

        The listing is sorted by latest_release descending. Since the endpoint caps
        page size at PAGE_SIZE regardless of what's requested, a single page can miss
        early-in-month releases once enough other modules have released more recently
        (pushing them past the page boundary before this script runs). Keep fetching
        pages until a page's oldest entry predates the target month, or MAX_PAGES is hit.
        """
        target_month_start = datetime(target_year, target_month, 1).date()

        all_modules: List[Dict] = []
        offset = 0
        pages_fetched = 0

        for page_num in range(self.MAX_PAGES):
            url = f"{self.FORGE_LISTING_BASE_URL}&limit={self.PAGE_SIZE}&offset={offset}"
            print(f"Fetching Forge listing from: {url}", file=sys.stderr)

            try:
                response = self._get(url)
            except requests.RequestException as e:
                # A failed page 1 would look like a quiet month, and a failed later page would
                # silently drop the oldest releases of the month: either way the set is wrong.
                where = "the first page" if page_num == 0 else f"page {page_num + 1} (offset {offset})"
                raise DiscoveryError(
                    f"Failed to fetch {where} of the Forge listing after retries: {e}. "
                    f"The month's module set would be incomplete, so nothing was written."
                ) from e

            page_modules = self.discover_from_html(response.text)
            pages_fetched += 1
            if not page_modules:
                if page_num == 0:
                    raise DiscoveryError(
                        "The first page of the Forge listing contained no puppetlabs modules. "
                        "The listing markup or a header check has probably changed; a quiet month "
                        "does not look like this. Nothing was written."
                    )
                break

            all_modules.extend(page_modules)

            oldest_on_page = page_modules[-1].get('release_date')
            try:
                oldest_date = datetime.strptime(oldest_on_page, '%Y-%m-%d').date()
            except (TypeError, ValueError):
                oldest_date = None

            if oldest_date is not None and oldest_date < target_month_start:
                break

            offset += self.PAGE_SIZE
        else:
            print(f"WARNING: Hit MAX_PAGES={self.MAX_PAGES} while paginating Forge listing; "
                  f"results may be incomplete for {target_year}-{target_month:02d}", file=sys.stderr)

        return {
            'metadata': {
                'discovered_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                'query_url': f"{self.FORGE_LISTING_BASE_URL}&limit={self.PAGE_SIZE}",
                'pages_fetched': pages_fetched,
                'modules_seen_on_page': len(all_modules),
            },
            'modules': all_modules
        }
    
    def recover_overshot_releases(self, discovered: Dict, target_month: int, target_year: int) -> Dict:
        """
        Recover modules whose *current* release lands after the target month but which
        also shipped a release inside the target month.

        The Forge listing page only exposes each module's single current_release, so a
        module that released twice in quick succession (e.g. once in the target month,
        then again early the following month) never surfaces via the normal per-month
        filter: its current_release date falls outside the target month entirely, and
        the in-month release is invisible without checking full version history.

        For every module whose current_release postdates the target month, this fetches
        the module's full release history from Forge and, if a release inside the target
        month is found, appends a synthetic module entry for that release so it flows
        into filter_by_month() normally.
        """
        target_period = (target_year, target_month)
        overshot = []

        for module in discovered.get('modules', []):
            release_date = module.get('release_date')
            if not release_date:
                continue
            try:
                rel_date = datetime.strptime(release_date, '%Y-%m-%d').date()
            except ValueError:
                continue
            if (rel_date.year, rel_date.month) > target_period:
                overshot.append(module)

        if not overshot:
            return discovered

        recovered = []
        for module in overshot:
            slug = module.get('slug')
            if not slug:
                continue
            try:
                match = self._find_release_in_month(slug, target_month, target_year)
            except ReleaseHistoryError as e:
                print(f"ERROR: could not check {slug} for a hidden {target_year}-{target_month:02d} release: {e}",
                      file=sys.stderr)
                self.recovery_failures.append({'slug': slug, 'reason': str(e)})
                continue
            if not match:
                continue
            print(
                f"Recovered hidden {target_year}-{target_month:02d} release for {slug}: "
                f"{match['version']} ({match['release_date']}), current release is "
                f"{module.get('latest_version')} ({module.get('release_date')})",
                file=sys.stderr,
            )
            recovered_module = dict(module)
            recovered_module['latest_version'] = match['version']
            recovered_module['release_date'] = match['release_date']
            recovered_module['released_in_target_month'] = False  # set by filter_by_month
            recovered_module['recovered_from_overshoot'] = True
            recovered.append(recovered_module)

        discovered['modules'] = discovered.get('modules', []) + recovered
        return discovered

    def _find_release_in_month(self, module_slug: str, target_month: int, target_year: int) -> Optional[Dict]:
        """Fetch a module's full release history and return its latest release in the target month, if any.

        Returns None only when the history was read and holds no release in the month. A failed fetch,
        or a page whose embedded data is missing or unreadable, raises ReleaseHistoryError instead, so
        a lost release is never mistaken for "nothing to recover".
        """
        releases_url = f"https://forge.puppet.com/modules/puppetlabs/{module_slug}/releases"
        try:
            response = self._get(releases_url)
        except requests.RequestException as e:
            raise ReleaseHistoryError(f"fetching {releases_url} failed: {e}") from e

        soup = BeautifulSoup(response.text, 'html.parser')
        next_data = soup.find('script', id='__NEXT_DATA__')
        if not next_data or not next_data.string:
            raise ReleaseHistoryError(f"{releases_url} has no embedded release data")

        try:
            payload = json.loads(next_data.string)
        except (json.JSONDecodeError, TypeError) as e:
            raise ReleaseHistoryError(f"{releases_url} has unreadable embedded release data: {e}") from e

        releases = (
            payload.get('props', {})
            .get('pageProps', {})
            .get('module', {})
            .get('releases', [])
        )

        best_match = None
        for release in releases:
            version = release.get('version', '')
            created_at = release.get('created_at', '')
            if not version or not created_at:
                continue
            try:
                parsed = datetime.strptime(created_at, '%Y-%m-%d %H:%M:%S %z')
                release_date = parsed.astimezone(timezone.utc)
            except ValueError:
                continue

            if release_date.year == target_year and release_date.month == target_month:
                if best_match is None or release_date > best_match['_sort_key']:
                    best_match = {
                        'version': version,
                        'release_date': release_date.strftime('%Y-%m-%d'),
                        '_sort_key': release_date,
                    }

        if best_match:
            best_match.pop('_sort_key', None)
        return best_match

    def filter_by_month(self, discovered: Dict, target_month: int, target_year: int) -> Dict:
        """Filter modules to only those released in target month/year."""
        filtered_modules = []
        discovered.setdefault('metadata', {})['target_month'] = datetime(target_year, target_month, 1).strftime('%B')
        discovered.setdefault('metadata', {})['target_year'] = target_year
        
        for module in discovered.get('modules', []):
            release_date = module.get('release_date')
            if not release_date:
                continue
            
            # Parse release_date (format: YYYY-MM-DD)
            try:
                rel_date = datetime.strptime(release_date, '%Y-%m-%d').date()
            except ValueError:
                continue
            
            # Check if in target month
            if rel_date.year == target_year and rel_date.month == target_month:
                module['released_in_target_month'] = True
                filtered_modules.append(module)
        
        discovered['modules'] = filtered_modules
        return discovered
    
    def enrich_with_sources(self, discovered: Dict) -> Dict:
        """Add release_notes_source info to each module."""
        source_counts: Dict[str, int] = {}

        for module in discovered.get('modules', []):
            name = module.get('slug', module.get('name', '')).lower()
            source_info = self.get_release_notes_source(name)
            assigned_source = source_info['source']
            module['release_notes_source'] = assigned_source
            source_counts[assigned_source] = source_counts.get(assigned_source, 0) + 1
            
            if assigned_source == 'external_docs':
                # Construct release notes URL from config
                config = source_info.get('config', {})
                module['release_notes_url'] = release_sources.build_external_docs_url(
                    name, module.get('latest_version'), config
                )
            elif assigned_source == 'forge_changelog':
                module['release_notes_url'] = f"https://forge.puppet.com/modules/puppetlabs/{module.get('slug')}/releases"
            else:
                module['release_notes_url'] = None

        discovered.setdefault('metadata', {})['source_summary'] = source_counts

        return discovered


def main():
    parser = argparse.ArgumentParser(
        description='Discover puppetlabs modules updated in target month from Forge listing'
    )
    parser.add_argument('--month', required=True, help='Target month name (e.g., March, march)')
    parser.add_argument('--year', required=True, type=int, help='Target year (e.g., 2026)')
    parser.add_argument(
        '--output',
        help='Output file path (default: data/{month_lower}_{year}_modules_discovered.json)'
    )
    parser.add_argument(
        '--config',
        default='config/release_notes_sources.yaml',
        help='Path to release_notes_sources.yaml config'
    )
    
    args = parser.parse_args()
    
    # Normalize month name
    month_name = args.month.capitalize()
    month_num = datetime.strptime(month_name, '%B').month
    
    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path(f"data/{args.month.lower()}_{args.year}_modules_discovered.json")
    
    # Run discovery
    print(f"Discovering modules updated in {month_name} {args.year}...", file=sys.stderr)

    discovery = ModuleDiscovery(Path(args.config))
    try:
        discovered = discovery.discover_modules(args.year, month_num)
    except DiscoveryError as e:
        print(f"\nERROR: {e}", file=sys.stderr)
        sys.exit(1)
    discovered = discovery.recover_overshot_releases(discovered, month_num, args.year)
    discovered = discovery.filter_by_month(discovered, month_num, args.year)
    discovered = discovery.enrich_with_sources(discovered)
    if discovery.recovery_failures:
        discovered.setdefault('metadata', {})['recovery_failures'] = discovery.recovery_failures

    # Save results
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(discovered, f, indent=2)

    print(f"Discovered {len(discovered['modules'])} modules released in {month_name} {args.year}", file=sys.stderr)
    print(f"Output saved to: {output_path}", file=sys.stderr)
    print(json.dumps(discovered, indent=2))

    if discovery.recovery_failures:
        banner = "!" * 78
        print(f"\n{banner}", file=sys.stderr)
        print(f"INCOMPLETE: the release history of {len(discovery.recovery_failures)} module(s) could not be "
              f"checked, so a {month_name} {args.year} release of theirs may be missing from the output:",
              file=sys.stderr)
        for failure in discovery.recovery_failures:
            print(f"  - {failure['slug']}: {failure['reason']}", file=sys.stderr)
        print("Re-run this stage, or check each module's /releases page on the Forge by hand, "
              "before going on.", file=sys.stderr)
        print(banner, file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    main()

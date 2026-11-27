#!/usr/bin/env python3
"""
Stage 4: Generate Roundup Markdown
Write final roundup post from curated highlights and release notes.

Usage:
    python scripts/04_generate_roundup.py --highlights data/march_2026_highlights_candidates.yaml --release-notes data/march_2026_release_notes_raw.json
    python scripts/04_generate_roundup.py --highlights data/march_2026_highlights_candidates.yaml --release-notes data/march_2026_release_notes_raw.json --output "posts/puppetlabs-modules-roundup/2026-03 March 2026 Puppetlabs Modules Roundup.md"
    python scripts/04_generate_roundup.py --validate "posts/puppetlabs-modules-roundup/2026-03 March 2026 Puppetlabs Modules Roundup.md" [--release-notes <json>] [--allow-link URL]

Output:
    - posts/puppetlabs-modules-roundup/YYYY-MM Month Year Puppetlabs Modules Roundup.md

Untrusted text (changelog bullets, external-docs text, the highlights YAML) is run through
lib/roundup_safety.sanitize_text before it is written, and the finished post is checked again
by lib/roundup_safety.check_markdown. `--validate` runs the same checks on any post, including a
hand-edited one.

Exit status:
    0  the post was generated (or, with --validate, passed) and every check was clean
    1  bad input, or any check failed. When generating, the post is still written so it can be
       inspected, and every problem is printed; with --validate nothing is written
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import re

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)

from lib import new_module_safety, roundup_safety


# Static AI usage disclosure appended to the bottom of every roundup.
# This text is intentionally identical for every post, so it lives here rather
# than being generated on each run.
AI_DISCLOSURE = """## 🤖 AI Disclosure

This roundup is produced by a mostly-automated pipeline, with some AI sprinkled in for orchestration and enrichment (or 'Combobulating' and 'Finagling'), followed by a human review (that would be me) before publishing.

The automation is an [open-source project](https://github.com/jst-cyr/puppetlabs-modules-roundup-writer) with deterministic python scripts to crawl the Forge and determine which `puppetlabs` modules were released during a specific month (and catching when a module gets more than one release in a month). By combining a template, automation scripts, and some AI orchestration the content all gets pulled together for a structured markdown document. I then jump in to double-check the content and update any wording that seems repetitive or irrelevant (and sometimes I need to add some extra context that isn't in the changelog notes)."""


# Release-notes keys whose values are not prose. They are validated where they are used (or rebuilt from the
# slug) rather than run through the text sanitiser, which would break a URL.
_NON_TEXT_KEYS = frozenset({'slug', 'forge_url', 'source_url', 'source', 'html_snapshot_path', 'release_notes_url'})


# Bullets that earlier versions of Stage 2 wrote into `parsed_bullets` when a module had no changelog content (current
# Stage 2 writes an empty list). They are not changes, so they are treated as "no bullets" and never shown as one.
_PLACEHOLDER_BULLETS = frozenset({
    'see release notes on puppet forge',
    'see release notes on help.puppet.com',
    'manual curator review required for this module.',
})


def _real_bullets(module: Dict, key: str = 'parsed_bullets') -> List[str]:
    """The module's non-blank bullets, leaving out a Stage 2 placeholder (which is not a change)."""
    bullets = []
    for bullet in module.get(key, []) or []:
        if not (bullet and bullet.strip()):
            continue
        if re.sub(r'\s+', ' ', bullet).strip().lower() in _PLACEHOLDER_BULLETS:
            continue
        bullets.append(bullet)
    return bullets


def _clean(value: Any) -> str:
    """The one sanitiser: untrusted text -> a single line that is safe to put in the post."""
    return roundup_safety.sanitize_text(value)


def _sanitize_structure(obj: Any, skip_keys=frozenset()) -> Any:
    """A copy of `obj` (dicts, lists, strings) with every string run through the sanitiser."""
    if isinstance(obj, str):
        return _clean(obj)
    if isinstance(obj, list):
        return [_sanitize_structure(item, skip_keys) for item in obj]
    if isinstance(obj, dict):
        return {key: (value if key in skip_keys else _sanitize_structure(value, skip_keys))
                for key, value in obj.items()}
    return obj


class RoundupGenerator:
    """Generate final roundup markdown from curated highlights and release notes."""

    def __init__(self, template_path: Optional[Path] = None):
        """Initialize generator with optional template file."""
        self.template_path = template_path or Path('templates/monthly-roundup.md')
        self.template_content = None
        
        if self.template_path.exists():
            with open(self.template_path, 'r', encoding='utf-8') as f:
                self.template_content = f.read()
    
    def generate(
        self,
        highlights_data: Dict,
        release_notes_data: Dict,
        month_name: str,
        year: int
    ) -> str:
        """
        Generate final roundup markdown.
        
        Args:
            highlights_data: Curated highlights from Stage 3 (with deletions)
            release_notes_data: Release notes from Stage 2
            month_name: Month name (e.g., "March")
            year: Year (e.g., 2026)
        
        Returns:
            Complete markdown content for roundup post
        """
        # Everything below reads sanitised copies: the highlights YAML is written by an LLM that has read
        # untrusted changelogs, and the release notes are scraped from them.
        highlights_data = _sanitize_structure(highlights_data or {})
        release_notes_data = _sanitize_structure(release_notes_data or {}, skip_keys=_NON_TEXT_KEYS)
        return self._generate_post(highlights_data, release_notes_data, month_name, year)
    
    def _format_highlights(self, highlights_data: Dict) -> str:
        """Format highlighted updates section from curated highlights."""
        sections = []
        themes = highlights_data.get('themes', [])
        major_features = highlights_data.get('major_features', [])
        single_updates = highlights_data.get('single_important_updates', [])
        breaking = highlights_data.get('breaking_changes', [])
        security = highlights_data.get('security_updates', [])

        for theme in themes[:2]:
            title = theme.get('title') or theme.get('phrase') or 'Notable theme'
            description = theme.get('description', '').strip()
            bullets = []

            for module_name in theme.get('modules', []):
                feature = self._find_best_item_for_theme(theme, major_features, single_updates, module_name)

                if feature and feature.get('bullet'):
                    bullets.append(feature['bullet'])

            if not bullets and theme.get('affected_modules'):
                bullets.append(f"Affected modules: {theme['affected_modules']}")

            sections.append(self._format_highlight_block(title, description, self._dedupe_preserve_order(bullets)[:2]))

        if not sections and major_features:
            top_features = major_features[:2]
            for feature in top_features:
                title = feature.get('title', 'Notable update')
                description = feature.get('description', '').strip()
                bullet = feature.get('bullet', '').strip()
                sections.append(self._format_highlight_block(title, description, [bullet] if bullet else []))

        if breaking:
            bullets = [f"{item['module']}: {item['bullet']}" for item in breaking[:2] if item.get('module') and item.get('bullet')]
            if bullets:
                sections.append(self._format_highlight_block('Breaking changes to review', 'A small number of releases include compatibility-impacting changes that may need extra review before rollout.', bullets))

        if security:
            bullets = [f"{item['module']}: {item['bullet']}" for item in security[:2] if item.get('module') and item.get('bullet')]
            if bullets:
                sections.append(self._format_highlight_block('Security-related updates', 'The following releases include security-relevant fixes or related maintenance work.', bullets))

        return "\n\n".join(section for section in sections if section) if sections else "_No major themes identified this month._"

    def _format_highlight_block(self, title: str, summary: str, bullets: List[str]) -> str:
        """Format a single highlight section in roundup style."""
        title = _clean(title)
        summary = _clean(summary)
        bullets = [_clean(bullet) for bullet in bullets]
        lines = [f"### {title}"]

        if summary:
            lines.append("")
            lines.append(summary)

        cleaned_bullets = [bullet.strip().rstrip('.') + '.' for bullet in bullets if bullet and bullet.strip()]
        if cleaned_bullets:
            lines.append("")
            lines.extend([f"- {bullet}" for bullet in cleaned_bullets])

        return "\n".join(lines)

    def _find_feature_for_module(self, items: List[Dict], module_name: str) -> Optional[Dict]:
        """Return the first highlight item that matches a module name."""
        for item in items:
            if item.get('module') == module_name:
                return item
        return None

    def _find_best_item_for_theme(
        self,
        theme: Dict,
        major_features: List[Dict],
        single_updates: List[Dict],
        module_name: str,
    ) -> Optional[Dict]:
        """Pick the module-specific highlight item that best matches the theme text."""
        candidates = [item for item in major_features + single_updates if item.get('module') == module_name]
        if not candidates:
            return None

        theme_text = ' '.join(
            [
                theme.get('title', ''),
                theme.get('phrase', ''),
                theme.get('description', ''),
                theme.get('candidate_reason', ''),
            ]
        )
        theme_keywords = self._keyword_set(theme_text)

        if not theme_keywords:
            return candidates[0]

        best_item = candidates[0]
        best_score = -1
        for item in candidates:
            candidate_text = ' '.join(
                [item.get('title', ''), item.get('description', ''), item.get('bullet', '')]
            )
            score = len(theme_keywords & self._keyword_set(candidate_text))
            if score > best_score:
                best_item = item
                best_score = score

        return best_item

    def _keyword_set(self, text: str) -> set[str]:
        """Extract a compact keyword set for loose theme matching."""
        stop_words = {
            'the', 'and', 'for', 'with', 'that', 'this', 'from', 'into', 'across',
            'more', 'most', 'than', 'have', 'has', 'had', 'was', 'were', 'will',
            'now', 'new', 'its', 'their', 'while', 'also', 'allow', 'allows',
            'making', 'make', 'made', 'using', 'used', 'use', 'updates', 'update',
            'improvements', 'improvement', 'several', 'focused', 'focuses', 'release',
            'releases', 'module', 'modules', 'support', 'supported'
        }
        words = re.findall(r'[a-z0-9_]{3,}', text.lower())
        return {word for word in words if word not in stop_words}

    def _dedupe_preserve_order(self, items: List[str]) -> List[str]:
        """Remove duplicates while preserving first-seen order."""
        seen = set()
        deduped = []
        for item in items:
            normalized = self._plain_text(item).lower()
            if normalized in seen:
                continue
            seen.add(normalized)
            deduped.append(item)
        return deduped
    
    def _format_module_entries(self, release_notes_data: Dict) -> str:
        """Format module entries (alphabetical order)."""
        modules = release_notes_data.get('release_notes', [])

        # Sort alphabetically by module name
        modules_sorted = sorted(modules, key=lambda m: m.get('name', '').lower())

        entries = []
        for module in modules_sorted:
            name = module.get('name', '')
            slug = module.get('slug', '')
            version = module.get('version', '')
            release_date = module.get('release_date', '')
            bullets = _real_bullets(module)
            releases_in_month = module.get('releases_in_month', [])

            if not (name and slug and version):
                print(f"WARNING: skipping a release-notes entry with no name, slug or version: "
                      f"name={name!r} slug={slug!r} version={version!r}", file=sys.stderr)
                continue
            if not (new_module_safety.valid_identifier(name) and new_module_safety.valid_identifier(slug)
                    and new_module_safety.safe_version(version)):
                print(f"WARNING: skipping a release-notes entry with an unusable name, slug or version "
                      f"(letters, digits, _ and - only; version letters, digits . + -): "
                      f"name={name!r} slug={slug!r} version={version!r}", file=sys.stderr)
                continue

            forge_url = module.get('forge_url')
            if not roundup_safety.is_allowed_link_target(forge_url):
                forge_url = f"https://forge.puppet.com/modules/puppetlabs/{slug}"
            is_new_module = self._is_new_module_release(module)
            if module.get('source') == 'external_docs':
                summary = self._build_external_summary_block(module)
                bullet_lines = []
            else:
                summary = _clean(self._summarize_module(module))
                bullet_lines = [f"- {_clean(bullet)}" for bullet in bullets if bullet]
            optional_line = self._optional_release_notes_line(module)
            rollover_line = self._rolled_up_release_line(releases_in_month)

            entry_lines = [
                f"### {name} {version}",
                "",
                self._release_header_line(release_date, forge_url, is_new_module),
                "",
                summary,
            ]

            if rollover_line:
                entry_lines.append("")
                entry_lines.append(rollover_line)

            if bullet_lines:
                entry_lines.append("")
                entry_lines.extend(bullet_lines)

            if optional_line:
                entry_lines.append("")
                entry_lines.append(optional_line)

            entry = "\n".join(entry_lines)
            entries.append(entry)

        return "\n\n---\n\n".join(entries)

    def _summarize_module(self, module: Dict) -> str:
        """Create a short editorial summary for a module entry."""
        bullets = [bullet.strip() for bullet in _real_bullets(module)]
        name = module.get('name', 'This module')

        if not bullets:
            return (f"{name} {module.get('version', '')} was released this month. Its changelog lists no changes "
                    f"to summarise, so see the release notes on the Forge for details.").replace('  ', ' ')

        first_bullet = self._strip_attribution(bullets[0]).rstrip('.')
        if module.get('source') == 'external_docs':
            return f"This release focuses on {first_bullet[:1].lower() + first_bullet[1:]}."

        if len(bullets) == 1:
            return f"This release focuses on {first_bullet[:1].lower() + first_bullet[1:]}."

        second_bullet = self._strip_attribution(bullets[1]).rstrip('.')
        return f"This release focuses on {first_bullet[:1].lower() + first_bullet[1:]} while also addressing {second_bullet[:1].lower() + second_bullet[1:]}."

    def _build_external_summary_block(self, module: Dict) -> str:
        """Create a structured deterministic summary for external docs modules."""
        raw_bullets = [self._plain_text(bullet).strip() for bullet in _real_bullets(module, 'parsed_bullets_full')]
        if not raw_bullets:
            raw_bullets = [self._plain_text(bullet).strip() for bullet in _real_bullets(module)]

        cleaned_bullets = [self._strip_attribution(bullet).rstrip('.') for bullet in raw_bullets]
        highlight_lines = self._select_external_highlights(cleaned_bullets, raw_bullets=raw_bullets)
        if not highlight_lines:
            name = module.get('name', 'This module')
            return (f"{name} {module.get('version', '')} was released this month. Its release notes list no changes "
                    f"to summarise, so see the official release notes for details.").replace('  ', ' ')

        lines = ["A few highlights from this release:"]
        lines.extend([f"- {_clean(item)}" for item in highlight_lines])
        return "\n".join(lines)

    def _select_external_highlights(self, bullets: List[str], raw_bullets: Optional[List[str]] = None) -> List[str]:
        """Select deterministic external highlights: new/enhanced, fixes, and CVE count."""
        if not bullets:
            return []

        normalized = []
        for bullet in bullets:
            text = re.sub(r'\s+', ' ', bullet).strip()
            if text:
                normalized.append(text)

        seen = set()
        unique_bullets = []
        for bullet in normalized:
            key = bullet.lower()
            if key in seen:
                continue
            seen.add(key)
            unique_bullets.append(bullet)

        cve_source = raw_bullets if raw_bullets else unique_bullets
        cve_matches = re.findall(r'\bCVE-\d{4}-\d+\b', ' '.join(cve_source), flags=re.IGNORECASE)
        cve_count = len({match.upper() for match in cve_matches})

        def is_security(text: str) -> bool:
            low = text.lower()
            return 'cve-' in low or 'security' in low or 'vulnerab' in low

        def is_fixed(text: str) -> bool:
            low = text.lower()
            return any(token in low for token in ['fixed', 'resolved', 'issue', 'error', 'fail'])

        def is_feature(text: str) -> bool:
            low = text.lower()
            return any(token in low for token in ['added', 'new', 'enhance', 'improv', 'support', 'introduc', 'updated'])

        security_bullets = [b for b in unique_bullets if is_security(b)]
        non_security_bullets = [b for b in unique_bullets if not is_security(b)]
        feature_candidates = [b for b in non_security_bullets if is_feature(b)]
        fixed_candidates = [b for b in non_security_bullets if is_fixed(b)]

        selected: List[str] = []

        if feature_candidates:
            selected.append(feature_candidates[0])

        for candidate in feature_candidates[1:] + non_security_bullets:
            if candidate not in selected:
                selected.append(candidate)
            if len(selected) >= 2:
                break

        fixed_choice = None
        for candidate in fixed_candidates:
            if candidate not in selected:
                fixed_choice = candidate
                break
        if fixed_choice:
            selected.append(fixed_choice)

        # Fill remaining slots from non-security bullets only.
        if len(selected) < 3:
            for candidate in non_security_bullets:
                if candidate not in selected:
                    selected.append(candidate)
                if len(selected) >= 3:
                    break

        # CVE handling is always last.
        # When there are 3 or fewer CVEs, list the CVE bullets directly so readers
        # see the specifics rather than a vague count.
        if cve_count > 0:
            if cve_count <= 3:
                selected.extend(security_bullets[:cve_count])
            else:
                noun = 'CVE' if cve_count == 1 else 'CVEs'
                selected.append(f"{cve_count} {noun} addressed.")

        return [item.rstrip('.') + '.' for item in selected[:5]]

    def _strip_attribution(self, bullet: str) -> str:
        """Trim trailing contributor attribution and excess whitespace from a changelog bullet."""
        bullet = self._plain_text(bullet)
        # Preserve CVE identifiers for security-related summaries.
        if not bullet.lstrip().upper().startswith('CVE-'):
            # Remove leading ticket IDs so summaries read naturally.
            ticket_prefix_patterns = [
                r'^\s*\([A-Z][A-Z0-9_]*-\d+\)\s*',
                r'^\s*[A-Z][A-Z0-9_]*-\d+\s*[:\-]?\s*',
            ]
            for pattern in ticket_prefix_patterns:
                bullet = re.sub(pattern, '', bullet)

        # Remove common trailing PR attribution patterns after link text is flattened.
        attribution_patterns = [
            r'\s*\(#\d+\)\s*$',
            r'\s*#\d+\s*\([^)]+\)\s*$',
            r'\s*#\d+\s*$',
        ]
        for pattern in attribution_patterns:
            bullet = re.sub(pattern, '', bullet)
        return re.sub(r'\s+', ' ', bullet).strip()

    def _plain_text(self, text: str) -> str:
        """Convert simple markdown links to plain text and normalize spacing.

        Backslash escapes on [ ] ( ) ! are undone first: the changelog parser keeps them, but the
        summary logic (ticket prefixes, PR numbers) works on plain text. Whatever is built from
        this text is sanitised again before it is written.
        """
        text = re.sub(r'\\([\[\]()!])', r'\1', text)
        text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
        return re.sub(r'\s+', ' ', text).strip()

    def _optional_release_notes_line(self, module: Dict) -> str:
        """Return an additional release notes link line when the source is external docs."""
        if module.get('source') != 'external_docs':
            return ''

        version = module.get('version', '')
        source_url = module.get('source_url', '')
        if not source_url:
            return ''
        if not roundup_safety.is_allowed_link_target(source_url):
            print(f"WARNING: not linking the release notes of {module.get('name')} {version}: {source_url!r} is not "
                  f"an https URL on {', '.join(roundup_safety.ALLOWED_LINK_HOSTS)}", file=sys.stderr)
            return ''

        return f"Check the official [release notes for {module.get('name')} {version}]({source_url}) for the full details."

    def _release_header_line(self, release_date: str, forge_url: str, is_new_module: bool) -> str:
        """Render module release line, with a special format for brand new modules."""
        if is_new_module:
            return f"🌟 ***New Module:*** {release_date} (🌐 [View on the Forge]({forge_url}))"
        return f"📅 Latest release: {release_date} (🌐 [View on the Forge]({forge_url}))"

    def _is_new_module_release(self, module: Dict) -> bool:
        """Determine whether this entry likely represents a newly released module."""
        if module.get('is_new_module') is True:
            return True

        version = str(module.get('version', '')).strip()
        releases_in_month = module.get('releases_in_month', [])

        # New modules generally debut at 1.0.0 and only have a single monthly release.
        is_initial_semver = bool(re.fullmatch(r'1\.0\.0(?:[-+][A-Za-z0-9._-]+)?', version))
        single_release_this_month = not isinstance(releases_in_month, list) or len(releases_in_month) <= 1
        return is_initial_semver and single_release_this_month

    def _rolled_up_release_line(self, releases_in_month: List[Dict]) -> str:
        """Return an informational line listing all rolled-up releases for the month."""
        if not isinstance(releases_in_month, list) or len(releases_in_month) <= 1:
            return ''

        parts = []
        for release in releases_in_month:
            version = release.get('version', '')
            release_date = release.get('release_date', '')
            if version and release_date:
                parts.append(f"{version} ({release_date})")
            elif version:
                parts.append(version)

        if not parts:
            return ''

        return f"Includes monthly releases: {', '.join(parts)}."

    def _generate_post(
        self,
        highlights_data: Dict,
        release_notes_data: Dict,
        month_name: str,
        year: int
    ) -> str:
        """Generate roundup markdown in the established post format."""
        markdown = []
        intro_paragraphs = [_clean(p) for p in self._build_intro(highlights_data, release_notes_data, month_name, year)]
        closing_paragraphs = [_clean(p) for p in self._build_closing(highlights_data, release_notes_data, month_name, year)]

        markdown.append(f"# Puppetlabs Modules Roundup – {month_name} {year}")
        markdown.append("")

        markdown.append("**Tags:** #puppet")
        markdown.append("")

        for paragraph in intro_paragraphs:
            markdown.append(paragraph)
            markdown.append("")

        markdown.append("## Highlighted Updates")
        markdown.append("")
        markdown.append(self._format_highlights(highlights_data))
        markdown.append("")

        markdown.append(f"## What Updates Happened to Puppetlabs Modules in {month_name} {year}?")
        markdown.append("")
        markdown.append(f"The following is an alphabetical listing of modules which received updates in {month_name} {year}. If a module had multiple versions released, the updates are collected together, numbered with the \"latest\" version available.")
        markdown.append("")
        markdown.append("---")
        markdown.append("")
        markdown.append(self._format_module_entries(release_notes_data))
        markdown.append("")

        markdown.append("## Until Next Time!")
        markdown.append("")

        for paragraph in closing_paragraphs:
            markdown.append(paragraph)
            markdown.append("")

        markdown.append(AI_DISCLOSURE)
        markdown.append("")

        return "\n".join(markdown)

    def _build_intro(
        self,
        highlights_data: Dict,
        release_notes_data: Dict,
        month_name: str,
        year: int,
    ) -> List[str]:
        """Build two varied intro paragraphs for the roundup."""
        module_count = len(release_notes_data.get('release_notes', []))
        theme_titles = [theme.get('title') or theme.get('phrase') for theme in highlights_data.get('themes', [])]
        theme_titles = [title for title in theme_titles if title]
        theme_summary = self._theme_summary(theme_titles)
        module_phrase = self._module_count_phrase(module_count)

        first_paragraphs = [
            f"{month_name} {year} brought {module_phrase} in the Puppetlabs Forge catalog, and this roundup pulls the most important changes into one place.",
            f"In {month_name} {year}, the Puppetlabs module lineup saw {module_phrase}, with the most notable updates collected here for a quick review.",
            f"This look back at {month_name} {year} covers {module_phrase} from Puppetlabs, with an emphasis on the changes most likely to matter in active environments.",
        ]

        second_paragraphs = [
            f"This month’s updates leaned toward {theme_summary}, making the release set more about practical compatibility and operations work than large feature launches.",
            f"Across the month, the clearest themes were {theme_summary}, so the summary below focuses on support changes, maintenance work, and operational impact.",
            f"The overall pattern in these releases was {theme_summary}, which makes this month’s roundup a useful quick scan for teams planning upgrades or routine maintenance.",
        ]

        intro_index = self._variant_index(month_name, year, len(first_paragraphs))
        return [
            first_paragraphs[intro_index],
            second_paragraphs[(intro_index + 1) % len(second_paragraphs)],
        ]

    def _build_closing(
        self,
        highlights_data: Dict,
        release_notes_data: Dict,
        month_name: str,
        year: int,
    ) -> List[str]:
        """Build varied closing paragraphs for the roundup."""
        module_count = len(release_notes_data.get('release_notes', []))
        next_month_name, next_year = self._next_month(month_name, year)
        top_modules = ', '.join(
            module.get('name', '') for module in release_notes_data.get('release_notes', [])[:2] if module.get('name')
        )
        modules_reference = top_modules if top_modules else 'the modules above'

        first_paragraphs = [
            f"That wraps up the {month_name} {year} roundup. If any of {modules_reference} intersect with your environment, the linked Forge pages and release notes are worth a closer look.",
            f"That’s the full pass through the {module_count} Puppetlabs module releases from {month_name} {year}. The Forge links above are the quickest path to the underlying release details.",
            f"That closes out the {month_name} {year} update set. For deeper implementation detail, the linked module pages and release notes remain the best source of truth.",
        ]

        second_paragraphs = [
            "If you have feedback on the roundup format or want a deeper look at a specific module area, the Perforce Community Slack is still the best place to continue the conversation.",
            "Feedback on the series is always useful, especially if there are module families or release-note patterns that deserve more attention in future editions.",
            "If there is a part of the Puppetlabs ecosystem that would benefit from more context in future roundups, that feedback is worth sending along.",
        ]

        final_lines = [
            f"Catch you in the next roundup for {next_month_name} {next_year}.",
            f"The next roundup will pick up with {next_month_name} {next_year} releases.",
            f"More updates coming next month when the {next_month_name} {next_year} releases land.",
        ]

        closing_index = self._variant_index(month_name, year + module_count, len(first_paragraphs))
        return [
            first_paragraphs[closing_index],
            second_paragraphs[(closing_index + 1) % len(second_paragraphs)],
            final_lines[(closing_index + 2) % len(final_lines)],
        ]

    def _module_count_phrase(self, module_count: int) -> str:
        """Return a readable module-count phrase for intro text."""
        if module_count == 1:
            return 'one Puppetlabs module release'
        return f'{module_count} Puppetlabs module releases'

    def _theme_summary(self, theme_titles: List[str]) -> str:
        """Compress top theme titles into a readable summary phrase."""
        if not theme_titles:
            return 'routine maintenance and compatibility work'

        normalized = [title.lower() for title in theme_titles[:2]]
        if len(normalized) == 1:
            return normalized[0]
        return f"{normalized[0]} and {normalized[1]}"

    def _variant_index(self, month_name: str, year: int, count: int) -> int:
        """Choose a deterministic variant index for a given month and year."""
        month_num = datetime.strptime(month_name, '%B').month
        return (year * 12 + month_num) % count

    def _next_month(self, month_name: str, year: int) -> Tuple[str, int]:
        """Return the following month and year."""
        month_num = datetime.strptime(month_name, '%B').month
        if month_num == 12:
            return 'January', year + 1
        next_month_num = month_num + 1
        return datetime(year, next_month_num, 1).strftime('%B'), year
    
    def validate(self, markdown: str, expected_modules: Optional[List[str]] = None) -> List[str]:
        """
        Validate generated markdown against AGENTS.md checklist.

        `expected_modules` is the list of module names in the release-notes file the post was (or should
        have been) built from. When given, the post must carry exactly those modules.

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        # Check for unresolved placeholders
        placeholders = re.findall(r'\{\{[A-Z_]+\}\}', markdown)
        if placeholders:
            errors.append(f"Unresolved placeholders: {', '.join(set(placeholders))}")
        
        module_section_match = re.search(
            r'## What Updates Happened to Puppetlabs Modules.*?\n(.*?)\n## Until Next Time!',
            markdown,
            re.DOTALL,
        )
        module_section = module_section_match.group(1) if module_section_match else ''

        # The generator emits "### {name} {version}" for each module.
        module_names = [m.group(1).lower() for m in re.finditer(r'^### (.+?) (\S+)$', module_section, re.MULTILINE)]
        if not module_names:
            errors.append('No module entries were generated')

        # Check alphabetical order of modules
        if module_names != sorted(module_names):
            errors.append("Module entries not in alphabetical order")

        # Every release-notes entry must have its block (a module skipped for missing fields would not).
        if expected_modules is not None:
            expected = sorted(str(name).lower() for name in expected_modules)
            if len(module_names) != len(expected):
                errors.append(f"{len(module_names)} module entries in the post but {len(expected)} in the release notes")
            absent = sorted(set(expected) - set(module_names))
            extra = sorted(set(module_names) - set(expected))
            if absent:
                errors.append(f"Modules in the release notes but missing from the post: {', '.join(absent)}")
            if extra:
                errors.append(f"Modules in the post but not in the release notes: {', '.join(extra)}")
        
        # Check that all modules have URLs
        release_lines = re.findall(r'^(?:📅 Latest release:|🌟 \*\*\*New Module:\*\*\*) .+$', module_section, re.MULTILINE)
        missing_urls = [line for line in release_lines if 'https://' not in line]
        if missing_urls:
            errors.append('Some module entries are missing Forge URLs')

        if '## Highlighted Updates' not in markdown:
            errors.append('Highlighted Updates section is missing')

        if '## Until Next Time!' not in markdown:
            errors.append('Until Next Time section is missing')
        
        return errors


def check_post(
    generator: 'RoundupGenerator',
    markdown: str,
    expected_modules: Optional[List[str]] = None,
    allowed_urls: Optional[List[str]] = None,
) -> List[str]:
    """Every problem in a roundup post: the AGENTS.md structure checks plus the injection checks."""
    return generator.validate(markdown, expected_modules) + roundup_safety.check_markdown(markdown, allowed_urls or [])


def _load_release_notes(path: Path) -> Dict:
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except UnicodeDecodeError as e:
        print(f"ERROR: {path} is not valid UTF-8 ({e.reason} at byte {e.start}).", file=sys.stderr)
        sys.exit(1)


def _modules_still_missing(release_notes_data: Dict) -> List[str]:
    """Modules Stage 2 reported it could not fetch (metadata.modules_missing) and nobody has added since."""
    present = set()
    for entry in release_notes_data.get('release_notes', []):
        present.update(str(entry.get(key, '')).lower() for key in ('name', 'slug'))
    reported = (release_notes_data.get('metadata') or {}).get('modules_missing') or []
    return [str(name) for name in reported if str(name).lower() not in present]


def validate_post(args) -> None:
    """--validate: check a finished (or hand-edited) post, print every problem, exit 1 on any."""
    post_path = Path(args.validate)
    if not post_path.exists():
        print(f"ERROR: post not found: {post_path}", file=sys.stderr)
        sys.exit(1)
    try:
        markdown = post_path.read_text(encoding='utf-8')
    except UnicodeDecodeError as e:
        print(f"ERROR: {post_path} is not valid UTF-8 ({e.reason} at byte {e.start}).", file=sys.stderr)
        sys.exit(1)

    expected = None
    problems: List[str] = []
    if args.release_notes:
        release_notes_data = _load_release_notes(Path(args.release_notes))
        expected = [entry.get('name', '') for entry in release_notes_data.get('release_notes', [])]
        problems.extend(f"release notes: module {name} was never fetched" for name in _modules_still_missing(release_notes_data))

    generator = RoundupGenerator(Path(args.template) if args.template else None)
    problems.extend(check_post(generator, markdown, expected, args.allow_link))
    if problems:
        print(f"FAIL: {post_path.name}: {len(problems)} problem(s)", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        sys.exit(1)
    print(f"OK: {post_path.name}: no problems found", file=sys.stderr)
    sys.exit(0)


def main():
    parser = argparse.ArgumentParser(
        description='Generate final roundup markdown from curated highlights and release notes'
    )
    parser.add_argument(
        '--highlights',
        help='Path to highlights_candidates.yaml (curated by hand)'
    )
    parser.add_argument(
        '--release-notes',
        help='Path to release_notes_raw.json from Stage 2'
    )
    parser.add_argument(
        '--validate',
        metavar='POST',
        help='Check an existing post (structure plus Liquid, HTML, images, links and bare URLs) and exit; '
             'exits 1 on any problem. With --release-notes it also checks the post has every module in that file'
    )
    parser.add_argument(
        '--allow-link',
        action='append',
        default=[],
        metavar='URL',
        help='With --validate: an extra exact URL a person added by hand that is allowed (repeatable)'
    )
    parser.add_argument(
        '--month',
        help='Month name (e.g., March) - will be inferred from filenames if not provided'
    )
    parser.add_argument(
        '--year',
        type=int,
        help='Year (e.g., 2026) - will be inferred from filenames if not provided'
    )
    parser.add_argument(
        '--output',
        help='Output markdown path (default: posts/puppetlabs-modules-roundup/YYYY-MM Month Year Puppetlabs Modules Roundup.md)'
    )
    parser.add_argument(
        '--template',
        default='templates/monthly-roundup.md',
        help='Path to template file'
    )
    
    args = parser.parse_args()

    if args.validate:
        validate_post(args)
        return
    if not args.highlights or not args.release_notes:
        parser.error('--highlights and --release-notes are required unless --validate is given')

    # Load inputs
    highlights_path = Path(args.highlights)
    release_notes_path = Path(args.release_notes)
    
    if not highlights_path.exists():
        print(f"ERROR: Highlights file not found: {highlights_path}", file=sys.stderr)
        sys.exit(1)
    if not release_notes_path.exists():
        print(f"ERROR: Release notes file not found: {release_notes_path}", file=sys.stderr)
        sys.exit(1)
    
    try:
        with open(highlights_path, 'r', encoding='utf-8') as f:
            highlights_data = yaml.safe_load(f)
    except UnicodeDecodeError as e:
        print(f"ERROR: {highlights_path} is not valid UTF-8 ({e.reason} at byte {e.start}). "
              f"Re-save it as UTF-8 and run again.", file=sys.stderr)
        sys.exit(1)

    release_notes_data = _load_release_notes(release_notes_path)
    
    # Infer month/year if not provided
    if not args.month or not args.year:
        # Try to extract from filename: "march_2026_..."
        match = re.search(r'(\w+)_(\d{4})', highlights_path.name)
        if match:
            month_name = match.group(1).capitalize()
            year = int(match.group(2))
        else:
            print("ERROR: Could not infer month/year. Provide --month and --year", file=sys.stderr)
            sys.exit(1)
    else:
        month_name = args.month.capitalize()
        year = args.year
    
    print(f"Generating roundup for {month_name} {year}...", file=sys.stderr)
    
    # Generate markdown
    generator = RoundupGenerator(Path(args.template) if args.template else None)
    markdown = generator.generate(highlights_data, release_notes_data, month_name, year)
    
    # Validate: structure, every release-notes module present, and the injection backstop
    expected = [entry.get('name', '') for entry in release_notes_data.get('release_notes', [])]
    errors = check_post(generator, markdown, expected)
    errors.extend(f"release notes: module {name} was never fetched (Stage 2 reported it missing)"
                  for name in _modules_still_missing(release_notes_data))
    
    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        # Format: posts/puppetlabs-modules-roundup/YYYY-MM Month Year Puppetlabs Modules Roundup.md
        month_num = datetime.strptime(month_name, '%B').month
        output_path = Path(f"posts/puppetlabs-modules-roundup/{year}-{month_num:02d} {month_name} {year} Puppetlabs Modules Roundup.md")
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Save output
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(markdown)
    
    print(f"Output saved to: {output_path}", file=sys.stderr)
    if errors:
        # The post is written so it can be inspected, but it must not be published as it stands.
        print(f"FAIL: {len(errors)} problem(s) found in the generated post:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        sys.exit(1)
    print("Roundup generated successfully!", file=sys.stderr)


if __name__ == '__main__':
    main()

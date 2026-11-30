#!/usr/bin/env python3
"""
New Modules on Puppet Forge: generate and validate the post.

Second step of the "New Modules on Puppet Forge" pipeline (independent of the
puppetlabs roundup's scripts 01-05). Fills templates/new-modules-roundup.md from the
discovery JSON written by new_modules_discover.py and the content YAML Claude
writes (descriptions, highlights, and any operator-requested spotlights).

Design: docs/specs/new-modules-roundup.md. Schemas: data/SCHEMA.md.

Usage:
    python scripts/new_modules_generate.py --discovery data/november_2026_new_modules.json \\
        --content data/november_2026_new_modules_content.yaml
    python scripts/new_modules_generate.py \\
        --validate "posts/new-modules-on-puppet-forge/2026-11 November 2026 New Modules on Puppet Forge.md" \\
        --discovery data/november_2026_new_modules.json

Output:
    posts/new-modules-on-puppet-forge/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md

Unlike stages 3 and 4 of the roundup, every validation failure here EXITS NON-ZERO
(status 1). Warnings (for example, a description outside 2-3 sentences) are printed
but don't fail the run.

How the template is used: the generator takes the first module block and the first
spotlight block as patterns and repeats them, removes the conditional pieces that
don't apply, fills every {{PLACEHOLDER}}, and strips all HTML comments from the
result. The AI Disclosure section is emitted exactly as the template has it, so
there is no second copy to keep in sync.

The template is also the source of truth for the post's skeleton. parse_structure() reads
the H1, the **Tags:** line, every "##" heading (in order) and the intro's closing line from
it, finding each section by what it holds rather than by its words, and --validate checks
a post against the same structure. Rewording any of those in the template needs no code
change. (File names keep "New Modules on Puppet Forge" whatever the title says.)
"""

import argparse
import calendar
import json
import re
import sys
import unicodedata
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)

from lib import new_module_discovery as nmd, new_module_filters as nmf, new_module_safety as safety, posts_featured, posts_layout

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEMPLATE = REPO_ROOT / "templates" / "new-modules-roundup.md"
DEFAULT_POSTS_DIR = REPO_ROOT / "posts"
DEFAULT_FILTERS_CONFIG = REPO_ROOT / "config" / "new_modules_filters.yaml"

EXIT_OK = 0
EXIT_FAILED = 1

MAX_HIGHLIGHTS = 3
PUBLISHED_EARLIER_MARKER = "⏪ ***Published earlier:***"

NO_NEW_MODULES_SENTENCE = "No new module met the bar this month."

_COMMENT_RE = re.compile(r'<!--.*?-->', re.DOTALL)
_TOKEN_RE = re.compile(r'\{\{|\}\}')
_SENTENCE_SPLIT_RE = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9`"\'(\[*_])')
# A bare "Puppet" that isn't the start of a proper name or a generic phrase. Post wording uses the product
# names "Puppet Core" and "Puppet Enterprise" instead. Used only to WARN about content text (never the template).
# Allowed after "Puppet": the proper names below (as written) and the generic nouns below (any case), as in
# "Puppet code" or "Puppet modules". "compatible with Puppet", "for Puppet" and "Puppet 8" still warn.
_PROPER_NAMES = 'Core|Enterprise|Forge|Development|Bolt|Server|Labs|Module|Community|agent|Agent'
_GENERIC_NOUNS = 'code|manifests?|DSL|language|modules?|class(?:es)?|resources?'
_BARE_PUPPET_RE = re.compile(rf'\bPuppet\b(?!\s+(?:(?:{_PROPER_NAMES})|(?i:{_GENERIC_NOUNS}))\b)')


class GenerationError(Exception):
    """The inputs or the template can't produce a valid post."""


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def included_modules(discovery: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Included modules (debut and catch-up) in post order: first release descending (newest first), ties by slug A-Z."""
    return newest_first([m for m in discovery.get('modules', []) if m.get('decision') == 'include'])


def newest_first(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort records by `first_release_at` descending, ties by slug ascending. The one ordering rule for the post.

    `first_release_at` is an ISO UTC string, so it sorts as text. Python's reverse sort keeps equal keys in their
    existing order, so sorting by slug first and then reversing on time gives slug A-Z within a tie.
    """
    return sorted(sorted(items, key=lambda m: m['slug']), key=lambda m: m['first_release_at'], reverse=True)


def count_sentences(text: str) -> int:
    return len([s for s in _SENTENCE_SPLIT_RE.split(' '.join(str(text).split())) if s.strip()])


# Written text is plain prose. The main rule is a CHARACTER ALLOWLIST (see disallowed_characters):
# letters, numbers, spaces, combining marks and a short list of punctuation. Nothing in that set can
# make a link, image, Liquid tag, HTML tag, heading, emphasis, code span or fence in any Markdown
# dialect. The checks below are belt and braces for things the character rule doesn't cover: a bare
# URL autolinks without any brackets, entities are text that decodes to markup, and a few line shapes
# (list markers, rules, deep indents) are made of allowed characters.
_BANNED_SUBSTRINGS = ('://', 'www.')
_ENTITY_RE = re.compile(r'&#?\w+;')
_LINE_RULES = [
    (re.compile(r'^ {4,}'), "is indented four or more spaces"),
    (re.compile(r'^\s*(?:[-+]|\d{1,9}[.)])(?:\s|$)'), "starts with a list marker"),
    (re.compile(r'^[ \t]*(?:[-+][ \t]*)+$'), "is a rule or heading underline (such as '---' or '- - -')"),
]
ALLOWED_TEXT_HINT = ("Write plain prose: letters, digits and spaces, and only these punctuation marks: {allowed}. "
                     "Brackets, braces, angle brackets, backticks, asterisks, underscores, '#', '|', '~', '^', "
                     "backslashes, '@' and '=' are not supported (so no inline code, <name> or a=b); use words. A module name "
                     "with an underscore (proxmox_virtual_environment) can't be written as is: use its plain name "
                     "(proxmox) or the name with spaces (proxmox virtual environment).")


def template_headings(template: str) -> List[str]:
    """Heading texts in the template (placeholders dropped; a heading with a leading emoji is also tried without it).

    Written text may not contain any of these after a '#' (see text_rule_errors). Derived from the template,
    so a reworded heading needs no code change.
    """
    found: List[str] = []
    for line in strip_comments(template).splitlines():
        match = re.match(r'^#{1,6}\s+(.+?)\s*$', line)
        if not match:
            continue
        text = match.group(1).split('{{')[0].strip()
        for variant in (text, re.sub(r'^[^A-Za-z0-9]+', '', text)):
            if variant and variant not in found:
                found.append(variant)
    return found


@lru_cache(maxsize=None)
def _default_template_text() -> str:
    return DEFAULT_TEMPLATE.read_text(encoding='utf-8')


def default_heading_texts() -> List[str]:
    """template_headings of the shipped template, for callers that are not handed a template."""
    return template_headings(_default_template_text())


# ---------------------------------------------------------------------------
# Template structure: title, tags line, headings, closing line of the intro
# ---------------------------------------------------------------------------

class Heading(NamedTuple):
    key: str      # 'spotlight', 'list', 'tail', 'disclosure', or 'section:<line>' for the ones in between
    line: str     # the heading as the template writes it, cut before its first {{token}} (so '## New ... for')
    prefix: bool  # True when the template heading carries tokens, so a post's heading only has to start with `line`


class TemplateStructure(NamedTuple):
    title: str                      # the H1 line with its tokens, e.g. '# New ... - {{MONTH_NAME}} {{YEAR}}'
    tags: Optional[str]             # the '**Tags:** ...' line, or None when the template has none
    headings: Tuple[Heading, ...]   # every H2, in template order
    invitation: str                 # the intro's final paragraph (the invitation to read the list)

    def heading(self, key: str) -> Heading:
        return next(h for h in self.headings if h.key == key)


OPTIONAL_HEADING_KEYS = frozenset({'spotlight'})     # the only template section a post may leave out


def parse_structure(template: str) -> TemplateStructure:
    """Read the post's skeleton from the template, so a wording change there needs no code change.

    Roles are found by what a section holds, not by its words: the Spotlight section is the H2 holding the
    spotlight tokens, the list is the H2 holding the module-block tokens, 'tail' is the H2 right after the
    list and the disclosure is the last H2. Raises GenerationError when the template can't carry the pipeline.
    """
    lines = strip_comments(template).splitlines()
    title = next((l.strip() for l in lines if re.match(r'^# \S', l)), None)
    if title is None:
        raise GenerationError("template has no title line ('# ...')")
    tags = next((l.strip() for l in lines if l.startswith('**Tags:**')), None)

    h2_at = [i for i, l in enumerate(lines) if re.match(r'^## \S', l)]
    if not h2_at:
        raise GenerationError("template has no '##' headings")
    ends = h2_at[1:] + [len(lines)]
    bodies = ['\n'.join(lines[start:end]) for start, end in zip(h2_at, ends)]
    spot_n = next((n for n, b in enumerate(bodies) if '{{SPOTLIGHT_TITLE_1}}' in b), None)
    list_n = next((n for n, b in enumerate(bodies) if '{{OWNER_1}}' in b), None)
    if spot_n is None:
        raise GenerationError("template is missing the Spotlight section (the '##' section holding {{SPOTLIGHT_TITLE_1}})")
    if list_n is None:
        raise GenerationError("template is missing the module list section (the '##' section holding {{OWNER_1}})")
    if spot_n >= list_n:
        raise GenerationError("template has the Spotlight section after the module list; it must come first")
    if len(h2_at) - list_n < 3:
        raise GenerationError("template needs a section after the module list, then a closing AI Disclosure section")

    headings: List[Heading] = []
    for n, i in enumerate(h2_at):
        raw = lines[i].strip()
        prefix = '{{' in raw
        line = raw.split('{{')[0].rstrip() if prefix else raw
        key = ('spotlight' if n == spot_n else 'list' if n == list_n else 'tail' if n == list_n + 1
               else 'disclosure' if n == len(h2_at) - 1 else f'section:{line}')
        headings.append(Heading(key, line, prefix))
    if len({h.line for h in headings}) != len(headings):
        raise GenerationError("template has two '##' headings with the same text")

    paragraphs = [p.strip() for p in re.split(r'\n[ \t]*\n', '\n'.join(lines[:h2_at[0]])) if p.strip()]
    intro = [p for p in paragraphs if p != title and p != tags and not p.startswith(title + '\n')]
    if not intro:
        raise GenerationError("template has no intro paragraph before its first '##' heading")
    return TemplateStructure(title, tags, tuple(headings), intro[-1])


@lru_cache(maxsize=None)
def default_structure() -> TemplateStructure:
    return parse_structure(_default_template_text())


def title_regex(structure: TemplateStructure) -> 're.Pattern[str]':
    """A regex for a filled-in title line: the template's H1 with a month name and a four-digit year as wildcards."""
    months = '|'.join(calendar.month_name[m] for m in range(1, 13))
    wildcards = {'{{MONTH_NAME}}': f'(?:{months})', '{{YEAR}}': r'[0-9]{4}'}
    return re.compile('^' + ''.join(
        wildcards.get(part, re.escape(part)) for part in re.split(r'(\{\{\w+\}\})', structure.title)) + '$')


def normalize_text(text: Any) -> str:
    """NFKC-normalise written text and unify line endings, so what is validated is exactly what is published.

    NFKC folds look-alikes (fullwidth brackets become ASCII brackets, which the allowlist then refuses,
    and an ellipsis becomes three dots) before any check runs. The generator emits THIS text.
    """
    return unicodedata.normalize('NFKC', str(text)).replace('\r\n', '\n').replace('\r', '\n').strip()


def disallowed_characters(text: str, allowed_punctuation: str, allow_newline: bool = False) -> List[str]:
    """Characters in `text` outside the allowlist, in order, without repeats.

    Allowed: letters (L*), numbers (N*), space separators (Zs), combining marks (Mn, Mc), the characters
    in `allowed_punctuation`, and a newline only when allow_newline. Everything else is refused, never
    stripped: stripping can build the very sequence being banned.
    """
    bad: List[str] = []
    for char in text:
        if char == '\n' and allow_newline:
            continue
        category = unicodedata.category(char)
        if category[0] in 'LN' or category in ('Zs', 'Mn', 'Mc') or char in allowed_punctuation:
            continue
        if char not in bad:
            bad.append(char)
    return bad


def _text_fields(content: Dict[str, Any]) -> List[Tuple[str, str, str, str]]:
    """(label, text, kind, limit key) for every free-text field. kind is 'line' or 'paragraphs'."""
    fields: List[Tuple[str, str, str, str]] = []
    for spot in content.get('spotlights') or []:
        slug = spot.get('slug')
        if spot.get('title'):
            fields.append((f"spotlight {slug} title", str(spot['title']), 'line', 'title_max_chars'))
        if spot.get('write_up'):
            fields.append((f"spotlight {slug} write_up", str(spot['write_up']), 'paragraphs', 'write_up_max_chars'))
    for entry in content.get('modules') or []:
        if entry.get('description'):
            fields.append((f"{entry.get('slug')} description", str(entry['description']), 'line',
                           'description_max_chars'))
        for i, bullet in enumerate(entry.get('highlights') or [], start=1):
            fields.append((f"{entry.get('slug')} highlight {i}", str(bullet), 'line', 'highlight_max_chars'))
    return fields


def text_rule_errors(label: str, text: str, kind: str, limit: int, heading_texts: List[str],
                     allowed_punctuation: Optional[str] = None) -> List[str]:
    """Plain-prose rules for one LLM-written field. `kind` is 'line' (no newline) or 'paragraphs'.

    The text is NFKC-normalised first (see normalize_text), and every check runs on that form.
    """
    allowed = allowed_punctuation if allowed_punctuation is not None else \
        nmf.DEFAULT_CONFIG['content_allowed_punctuation']
    errors: List[str] = []
    body = normalize_text(text)
    if len(body) > limit:
        errors.append(f"{label}: {len(body)} characters is over the {limit} character limit")

    bad = disallowed_characters(body, allowed, allow_newline=(kind == 'paragraphs'))
    if bad:
        shown = ', '.join(f"{c!r} (U+{ord(c):04X})" for c in bad[:12]) + (', ...' if len(bad) > 12 else '')
        errors.append(f"{label}: contains characters that aren't allowed: {shown}. "
                      + ALLOWED_TEXT_HINT.format(allowed=' '.join(allowed)))

    lowered = body.lower()
    for banned in _BANNED_SUBSTRINGS:
        if banned in lowered:
            errors.append(f"{label}: contains '{banned}'. Web addresses are not allowed in written text "
                          "(a bare address becomes a link); the template supplies every link")
    if _ENTITY_RE.search(body):
        errors.append(f"{label}: contains an HTML character entity (such as '&#104;' or '&amp;'); write the character")
    if kind == 'line' and '\n' in body:
        errors.append(f"{label}: must be a single line (no newlines)")
    for number, line in enumerate(body.split('\n'), start=1):
        for pattern, why in _LINE_RULES:
            if pattern.match(line):
                errors.append(f"{label}: line {number} {why}; write plain sentences")
                break
    for heading in heading_texts:
        if re.search(r'#+\s*' + re.escape(heading), body, re.IGNORECASE):
            errors.append(f"{label}: contains the template heading '{heading}'")
    return errors


def validate_content(
    content: Dict[str, Any], discovery: Dict[str, Any], month_name: str, year: int,
    limits: Optional[Dict[str, int]] = None, heading_texts: Optional[List[str]] = None,
    allowed_punctuation: Optional[str] = None,
) -> Tuple[List[str], List[str]]:
    """Check the content YAML against the discovery JSON. Returns (errors, warnings).

    `limits` are the content_limits from config/new_modules_filters.yaml, `heading_texts` the
    template's headings (see template_headings) and `allowed_punctuation` the content_allowed_punctuation
    set; all three default to the shipped values.
    """
    limits = {**nmf.DEFAULT_CONFIG['content_limits'], **(limits or {})}
    heading_texts = heading_texts if heading_texts is not None else default_heading_texts()
    errors: List[str] = []
    warnings: List[str] = []

    if not isinstance(content, dict):
        return ["content YAML must be a mapping"], []

    if 'intro_hook' in content:
        errors.append("intro_hook is no longer supported; remove it from the content YAML "
                      "(the opening comes from the template)")

    if str(content.get('month', '')).strip().lower() != month_name.lower() or content.get('year') != year:
        errors.append(f"content says {content.get('month')} {content.get('year')} but the discovery window is "
                      f"{month_name} {year}")

    modules = discovery.get('modules', [])
    included = {m['slug'] for m in modules if m.get('decision') == 'include'}
    excluded = {m['slug'] for m in modules if m.get('decision') != 'include'}

    entries = content.get('modules') or []
    seen: Dict[str, int] = {}
    for entry in entries:
        slug = str(entry.get('slug', ''))
        seen[slug] = seen.get(slug, 0) + 1
    for slug, count in seen.items():
        if count > 1:
            errors.append(f"{slug}: {count} entries in modules (need exactly one)")
        if slug in excluded:
            errors.append(f"{slug}: is excluded by the filters but has a modules entry")
        elif slug not in included:
            errors.append(f"{slug}: unknown slug (not in the discovery JSON)")
    for slug in sorted(included - set(seen)):
        errors.append(f"{slug}: included module has no modules entry")

    for entry in entries:
        slug = str(entry.get('slug', ''))
        description = str(entry.get('description') or '').strip()
        if not description:
            errors.append(f"{slug}: description is empty")
        else:
            sentences = count_sentences(description)
            if sentences > 4:
                errors.append(f"{slug}: description has {sentences} sentences (maximum 4)")
            elif sentences != 2 and sentences != 3:
                warnings.append(f"{slug}: description has {sentences} sentence(s); aim for 2-3")
        highlights = entry.get('highlights') or []
        if len(highlights) > MAX_HIGHLIGHTS:
            errors.append(f"{slug}: {len(highlights)} highlights (maximum {MAX_HIGHLIGHTS})")

    spotlight_seen = set()
    for spot in content.get('spotlights') or []:
        slug = str(spot.get('slug', ''))
        if slug in spotlight_seen:
            errors.append(f"{slug}: listed twice in spotlights")
        spotlight_seen.add(slug)
        if slug in excluded:
            errors.append(f"spotlight {slug}: module is excluded by the filters")
        elif slug not in included:
            errors.append(f"spotlight {slug}: unknown slug (not an included module)")
        elif slug not in seen:
            errors.append(f"spotlight {slug}: has no entry in modules")
        for key in ('title', 'write_up'):
            if not str(spot.get(key) or '').strip():
                errors.append(f"spotlight {slug}: {key} is empty")
        if str(spot.get('usage') or '').strip():
            errors.append(f"spotlight {slug}: spotlight usage is no longer supported; describe the module in prose")

    for label, text, kind, limit_key in _text_fields(content):
        text = normalize_text(text)
        errors.extend(text_rule_errors(label, text, kind, limits[limit_key], heading_texts, allowed_punctuation))
        if _TOKEN_RE.search(text):
            errors.append(f"{label}: contains '{{{{' or '}}}}', which would leave a placeholder token in the post")
        if '<!--' in text:
            errors.append(f"{label}: contains an HTML comment, which the generator strips")
        if safety.has_html_tag(text):
            errors.append(f"{label}: contains a raw HTML tag; write plain Markdown")
        if _BARE_PUPPET_RE.search(text):
            warnings.append(f"{label}: uses the bare word 'Puppet'; say Puppet Core or Puppet Enterprise "
                            "when you mean the product (generic uses such as 'Puppet code' are fine)")
    return errors, warnings


# ---------------------------------------------------------------------------
# Template handling
# ---------------------------------------------------------------------------

def _find(text: str, needle: str, what: str, start: int = 0) -> int:
    index = text.find(needle, start)
    if index < 0:
        raise GenerationError(f"template is missing {what} ({needle!r})")
    return index


def heading_regex(heading: Heading) -> 're.Pattern[str]':
    """Matches the heading as a whole line (for a heading with tokens, a line that starts with its fixed text)."""
    return re.compile('^' + re.escape(heading.line) + (r'[^\n]*' if heading.prefix else r'[ \t]*') + '$', re.MULTILINE)


def _heading_offset(template: str, structure: TemplateStructure, key: str, start: int = 0) -> int:
    """Offset of a template heading, ignoring anything inside an HTML comment."""
    heading = structure.heading(key)
    blanked = _COMMENT_RE.sub(lambda m: re.sub(r'[^\n]', ' ', m.group(0)), template)
    match = heading_regex(heading).search(blanked, start)
    if not match:
        raise GenerationError(f"template is missing the heading {heading.line!r}")
    return match.start()


def split_template(template: str, structure: Optional[TemplateStructure] = None) -> Dict[str, str]:
    """Cut the template into header, spotlight pattern, list intro, module-block pattern and tail.

    The cut points are the template's own headings (see parse_structure), so rewording one changes nothing here.
    """
    structure = structure or parse_structure(template)
    spot_start = _heading_offset(template, structure, 'spotlight')
    list_start = _heading_offset(template, structure, 'list', spot_start)
    block_start = _find(template, "### {{OWNER_1}}", "the first module block", list_start)
    tail_start = _heading_offset(template, structure, 'tail', block_start)

    spotlight = template[spot_start:list_start]
    first = _find(spotlight, "### {{SPOTLIGHT_TITLE_1}}", "the first spotlight block")
    second = spotlight.find("### {{SPOTLIGHT_TITLE_2}}", first)
    spotlight_block = spotlight[first:second if second >= 0 else len(spotlight)]

    block_area = template[block_start:tail_start]
    module_block = re.split(r'\n---\s*\n', block_area, maxsplit=1)[0]

    list_intro = template[list_start:block_start].rstrip()
    if list_intro.endswith('---'):
        list_intro = list_intro[:-3].rstrip()

    return {
        'header': template[:spot_start],
        'spotlight_block': spotlight_block,
        'list_intro': list_intro,
        'module_block': module_block,
        'tail': template[tail_start:],
    }


def strip_comments(text: str) -> str:
    return _COMMENT_RE.sub('', text)


def tidy(text: str) -> str:
    """Collapse runs of blank lines left behind by removed comments and lines."""
    text = re.sub(r'[ \t]+\n', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip('\n') + '\n'


_PLACEHOLDER_RE = re.compile(r'\{\{(\w+)\}\}')


def _fill(text: str, values: Dict[str, str]) -> str:
    """Replace every {{KEY}} in ONE pass. A value that itself contains '{{OTHER}}' is never re-expanded."""
    return _PLACEHOLDER_RE.sub(lambda m: values.get(m.group(1), m.group(0)), text)


def _plural(n: int, singular: str, plural: Optional[str] = None) -> str:
    return f"{n} {singular if n == 1 else (plural or singular + 's')}"


UNLABELLED_REQUIREMENT = "Declared requirement"


def _checked_text(label: str, text: Any, allowed_punctuation: Optional[str], limit_key: str) -> str:
    """NFKC-normalise `text` and hold it to the same rules as any written field. Raises GenerationError.

    Used for text that comes from the discovery JSON or config rather than the content YAML (the product
    label in the facts line, the 'Published earlier' note), since the JSON can be hand-edited.
    """
    body = normalize_text(text)
    errors = text_rule_errors(label, body, 'line', nmf.DEFAULT_CONFIG['content_limits'][limit_key],
                              default_heading_texts(), allowed_punctuation)
    if errors:
        raise GenerationError('; '.join(errors))
    return body


def requirement_label(name: Optional[str], requirement_labels: Dict[str, str],
                      allowed_punctuation: Optional[str] = None) -> str:
    """Product label for a declared requirement, matched case-insensitively.

    A name with no label gets a neutral phrase. It never falls back to the raw name, because
    the raw name is the bare word "Puppet", which the post must not use for the product.
    """
    labels = {str(k).lower(): str(v) for k, v in (requirement_labels or {}).items()}
    label = labels.get(str(name or 'puppet').lower())
    if not label:
        return UNLABELLED_REQUIREMENT
    return _checked_text(f"requirement label for '{name or 'puppet'}'", label, allowed_punctuation, 'title_max_chars')


def _count(value: Any) -> int:
    try:
        return max(int(value or 0), 0)
    except (TypeError, ValueError):
        return 0


def facts_line(module: Dict[str, Any], requirement_labels: Dict[str, str],
               allowed_punctuation: Optional[str] = None) -> str:
    """Key facts from discovery fields only; anything without data is left out.

    Operating systems and the version range are untrusted Forge metadata, so each is checked
    against a conservative allow-list and left out when it doesn't match.
    """
    parts: List[str] = []
    systems = [s for s in map(safety.safe_os_name, module.get('operatingsystems') or []) if s]
    if systems:
        parts.append("Supports: " + ', '.join(systems))
    requirement = safety.safe_version_requirement(module.get('puppet_requirement'))
    if requirement:
        label = requirement_label(module.get('puppet_requirement_name'), requirement_labels, allowed_punctuation)
        parts.append(f"{label} {requirement}")
    extras = []
    if _count(module.get('task_count')):
        extras.append(_plural(_count(module['task_count']), 'Bolt task'))
    if _count(module.get('plan_count')):
        extras.append(_plural(_count(module['plan_count']), 'plan'))
    if extras:
        parts.append(', '.join(extras))
    if module.get('kind') == nmd.KIND_DEBUT and _count(module.get('releases_in_window')) > 1:
        parts.append(f"{_count(module['releases_in_window'])} releases this month")
    return ' · '.join(parts)


def _post_version(module: Dict[str, Any]) -> str:
    raw = module.get('window_version') or module.get('latest_version') or module.get('debut_version')
    return safety.safe_version(raw) or 'unknown'


_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def _identity(module: Dict[str, Any]) -> Dict[str, str]:
    """Owner, name, links and author text for a module, checked and escaped for Markdown.

    The Forge URL and the namespace URL are rebuilt from the owner and name rather than read from
    the JSON, so a hand-edited or hostile value can't redirect a link.
    """
    owner, name = str(module.get('owner', '')), str(module.get('name', ''))
    if not (safety.valid_identifier(owner) and safety.valid_identifier(name)):
        raise GenerationError(f"{module.get('slug')}: owner or module name has unexpected characters")
    return {
        'owner': owner,
        'name': name,
        'forge_url': f"{nmd.FORGE_MODULES_URL}/{owner}/{name}",
        'owner_url': nmd.owner_url(owner),
        'author': safety.md_escape(safety.safe_author_name(module.get('author_name'), owner)),
    }


def published_earlier_note(module: Dict[str, Any]) -> str:
    """The fixed sentence for an earlier arrival's 'Published earlier' line, from its first-release date alone.

    Built here rather than read from the discovery JSON, so a stale or hand-edited note can't reach the post.
    --validate checks each such line against this same text.
    """
    try:
        return nmd.catch_up_note(date.fromisoformat(str(module.get('first_release_date'))))
    except ValueError:
        raise GenerationError(f"{module.get('slug')}: first_release_date {module.get('first_release_date')!r} "
                              "is not YYYY-MM-DD")


def render_module_block(pattern: str, module: Dict[str, Any], entry: Dict[str, Any],
                        labels: Dict[str, str], allowed_punctuation: Optional[str] = None) -> str:
    ident = _identity(module)
    first_release_date = str(module.get('first_release_date', ''))
    if not _DATE_RE.match(first_release_date):
        raise GenerationError(f"{module.get('slug')}: first_release_date {first_release_date!r} is not YYYY-MM-DD")
    source_url = safety.safe_url(module.get('source_url'))

    block = strip_comments(pattern)

    if module.get('kind') != nmd.KIND_CATCH_UP:
        block = re.sub(r'^' + re.escape(PUBLISHED_EARLIER_MARKER) + r'.*\n?', '', block, flags=re.MULTILINE)
    if not source_url:
        block = re.sub(r'\s*·\s*💻 \[Source\]\(\{\{SOURCE_URL_1\}\}\)', '', block)

    # Highlights go in through a placeholder, so every value is filled in a single pass.
    highlights = [normalize_text(h) for h in entry.get('highlights') or [] if normalize_text(h)]
    bullet_re = re.compile(r'^- \{\{MODULE_HIGHLIGHT_1[A-Z]\}\}\n?', re.MULTILINE)
    if bullet_re.search(block):
        block = bullet_re.sub('', block)
        block = block.replace('{{MODULE_DESCRIPTION_1}}\n', '{{MODULE_DESCRIPTION_1}}\n\n{{MODULE_HIGHLIGHTS_1}}\n', 1)
    bullets = '\n'.join(f"- {h}" for h in highlights)

    facts = facts_line(module, labels, allowed_punctuation)
    if not facts:
        block = re.sub(r'^🧩 \{\{FACTS_LINE_1\}\}\n?', '', block, flags=re.MULTILINE)

    block = _fill(block, {
        'OWNER_1': ident['owner'],
        'MODULE_NAME_1': ident['name'],
        'VERSION_1': _post_version(module),
        'FIRST_RELEASE_DATE_1': first_release_date,
        'AUTHOR_1': ident['author'],
        'OWNER_URL_1': ident['owner_url'],
        'FORGE_URL_1': ident['forge_url'],
        'SOURCE_URL_1': source_url or '',
        'CATCH_UP_NOTE_1': published_earlier_note(module) if module.get('kind') == nmd.KIND_CATCH_UP else '',
        'MODULE_DESCRIPTION_1': normalize_text(entry['description']),
        'MODULE_HIGHLIGHTS_1': bullets,
        'FACTS_LINE_1': facts,
    })
    return tidy(block).rstrip('\n')


def render_spotlight_block(pattern: str, module: Dict[str, Any], spot: Dict[str, Any]) -> str:
    ident = _identity(module)
    block = strip_comments(pattern)
    block = _fill(block, {
        'SPOTLIGHT_TITLE_1': normalize_text(spot['title']),
        'SPOTLIGHT_MODULE_1': f"{ident['owner']}/{ident['name']}",
        'SPOTLIGHT_FORGE_URL_1': ident['forge_url'],
        'SPOTLIGHT_AUTHOR_1': ident['author'],
        'SPOTLIGHT_OWNER_URL_1': ident['owner_url'],
        'SPOTLIGHT_WRITE_UP_1': normalize_text(spot['write_up']),
    })
    return tidy(block).rstrip('\n')


def render_header(header: str, featured_count: int, publisher_count: int, catch_up_count: int) -> str:
    """Fill the intro. `featured_count` counts every module in the list (debuts and earlier arrivals together)
    and `publisher_count` the distinct owners among them."""
    header = strip_comments(header)
    header = header.replace('{{NEW_MODULE_COUNT}} new modules', _plural(featured_count, 'new module'))
    header = header.replace('{{PUBLISHER_COUNT}} publishers', _plural(publisher_count, 'publisher'))

    debut_count = featured_count - catch_up_count
    if debut_count == 0:
        # Only earlier arrivals: say that no new module met the bar instead of counting the earlier ones as new.
        header = re.sub(r"This month we have .*?\*\*\d+ publishers?\*\*\.", NO_NEW_MODULES_SENTENCE, header)

    # The conditional sentences, in the same paragraph as the first: only when an earlier arrival is in the list.
    if catch_up_count == 0:
        header = re.sub(r' That includes [^\n]*', '', header)
    else:
        count_phrase = _plural(catch_up_count, 'earlier arrival')
        header = header.replace('{{CATCH_UP_COUNT}} earlier arrivals', count_phrase)
        if catch_up_count == 1:
            header = header.replace('that are now ready', 'that is now ready').replace(
                'on their entries', 'on its entry')
        if debut_count == 0:
            header = header.replace('That includes', 'The list includes')
    return header


def generate_post(
    template: str, discovery: Dict[str, Any], content: Dict[str, Any], month_name: str, year: int,
    allowed_punctuation: Optional[str] = None,
) -> str:
    """Fill the template. Content and discovery are assumed to have passed validate_content."""
    structure = parse_structure(template)
    parts = split_template(template, structure)
    modules = included_modules(discovery)
    if not modules:
        raise GenerationError("no included modules: this is an empty month, so no post is generated")

    entries = {e['slug']: e for e in content.get('modules') or []}
    labels = discovery.get('requirement_labels') or {}
    catch_up = [m for m in modules if m['kind'] == nmd.KIND_CATCH_UP]

    header = render_header(parts['header'], len(modules), len({m['owner'].lower() for m in modules}),
                           len(catch_up))

    by_slug = {m['slug']: m for m in modules}
    spotlights = newest_first([{**s, 'first_release_at': by_slug[s['slug']]['first_release_at']}
                               for s in content.get('spotlights') or []])
    sections = [header.rstrip('\n')]
    if spotlights:
        blocks = [render_spotlight_block(parts['spotlight_block'], by_slug[s['slug']], s) for s in spotlights]
        sections.append(structure.heading('spotlight').line + "\n\n" + "\n\n".join(blocks))

    # The template's own text (header, list intro, tail) gets the month tokens. Module and spotlight
    # blocks were filled on their own above, so untrusted text in them is never scanned for tokens.
    template_values = {
        'MONTH_NAME': month_name,
        'YEAR': str(year),
        'CATCH_UP_LOOKBACK_MONTHS': str(_count(discovery.get('catch_up_lookback_months', 12))),
    }
    sections[0] = _fill(sections[0], template_values)
    list_intro = _fill(strip_comments(parts['list_intro']).strip('\n'), template_values)
    module_blocks = [render_module_block(parts['module_block'], m, entries[m['slug']], labels, allowed_punctuation)
                     for m in modules]
    sections.append(list_intro + "\n\n---\n\n" + "\n\n---\n\n".join(module_blocks) + "\n\n---")
    sections.append(_fill(strip_comments(parts['tail']).strip('\n'), template_values))

    text = tidy("\n\n".join(sections))
    leftover = sorted(set(re.findall(r'\{\{[^}]*\}\}?', text)))
    if leftover:
        raise GenerationError("unfilled placeholder(s) remain: " + ', '.join(leftover))
    return text


# ---------------------------------------------------------------------------
# Post validation
# ---------------------------------------------------------------------------

_BLOCK_HEADING_RE = re.compile(r'^### ([A-Za-z0-9_-]+)/([A-Za-z0-9_]+)(?:[ \t]+\S+)?[ \t]*$', re.MULTILINE)


_FENCE_OPEN_RE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')
_FENCE_CLOSE_RE = re.compile(r'^ {0,3}(`{3,}|~{3,})[ \t]*$')
# A fence-looking line a renderer might read differently from the scanner above: indented four or more
# spaces, or sitting inside a list item or a blockquote. The generated post never has one.
_AMBIGUOUS_FENCE_RE = re.compile(
    r'^(?:[ \t]{4,}|\t|[ \t]*(?:[>*+-]|\d{1,9}[.)])[ \t]+)(?:`{3,}|~{3,})', re.MULTILINE)
_INLINE_OPEN_RE = re.compile(r'\]\s*\(')     # "](" , and a gap between ] and ( still links on some renderers
# A reference definition may put its target on the next line.
# The id may be empty ("[]:"), since "[][]" resolves to it. The target runs to a space or newline, which is all
# Redcarpet stops at (Python's \S would stop earlier, at a tab, NBSP or other Unicode whitespace).
_REF_DEF_RE = re.compile(r'^[ ]{0,3}\[[^\]\n]*\]:[ \t]*\n?[ \t]*<?([^ \n\r]+)', re.MULTILINE)
_FOOTNOTE_DEF_RE = re.compile(r'^[ ]{0,3}\[\^[^\]\n]*\]:', re.MULTILINE)
_AUTOLINK_RE = re.compile(r'<([A-Za-z][A-Za-z0-9+.-]*:[^>\s]*)>')
# A bare URL runs to the next whitespace, the way a renderer reads it, not to the first odd character.
_BARE_URL_RE = re.compile(r'https?://[^ \t\n\v\f\r]+', re.IGNORECASE)
# Autolinks that need no scheme. Redcarpet links "www." after the start of text, whitespace or ANY punctuation
# (so also after "-" or "_"), but not after a letter or digit. After "//" it is part of a URL already seen.
# (A www. inside an https:// URL is reported twice; that is harmless, because a www. target never passes.)
_WWW_RE = re.compile(r'(?<![A-Za-z0-9])www\.[^ \t\n\v\f\r]+', re.IGNORECASE)
# Anchored at the start of a run of local-part characters, so a long run with no "@" is scanned once, not repeatedly.
_EMAIL_RE = re.compile(r'(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+')
_TRAILING_PUNCTUATION = ".,;:!?)'\">*_]"
# A scheme-relative or site-relative target after a quote, a paren or a colon that isn't part of a scheme.
_SCHEME_RELATIVE_RE = re.compile(r'(?:="|\(\s*|(?<![A-Za-z0-9+.-]):\s*)//')
_FORGE_URL_RE = re.compile(r'^https://forge\.puppet\.com(/[A-Za-z0-9._~/%-]*)?$')
_FACTS_BARE_PUPPET_RE = re.compile(r'\bPuppet(?!\s+(?:Core|Enterprise)\b)\s*(?:[<>=~^]|v?\d)', re.IGNORECASE)
FORGE_ROOT_URL = "https://forge.puppet.com"


def _blank(text: str) -> str:
    """Replace every character except newlines with a space, so offsets and line numbers don't move."""
    return re.sub(r'[^\n]', ' ', text)


def _mask_fences(text: str) -> Tuple[str, Optional[int]]:
    """Blank out fenced code blocks the way CommonMark finds them, keeping every offset in place.

    An opening fence is 3+ backticks or tildes with 0-3 spaces of indent (a backtick fence's
    info string can't hold a backtick). It closes at a line of the same character, at least as
    long as the opening, with 0-3 spaces of indent and nothing after it. So a longer or slightly
    indented closing line does close it, and everything after it is ordinary Markdown.

    Returns (text with fenced lines blanked, 1-based line number of an UNCLOSED fence or None).
    An unclosed fence runs to the end of the document in a renderer, but its lines are LEFT
    VISIBLE here so the link and HTML checks still see them; the caller reports the fence.
    """
    lines = text.split('\n')
    out = list(lines)
    fence: Optional[Tuple[str, int, int]] = None      # (char, length, index of opening line)
    for index, line in enumerate(lines):
        if fence is None:
            match = _FENCE_OPEN_RE.match(line)
            if match and not (match.group(1)[0] == '`' and '`' in match.group(2)):
                fence = (match.group(1)[0], len(match.group(1)), index)
            continue
        close = _FENCE_CLOSE_RE.match(line)
        if close and close.group(1)[0] == fence[0] and len(close.group(1)) >= fence[1]:
            for k in range(fence[2], index + 1):
                out[k] = _blank(lines[k])
            fence = None
    return '\n'.join(out), (fence[2] + 1 if fence is not None else None)


def _mask_inline_code_paragraph(para: str) -> str:
    """Blank out CommonMark code spans in one paragraph: a run of N backticks closes at the next run of exactly N.

    A backslash-escaped backtick is a literal character, not a delimiter, and an opening run with
    no matching close stays as text. The result has the same length as the input.
    """
    out: List[str] = []
    i, n = 0, len(para)
    while i < n:
        char = para[i]
        if char == '\\' and i + 1 < n:
            out.append(para[i:i + 2])
            i += 2
        elif char == '`':
            j = i
            while j < n and para[j] == '`':
                j += 1
            run = j - i
            k, close = j, -1
            while k < n:
                if para[k] == '`':
                    m = k
                    while m < n and para[m] == '`':
                        m += 1
                    if m - k == run:
                        close = k
                        break
                    k = m
                else:
                    k += 1
            if close >= 0:
                out.append(_blank(para[i:close + run]))
                i = close + run
            else:
                out.append(para[i:j])
                i = j
        else:
            out.append(char)
            i += 1
    return ''.join(out)


# A code span can't cross a blank line, and a renderer also starts a new block at a list item, a
# heading or a quote, so a backtick in one list item never pairs with a backtick in the next.
_BLOCK_SPLIT_RE = re.compile(
    r'(\n[ \t]*\n|\n(?=[ \t]{0,3}(?:#{1,6}(?:[ \t]|$)|[-*+](?:[ \t]|$)|\d{1,9}[.)](?:[ \t]|$)|>)))', re.MULTILINE)


def mask_code(text: str) -> Tuple[str, Optional[int]]:
    """Blank out fenced code and inline code spans, once, keeping every offset and line number.

    Returns (masked text, line of an unclosed fence or None). Slices of the masked text line up
    with the same slices of the original, so the post is masked ONCE and then cut into sections.
    """
    fenced, unclosed = _mask_fences(text)
    pieces = _BLOCK_SPLIT_RE.split(fenced)                   # code spans never cross a block boundary
    masked = ''.join(piece if index % 2 else _mask_inline_code_paragraph(piece)
                     for index, piece in enumerate(pieces))
    return masked, unclosed


def strip_code(text: str) -> str:
    """The text with fenced code blocks and inline code spans blanked out."""
    return mask_code(text)[0]


def unclosed_fence_line(text: str) -> Optional[int]:
    """1-based line of a code fence that is never closed, or None."""
    return _mask_fences(text)[1]


def _inline_destinations(plain: str) -> List[str]:
    """The whole destination of every inline link, as a renderer reads it.

    That is everything from the opening paren up to the matching UNBALANCED closing paren, spaces,
    quotes and '>' included. A destination that never closes runs on (to a limit), which fails closed.
    """
    found: List[str] = []
    consumed = 0
    for match in _INLINE_OPEN_RE.finditer(plain):
        if match.start() < consumed:
            continue            # inside a destination already read whole; it is checked as one string, so no rescan
        start = match.end()
        limit = min(len(plain), start + 2000)
        depth, end = 1, start
        while end < limit:
            char = plain[end]
            if char == '(':
                depth += 1
            elif char == ')':
                depth -= 1
                if depth == 0:
                    break
            end += 1
        found.append(plain[start:end].strip())
        consumed = end
    return found


def link_targets(text: str, masked: bool = False) -> List[str]:
    """Every link target in `text` outside code, each as the WHOLE string a renderer would read.

    Covers inline links (everything up to the unbalanced paren), reference definitions (target on the
    same or the next line), autolinks, bare URLs (up to whitespace), bare `www.` addresses and email
    addresses. A bare URL or `www.` address loses trailing sentence punctuation and closing marks only.
    Pass masked=True when `text` is already a slice of a mask_code() result.
    """
    plain = text if masked else strip_code(text)
    found: List[str] = []

    def add(target: str) -> None:
        if target and target not in found:
            found.append(target)

    for destination in _inline_destinations(plain):
        add(destination)
    for match in _REF_DEF_RE.finditer(plain):
        add(match.group(1).rstrip('>'))
    for match in _AUTOLINK_RE.finditer(plain):
        add(match.group(1))
    for regex in (_BARE_URL_RE, _WWW_RE):
        for match in regex.finditer(plain):
            add(match.group(0).rstrip(_TRAILING_PUNCTUATION))
    for match in _EMAIL_RE.finditer(plain):
        add(match.group(0))
    return found


def template_links(template: str) -> Set[str]:
    """Every link target the template itself carries (placeholders excluded). Derived, never hardcoded."""
    return {t for t in link_targets(strip_comments(template)) if '{{' not in t and '}}' not in t}


def with_www_forms(links: Iterable[str]) -> Set[str]:
    """The links plus the bare `www.` form of any `http(s)://www.` link, since both are reported as targets."""
    allowed = set(links)
    for link in list(allowed):
        match = re.match(r'https?://(www\..*)$', link, re.IGNORECASE)
        if match:
            allowed.add(match.group(1))
    return allowed


def _is_forge_url(target: str) -> bool:
    """True only for https://forge.puppet.com or a path on it: no userinfo, port, query or look-alike host.

    The WHOLE target must match, so 'https://forge.puppet.com>@evil.example' and similar don't pass.
    """
    return bool(_FORGE_URL_RE.match(target))


def find_headings(masked: str, structure: Optional[TemplateStructure] = None) -> Dict[str, List[int]]:
    """Offsets of each template H2 heading, matched as a whole line outside code (never as a substring).

    Keyed by the heading's role (see parse_structure). `structure` defaults to the shipped template's.
    """
    structure = structure or default_structure()
    return {h.key: [m.start() for m in heading_regex(h).finditer(masked)] for h in structure.headings}


def locate_sections(post: str, structure: Optional[TemplateStructure] = None) -> Dict[str, Any]:
    """The masked post and where its template sections are. Used by validate_post and the tests."""
    masked, unclosed = mask_code(post)
    headings = find_headings(masked, structure)
    list_pos = headings['list'][0] if headings['list'] else None
    tail_pos = None
    if list_pos is not None:
        later = [p for p in headings['tail'] if p > list_pos]
        # The LAST one, so a copy of the heading injected into a block can't cut the checked section short.
        tail_pos = later[-1] if later else None
    spot_pos = headings['spotlight'][0] if headings['spotlight'] else None
    return {'masked': masked, 'unclosed': unclosed, 'headings': headings, 'list': list_pos, 'tail': tail_pos,
            'spotlight': spot_pos}


def _list_section(post: str) -> Optional[str]:
    """The module-list section of a post (raw text), cut at line-anchored headings, or None."""
    found = locate_sections(post)
    if found['list'] is None:
        return None
    return post[found['list']:found['tail'] if found['tail'] is not None else len(post)]


def link_failures(masked_post: str, included: List[Dict[str, Any]], blocks: Dict[str, str], outside: str,
                  unclosed: Optional[int], allowed_links: Set[str]) -> List[str]:
    """Check every link in the post.

    Inside a module's own block a link may only go to the Forge or to that module's checked source URL.
    Everywhere else (`outside` is the whole post with those blocks blanked out) a link may go to the Forge,
    to a link the template itself carries, or to one the person passed with --allow-link. A bare `www.`
    address or an email address counts as a link, because it autolinks.

    Every text argument is a slice of the one masked post, so code has already been blanked out.
    """
    failures: List[str] = []
    for target in link_targets(outside, masked=True):
        if not (_is_forge_url(target) or target in allowed_links):
            failures.append(f"link to {target!r} is not a Forge URL, one of the template's own links, or an "
                            "--allow-link")
    if _SCHEME_RELATIVE_RE.search(masked_post):
        failures.append("a scheme-relative or site-relative target ('//host') follows a quote, a paren or a colon; "
                        "every link in the post must be a full https URL")
    for module in included:
        block = blocks.get(module['slug'].lower())
        if block is None:
            continue
        source = safety.safe_url(module.get('source_url'))
        for target in link_targets(block, masked=True):
            if not _is_forge_url(target) and target != source:
                failures.append(f"{module['slug']}: link target {target!r} is neither a Forge URL nor the "
                                "module's source URL")
    if unclosed is not None:
        failures.append(f"code fence opened on line {unclosed} is never closed, so everything after it would "
                        "render as code and escape the link and HTML checks")
    if _AMBIGUOUS_FENCE_RE.search(masked_post):
        failures.append("a code fence is indented four or more spaces or sits inside a list item or quote; "
                        "renderers and this check can read those differently, so the post must not have one")
    if safety.has_html_tag(masked_post):
        failures.append("raw HTML tag in the post (outside code fences); the post must be plain Markdown")
    for line in masked_post.splitlines():
        if line.startswith('🧩') and _FACTS_BARE_PUPPET_RE.search(line):
            failures.append(f"facts line uses the bare word 'Puppet' for the product: {line[:100]}")
    return failures


def odd_characters(post: str) -> List[Tuple[int, str]]:
    """(line, repr) of every tab, control character, or Unicode whitespace other than a space and a newline.

    Renderers and Python disagree about what separates a URL from the text after it (a tab, a no-break space,
    U+3000 and the C0 separators end a token for one and not the other), so the post may hold none of them.
    """
    found: List[Tuple[int, str]] = []
    line = 1
    for char in post:
        if char == '\n':
            line += 1
        elif char != ' ' and (char.isspace() or unicodedata.category(char) in ('Cc', 'Zs', 'Zl', 'Zp')):
            found.append((line, repr(char)))
    return found


def definition_failures(post: str, allowed_links: Set[str]) -> List[str]:
    """Reference and footnote definitions anywhere in the RAW post, even inside code.

    A renderer collects definitions in a first pass that ignores code, then resolves `[text][id]` anywhere.
    So a definition is checked wherever it sits, and a footnote definition is simply refused.
    """
    failures: List[str] = []
    for match in _REF_DEF_RE.finditer(post):
        target = match.group(1).rstrip('>')
        if not (_is_forge_url(target) or target in allowed_links):
            failures.append(f"reference definition target {target!r} is not a Forge URL, one of the template's own "
                            "links, or an --allow-link (definitions count even inside code)")
    if _FOOTNOTE_DEF_RE.search(post):
        failures.append("a footnote definition appears in the post; footnotes are not used and can hide a link")
    return failures


def title_and_tags_failures(masked: str, structure: TemplateStructure, discovery: Dict[str, Any]) -> List[str]:
    """The post's single H1 must be the template's title with the month and year filled in, and the tags line
    the template's own. `masked` is the post with code blanked, so a '#' line in a code block isn't a title."""
    failures: List[str] = []
    titles = re.findall(r'^# [^\n]*$', masked, re.MULTILINE)
    if not titles:
        failures.append(f"the title is missing; the post must start with the template's title, '{structure.title}'")
    else:
        if len(titles) > 1:
            failures.append(f"there are {len(titles)} '# ' title lines; the post has exactly one")
        expected: Optional[str] = None
        try:
            _num, month_name, year = window_month(discovery, None, None)
            expected = _fill(structure.title, {'MONTH_NAME': month_name, 'YEAR': str(year)})
        except (GenerationError, ValueError):
            pass          # a window spanning several months: any month and year will do
        title = titles[0].rstrip()
        if expected is not None:
            if title != expected:
                failures.append(f"the title is '{title}' but the template's title for this month reads '{expected}'")
        elif not title_regex(structure).match(title):
            failures.append(f"the title is '{title}' but the template's title reads '{structure.title}' "
                            "(with a month name and a year)")
    if structure.tags is not None:
        count = len(re.findall(r'^' + re.escape(structure.tags) + r'[ \t]*$', masked, re.MULTILINE))
        if count != 1:
            failures.append(f"the tags line '{structure.tags}' must appear exactly once, as the template has it "
                            f"(found {count})")
    return failures


def validate_post(
    post: str,
    discovery: Dict[str, Any],
    posts_dir: Optional[Path] = None,
    post_path: Optional[Path] = None,
    template_text: Optional[str] = None,
    allowed_links: Iterable[str] = (),
) -> List[str]:
    """Checks for a generated (and possibly hand-edited) post. Returns failures; empty means pass.

    `template_text` (default: the shipped template) supplies everything structural: the title and tags line,
    the H2 headings and their order, the intro's closing line and the set of links that may appear outside
    the module blocks. `allowed_links` adds links the person has put in by hand (see --allow-link).
    """
    failures: List[str] = []
    if template_text is None:
        template_text = _default_template_text()
    structure = parse_structure(template_text)
    allowed = with_www_forms(template_links(template_text) | set(allowed_links))

    if _TOKEN_RE.search(post):
        failures.append("'{{' or '}}' placeholder tokens remain")
    if '{%' in post or '%}' in post:
        failures.append("a Liquid tag marker ('{%' or '%}') appears in the post; dev.to runs Liquid before Markdown, "
                        "so no such marker may appear anywhere, code or not")
    if '<!--' in post:
        failures.append("an HTML comment remains (the generator strips them all)")
    odd = odd_characters(post)
    if odd:
        shown = ', '.join(f"{char} on line {line}" for line, char in odd[:8]) + (', ...' if len(odd) > 8 else '')
        failures.append(f"the post contains a tab, control character or non-ASCII whitespace ({shown}); only spaces "
                        "and newlines are allowed, since renderers disagree about where a URL ends")
    failures.extend(definition_failures(post, allowed))

    # The post is masked ONCE (code blanked, offsets kept) and every section below is a slice of it.
    found = locate_sections(post, structure)
    masked, unclosed, headings = found['masked'], found['unclosed'], found['headings']

    failures.extend(title_and_tags_failures(masked, structure, discovery))

    # Every H2 the template has appears exactly once, in the template's order. Only Spotlight may be absent.
    for heading in structure.headings:
        count = len(headings[heading.key])
        if count > 1:
            failures.append(f"the '{heading.line}' heading appears {count} times; "
                            "each template heading must appear exactly once, on its own line")
        elif count == 0 and heading.key not in OPTIONAL_HEADING_KEYS and heading.key != 'list':
            failures.append(f"the '{heading.line}' section is missing (expected it as a '##' heading on its own line)")
    firsts = [(headings[h.key][0], h.line) for h in structure.headings if headings[h.key]]
    if [line for _, line in firsts] != [line for _, line in sorted(firsts)]:
        failures.append("the template headings are out of order; expected " + ', '.join(
            h.line for h in structure.headings if headings[h.key]))

    modules = discovery.get('modules', [])
    included = included_modules(discovery)
    # Forge slugs can carry capitals (an owner called "Alice1"), but links and the featured set are
    # lowercase, so every slug comparison in here is case-insensitive.
    included_slugs = [m['slug'].lower() for m in included]
    excluded_slugs = {m['slug'].lower() for m in modules if m.get('decision') != 'include'}

    list_pos, tail_pos, spot_pos = found['list'], found['tail'], found['spotlight']
    if list_pos is None:
        failures.append(f"the module list section ('{structure.heading('list').line} ...') is missing")
        section = ''
    else:
        section = masked[list_pos:tail_pos if tail_pos is not None else len(masked)]

    # Blocks, in the order they appear.
    block_headings = list(_BLOCK_HEADING_RE.finditer(section))
    block_slugs = [f"{m.group(1)}-{m.group(2)}".lower() for m in block_headings]
    blocks: Dict[str, str] = {}
    spans: Dict[str, Tuple[int, int]] = {}
    for i, match in enumerate(block_headings):
        end = block_headings[i + 1].start() if i + 1 < len(block_headings) else len(section)
        slug = block_slugs[i]
        if slug in blocks:
            failures.append(f"{slug}: appears in more than one block")
        blocks[slug] = section[match.start():end]
        spans[slug] = (list_pos + match.start(), list_pos + end)

    for slug in included_slugs:
        if slug not in blocks:
            failures.append(f"{slug}: included module has no block")
    for slug in block_slugs:
        if slug in excluded_slugs:
            failures.append(f"{slug}: excluded module appears in the post")
        elif slug not in included_slugs:
            failures.append(f"{slug}: unknown module appears in the post")

    present = [s for s in block_slugs if s in included_slugs]
    expected_order = [s for s in included_slugs if s in blocks]
    if present != expected_order:
        failures.append("module blocks are not in first-release order (newest first, ties by slug); expected "
                        + ', '.join(expected_order))

    for module in included:
        block = blocks.get(module['slug'].lower())
        if block is None:
            continue
        forge_link = f"](https://forge.puppet.com/modules/{module['owner']}/{module['name']})"
        author_link = f"](https://forge.puppet.com/modules/{module['owner']})"
        if forge_link not in block:
            failures.append(f"{module['slug']}: missing Forge link {forge_link[2:-1]}")
        if author_link not in block:
            failures.append(f"{module['slug']}: missing author link {author_link[2:-1]}")
        has_note = PUBLISHED_EARLIER_MARKER in block
        if module['kind'] == nmd.KIND_CATCH_UP and has_note:
            expected = f"{PUBLISHED_EARLIER_MARKER} {published_earlier_note(module)}"
            if expected not in [line.strip() for line in block.splitlines()]:
                failures.append(f"{module['slug']}: the 'Published earlier' line is not the fixed wording; "
                                f"expected \"{expected}\"")
        if module['kind'] == nmd.KIND_CATCH_UP and not has_note:
            failures.append(f"{module['slug']}: earlier arrival is missing its 'Published earlier' line")
        if module['kind'] != nmd.KIND_CATCH_UP and has_note:
            failures.append(f"{module['slug']}: has a 'Published earlier' line but is not an earlier arrival")

    catch_up_count = sum(1 for m in included if m['kind'] == nmd.KIND_CATCH_UP)
    intro = masked[:list_pos] if list_pos is not None else masked
    has_intro_sentence = bool(re.search(r'\*\*\d+ earlier arrivals?\*\*', intro))
    if catch_up_count and not has_intro_sentence:
        failures.append("the intro's earlier-arrivals sentence is missing")
    if not catch_up_count and has_intro_sentence:
        failures.append("the intro mentions earlier arrivals but no earlier arrival is included")

    # "Let's take a look at the list!" is the intro's own final paragraph, before the first H2, and appears once.
    h2_positions = [p for p in (spot_pos, list_pos) if p is not None]
    if h2_positions:
        first_h2 = min(h2_positions)
        paragraphs = [p.strip() for p in re.split(r'\n[ \t]*\n', post[:first_h2]) if p.strip()]
        if not paragraphs or paragraphs[-1] != structure.invitation:
            failures.append(f"the intro must end with \"{structure.invitation}\" as its own final paragraph, "
                            "right before the first '##' heading")
    if post.count(structure.invitation) > 1:
        failures.append(f"\"{structure.invitation}\" appears {post.count(structure.invitation)} times; it belongs once, "
                        "at the end of the intro")

    # Spotlights: only included modules, in first-release order (newest first, the same as the list).
    spotlight_text = ''
    if spot_pos is not None and list_pos is not None and list_pos > spot_pos:
        spotlight_text = masked[spot_pos:list_pos]
        spot_slugs = posts_featured.extract_module_slugs(spotlight_text)
        for slug in spot_slugs:
            if slug in excluded_slugs or slug not in included_slugs:
                failures.append(f"spotlight {slug}: not an included module")
        in_order = [s for s in included_slugs if s in spot_slugs]
        if [s for s in spot_slugs if s in included_slugs] != in_order:
            failures.append("spotlights are not in first-release order (newest first)")

    # Blank out each included module's own block; every other part of the post is checked against the
    # wider allowlist (Forge, the template's links, --allow-link).
    outside = masked
    for slug, (start, end) in spans.items():
        if slug in included_slugs:
            outside = outside[:start] + _blank(outside[start:end]) + outside[end:]
    failures.extend(link_failures(masked, included, blocks, outside, unclosed, allowed))

    # The generator emits no code at all, so a backtick in the module list or a spotlight is always wrong.
    raw_sections = []
    if list_pos is not None:
        raw_sections.append(('module list', post[list_pos:tail_pos if tail_pos is not None else len(post)]))
    if spot_pos is not None and list_pos is not None and list_pos > spot_pos:
        raw_sections.append(('spotlight', post[spot_pos:list_pos]))
    for name, raw in raw_sections:
        if '`' in raw or re.search(r'^[ \t]*~{3,}', raw, re.MULTILINE):
            failures.append(f"a backtick or a ~~~ fence (code) appears in the {name} section; written text is plain "
                            "prose and the generator emits no code")

    # Nothing already featured in an earlier post may appear.
    featured = posts_featured.build_featured_index(posts_dir or DEFAULT_POSTS_DIR, exclude_post=post_path)
    for slug in posts_featured.extract_module_slugs(post):
        if slug in featured:
            failures.append(f"{slug}: already featured in {', '.join(featured[slug])}")

    return failures


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

def _load_json(path: Path, label: str) -> Dict[str, Any]:
    if not path.exists():
        raise GenerationError(f"{label} not found: {path}")
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise GenerationError(f"{label} is not valid JSON ({path}): {e}")


def window_month(discovery: Dict[str, Any], month_arg: Optional[str], year_arg: Optional[int]) -> Tuple[int, str, int]:
    """(month number, month name, year) the post is for. Taken from the window unless it spans months."""
    if month_arg and year_arg:
        month = datetime.strptime(month_arg.strip().capitalize(), '%B').month
        return month, date(year_arg, month, 1).strftime('%B'), year_arg
    try:
        start = datetime.strptime(discovery['window']['start'], '%Y-%m-%d').date()
        end = datetime.strptime(discovery['window']['end'], '%Y-%m-%d').date()
    except (KeyError, ValueError):
        raise GenerationError("discovery JSON has no usable 'window'; pass --month and --year")
    if (start.year, start.month) != (end.year, end.month) or start.day != 1:
        raise GenerationError(
            f"the discovery window {start} to {end} spans more than one calendar month; "
            "pass --month and --year to say which month the post is for")
    return start.month, start.strftime('%B'), start.year


def run_generate(args) -> int:
    discovery = _load_json(Path(args.discovery), "discovery JSON")
    if not args.content:
        raise GenerationError("--content is required when generating")
    content_path = Path(args.content)
    if not content_path.exists():
        raise GenerationError(f"content YAML not found: {content_path}")
    try:
        content = yaml.safe_load(content_path.read_text(encoding='utf-8')) or {}
    except yaml.YAMLError as e:
        raise GenerationError(f"content YAML is not valid YAML: {e}")

    try:
        month_num, month_name, year = window_month(discovery, args.month, args.year)
    except ValueError as e:
        raise GenerationError(str(e))

    template_path = Path(args.template)
    if not template_path.exists():
        raise GenerationError(f"template not found: {template_path}")
    template_text = template_path.read_text(encoding='utf-8')
    try:
        config = nmf.load_filters_config(Path(args.config))
    except (nmf.ConfigError, OSError) as e:
        raise GenerationError(f"filters config could not be read: {e}")
    limits, allowed = config['content_limits'], config['content_allowed_punctuation']

    errors, warnings = validate_content(content, discovery, month_name, year, limits,
                                        template_headings(template_text), allowed)
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        print("ERROR: the content YAML does not match the discovery JSON:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return EXIT_FAILED

    post = generate_post(template_text, discovery, content, month_name, year, allowed)

    posts_dir = Path(args.posts_dir)
    output = (Path(args.output) if args.output
              else posts_layout.new_modules_posts_dir(posts_dir) / nmd.post_filename(year, month_num))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(post, encoding='utf-8')

    modules = included_modules(discovery)
    catch_up = sum(1 for m in modules if m['kind'] == nmd.KIND_CATCH_UP)
    print(f"Generated {output}: {len(modules) - catch_up} new modules, {catch_up} earlier arrivals "
          f"({len(content.get('spotlights') or [])} spotlights)", file=sys.stderr)
    if catch_up and not discovery.get('featured_count'):
        print("NOTE: no earlier new-modules post exists, so this looks like the launch post. The 'This month' "
              "sentence comes from the template, so the person publishing should reword it by hand so it says the "
              "list covers earlier months as well, keeping \"Let's take a look at the list!\" as the intro's final "
              "paragraph (the skill never edits post prose).",
              file=sys.stderr)

    failures = validate_post(post, discovery, posts_dir, output, template_text)
    if failures:
        print("ERROR: the generated post failed validation:", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return EXIT_FAILED
    return EXIT_OK


def run_validate(args) -> int:
    post_path = Path(args.validate)
    if not post_path.exists():
        raise GenerationError(f"post not found: {post_path}")
    discovery = _load_json(Path(args.discovery), "discovery JSON")
    template_path = Path(args.template)
    if not template_path.exists():
        raise GenerationError(f"template not found: {template_path}")
    allowed_links = []
    for link in args.allow_link or []:
        if not safety.safe_url(link):
            raise GenerationError(f"--allow-link {link!r} is not a plain http(s) URL")
        allowed_links.append(link)
    failures = validate_post(post_path.read_text(encoding='utf-8'), discovery, Path(args.posts_dir), post_path,
                             template_path.read_text(encoding='utf-8'), allowed_links)
    if failures:
        print(f"Validation FAILED for {post_path.name} ({len(failures)} problems):", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return EXIT_FAILED
    print(f"Validation passed for {post_path.name}: {len(included_modules(discovery))} modules checked.")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Generate or validate a "New Modules on Puppet Forge" post')
    parser.add_argument('--discovery', required=True, help='Discovery JSON from new_modules_discover.py')
    parser.add_argument('--content', help='Content YAML (descriptions, highlights, spotlights); needed to generate')
    parser.add_argument('--validate', metavar='POST', help='Validate an existing post instead of generating one')
    parser.add_argument('--template', default=str(DEFAULT_TEMPLATE), help='Path to the post template')
    parser.add_argument('--allow-link', action='append', metavar='URL', default=[],
                        help='With --validate: a link you added by hand (for example a related article) that may '
                             'appear outside the module blocks. Repeatable. Without it, any link that is not a '
                             'Forge URL or one of the template\'s own links fails validation')
    parser.add_argument('--config', default=str(DEFAULT_FILTERS_CONFIG),
                        help='Path to new_modules_filters.yaml (for the content length limits)')
    parser.add_argument('--output', help='Output path (default: posts/new-modules-on-puppet-forge/{YYYY}-{MM} {Month} {Year} New Modules on Puppet Forge.md)')
    parser.add_argument('--posts-dir', default=str(DEFAULT_POSTS_DIR), help='posts/ directory; the default output folder and the featured check use its new-modules-on-puppet-forge/ subfolder')
    parser.add_argument('--month', help='Month name, when the discovery window spans several months')
    parser.add_argument('--year', type=int, help='Year, when the discovery window spans several months')
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run_validate(args) if args.validate else run_generate(args)
    except (GenerationError, posts_layout.PostsFolderError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return EXIT_FAILED


if __name__ == '__main__':
    # Module names, READMEs and post text are UTF-8; don't let a Windows code page crash a summary.
    for _stream in (sys.stdout, sys.stderr):
        _stream.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())

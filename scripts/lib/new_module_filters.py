"""Rule engine for the "New Modules on Puppet Forge" article.

Pure functions over pre-fetched data: nothing here touches the network or the
file system (apart from the two small loaders at the bottom, which only read
YAML). The discover script fetches the module, its README and changelog, the
other modules sharing its name, and its owner's user record once, and passes
them in as a ModuleInputs. That keeps every rule unit-testable from small
hand-made dicts and lets --check-labels re-run the rules cheaply.

Design: docs/specs/new-modules-roundup.md ("Filter rules").

Every rule returns a RuleResult: a stable rule ID, a verdict ('exclude' or
'signal') and a short human-readable evidence string for the filter report.
A candidate is excluded when any 'exclude' rule fires. 'signal' results never
exclude; they are recorded so the report can show near-misses.

Rules are grouped by the data they need:
  LISTING_RULES  need only the paged listing payload (S1, E1, E2, E3, Q1, Q3),
                 so they run BEFORE any per-module fetch. A module that fails
                 one of them costs nothing further.
  CONTENT_RULES  need the README, changelog and same-name modules (Q2, T1-T4).
  SIGNAL_RULES   record near-misses (W1-W5) and never exclude.
Q4_source_unreachable is the one rule that needs the network, so it is not in this engine: it
lives in new_module_source_check.py and the discover script runs it last. Only its rule ID
and its settings (cfg['source_check']) are declared here.
"""

import copy
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

import yaml

from . import date_utils
from .new_module_safety import derive_source_url

EXCLUDE = 'exclude'
SIGNAL = 'signal'

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

RULE_IDS = [
    'S1_excluded_owner',
    'E1_all_releases_deleted', 'E2_deprecated', 'E3_no_puppet_compat',
    'Q1_placeholder_name', 'Q2_readme_too_short', 'Q3_no_source', 'Q4_source_unreachable',
    'T1_supersedes_existing', 'T2_continues_version_line', 'T3_declared_fork', 'T4_mature_debut',
    'W1_same_name_exists', 'W2_pre_forge_history', 'W3_fork_phrase_unlinked',
    'W4_major_debut_alone', 'W5_new_account',
]

DEFAULT_CONFIG: Dict[str, Any] = {
    'calibration_mode': True,
    'calibration_started': None,
    'calibration_months': 6,
    'excluded_owners': ['puppetlabs'],
    'rules': {rule_id: True for rule_id in RULE_IDS},
    'thresholds': {
        'readme_min_chars': 500,
        'mature_debut_major': 2,
        'fork_phrase_link_window_chars': 80,
    },
    # Q4_source_unreachable: the request made to each surviving module's source URL (see new_module_source_check.py).
    'source_check': {
        'timeout_seconds': 8,
        'max_redirects': 3,
        'delay_seconds': 0.5,
    },
    'patterns': {
        'placeholder_name': r'^(test|hello_?world|example|demo|sample|my_?module|foo|bar|tmp|temp)\d*$',
        'fork_phrases': [
            'fork of', 'forked from', 'continuation of',
            'successor to', 'migrated from', 'previously published as',
        ],
    },
    'eligibility': {
        'puppet_requirement_names': ['puppet'],
        'requirement_labels': {'puppet': 'Puppet Core'},
        'waive_endorsements': ['validated', 'supported'],
    },
    'catch_up': {
        'lookback_months': 12,
        'series_start': date(2026, 1, 1),
    },
    # Maximum length of each piece of LLM-written text (checked by new_modules_generate.py).
    'content_limits': {
        'description_max_chars': 600,
        'highlight_max_chars': 200,
        'write_up_max_chars': 3000,
        'title_max_chars': 120,
    },
    # Written text may contain letters, numbers, spaces and combining marks (any script) plus ONLY these
    # punctuation characters; anything else is refused, never stripped. Nothing in this set can make a
    # link, image, Liquid tag, HTML tag, heading, emphasis, code span or fence, in any Markdown dialect.
    'content_allowed_punctuation': ".,;:!?'\"-()/&%+$’“”–—",
    'force_include': [],
    'force_exclude': [],
}


# Characters that can start a link, image, tag, heading, emphasis, code span or escape in some Markdown
# dialect. content_allowed_punctuation may never include any of them.
UNSAFE_CONTENT_CHARS = r'[]{}<>`*_#|~^\@='


class ConfigError(ValueError):
    """The filters config is invalid (for example an override without a reason)."""


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def _as_date(value: Any, label: str) -> Optional[date]:
    if value is None or value == '':
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value), '%Y-%m-%d').date()
    except ValueError:
        raise ConfigError(f"{label} must be a YYYY-MM-DD date, got {value!r}")


def _normalize_overrides(entries: Any, label: str) -> List[Dict[str, str]]:
    result = []
    for entry in entries or []:
        if not isinstance(entry, dict) or not str(entry.get('slug', '')).strip():
            raise ConfigError(f"{label}: every entry needs a 'slug' (got {entry!r})")
        if not str(entry.get('reason', '')).strip():
            raise ConfigError(f"{label}: entry for {entry['slug']!r} needs a non-empty 'reason'")
        result.append({'slug': str(entry['slug']).strip(), 'reason': str(entry['reason']).strip()})
    return result


def normalize_config(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Fill defaults into a raw config dict and validate it. Raises ConfigError."""
    cfg = _deep_merge(DEFAULT_CONFIG, raw or {})

    cfg['calibration_started'] = _as_date(cfg.get('calibration_started'), 'calibration_started')
    cfg['catch_up']['series_start'] = _as_date(cfg['catch_up'].get('series_start'), 'catch_up.series_start')
    if cfg['catch_up']['series_start'] is None:
        raise ConfigError("catch_up.series_start is required")

    lookback = cfg['catch_up'].get('lookback_months')
    if not isinstance(lookback, int) or isinstance(lookback, bool) or lookback < 0:
        raise ConfigError(f"catch_up.lookback_months must be a non-negative integer, got {lookback!r}")

    try:
        re.compile(cfg['patterns']['placeholder_name'])
    except re.error as e:
        raise ConfigError(f"patterns.placeholder_name is not a valid regex: {e}")

    unknown_rules = set(cfg['rules']) - set(RULE_IDS)
    if unknown_rules:
        raise ConfigError(f"rules: unknown rule ID(s): {', '.join(sorted(unknown_rules))}")

    cfg['force_include'] = _normalize_overrides(cfg.get('force_include'), 'force_include')
    cfg['force_exclude'] = _normalize_overrides(cfg.get('force_exclude'), 'force_exclude')
    both = {e['slug'] for e in cfg['force_include']} & {e['slug'] for e in cfg['force_exclude']}
    if both:
        raise ConfigError(f"slug(s) in both force_include and force_exclude: {', '.join(sorted(both))}")

    check = cfg['source_check']
    for key, kind in (('timeout_seconds', (int, float)), ('max_redirects', int), ('delay_seconds', (int, float))):
        value = check.get(key)
        if not isinstance(value, kind) or isinstance(value, bool) or value < 0 or (key == 'timeout_seconds' and value == 0):
            raise ConfigError(f"source_check.{key} must be a {'non-negative integer' if key == 'max_redirects' else 'positive number'}"
                              f", got {value!r}")
    if check['max_redirects'] > 10 or check['timeout_seconds'] > 60:
        raise ConfigError("source_check: max_redirects may be at most 10 and timeout_seconds at most 60")

    for key, value in cfg['content_limits'].items():
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ConfigError(f"content_limits.{key} must be a positive integer, got {value!r}")

    allowed = cfg['content_allowed_punctuation']
    if not isinstance(allowed, str) or not allowed:
        raise ConfigError("content_allowed_punctuation must be a non-empty string of characters")
    unsafe = sorted({c for c in allowed if c in UNSAFE_CONTENT_CHARS or unicodedata.category(c)[0] in 'CZ'
                     or c == '\n'})
    if unsafe:
        raise ConfigError("content_allowed_punctuation may not contain markup, control or separator characters: "
                          + ', '.join(f"{c!r}" for c in unsafe))

    cfg['excluded_owners'] = [str(o).lower() for o in cfg.get('excluded_owners') or []]
    return cfg


def load_filters_config(path: Path) -> Dict[str, Any]:
    """Read and normalize config/new_modules_filters.yaml. A missing file means all defaults."""
    path = Path(path)
    raw: Dict[str, Any] = {}
    if path.exists():
        with open(path, 'r', encoding='utf-8') as f:
            raw = yaml.safe_load(f) or {}
        if not isinstance(raw, dict):
            raise ConfigError(f"{path}: expected a mapping at the top level")
    return normalize_config(raw)


def rule_enabled(cfg: Dict[str, Any], rule_id: str) -> bool:
    return bool(cfg.get('rules', {}).get(rule_id, True))


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RuleResult:
    rule: str
    verdict: str
    evidence: str

    def as_dict(self) -> Dict[str, str]:
        return {'rule': self.rule, 'verdict': self.verdict, 'evidence': self.evidence}


@dataclass
class ModuleInputs:
    """Everything the rules may look at for one module, fetched ahead of time.

    module     module dict shaped like the v3 API (owner, releases, current_release...)
    readme     README markdown, or None when it wasn't fetched
    changelog  changelog markdown, or None
    same_name  OTHER modules with the same name under any owner (not this one)
    user       the owner's v3/users record, or None
    window     (start, end) of the target window, for W5
    """
    module: Dict[str, Any]
    readme: Optional[str] = None
    changelog: Optional[str] = None
    same_name: List[Dict[str, Any]] = field(default_factory=list)
    user: Optional[Dict[str, Any]] = None
    window: Optional[Tuple[date, date]] = None


# ---------------------------------------------------------------------------
# Small helpers over a module dict
# ---------------------------------------------------------------------------

def owner_slug(module: Dict[str, Any]) -> str:
    owner = module.get('owner') or {}
    return str(owner.get('username') or owner.get('slug') or '')


def module_slug(module: Dict[str, Any]) -> str:
    """'owner-name', as Forge writes it. Derived from owner and name when 'slug' is absent."""
    return str(module.get('slug') or f"{owner_slug(module)}-{module.get('name', '')}")


def release_times(module: Dict[str, Any]) -> List[Tuple[datetime, Dict[str, Any]]]:
    """(UTC created_at, release) for every release in the full history, deleted ones included."""
    result = []
    for release in module.get('releases') or []:
        created = release.get('created_at')
        if not created:
            continue
        try:
            result.append((date_utils.parse_forge_timestamp(created), release))
        except ValueError:
            continue
    return sorted(result, key=lambda pair: pair[0])


def first_release_at(module: Dict[str, Any]) -> Optional[datetime]:
    """min(created_at) over ALL releases, including deleted ones (UTC). None when there are none."""
    times = release_times(module)
    return times[0][0] if times else None


def debut_version(module: Dict[str, Any]) -> Optional[str]:
    times = release_times(module)
    return str(times[0][1].get('version')) if times else None


_VERSION_RE = re.compile(r'(\d+)\.(\d+)\.(\d+)')


def version_tuple(version: Optional[str]) -> Optional[Tuple[int, int, int]]:
    match = _VERSION_RE.search(version or '')
    return tuple(int(g) for g in match.groups()) if match else None  # type: ignore[return-value]


def _requirements(module: Dict[str, Any]) -> List[Dict[str, Any]]:
    metadata = (module.get('current_release') or {}).get('metadata') or {}
    return [r for r in metadata.get('requirements') or [] if isinstance(r, dict)]


def puppet_requirement(module: Dict[str, Any], cfg: Dict[str, Any]) -> Optional[Tuple[str, str]]:
    """(requirement name, version_requirement) of the declared Puppet requirement, or None."""
    names = {n.lower() for n in cfg['eligibility']['puppet_requirement_names']}
    for requirement in _requirements(module):
        name = str(requirement.get('name', ''))
        if name.lower() in names:
            return name, str(requirement.get('version_requirement') or '')
    return None


def eligible_via(module: Dict[str, Any], cfg: Dict[str, Any]) -> Optional[str]:
    """What shows this module is ready for Puppet: 'puppet_requirement', 'validated', 'supported' or None.

    A declared requirement is checked first because it is always true of the
    current metadata. Only endorsements in waive_endorsements count as a badge.
    """
    if puppet_requirement(module, cfg):
        return 'puppet_requirement'
    endorsement = module.get('endorsement')
    if endorsement and str(endorsement).lower() in {e.lower() for e in cfg['eligibility']['waive_endorsements']}:
        return str(endorsement).lower()
    return None


def _changelog_versions(text: Optional[str]) -> List[str]:
    """Version numbers a changelog lists as headings ('## [1.2.3]', '### v1.2.3') or bold lines, in order."""
    if not text:
        return []
    found: List[str] = []
    pattern = re.compile(
        r'^[ \t]{0,3}(?:#{1,6}[ \t]*\[?(?:v|version[ \t]+|release[ \t]+)?|[*-][ \t]+\*\*\[?v?|\*\*\[?v?)'
        r'(\d+\.\d+\.\d+)',
        re.IGNORECASE | re.MULTILINE,
    )
    for match in pattern.finditer(text):
        version = match.group(1)
        if version not in found:
            found.append(version)
    return found


def _lower_than(version: str, debut: Tuple[int, int, int]) -> bool:
    parsed = version_tuple(version)
    return parsed is not None and parsed < debut


def _older_same_name(inp: ModuleInputs) -> List[Dict[str, Any]]:
    """Same-name modules whose first release is strictly earlier than this module's."""
    mine = first_release_at(inp.module)
    if mine is None:
        return []
    older = []
    for other in inp.same_name:
        theirs = first_release_at(other)
        if theirs is not None and theirs < mine:
            older.append(other)
    return older


def _pre_debut_versions(inp: ModuleInputs) -> List[str]:
    debut = version_tuple(debut_version(inp.module))
    if debut is None:
        return []
    return [v for v in _changelog_versions(inp.changelog) if _lower_than(v, debut)]


def _forge_versions(module: Dict[str, Any]) -> set:
    return {str(r.get('version')) for r in module.get('releases') or [] if r.get('version')}


def _shared_with_older(inp: ModuleInputs) -> Tuple[List[str], str]:
    """(pre-debut changelog versions that are also Forge releases of an older same-name module, that module's slug)."""
    pre = _pre_debut_versions(inp)
    best: List[str] = []
    best_slug = ''
    for other in _older_same_name(inp):
        shared = [v for v in pre if v in _forge_versions(other)]
        if len(shared) > len(best):
            best, best_slug = shared, module_slug(other)
    return best, best_slug


def _fmt_versions(versions: List[str], limit: int = 3) -> str:
    shown = ', '.join(versions[:limit])
    return shown + (f", +{len(versions) - limit} more" if len(versions) > limit else '')


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ('' if n == 1 else 's')


# ---------------------------------------------------------------------------
# Rules. Each takes (ModuleInputs, cfg) and returns a RuleResult or None.
# ---------------------------------------------------------------------------

def rule_s1(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    owner = owner_slug(inp.module)
    if owner.lower() in cfg['excluded_owners']:
        return RuleResult('S1_excluded_owner', EXCLUDE, f"owner {owner} is out of scope")
    return None


def rule_e1(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    releases = inp.module.get('releases') or []
    if not releases:
        return RuleResult('E1_all_releases_deleted', EXCLUDE, "module has no releases")
    if all(r.get('deleted_at') for r in releases):
        return RuleResult('E1_all_releases_deleted', EXCLUDE, f"all {_plural(len(releases), 'release')} deleted")
    return None


def rule_e2(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    deprecated_at = inp.module.get('deprecated_at')
    if deprecated_at:
        return RuleResult('E2_deprecated', EXCLUDE, f"deprecated {deprecated_at}")
    return None


def rule_e3(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    if eligible_via(inp.module, cfg):
        return None
    # Evidence says how many other requirements there were, not what they were called: the only
    # thing E3 reads is whether a Puppet requirement is declared.
    others = [r for r in _requirements(inp.module) if r.get('name')]
    requirements = f"requirements list has no puppet entry ({_plural(len(others), 'other requirement')} listed)" \
        if others else "requirements list has no puppet entry (list is empty)"
    endorsement = inp.module.get('endorsement') or 'none'
    return RuleResult('E3_no_puppet_compat', EXCLUDE, f"{requirements}; endorsement {endorsement}")


def rule_q1(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    name = str(inp.module.get('name', ''))
    if re.match(cfg['patterns']['placeholder_name'], name, re.IGNORECASE):
        return RuleResult('Q1_placeholder_name', EXCLUDE, f"name '{name}' matches the placeholder pattern")
    return None


def rule_q2(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    if inp.readme is None:
        return None
    minimum = cfg['thresholds']['readme_min_chars']
    length = len(inp.readme.strip())
    if length < minimum:
        return RuleResult('Q2_readme_too_short', EXCLUDE, f"README {length} chars < {minimum}")
    return None


def rule_q3(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    if derive_source_url(inp.module) is None:
        return RuleResult('Q3_no_source', EXCLUDE,
                          "no usable https source URL (metadata.source, metadata.project_page and homepage_url "
                          "are empty or not a public https or git address)")
    return None


def rule_t1(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    me = module_slug(inp.module)
    ref_forms = {me.lower(), f"{owner_slug(inp.module)}/{inp.module.get('name', '')}".lower()}
    for other in inp.same_name:
        superseded_by = other.get('superseded_by')
        target = str(superseded_by.get('slug', '')) if isinstance(superseded_by, dict) else str(superseded_by or '')
        if target and target.lower() == me.lower():
            return RuleResult('T1_supersedes_existing', EXCLUDE, f"{module_slug(other)} is superseded_by {me}")
        deprecated_for = str(other.get('deprecated_for') or '').lower()
        if deprecated_for and any(form in deprecated_for for form in ref_forms):
            return RuleResult('T1_supersedes_existing', EXCLUDE,
                              f"{module_slug(other)} is deprecated_for {me}")
    return None


def rule_t2(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    shared, other_slug = _shared_with_older(inp)
    if shared:
        return RuleResult(
            'T2_continues_version_line', EXCLUDE,
            f"changelog shares {_plural(len(shared), 'version')} ({_fmt_versions(shared)}) with {other_slug}",
        )
    return None


_LINK_RE = re.compile(r'\[[^\]\n]+\]\([^)\s]+\)')
_FORGE_REF_RE = re.compile(r'forge\.puppet\.com/(?:modules/)?[\w-]+/[\w-]+', re.IGNORECASE)


def _phrase_regex(cfg: Dict[str, Any]) -> re.Pattern:
    phrases = [re.escape(p).replace(r'\ ', r'\s+') for p in cfg['patterns']['fork_phrases']]
    return re.compile(r'\b(?:' + '|'.join(phrases) + r')\b', re.IGNORECASE)


def fork_phrase_matches(readme: Optional[str], cfg: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Return (linked, unlinked) fork-phrase hits in a README.

    A hit is "linked" when a Markdown link or a Forge owner/name reference follows
    within fork_phrase_link_window_chars, in the same paragraph. Everything else
    is "unlinked", which only ever produces the W3 signal. Word boundaries keep
    'removed from' from matching.
    """
    if not readme:
        return [], []
    window = cfg['thresholds']['fork_phrase_link_window_chars']
    linked, unlinked = [], []
    for match in _phrase_regex(cfg).finditer(readme):
        following = readme[match.end():match.end() + window]
        following = re.split(r'\n\s*\n', following, maxsplit=1)[0]  # stay inside the paragraph
        snippet = ' '.join(readme[match.start():match.end() + window].split())
        if _LINK_RE.search(following) or _FORGE_REF_RE.search(following):
            linked.append(snippet)
        else:
            unlinked.append(snippet)
    return linked, unlinked


def rule_t3(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    linked, _ = fork_phrase_matches(inp.readme, cfg)
    if linked:
        return RuleResult('T3_declared_fork', EXCLUDE, f"README says: \"{linked[0]}\"")
    return None


def _debut_major(inp: ModuleInputs) -> Optional[int]:
    parsed = version_tuple(debut_version(inp.module))
    return parsed[0] if parsed else None


def rule_t4(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    major = _debut_major(inp)
    threshold = cfg['thresholds']['mature_debut_major']
    if major is None or major < threshold:
        return None
    older = _older_same_name(inp)
    pre = _pre_debut_versions(inp)
    if not older and not pre:
        return None
    parts = []
    if older:
        first_older = sorted(older, key=lambda m: first_release_at(m))[0]
        parts.append(f"{_plural(len(older), 'older same-name module')} "
                     f"(oldest {module_slug(first_older)} {first_release_at(first_older):%Y})")
    if pre:
        parts.append(f"changelog lists {_plural(len(pre), 'pre-debut version')} ({_fmt_versions(pre)})")
    return RuleResult('T4_mature_debut', EXCLUDE, f"debut major {major}; " + "; ".join(parts))


# Signals ---------------------------------------------------------------

def signal_w1(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    older = _older_same_name(inp)
    if older:
        owners = sorted({owner_slug(m) for m in older})
        return RuleResult('W1_same_name_exists', SIGNAL,
                          f"{_plural(len(older), 'older module')} named '{inp.module.get('name')}' "
                          f"({', '.join(owners[:4])}{', ...' if len(owners) > 4 else ''})")
    return None


def signal_w2(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    pre = _pre_debut_versions(inp)
    if pre and not _shared_with_older(inp)[0]:
        return RuleResult('W2_pre_forge_history', SIGNAL,
                          f"changelog lists {_plural(len(pre), 'version')} older than the debut "
                          f"({_fmt_versions(pre)}) with no Forge overlap")
    return None


def signal_w3(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    linked, unlinked = fork_phrase_matches(inp.readme, cfg)
    if unlinked and not linked:
        return RuleResult('W3_fork_phrase_unlinked', SIGNAL, f"README says: \"{unlinked[0]}\" (no nearby link)")
    return None


def signal_w4(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    major = _debut_major(inp)
    if major is not None and major >= cfg['thresholds']['mature_debut_major'] \
            and not _older_same_name(inp) and not _pre_debut_versions(inp):
        return RuleResult('W4_major_debut_alone', SIGNAL,
                          f"debut version {debut_version(inp.module)} with no corroborating signal")
    return None


def signal_w5(inp: ModuleInputs, cfg: Dict[str, Any]) -> Optional[RuleResult]:
    if not inp.user or not inp.window:
        return None
    created = inp.user.get('created_at')
    if not created:
        return None
    try:
        created_date = date_utils.parse_forge_timestamp(str(created)).date()
    except ValueError:
        return None
    start, end = inp.window
    if start <= created_date <= end:
        return RuleResult('W5_new_account', SIGNAL, f"owner account created {created_date.isoformat()}")
    return None


RuleFunc = Callable[[ModuleInputs, Dict[str, Any]], Optional[RuleResult]]

LISTING_RULES: List[Tuple[str, RuleFunc]] = [
    ('S1_excluded_owner', rule_s1),
    ('E1_all_releases_deleted', rule_e1),
    ('E2_deprecated', rule_e2),
    ('E3_no_puppet_compat', rule_e3),
    ('Q1_placeholder_name', rule_q1),
    ('Q3_no_source', rule_q3),
]
CONTENT_RULES: List[Tuple[str, RuleFunc]] = [
    ('Q2_readme_too_short', rule_q2),
    ('T1_supersedes_existing', rule_t1),
    ('T2_continues_version_line', rule_t2),
    ('T3_declared_fork', rule_t3),
    ('T4_mature_debut', rule_t4),
]
SIGNAL_RULES: List[Tuple[str, RuleFunc]] = [
    ('W1_same_name_exists', signal_w1),
    ('W2_pre_forge_history', signal_w2),
    ('W3_fork_phrase_unlinked', signal_w3),
    ('W4_major_debut_alone', signal_w4),
    ('W5_new_account', signal_w5),
]


def _run(rules: Iterable[Tuple[str, RuleFunc]], inp: ModuleInputs, cfg: Dict[str, Any]) -> List[RuleResult]:
    results = []
    for rule_id, func in rules:
        if not rule_enabled(cfg, rule_id):
            continue
        result = func(inp, cfg)
        if result is not None:
            results.append(result)
    return results


def evaluate_listing(inp: ModuleInputs, cfg: Dict[str, Any]) -> List[RuleResult]:
    """Run the rules that need only the listing payload. Returns the 'exclude' hits."""
    return _run(LISTING_RULES, inp, cfg)


def evaluate_content(inp: ModuleInputs, cfg: Dict[str, Any]) -> Tuple[List[RuleResult], List[RuleResult]]:
    """Run the rules that need README, changelog and same-name modules: (exclude hits, signals)."""
    return _run(CONTENT_RULES, inp, cfg), _run(SIGNAL_RULES, inp, cfg)


@dataclass
class Evaluation:
    hits: List[RuleResult]
    signals: List[RuleResult]

    @property
    def excluded(self) -> bool:
        return bool(self.hits)


def evaluate(inp: ModuleInputs, cfg: Dict[str, Any]) -> Evaluation:
    """Run every rule. Used when all inputs are available (tests, --check-labels)."""
    listing_hits = evaluate_listing(inp, cfg)
    content_hits, signals = evaluate_content(inp, cfg)
    return Evaluation(listing_hits + content_hits, signals)


# ---------------------------------------------------------------------------
# Overrides
# ---------------------------------------------------------------------------

def _override_lookup(cfg: Dict[str, Any], key: str) -> Dict[str, str]:
    return {entry['slug'].lower(): entry['reason'] for entry in cfg.get(key, [])}


def decide(slug: str, hits: List[RuleResult], cfg: Dict[str, Any]) -> Tuple[str, Optional[Dict[str, Any]]]:
    """Return (decision, override) for a module.

    force_exclude always wins. force_include rescues a module the rules
    excluded, except one excluded for scope (S1). An override is returned only
    when it changed the outcome, so the filter report lists overrides that are
    actually in effect.
    """
    key = slug.lower()
    force_exclude = _override_lookup(cfg, 'force_exclude')
    force_include = _override_lookup(cfg, 'force_include')

    if key in force_exclude:
        return 'exclude', {'type': 'force_exclude', 'reason': force_exclude[key],
                           'overridden_rules': [h.rule for h in hits]}
    if hits and key in force_include and not any(h.rule == 'S1_excluded_owner' for h in hits):
        return 'include', {'type': 'force_include', 'reason': force_include[key],
                           'overridden_rules': [h.rule for h in hits]}
    return ('exclude' if hits else 'include'), None


# ---------------------------------------------------------------------------
# Ground-truth labels
# ---------------------------------------------------------------------------

LABEL_VALUES = ('include', 'exclude')


def normalize_labels(raw: Any) -> Dict[str, Dict[str, Any]]:
    """Validate a labels mapping (slug -> {expected, reason, labelled}). Raises ConfigError."""
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ConfigError("labels file must be a mapping of slug -> {expected, reason, labelled}")
    labels = {}
    for slug, entry in raw.items():
        if not isinstance(entry, dict) or entry.get('expected') not in LABEL_VALUES:
            raise ConfigError(f"label {slug!r}: 'expected' must be one of {', '.join(LABEL_VALUES)}")
        labels[str(slug)] = dict(entry)
    return labels


def load_labels(path: Path) -> Dict[str, Dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        return {}
    with open(path, 'r', encoding='utf-8') as f:
        return normalize_labels(yaml.safe_load(f))


def check_labels(
    labels: Dict[str, Dict[str, Any]],
    decisions: Dict[str, Optional[Tuple[str, List[RuleResult]]]],
) -> List[Dict[str, Any]]:
    """Compare labelled expectations with rule-engine decisions.

    `decisions` maps slug -> (decision, hits) from the rules alone (no overrides),
    or None when the module couldn't be evaluated. Only slugs present in `decisions`
    are checked. Returns one dict per disagreement.
    """
    disagreements = []
    by_key = {slug.lower(): outcome for slug, outcome in decisions.items()}   # Forge slugs can carry capitals
    for slug, label in labels.items():
        if slug.lower() not in by_key:
            continue
        outcome = by_key[slug.lower()]
        if outcome is None:
            disagreements.append({'slug': slug, 'expected': label['expected'], 'actual': 'unknown',
                                  'rules': [], 'reason': label.get('reason', '')})
            continue
        actual, hits = outcome
        if actual != label['expected']:
            disagreements.append({'slug': slug, 'expected': label['expected'], 'actual': actual,
                                  'rules': [h.rule for h in hits], 'reason': label.get('reason', '')})
    return disagreements

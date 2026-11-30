"""Sanitizers for untrusted Forge metadata that ends up in the published post.

Anyone can publish a module that passes the filters, so everything copied from
Forge metadata into the post (source URL, display name, operating systems,
version ranges, versions) is attacker-controlled text that is published as
Markdown under the operator's name. These helpers either normalise a value to
something safe, or return None or a fallback so the value is left out.

Both new_modules_discover.py (when it builds records) and new_modules_generate.py
(which re-checks, because the discovery JSON can be hand-edited) use them. Pure
functions, no network.
"""

import re
from typing import Any, Optional
from urllib.parse import urlsplit

_IDENTIFIER_RE = re.compile(r'^[A-Za-z0-9_-]+$')
_HOST_RE = re.compile(r'^[A-Za-z0-9.-]+(?::\d{1,5})?$')
# whitespace, control characters, and anything that could end a link target, open a tag, or start another link
_URL_FORBIDDEN_RE = re.compile(r'[\s\x00-\x1f\x7f()<>\[\]{}"\'`\\|]')
_OS_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9 ._+-]{0,39}$')
_VERSION_RE = re.compile(r'^[0-9A-Za-z.+-]{1,64}$')
# No '*' or '~': in Markdown they start emphasis or strikethrough, so a range holding one is left out.
_VERSION_RANGE_RE = re.compile(r'^[0-9A-Za-z.,\s<>=^|+-]{1,80}$')
_HTML_START = r'<[A-Za-z/!?]'
# What a renderer treats as the start of a raw tag: Redcarpet accepts a digit after '<' or '</' too.
# (safe_version_requirement keeps the letter-only rule above and spaces a '<' before a digit instead, so '<9.0.0' survives.)
_HTML_TAG_START = r'<[A-Za-z0-9/!?]'
_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f  ]+')
_MARKDOWN_SPECIAL_RE = re.compile(r'([\\\[\]()<>*_`{}&|!#~])')

MAX_URL_LENGTH = 300
MAX_AUTHOR_LENGTH = 80


def valid_identifier(text: Any) -> bool:
    """True for a Forge owner or module name: letters, digits, underscore and hyphen only."""
    return bool(_IDENTIFIER_RE.match(str(text or '')))


def safe_url(value: Any) -> Optional[str]:
    """An http(s) URL that is safe inside a Markdown link target, else None.

    Needs scheme http or https and a plain host (no userinfo), and rejects whitespace,
    control characters and any of ()<>[]{}"'`\\| so the URL can't end the link early,
    start a new one, or open an HTML tag.
    """
    text = str(value or '').strip()
    if not text or len(text) > MAX_URL_LENGTH or _URL_FORBIDDEN_RE.search(text):
        return None
    try:
        parts = urlsplit(text)
    except ValueError:
        return None
    if parts.scheme.lower() not in ('http', 'https') or not _HOST_RE.match(parts.netloc or ''):
        return None
    return text


_SCP_RE = re.compile(r'^(?:[A-Za-z0-9._-]+@)?(?P<host>[A-Za-z0-9.-]+):(?P<path>[A-Za-z0-9._~-][A-Za-z0-9._~/-]*)$')
_GIT_SCHEMES = ('ssh', 'git', 'git+ssh', 'ssh+git', 'git+https', 'git+http')


def _source_candidate(value: Any) -> Optional[str]:
    """One declared address as a safe http(s) URL: SSH, git:// and git+https forms converted, .git and '/' stripped."""
    text = str(value or '').strip()
    if not text:
        return None
    if '://' in text:
        try:
            parts = urlsplit(text)
            scheme, host, path = parts.scheme.lower(), parts.hostname, parts.path
        except ValueError:
            return None
        if scheme in ('http', 'https'):
            url = text
        elif scheme in _GIT_SCHEMES and host:                 # credentials and any port are dropped
            url = f'https://{host}{path}'
        else:
            return None
    else:
        match = _SCP_RE.match(text)                           # git@host:owner/repo.git
        if not match or '.' not in match.group('host') or match.group('path')[0] == '/':
            return None
        url = f"https://{match.group('host')}/{match.group('path')}"
    url = url.rstrip('/')
    if url.endswith('.git'):
        url = url[:-len('.git')].rstrip('/')
    return safe_url(url)


def derive_source_url(module: Any) -> Optional[str]:
    """The https source URL the post links for a Forge module record, or None when none can be derived.

    Tries metadata.source, then metadata.project_page, then the module's homepage_url. An https URL passes
    through; an SSH, scp-style (git@host:owner/repo), ssh://, git:// or git+https address becomes
    https://host/owner/repo. A trailing '.git' and '/' are removed and the result must pass safe_url.
    An http URL is used only when no candidate gives https. Discovery's source_url and rule Q4's request use
    this one function, so the link in the post is the URL that was checked.
    """
    module = module if isinstance(module, dict) else {}
    current = module.get('current_release')
    metadata = (current.get('metadata') if isinstance(current, dict) else None) or {}
    if not isinstance(metadata, dict):
        metadata = {}
    found = [url for url in (_source_candidate(v) for v in (
        metadata.get('source'), metadata.get('project_page'), module.get('homepage_url'))) if url]
    https = [url for url in found if url.lower().startswith('https://')]
    return (https or found or [None])[0]


def safe_author_name(name: Any, username: str) -> str:
    """A display name cleaned of control characters, or the username when nothing usable is left.

    A name that carries a URL falls back to the username too: a display name has no business
    being a link. Markdown escaping is a separate step (md_escape), applied when filling.
    """
    cleaned = ' '.join(_CONTROL_RE.sub(' ', str(name or '')).split())[:MAX_AUTHOR_LENGTH].strip()
    if (not cleaned or '://' in cleaned or '@' in cleaned
            or re.search(r'\bwww\.', cleaned, re.IGNORECASE)):          # an email address would autolink
        return username
    return cleaned


def md_escape(text: Any) -> str:
    """Backslash-escape Markdown and HTML metacharacters, and flatten newlines to spaces.

    Spaces, accents, hyphens and apostrophes pass through, so ordinary names stay readable.
    """
    flat = ' '.join(_CONTROL_RE.sub(' ', str(text or '')).split())
    # dev.to's Liquid ignores backslash escapes, so a name holding '{%' or '%}' would break the post.
    # Remove the markers until none are left (removing one can expose another).
    while '{%' in flat or '%}' in flat:
        flat = ' '.join(flat.replace('{%', '').replace('%}', '').split())
    return _MARKDOWN_SPECIAL_RE.sub(r'\\\1', flat)


def safe_os_name(name: Any) -> Optional[str]:
    """An operating-system name made only of letters, digits, spaces and . _ + -, else None."""
    text = str(name or '').strip()
    return text if _OS_RE.match(text) else None


def safe_version(version: Any) -> Optional[str]:
    """A release version made only of letters, digits and . + -, else None."""
    text = str(version or '').strip()
    return text if _VERSION_RE.match(text) else None


def safe_version_requirement(value: Any) -> Optional[str]:
    """A version range such as '>= 7.0.0 < 9.0.0', else None.

    Only letters, digits, whitespace and . , < > = ^ | + - are allowed (no '*' or '~', which are Markdown
    emphasis marks), and a '<' may not start an HTML tag, so a range can never carry a link or markup.
    """
    text = ' '.join(str(value or '').split())
    # '<9.0.0' is legal Forge metadata, but a renderer reads '<9' as the start of a tag; '< 9.0.0' reads the same
    # and starts none. So the stored and emitted range is always the spaced form ('<=9' and '<a' need no change).
    text = re.sub(r'<(?=[0-9])', '< ', text)
    if not _VERSION_RANGE_RE.match(text) or re.search(_HTML_START, text):
        return None
    return text


def has_html_tag(text: str) -> bool:
    """True when `text` has something that starts a raw HTML tag.

    A '<' is escaped, and so doesn't count, only when an ODD number of backslashes precede it:
    a doubled backslash is itself an escaped backslash and leaves the '<' live.
    """
    for match in re.finditer(_HTML_TAG_START, text):
        backslashes = 0
        while match.start() - backslashes - 1 >= 0 and text[match.start() - backslashes - 1] == '\\':
            backslashes += 1
        if backslashes % 2 == 0:
            return True
    return False

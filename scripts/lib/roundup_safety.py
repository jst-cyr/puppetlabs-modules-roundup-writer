"""Sanitiser and post checker for the puppetlabs Modules Roundup.

Everything the roundup copies into the post from outside the repo is untrusted text:
changelog bullets (written by whoever merged a PR), external-docs text, and the highlights
YAML (written by an LLM that has read those changelogs). The post is published on dev.to,
which runs Liquid over the raw text first and then renders it with Redcarpet, where raw
HTML passes through, `[text] (url)` with a space still links, and a bare URL autolinks.

Two entry points, both pure (no network):

  sanitize_text(text)   -> text that is safe to interpolate into the post, on one line
  check_markdown(post)  -> a list of problems found in a finished post (empty when clean)

Design rule: never mirror the renderer's parsing. Every time this code decided what the
renderer would see (which `]` closes a link, which backslash escapes what) a mismatch was
another bypass. So the sanitiser removes the author's link syntax at the source:

* Every `[` and `]` in untrusted text is backslash-escaped (any backslash run right before
  one is dropped first, so escape pairing can't matter), and a `(` that follows a `]` is
  escaped too. No author-controlled link, image or reference survives.
* The only live links are re-created by this code, from a (label, target) pair found by a
  conservative regex, with a plain label and a target that matches one of a few exact shapes
  (a GitHub PR or issue, a GitHub profile, a Forge module page, a help.puppet.com page: the
  credits the pipeline adds itself, and the pages it links to). Anything else is reduced to
  its label text.
* `://`, `www.` and `user@host` are broken with an HTML entity so nothing autolinks; Liquid
  markers are removed; a `<` that starts a tag is escaped; images are removed.

The checker is the independent backstop and doesn't depend on bracket matching either: it
flags every `]` followed by optional whitespace and `(` unless it belongs to a link of exactly
the allowed shape, every `![`, and the rest of the list in check_markdown.
"""

import re
import sys
import unicodedata
from typing import Iterable, List

# Kept for messages and documentation; the real rule is the exact shapes in _ALLOWED_TARGET_RE.
ALLOWED_LINK_HOSTS = ('github.com', 'forge.puppet.com', 'help.puppet.com')

# A longer field is cut (with a warning), which also bounds the work done on hostile input.
MAX_FIELD_CHARS = 5000

_NAME = r'[A-Za-z0-9_.-]{1,100}'
_ALLOWED_TARGET_RE = re.compile(
    rf'https://github\.com/{_NAME}/{_NAME}/(?:pull|issues)/\d{{1,10}}'                # a PR or issue (credits)
    r'|https://github\.com/[A-Za-z0-9_-]{1,39}'                                       # a profile (author credits)
    r'|https://forge\.puppet\.com/?'                                                  # the Forge home page
    r'|https://forge\.puppet\.com/modules/[A-Za-z0-9_-]{1,64}/[A-Za-z0-9_-]{1,64}'    # a module page
    r'(?:/(?:releases(?:/[0-9A-Za-z.+-]{1,64})?|readme|changelog|reference|dependencies|scores))?'
    r'(?:#[A-Za-z0-9._-]{1,80})?'
    r'|https://help\.puppet\.com/[A-Za-z0-9_./-]{1,200}(?:#[A-Za-z0-9._-]{1,80})?',   # a docs page
    re.ASCII)
# URLs the pipeline itself puts in every post (the AI Disclosure's project link).
PIPELINE_OWN_URLS = ('https://github.com/jst-cyr/puppetlabs-modules-roundup-writer',)

_LIQUID_MARKERS = ('{%', '%}', '{{', '}}')
# What a renderer treats as the start of a raw tag. Redcarpet accepts a digit after '<' or '</' too, and then copies
# everything up to the next '>' verbatim, so the sanitiser escapes EVERY '<' and the checker flags all of these.
_TAG_START_RE = re.compile(r'<[A-Za-z0-9/!?]')
_LT_RE = re.compile(r'<')
_URL_RUN = r'[^\s\x00-\x1f\x7f()<>\[\]{}"\'`\\|]*'
# Redcarpet looks back over letters only to find a scheme, so `1https://` and `x_https://` autolink.
# Group 2 sits in a lookahead (nothing past '://' is consumed), so a second URL inside the first is matched on its own.
_BARE_URL_RE = re.compile(r'([A-Za-z]*)://(?=(' + _URL_RUN + r'))')
# Redcarpet autolinks `www.` after any punctuation; only a letter or digit before it stops that.
_WWW_RE = re.compile(r'(?<![A-Za-z0-9])www\.', re.IGNORECASE)
_EMAIL_AT_RE = re.compile(r'(?<=[A-Za-z0-9._%+-])@(?=[A-Za-z0-9])')
_REF_DEF_RE = re.compile(r'^\s{0,3}\[[^\]]+\]:\s*\S')
_TRAILING_PUNCT = ".,;:!?)]}'\"*_"
_ODD_CATEGORIES = ('Cc', 'Cf', 'Zl', 'Zp', 'Cs')

# Sanitiser: cosmetic reductions (the escape pass afterwards is what makes the result safe).
_IMAGE_RE = re.compile(r'!\[[^\[\]]*\]\s*(?:\((?:[^()]|\([^()]*\))*\)|\[[^\[\]]*\])?')
_LINK_RE = re.compile(r'\[([^\[\]]*)\]\s*\(((?:[^()]|\([^()]*\))*)\)')
_KEPT_LABEL_RE = re.compile(r"[A-Za-z0-9 _.#:,'+-]{1,80}")
_SENTINEL = '\x00'

# Checker: a link of this exact outline (no nested brackets, no backslash, no title, no whitespace).
_CHECK_LINK_RE = re.compile(r'\[([^\[\]\\]{0,300})\]\(([^()\s]{1,300})\)')
_CLOSE_THEN_PAREN_RE = re.compile(r'\]\s*\(')


# ---------------------------------------------------------------------------
# Link targets
# ---------------------------------------------------------------------------

def is_allowed_link_target(url: str, allowed_urls: Iterable[str] = ()) -> bool:
    """True when `url` has exactly one of the allowed shapes, or is listed verbatim in `allowed_urls`.

    Allowed: https://github.com/{owner}/{repo}/(pull|issues)/N, https://github.com/{login},
    https://forge.puppet.com and its module pages, https://help.puppet.com/{path}, and the
    pipeline's own project link. Nothing else on those hosts (no releases/download, no oauth
    paths, no query strings, no userinfo, no port, no look-alike host).
    """
    text = str(url or '')
    if text in PIPELINE_OWN_URLS or (text and text in set(allowed_urls)):
        return True
    return len(text) <= 300 and _ALLOWED_TARGET_RE.fullmatch(text) is not None


def _bare_url_candidate(match: 're.Match') -> str:
    """The URL a _BARE_URL_RE match stands for, without trailing prose punctuation."""
    return (match.group(1) + '://' + match.group(2)).rstrip(_TRAILING_PUNCT)


# ---------------------------------------------------------------------------
# Sanitiser
# ---------------------------------------------------------------------------

def _strip_odd_chars(text: str) -> str:
    out = []
    for char in text:
        category = unicodedata.category(char)
        if char in '\n\t\r' or category in ('Cc', 'Zl', 'Zp'):
            out.append(' ')
        elif category in ('Cf', 'Cs'):
            continue
        else:
            out.append(char)
    return ' '.join(''.join(out).split())


def _strip_liquid(text: str) -> str:
    """Remove {% %} {{ }} until none remain (removing one pair can expose another).

    dev.to's Liquid ignores backslash escapes and runs before Markdown, so this is plain
    substring removal, also inside code spans.
    """
    while any(marker in text for marker in _LIQUID_MARKERS):
        for marker in _LIQUID_MARKERS:
            text = text.replace(marker, '')
    return text


def _first_unescaped(pattern: 're.Pattern', text: str):
    """The first match of `pattern` (which starts with '<') with an EVEN number of backslashes before it.

    An odd run escapes the '<' (the sanitiser always writes exactly one); an even run leaves it live.
    """
    for match in pattern.finditer(text):
        backslashes = 0
        while match.start() - backslashes - 1 >= 0 and text[match.start() - backslashes - 1] == '\\':
            backslashes += 1
        if backslashes % 2 == 0:
            return match
    return None


def _unwrap_code_spans_holding_tags(text: str) -> str:
    """Drop the backticks around a code span whose content has an unescaped '<'.

    The '<' is then escaped like any other, so the reader still sees the text (just not in
    monospace). Nothing depends on this agreeing with the renderer about where a span ends:
    it only ever removes backticks.
    """
    out = []
    i = 0
    n = len(text)
    while i < n:
        char = text[i]
        if char == '\\':
            out.append(text[i:i + 2])
            i += 2
            continue
        if char == '`':
            run = 1
            while i + run < n and text[i + run] == '`':
                run += 1
            closer = text.find('`' * run, i + run)
            if closer < 0:
                out.append(text[i:i + run])
                i += run
                continue
            content = text[i + run:closer]
            span_end = closer + run
            out.append(content if _first_unescaped(_LT_RE, content) else text[i:span_end])
            i = span_end
            continue
        out.append(char)
        i += 1
    return ''.join(out)


def _escape_structure(text: str) -> str:
    """Escape every bracket, the '(' after a ']', and EVERY '<' (a renderer also starts a tag at '<1'); protect kept-link placeholders.

    A run of backslashes right before one of those characters is dropped first, so the result
    never depends on how a renderer pairs backslashes. A '!' right before a kept link gets a
    space, so the link can't become an image.
    """
    out: List[str] = []
    i = 0
    n = len(text)
    after_close = False                     # the last non-space thing written was an escaped ']'
    while i < n:
        char = text[i]
        if char == '\\':
            j = i
            while j < n and text[j] == '\\':
                j += 1
            following = text[j] if j < n else ''
            if following in ('[', ']', '<', _SENTINEL) or (following == '(' and after_close):
                i = j
                continue
            out.append(text[i:j])
            after_close = False
            i = j
            continue
        if char == _SENTINEL:
            end = text.index(_SENTINEL, i + 1)
            if out and out[-1] == '!':
                out.append(' ')
            out.append(text[i:end + 1])
            after_close = False
            i = end + 1
            continue
        if char == '[':
            out.append('\\[')
            after_close = False
        elif char == ']':
            out.append('\\]')
            after_close = True
        elif char == '(' and after_close:
            out.append('\\(')
            after_close = False
        elif char == '<':
            out.append('\\<')
            after_close = False
        else:
            out.append(char)
            if not char.isspace():
                after_close = False
        i += 1
    return ''.join(out)


def sanitize_text(value) -> str:
    """Make untrusted text safe to place in the roundup post, on a single line.

    Idempotent: sanitising already-sanitised text changes nothing, so it is safe to apply
    again to a line assembled from sanitised pieces. A field longer than MAX_FIELD_CHARS is cut.
    """
    text = '' if value is None else str(value)
    if len(text) > MAX_FIELD_CHARS:
        print(f"WARNING: a text field of {len(text)} characters was cut to {MAX_FIELD_CHARS}", file=sys.stderr)
        text = text[:MAX_FIELD_CHARS]
    text = _strip_odd_chars(text)
    text = _strip_liquid(text)
    text = _unwrap_code_spans_holding_tags(text)
    text = _IMAGE_RE.sub('', text)

    kept: List[str] = []

    def reduce_link(match: 're.Match') -> str:
        label, target = match.group(1), match.group(2)
        plain = f"[{label}]({target})" == match.group(0)       # no whitespace between ']' and '('
        if (plain and _KEPT_LABEL_RE.fullmatch(label) and not _WWW_RE.search(label)
                and is_allowed_link_target(target)):
            kept.append(f"[{label}]({target})")                # rebuilt from the validated pair
            return f"{_SENTINEL}{len(kept) - 1}{_SENTINEL}"
        return label                                           # any other link: keep the readable text only

    text = _LINK_RE.sub(reduce_link, text)
    text = _strip_liquid(text)
    text = _escape_structure(text)
    text = _BARE_URL_RE.sub(lambda m: f"{m.group(1)}&#58;//", text)
    text = _WWW_RE.sub(lambda m: f"{m.group(0)[:3]}&#46;", text)
    text = _EMAIL_AT_RE.sub('&#64;', text)
    text = re.sub(f"{_SENTINEL}(\\d+){_SENTINEL}", lambda m: kept[int(m.group(1))], text)
    text = ' '.join(_strip_liquid(text).split())
    if _line_problems(text):
        # Should be unreachable; if a pathological input ever gets here, drop the markup outright.
        text = re.sub(r'[<>\[\]{}!`@&]|://|(?i:www\.)', ' ', text)
        text = ' '.join(text.split())
    return text


# ---------------------------------------------------------------------------
# Checker
# ---------------------------------------------------------------------------

def _snippet(line: str, index: int) -> str:
    return line[max(0, index - 15):index + 45].replace('\n', ' ')


def _line_problems(line: str, allowed_urls: Iterable[str] = ()) -> List[str]:
    """Problems in a single line of Markdown (no line number in the messages)."""
    problems: List[str] = []

    for char in line:
        if char != '\t' and unicodedata.category(char) in _ODD_CATEGORIES:
            problems.append(f"control or invisible character U+{ord(char):04X}")
            break

    for marker in _LIQUID_MARKERS:
        if marker in line:
            problems.append(f"Liquid marker {marker!r}: {_snippet(line, line.index(marker))!r}")
    match = _first_unescaped(_TAG_START_RE, line)      # '<' + letter, digit, '/', '!' or '?', not escaped by an odd run
    if match:
        kind = 'HTML comment' if line.startswith('<!--', match.start()) else 'raw HTML tag'
        problems.append(f"{kind}: {_snippet(line, match.start())!r}")

    # Redcarpet decides "image" from the previous character alone, so an escaped '!' still makes one.
    bang = line.find('![')
    if bang >= 0:
        problems.append(f"image: {_snippet(line, bang)!r}")

    # Links: judge only links of the exact outline [label](target); anything else with ']' then '(' is flagged
    # without trying to work out which bracket closes what.
    masked: List[str] = []
    last = 0
    for match in _CHECK_LINK_RE.finditer(line):
        if not is_allowed_link_target(match.group(2), allowed_urls):
            problems.append(f"link target outside the allowed shapes (GitHub PR, issue or profile; Forge module page; "
                            f"help.puppet.com page; https only): {match.group(2)[:80]!r}")
        masked.append(line[last:match.start()])
        masked.append('\x01' * (match.end() - match.start()))
        last = match.end()
    masked.append(line[last:])
    rest = ''.join(masked)
    close = _CLOSE_THEN_PAREN_RE.search(rest)
    if close:
        problems.append(f"unverifiable link syntax (a ']' followed by '(', possibly after whitespace, that is not a "
                        f"plain [label](allowed-target) link): {_snippet(rest, close.start())!r}")

    for match in _BARE_URL_RE.finditer(rest):
        if not is_allowed_link_target(_bare_url_candidate(match), allowed_urls):
            problems.append(f"bare URL outside the allowed shapes (it would autolink): {_bare_url_candidate(match)[:80]!r}")
    for match in _WWW_RE.finditer(rest):
        problems.append(f"bare www address (it would autolink): {_snippet(rest, match.start())!r}")
    email = _EMAIL_AT_RE.search(rest)
    if email:
        problems.append(f"email address (it would autolink): {_snippet(rest, email.start())!r}")
    if _REF_DEF_RE.match(line):
        problems.append(f"reference-style link definition: {line[:60]!r}")

    seen = set()
    unique = []
    for problem in problems:
        if problem not in seen:
            seen.add(problem)
            unique.append(problem)
    return unique


def check_markdown(markdown: str, allowed_urls: Iterable[str] = ()) -> List[str]:
    """Every injection-style problem in a finished post, as 'line N: ...' messages. Empty when clean.

    Flags: Liquid markers, raw HTML tags and comments, any `![`, any `]` followed by `(` (after
    optional whitespace) that is not part of a plain link to an allowed target, link targets and
    bare URLs outside the allowed shapes, bare www addresses, email addresses, reference-style
    link definitions, and control or invisible characters. A '<' that is backslash-escaped is
    fine. Best-effort and deliberately conservative: it is not a renderer. `allowed_urls` are
    extra exact URLs a person added by hand.
    """
    allowed = tuple(allowed_urls)
    problems: List[str] = []
    for number, line in enumerate(markdown.split('\n'), 1):
        for problem in _line_problems(line.rstrip('\r'), allowed):
            problems.append(f"line {number}: {problem}")
    return problems

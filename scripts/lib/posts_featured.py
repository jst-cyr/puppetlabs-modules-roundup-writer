"""Works out which modules earlier "New Modules on Puppet Forge" posts already featured.

The set is derived from the published posts themselves (posts/ is tracked
output), the same pattern as posts_attribution_cache, so there is no separate
state file to forget to commit. Catch-up uses it to feature a module at most
once, and the generator's --validate uses it to reject a post that repeats one.

Only module LINKS count: a link to forge.puppet.com/modules/{owner}/{name} in a
Markdown link target or autolink. A prose mention of a module doesn't, and
neither does a link to an owner's namespace page (forge.puppet.com/modules/{owner}).
Spotlights, catch-up entries and ordinary module blocks all carry such a link.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Set, Union

POST_GLOB = "*New Modules on Puppet Forge.md"

# A module link: the URL sits in a Markdown link target "](...)" or an autolink "<...>".
_MODULE_LINK_RE = re.compile(
    r'(?:\]\(|<)\s*https?://forge\.puppet\.com/modules/([A-Za-z0-9_-]+)/([A-Za-z0-9_-]+)',
)
_COMMENT_RE = re.compile(r'<!--.*?-->', re.DOTALL)


def extract_module_slugs(text: str) -> List[str]:
    """Return '{owner}-{name}' slugs for every module link in `text`, in order, de-duplicated.

    HTML comments are ignored, since the generator strips them from published posts
    and a link left in one isn't a promotion.
    """
    seen: List[str] = []
    for owner, name in _MODULE_LINK_RE.findall(_COMMENT_RE.sub('', text)):
        slug = f"{owner}-{name}".lower()
        if slug not in seen:
            seen.append(slug)
    return seen


def _same_file(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return a.name == b.name


def build_featured_index(
    posts_dir: Optional[Union[Path, str]] = None,
    exclude_post: Optional[Union[Path, str]] = None,
) -> Dict[str, List[str]]:
    """Return {slug: [post file names that feature it]} for every earlier new-modules post.

    `exclude_post` is ignored entirely. Pass the post being generated so that
    re-running a month gives the same result. Returns {} if posts_dir doesn't exist.
    """
    posts_dir = Path(posts_dir) if posts_dir else Path("posts")
    exclude = Path(exclude_post) if exclude_post else None
    index: Dict[str, List[str]] = {}
    if not posts_dir.exists():
        return index

    for post in sorted(posts_dir.glob(POST_GLOB)):
        if exclude is not None and _same_file(post, exclude):
            continue
        text = post.read_text(encoding="utf-8")
        for slug in extract_module_slugs(text):
            index.setdefault(slug, []).append(post.name)
    return index


def build_featured_set(
    posts_dir: Optional[Union[Path, str]] = None,
    exclude_post: Optional[Union[Path, str]] = None,
) -> Set[str]:
    """Return the '{owner}-{name}' slugs already featured in earlier new-modules posts.

    Reads posts_dir/*New Modules on Puppet Forge.md and ignores `exclude_post`.
    No network calls.
    """
    return set(build_featured_index(posts_dir, exclude_post))

"""GitHub-handle attribution and Perforce/community classification.

Extracted from 05_count_contributions.py so the same regex and classification
logic can be applied per-bullet (report_module_releases.py) as well as
per-post (05_count_contributions.py).

"perforce" means the person is an employee of Perforce Puppet, as recorded by
hand in config/perforce_contributors.yaml. "community" means a contributor not
known to work there. "bot" is an automation account, which is neither. A handle
in no list is "unknown" (a to-do for the curator). GitHub handles are
case-insensitive, so every lookup is too.
"""

import re
from pathlib import Path
from typing import Tuple

import yaml

# Matches a markdown link whose URL is exactly a GitHub profile, e.g.
# "[jcpunk](https://github.com/jcpunk)". Callers should additionally check
# that the link text and URL segment match (see 05_count_contributions.py's
# `count_contributions`) to avoid treating an unrelated link as attribution.
ATTRIBUTION_RE = re.compile(r"\[([A-Za-z0-9_-]+)\]\(https://github\.com/([A-Za-z0-9_-]+)\)")


def load_classification(config_path: Path) -> Tuple[set, set, set]:
    """Load config/perforce_contributors.yaml into lowercased (perforce, community, bots) handle sets."""
    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if "internal" in data and "perforce" not in data:
        # The key used to be `internal`. Reading it as an empty list would silently report every Perforce
        # Puppet employee as "unknown", so fail instead.
        raise ValueError(f"{config_path}: the 'internal' list was renamed 'perforce'; rename the key")
    perforce = {u.lower() for u in (data.get("perforce") or [])}
    community = {u.lower() for u in (data.get("community") or [])}
    bots = {u.lower() for u in (data.get("bots") or [])}
    return perforce, community, bots


def classify_handle(handle: str, perforce_set: set, community_set: set, bots_set: frozenset = frozenset()) -> str:
    """Classify a GitHub handle as 'bot', 'perforce', 'community' or 'unknown' (case-insensitively)."""
    key = handle.lower()
    if key in bots_set:
        return "bot"
    if key in perforce_set:
        return "perforce"
    if key in community_set:
        return "community"
    return "unknown"

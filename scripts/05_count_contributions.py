#!/usr/bin/env python3
"""
Stage 5 (optional): Count Perforce vs. Community Contributions
Scans a generated roundup post for GitHub contributor attributions
(`([user](https://github.com/user))`) and classifies each contribution as
made by a Perforce employee (per config/perforce_contributors.yaml) or by a
community contributor.

Counts CONTRIBUTIONS (one per attributed bullet), not unique contributors --
someone who lands 5 PRs in a month counts 5 times. GitHub handles are
case-insensitive, so `Octocat` and `octocat` are one person (shown in the
spelling the post uses most).

Usage:
    python scripts/05_count_contributions.py --post "posts/puppetlabs-modules-roundup/2026-06 June 2026 Puppetlabs Modules Roundup.md"

Output:
    Human-readable summary to stdout. Any GitHub handle not found in
    config/perforce_contributors.yaml is reported under "Unknown" so the
    curator can classify it and add it to the config for next time.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)

from lib.contributor_classification import ATTRIBUTION_RE, classify_handle, load_classification

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config" / "perforce_contributors.yaml"


def count_contributions(post_path: Path):
    """Count attributed contributions per contributor.

    GitHub handles are case-insensitive, so one person credited as `Octocat` and `octocat` is one contributor.
    They are shown in the spelling the post uses most (the one seen first wins a tie).
    """
    text = post_path.read_text(encoding="utf-8")
    spellings_by_person = {}    # lowercased handle -> Counter of the spellings used, in first-seen order
    for display_name, url_name in ATTRIBUTION_RE.findall(text):
        # The link text and URL segment should match for a real attribution;
        # skip anything else (e.g. a stray link that isn't a user attribution).
        if display_name.lower() != url_name.lower():
            continue
        spellings_by_person.setdefault(display_name.lower(), Counter())[display_name] += 1
    counts = Counter()
    for spellings in spellings_by_person.values():
        counts[spellings.most_common(1)[0][0]] = sum(spellings.values())
    return counts


def main():
    parser = argparse.ArgumentParser(description="Count Perforce vs. community contributions in a roundup post")
    parser.add_argument("--post", required=True, help="Path to the generated roundup post markdown file")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="Path to perforce_contributors.yaml")
    args = parser.parse_args()

    post_path = Path(args.post)
    if not post_path.exists():
        print(f"ERROR: post file not found: {post_path}", file=sys.stderr)
        sys.exit(1)

    config_path = Path(args.config)
    if not config_path.exists():
        print(f"ERROR: config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    try:
        perforce_set, community_set, bots_set = load_classification(config_path)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
    counts = count_contributions(post_path)

    perforce_total = 0
    community_total = 0
    bot_total = 0
    unknown_total = 0
    perforce_rows, community_rows, bot_rows, unknown_rows = [], [], [], []

    for user, n in counts.items():
        classification = classify_handle(user, perforce_set, community_set, bots_set)
        if classification == "perforce":
            perforce_total += n
            perforce_rows.append((user, n))
        elif classification == "community":
            community_total += n
            community_rows.append((user, n))
        elif classification == "bot":
            bot_total += n
            bot_rows.append((user, n))
        else:
            unknown_total += n
            unknown_rows.append((user, n))

    total = perforce_total + community_total + bot_total + unknown_total

    def print_rows(label, rows, total_n):
        print(f"\n{label} ({total_n} contributions, {len(rows)} contributors):")
        for user, n in sorted(rows, key=lambda r: -r[1]):
            print(f"  {n:>3}  {user}")

    print(f"Contribution count for {post_path.name}")
    print(f"Total attributed contributions: {total}")
    print_rows("Perforce employees", perforce_rows, perforce_total)
    print_rows("Community contributors", community_rows, community_total)
    if bot_rows:
        print_rows("Automation (bot accounts)", bot_rows, bot_total)
    if unknown_rows:
        print_rows("UNKNOWN -- not in config/perforce_contributors.yaml, please classify", unknown_rows, unknown_total)
        print(
            f"\nAdd these {len(unknown_rows)} handle(s) to the 'perforce', 'community' or 'bots' list in "
            f"{config_path} before trusting these totals.",
            file=sys.stderr,
        )

    print(f"\nSummary: {perforce_total} Perforce / {community_total} community / {bot_total} bot / {unknown_total} unknown = {total} total")


if __name__ == "__main__":
    main()

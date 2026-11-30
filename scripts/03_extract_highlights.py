#!/usr/bin/env python3
"""
Stage 3: Validate and install the highlights candidates YAML
The highlights YAML is written by an agent (or a person) who reads the Stage 2 release notes and picks out
themes, breaking changes, major features and security updates. This script checks that file and copies it to
the path Stage 4 expects. It does not analyse anything itself. How to write the YAML is in
.claude/skills/monthly-roundup/references/highlights-yaml.md.

Usage:
    python scripts/03_extract_highlights.py --input data/march_2026_release_notes_raw.json --from-file <highlights.yaml>
    python scripts/03_extract_highlights.py --input data/march_2026_release_notes_raw.json --from-file <highlights.yaml> --output data/march_2026_highlights_candidates.yaml

How it works:
    - Reads release_notes_raw.json from Stage 2 (it must exist and be UTF-8)
    - Loads the YAML given with --from-file and checks its structure
    - Prints validation problems as warnings (they do not change the exit status)
    - Copies the YAML to the output path

Exit status:
    0  the file was loaded and copied (read the warnings, they are not errors)
    1  bad input: a missing or unreadable file, or YAML that does not have the required keys

Output:
    - data/{month}_{year}_highlights_candidates.yaml (for the curator to review and edit)
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Install with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


class YAMLResultsParser:
    """Parse the highlights YAML and validate its structure."""

    @staticmethod
    def parse_from_file(yaml_file: Path) -> Optional[Dict]:
        """Load and validate YAML results file."""
        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                results = yaml.safe_load(f)

            # Validate structure
            required_keys = {'themes', 'breaking_changes', 'major_features', 'security_updates'}
            if not isinstance(results, dict) or not all(key in results for key in required_keys):
                print(f"ERROR: YAML missing required keys. Expected: {required_keys}", file=sys.stderr)
                return None

            # Each category must be a list of mappings: Stage 4 slices and .get()s them, so a null, a scalar or a
            # list of strings would crash it later with a traceback.
            for key in sorted(required_keys):
                value = results[key]
                if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
                    print(f"ERROR: '{key}' must be a list of mappings (use [] for none).", file=sys.stderr)
                    return None

            return results
        except UnicodeDecodeError as e:
            # Typically a file saved in a Windows code page (smart quotes, dashes) instead of UTF-8.
            print(f"ERROR: {yaml_file} is not valid UTF-8 ({e.reason} at byte {e.start}). "
                  f"Re-save it as UTF-8 and run again.", file=sys.stderr)
            return None
        except (yaml.YAMLError, FileNotFoundError) as e:
            print(f"ERROR: Failed to parse YAML: {e}", file=sys.stderr)
            return None

    @staticmethod
    def validate(highlights: Dict) -> List[str]:
        """Validate highlights structure."""
        errors = []

        # Check for at least some highlights
        total = sum(len(highlights.get(k, [])) for k in ['themes', 'breaking_changes', 'major_features', 'security_updates'])
        if total == 0:
            errors.append("No highlights found in any category")

        # Check themes have affected_modules
        for theme in highlights.get('themes', []):
            if 'affected_modules' not in theme:
                errors.append(f"Theme '{theme.get('title', 'unknown')}' missing affected_modules field")

        return errors


def main():
    parser = argparse.ArgumentParser(
        description='Validate a highlights candidates YAML and install it where Stage 4 reads it'
    )
    parser.add_argument(
        '--input',
        required=True,
        help='Path to release_notes_raw.json from Stage 2'
    )
    parser.add_argument(
        '--from-file',
        required=True,
        help='The highlights YAML to validate and install (see references/highlights-yaml.md in the monthly-roundup skill)'
    )
    parser.add_argument(
        '--output',
        help='Output YAML path (default: input filename with suffix _highlights_candidates.yaml)'
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    # Load release notes
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            release_notes_data = json.load(f)
    except UnicodeDecodeError as e:
        print(f"ERROR: {input_path} is not valid UTF-8 ({e.reason} at byte {e.start}). "
              f"Re-run Stage 2 to regenerate it.", file=sys.stderr)
        sys.exit(1)

    num_modules = len(release_notes_data.get('release_notes', []))

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        # Replace 'release_notes_raw' with 'highlights_candidates'
        output_path = input_path.parent / input_path.name.replace(
            'release_notes_raw', 'highlights_candidates'
        ).replace('.json', '.yaml')

    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Loading highlights from: {args.from_file} ({num_modules} modules in the release notes)", file=sys.stderr)
    highlights = YAMLResultsParser.parse_from_file(Path(args.from_file))
    if not highlights:
        sys.exit(1)

    # Validate
    errors = YAMLResultsParser.validate(highlights)
    if errors:
        print("⚠️  Validation warnings:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)

    # Copy to output location
    with open(args.from_file, 'r', encoding='utf-8') as src:
        content = src.read()
    with open(output_path, 'w', encoding='utf-8') as dst:
        dst.write(content)

    print(f"✅ Highlights loaded and saved to: {output_path}", file=sys.stderr)


if __name__ == '__main__':
    main()

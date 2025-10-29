#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.8"
# ///
"""Convert JSON lexicon files to Sogou Pinyin text format.

This script reads a JSON lexicon file containing word entries with their
pronunciations and converts them to Sogou Pinyin text format (.txt).
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def load_json_lexicon(input_path: Path) -> List[Dict[str, Any]]:
    """Load and parse JSON lexicon file.

    Args:
        input_path: Path to the input JSON file

    Returns:
        List of lexicon entries as dictionaries

    Raises:
        FileNotFoundError: If the input file does not exist
        json.JSONDecodeError: If the JSON file is malformed
    """
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    with open(input_path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(
                f"Failed to parse JSON file: {e.msg}",
                e.doc,
                e.pos,
            )

    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON array, got {type(data).__name__}")

    return data


def convert_entry_to_sogou_format(entry: Dict[str, Any]) -> Optional[str]:
    """Convert a single lexicon entry to Sogou Pinyin format.

    Args:
        entry: Dictionary containing token, encode, and optional textfreq

    Returns:
        Formatted string in Sogou format (pinyin + token),
        or None if the entry should be skipped

    Examples:
        >>> entry = {"token": "测试", "encode": [["ce", "shi"]]}
        >>> convert_entry_to_sogou_format(entry)
        "'ce'shi 测试"
    """
    token = entry.get("token", "")
    encode = entry.get("encode", [])

    ## ---
    ## Skip entries with empty token or no pronunciation data
    ## ---
    if not token or not encode or len(encode) == 0:
        return None

    # Use the first pronunciation
    first_pronunciation = encode[0]
    if not isinstance(first_pronunciation, list) or len(first_pronunciation) == 0:
        return None

    ## ---
    ## Format Sogou pinyin: start with ' and separate syllables with '
    ## Use space to separate pinyin and token, no frequency
    ## ---
    pinyin = "'" + "'".join(first_pronunciation)

    # Sogou format: 'pinyin + space + token (no frequency)
    return f"{pinyin} {token}"


def convert_json_to_sogou(input_path: Path, output_path: Path) -> Tuple[int, int]:
    """Convert JSON lexicon to Sogou Pinyin text format.

    Args:
        input_path: Path to input JSON file
        output_path: Path to output TXT file

    Returns:
        Tuple of (total_entries, converted_entries)

    Raises:
        FileNotFoundError: If input file not found
        json.JSONDecodeError: If JSON parsing fails
        IOError: If output file cannot be written
    """
    # Load JSON data
    lexicon_data = load_json_lexicon(input_path)
    total_entries = len(lexicon_data)

    # Convert entries
    converted_lines = []
    for entry in lexicon_data:
        sogou_line = convert_entry_to_sogou_format(entry)
        if sogou_line:
            converted_lines.append(sogou_line)

    # Write output file
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(converted_lines))
        if converted_lines:  # Add trailing newline if file is not empty
            f.write("\n")

    converted_entries = len(converted_lines)
    return total_entries, converted_entries


def main() -> int:
    """Main entry point for the script.

    Returns:
        Exit code (0 for success, 1 for error)
    """
    if len(sys.argv) != 3:
        print("Usage: python json_to_sogou.py <input_json> <output_txt>")
        print("\nExample:")
        print("  python json_to_sogou.py lexicon/大词库.json output/sogou_dict.txt")
        return 1

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    try:
        total, converted = convert_json_to_sogou(input_path, output_path)
        print(f"Conversion complete!")
        print(f"  Total entries: {total}")
        print(f"  Converted entries: {converted}")
        print(f"  Skipped entries: {total - converted}")
        print(f"  Output file: {output_path}")
        return 0

    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON - {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

"""Conservative cleanup of page-level NCERT extraction JSONL.

Three transformations:
1. Remove repeated top/bottom page furniture found across many pages.
2. Rejoin words split by PDF line-end hyphenation.
3. Join visual line wraps without flattening headings or paragraph boundaries.

The script never changes source_page_ids or document_id.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HEADING = re.compile(r"^(?:chapter\\s+\\d+|contents|preface|index|[0-9]+(?:\\.[0-9]+)*\\s+\\S.*)$", re.I)
PAGE_NUMBER = re.compile(r"^(?:page\\s+)?\\d+(?:\\s*(?:of|/)\\s*\\d+)?$", re.I)


def normalize_line(line: str) -> str:
    value = unicodedata.normalize("NFKC", line).casefold()
    value = re.sub(r"\\s+", " ", value).strip()
    value = re.sub(r"\\d+", "#", value)
    return value


def find_repeated_marginalia(records: list[dict], min_pages: int = 3) -> set[str]:
    """Find exact normalized lines recurring near page edges, not body text."""
    occurrences: Counter[str] = Counter()
    for record in records:
        lines = [line.strip() for line in record["text"].splitlines() if line.strip()]
        edge_lines = set(lines[:3] + lines[-3:])
        occurrences.update(normalize_line(line) for line in edge_lines if len(line.strip()) >= 4)
    threshold = max(min_pages, (len(records) + 4) // 5)
    return {line for line, count in occurrences.items() if count >= threshold}


def remove_repeated_marginalia(text: str, repeated: set[str]) -> str:
    kept = []
    lines = text.splitlines()
    last = len(lines) - 1
    for index, line in enumerate(lines):
        key = normalize_line(line)
        at_edge = index < 3 or index >= max(0, last - 2)
        if at_edge and key in repeated:
            continue
        kept.append(line)
    return "\\n".join(kept)


def rejoin_hyphenated_words(text: str) -> str:
    # Only join alphabetic words split at a line boundary; preserve true hyphens.
    return re.sub(r"(?<=[A-Za-z])-[ \\t]*\\n[ \\t]*(?=[a-z])", "", text)


def is_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if HEADING.match(stripped) or stripped.endswith(":"):
        return True
    letters = [char for char in stripped if char.isalpha()]
    return len(stripped) <= 100 and bool(letters) and sum(c.isupper() for c in letters) / len(letters) > 0.8


def normalize_wrapped_lines(text: str) -> str:
    """Join ordinary line wraps; retain blank lines, headings and list starts."""
    paragraphs = re.split(r"\\n\\s*\\n", text.strip())
    output = []
    for paragraph in paragraphs:
        lines = [re.sub(r"\\s+", " ", line).strip() for line in paragraph.splitlines()]
        lines = [line for line in lines if line]
        if not lines:
            continue
        if any(is_heading(line) for line in lines):
            output.extend(lines)
            continue
        merged = lines[0]
        for line in lines[1:]:
            if re.match(r"^(?:[•●▪*-]\\s+|\\(?[0-9]+[.)]\\s+)", line):
                output.append(merged)
                merged = line
            elif merged.endswith(("-", "—")) or re.match(r"^[a-z]", line):
                merged += " " + line
            elif merged.endswith((".", "!", "?", ":", ";")):
                output.append(merged)
                merged = line
            else:
                merged += " " + line
        output.append(merged)
    return "\\n\\n".join(output)


def clean_records(records: list[dict]) -> list[dict]:
    repeated = find_repeated_marginalia(records)
    cleaned = []
    for record in records:
        item = dict(record)
        text = remove_repeated_marginalia(item["text"], repeated)
        text = rejoin_hyphenated_words(text)
        text = normalize_wrapped_lines(text)
        if text.strip():
            item["text"] = text.strip()
            # Provenance fields and original IDs are deliberately untouched.
            cleaned.append(item)
    return cleaned


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON at {path}:{number}: {exc}") from exc
            if not isinstance(row, dict) or not isinstance(row.get("text"), str):
                raise ValueError(f"Expected a passage object with text at {path}:{number}")
            rows.append(row)
    return rows


def write_jsonl(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Baseline JSONL")
    parser.add_argument("--output", type=Path, required=True, help="Improved JSONL")
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Input and output must be different files.")
    source = read_jsonl(args.input)
    result = clean_records(source)
    write_jsonl(result, args.output)
    print(f"Input passages: {len(source)}")
    print(f"Output passages: {len(result)}")
    print(f"Removed empty passages: {len(source) - len(result)}")
    print(f"Output: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

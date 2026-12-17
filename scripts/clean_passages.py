"""Conservative cleanup of page-level NCERT extraction JSONL."""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

HEADING = re.compile(
    r"^(?:chapter\s+\d+|contents|preface|index|"
    r"[0-9]+(?:\.[0-9]+)*\s+\S.*)$",
    re.IGNORECASE,
)
LIST_ITEM = re.compile(r"^(?:[•●▪*-]\s+|\(?[0-9]+[.)]\s+)")


def normalize_line(line: str) -> str:
    value = unicodedata.normalize("NFKC", line).casefold()
    value = re.sub(r"\s+", " ", value).strip()
    return re.sub(r"\d+", "#", value)


def find_repeated_marginalia(records: list[dict], min_pages: int = 3) -> set[str]:
    """Find normalized lines repeated near page edges on multiple pages."""
    occurrences: Counter[str] = Counter()
    for record in records:
        lines = [line.strip() for line in record["text"].splitlines() if line.strip()]
        edge_lines = lines[:3] + lines[-3:]
        occurrences.update({normalize_line(line) for line in edge_lines if len(line) >= 4})
    threshold = max(min_pages, (len(records) + 4) // 5)
    return {line for line, count in occurrences.items() if count >= threshold}


def remove_repeated_marginalia(text: str, repeated: set[str]) -> str:
    """Remove detected furniture only from the first/last three non-empty lines."""
    lines = text.splitlines()
    nonempty = [index for index, line in enumerate(lines) if line.strip()]
    edge_indexes = set(nonempty[:3] + nonempty[-3:])
    return "\n".join(
        line for index, line in enumerate(lines)
        if not (index in edge_indexes and normalize_line(line) in repeated)
    )


def collapse_consecutive_duplicate_lines(text: str) -> str:
    """Collapse adjacent identical extracted lines without deduplicating across paragraphs."""
    output: list[str] = []
    previous_key: str | None = None
    for line in text.splitlines():
        key = re.sub(r"\s+", " ", line).strip()
        if key and key == previous_key:
            continue
        output.append(line)
        previous_key = key if key else None
    return "\n".join(output)


def rejoin_hyphenated_words(text: str) -> str:
    """Undo a line-break hyphen only when the next line starts lowercase."""
    return re.sub(r"(?<=[A-Za-z])-[ \t]*\n[ \t]*(?=[a-z])", "", text)


def is_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if HEADING.match(stripped) or stripped.endswith(":"):
        return True
    letters = [char for char in stripped if char.isalpha()]
    return (
        len(stripped) <= 100
        and bool(letters)
        and sum(char.isupper() for char in letters) / len(letters) > 0.8
    )


def normalize_wrapped_lines(text: str) -> str:
    """Join visual line wraps without crossing headings, lists or sentence ends."""
    paragraphs = re.split(r"\n\s*\n", text.strip())
    output: list[str] = []

    for paragraph in paragraphs:
        lines = [re.sub(r"\s+", " ", line).strip() for line in paragraph.splitlines()]
        lines = [line for line in lines if line]
        current = ""

        for line in lines:
            if is_heading(line) or LIST_ITEM.match(line):
                if current:
                    output.append(current)
                if is_heading(line):
                    output.append(line)
                    current = ""
                else:
                    current = line
                continue

            if not current:
                current = line
            elif current.endswith("-"):
                current = current[:-1] + line
            elif current.endswith(("—", ".", "!", "?", ":", ";")):
                output.append(current)
                current = line
            else:
                current += " " + line

        if current:
            output.append(current)

    return "\n\n".join(output)


def clean_records(records: list[dict]) -> list[dict]:
    repeated = find_repeated_marginalia(records)
    cleaned = []
    for record in records:
        item = dict(record)
        text = remove_repeated_marginalia(item["text"], repeated)
        text = collapse_consecutive_duplicate_lines(text)
        text = rejoin_hyphenated_words(text)
        text = normalize_wrapped_lines(text)
        if text.strip():
            item["text"] = text.strip()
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
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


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

#!/usr/bin/env python3
"""Validate data/works.json for the 72-work Chinese curriculum anthology."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REQUIRED_KEYS = {"id", "title", "dynasty", "author", "type", "paragraphs", "famous"}
VALID_TYPES = {"poem", "prose"}
EXPECTED_COUNT = 72
FORBIDDEN_PATTERNS = [
    ("……", "中文省略号 ……"),
    ("...", "英文省略号 ..."),
    ("（略）", "占位符 （略）"),
    ("(略)", "占位符 (略)"),
    ("[此处省略]", "占位符 [此处省略]"),
]


def main() -> int:
    data_path = Path(__file__).resolve().parent.parent / "data" / "works.json"
    if not data_path.exists():
        print(f"[ERROR] File not found: {data_path}")
        return 1

    try:
        works = json.loads(data_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[ERROR] Invalid JSON in {data_path}: {exc}")
        return 1

    if not isinstance(works, list):
        print("[ERROR] Root JSON value must be a list of work objects.")
        return 1

    errors: list[str] = []
    if len(works) != EXPECTED_COUNT:
        errors.append(f"Expected exactly {EXPECTED_COUNT} works, found {len(works)}.")

    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    stats: list[tuple[int, str, str, str]] = []

    for index, work in enumerate(works):
        prefix = f"works[{index}]"
        if not isinstance(work, dict):
            errors.append(f"{prefix}: expected an object.")
            continue

        missing = REQUIRED_KEYS - work.keys()
        if missing:
            errors.append(f"{prefix}: missing required fields: {sorted(missing)}")
            continue

        work_id = work["id"]
        title = work["title"]
        if not isinstance(work_id, str) or not work_id.strip():
            errors.append(f"{prefix}: 'id' must be a non-empty string.")
        elif work_id in seen_ids:
            errors.append(f"{prefix}: duplicate id '{work_id}'.")
        else:
            seen_ids.add(work_id)

        if not isinstance(title, str) or not title.strip():
            errors.append(f"{prefix} ({work_id}): 'title' must be a non-empty string.")
        elif title in seen_titles:
            errors.append(f"{prefix} ({work_id}): duplicate title '{title}'.")
        else:
            seen_titles.add(title)

        if work["type"] not in VALID_TYPES:
            errors.append(f"{prefix} ({work_id}): 'type' must be one of {sorted(VALID_TYPES)}.")

        paragraphs = work["paragraphs"]
        if not isinstance(paragraphs, list) or not paragraphs or not all(
            isinstance(p, str) and p.strip() for p in paragraphs
        ):
            errors.append(f"{prefix} ({work_id}): 'paragraphs' must be a non-empty list of strings.")
            continue

        full_text = "\n".join(paragraphs)
        char_count = len(re.sub(r"\s+", "", full_text))
        stats.append((char_count, work_id, title, work["type"]))

        for token, label in FORBIDDEN_PATTERNS:
            if token in full_text:
                errors.append(f"{prefix} ({work_id} / {title}): contains forbidden {label}.")

        famous = work["famous"]
        if not isinstance(famous, list) or len(famous) < 1 or not all(
            isinstance(q, str) and q.strip() for q in famous
        ):
            errors.append(f"{prefix} ({work_id} / {title}): 'famous' must contain at least 1 non-empty quote.")
            continue

        for q_index, quote in enumerate(famous):
            if quote not in full_text:
                errors.append(
                    f"{prefix} ({work_id} / {title}): famous[{q_index}] not found verbatim in paragraphs: {quote!r}"
                )

    print(f"\n=== Character Count Manifest ({len(stats)} works) ===")
    for idx, (count, wid, title, wtype) in enumerate(stats, 1):
        flag = "  [SHORT?]" if (wtype == "prose" and count < 180) or (wtype == "poem" and count < 28) else ""
        print(f"  {idx:02d}. [{wtype:5s}] {count:5d} chars | {title} ({wid}){flag}")

    if stats:
        total_chars = sum(c for c, _, _, _ in stats)
        by_len = sorted(stats, key=lambda x: x[0])
        print(f"\nTotal characters (non-whitespace): {total_chars}")
        print("Shortest 5:")
        for c, wid, title, _ in by_len[:5]:
            print(f"  - {title} ({wid}): {c} chars")
        print("Longest 5:")
        for c, wid, title, _ in by_len[-5:]:
            print(f"  - {title} ({wid}): {c} chars")

    if errors:
        print(f"\n[FAIL] Found {len(errors)} error(s):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"\n[OK] Validated {len(works)} work(s) in {data_path.name} with zero errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3

from __future__ import annotations

import sys
from pathlib import Path


REQUIRED_LABELS = [
    "Student ID",
    "Repository URL",
    "Issue URL",
    "Verified corrected event",
    "Validator result",
    "API result",
    "Dashboard result",
    "Data format decision",
    "Remaining risk or next check",
    "Assistance",
]


def validate(path: Path) -> int:
    if not path.exists():
        print(f"FAIL: {path} does not exist. Create it from the supplied template first.")
        return 1

    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as error:
        print(f"FAIL: {path} could not be read: {error}")
        return 1

    entries: dict[str, str] = {}
    for line in lines:
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        entries[label.strip()] = value.strip()

    failures: list[str] = []
    for label in REQUIRED_LABELS:
        value = entries.get(label, "")
        if not value:
            failures.append(f"{label} is missing or empty")
        elif "REPLACE_ME" in value:
            failures.append(f"{label} still contains REPLACE_ME")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"Result: {len(failures)} failed handover check(s).")
        return 1

    print(f"PASS: {path} contains all required handover entries.")
    print("Note: this structural check does not prove that the statements are accurate.")
    return 0


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/validate_handover.py PATH_TO_HANDOVER")
        return 2
    return validate(Path(sys.argv[1]))


if __name__ == "__main__":
    raise SystemExit(main())


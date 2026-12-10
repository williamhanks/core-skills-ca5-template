#!/usr/bin/env python3

from __future__ import annotations

import csv
import sys
from pathlib import Path


REQUIRED_COLUMNS = [
    "event_id",
    "event_name",
    "category",
    "status",
    "capacity",
    "city",
]
ALLOWED_CATEGORIES = {"Workshop", "Clinic", "Talk"}
ALLOWED_STATUSES = {"Planned", "Confirmed", "Cancelled"}
EXPECTED_ROWS = {
    "Python Basics": {
        "event_id": "EVT-101",
        "event_name": "Python Basics",
        "category": "Workshop",
        "status": "Confirmed",
        "capacity": "40",
        "city": "Dublin",
    },
    "Design Jam": {
        "event_id": "EVT-102",
        "event_name": "Design Jam",
        "category": "Workshop",
        "status": "Confirmed",
        "capacity": "30",
        "city": "Cork",
    },
    "Data Clinic": {
        "event_id": "EVT-103",
        "event_name": "Data Clinic",
        "category": "Clinic",
        "status": "Confirmed",
        "capacity": "25",
        "city": "Galway",
    },
    "Cloud Q&A": {
        "event_id": "EVT-104",
        "event_name": "Cloud Q&A",
        "category": "Talk",
        "status": "Planned",
        "capacity": "15",
        "city": "Dublin",
    },
    "Git Lab": {
        "event_id": "EVT-105",
        "event_name": "Git Lab",
        "category": "Workshop",
        "status": "Confirmed",
        "capacity": "35",
        "city": "Limerick",
    },
}


def fail(message: str) -> None:
    print(f"FAIL: {message}")


def validate(path: Path) -> int:
    if not path.exists():
        fail(f"{path} does not exist. Preserve the raw file and create a clean working copy first.")
        return 1

    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != REQUIRED_COLUMNS:
                fail("the header must be exactly: " + ",".join(REQUIRED_COLUMNS))
                return 1
            rows = list(reader)
    except (csv.Error, UnicodeError) as error:
        fail(f"the CSV could not be read: {error}")
        return 1

    problems: list[str] = []

    if len(rows) != 5:
        problems.append(f"expected 5 event records, found {len(rows)}")

    seen_ids: set[str] = set()
    names: dict[str, dict[str, str]] = {}
    invalid_fields: set[tuple[str, str]] = set()

    for line_number, row in enumerate(rows, start=2):
        if None in row:
            problems.append(f"line {line_number}: contains extra values after the city field")

        cleaned: dict[str, str] = {}
        for field in REQUIRED_COLUMNS:
            value = row.get(field)
            if value is None:
                cleaned[field] = ""
                problems.append(f"line {line_number}: {field} is missing because the row has too few values")
                continue
            cleaned[field] = value.strip()
            if not cleaned[field]:
                problems.append(f"line {line_number}: {field} is missing")

        event_name = cleaned["event_name"]
        for field in REQUIRED_COLUMNS:
            if not cleaned[field]:
                invalid_fields.add((event_name, field))

        event_id = cleaned["event_id"]
        if event_id in seen_ids:
            problems.append(f"line {line_number}: duplicate event_id {event_id}")
            invalid_fields.add((event_name, "event_id"))
        seen_ids.add(event_id)

        category = cleaned["category"]
        if category and category not in ALLOWED_CATEGORIES:
            problems.append(
                f"line {line_number}: category {category!r} is not one of {sorted(ALLOWED_CATEGORIES)}"
            )
            invalid_fields.add((event_name, "category"))

        status = cleaned["status"]
        if status and status not in ALLOWED_STATUSES:
            problems.append(
                f"line {line_number}: status {status!r} is not one of {sorted(ALLOWED_STATUSES)}"
            )
            invalid_fields.add((event_name, "status"))

        capacity_text = cleaned["capacity"]
        if capacity_text:
            try:
                capacity = int(capacity_text)
                if capacity <= 0:
                    problems.append(f"line {line_number}: capacity must be greater than zero")
                    invalid_fields.add((event_name, "capacity"))
            except ValueError:
                problems.append(f"line {line_number}: capacity must be a whole number")
                invalid_fields.add((event_name, "capacity"))

        if event_name in names:
            problems.append(f"line {line_number}: duplicate event_name {event_name!r}")
            invalid_fields.add((event_name, "event_name"))
        names[event_name] = cleaned

    unexpected_names = sorted(set(names) - set(EXPECTED_ROWS))
    for event_name in unexpected_names:
        problems.append(f"unexpected event {event_name!r}; preserve the supplied event records")

    for event_name, expected_fields in EXPECTED_ROWS.items():
        row = names.get(event_name)
        if row is None:
            problems.append(f"required event {event_name!r} is missing")
            continue
        for field, expected in expected_fields.items():
            if (event_name, field) in invalid_fields:
                continue
            actual = row[field]
            if actual != expected:
                problems.append(
                    f"{event_name}: {field} does not match the supplied source-update evidence; inspect the repaired working JSON"
                )

    if problems:
        for problem in problems:
            fail(problem)
        print(f"Result: {len(problems)} failed check(s).")
        return 1

    print(f"PASS: {path} contains 5 valid, unique event records.")
    return 0


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/validate_data.py PATH_TO_CSV")
        return 2
    return validate(Path(sys.argv[1]))


if __name__ == "__main__":
    raise SystemExit(main())


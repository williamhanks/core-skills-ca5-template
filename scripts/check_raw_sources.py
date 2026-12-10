#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

EXPECTED = {
    ROOT / "data" / "raw" / "events-raw.csv": """event_id,event_name,category,status,capacity,city
EVT-101,Python Basics,Workshop,Confirmed,40,Dublin
EVT-102,Design Jam,Workshop,Confirmed,30,Cork
EVT-103,Data Clinic,Clinic,,25,Galway
EVT-104,Cloud Q&A,Talk,Planned,-15,Dublin
EVT-104,Git Lab,Workshop,Confirmed,35,Limerick
""",
    ROOT / "data" / "raw" / "source-update-raw.json": """{
  \"source\": \"Harbourview booking desk\",
  \"received\": \"2026-11-28\"
  \"updates\": [
    {
      \"event_name\": \"Data Clinic\",
      \"field\": \"status\",
      \"correct_value\": \"Confirmed\"
    },
    {
      \"event_name\": \"Cloud Q&A\",
      \"field\": \"capacity\",
      \"correct_value\": 15
    },
    {
      \"event_name\": \"Git Lab\",
      \"field\": \"event_id\",
      \"correct_value\": \"EVT-105\"
    }
  ]
}
""",
}


def normalise(text: str) -> str:
    return text.replace("\r\n", "\n").rstrip("\n") + "\n"


def main() -> int:
    failures: list[str] = []
    for path, expected in EXPECTED.items():
        if not path.exists():
            failures.append(f"{path.relative_to(ROOT)} is missing")
            continue
        actual = normalise(path.read_text(encoding="utf-8-sig"))
        if actual != expected:
            failures.append(f"{path.relative_to(ROOT)} has changed")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print("Restore the protected source files before continuing.")
        return 1

    print("PASS: both protected raw source files are unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


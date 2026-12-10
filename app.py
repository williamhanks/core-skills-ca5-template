#!/usr/bin/env python3

from __future__ import annotations

import csv
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "clean" / "events.csv"
INDEX_PATH = ROOT / "static" / "index.html"
REQUIRED_COLUMNS = [
    "event_id",
    "event_name",
    "category",
    "status",
    "capacity",
    "city",
]


class DataError(ValueError):
    """The clean CSV cannot be served safely."""


def load_events() -> list[dict[str, object]]:
    if not DATA_PATH.exists():
        raise FileNotFoundError(DATA_PATH)

    events: list[dict[str, object]] = []
    seen_ids: set[str] = set()
    try:
        handle = DATA_PATH.open(newline="", encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        raise DataError(f"Clean data could not be opened: {error}") from error

    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != REQUIRED_COLUMNS:
            raise DataError("Clean data has an unexpected header.")
        try:
            rows = list(reader)
        except (csv.Error, UnicodeError) as error:
            raise DataError(f"Clean data is not valid CSV: {error}") from error

        for line_number, row in enumerate(rows, start=2):
            if None in row:
                raise DataError(f"Clean data line {line_number} has extra values.")
            if any(row.get(field) is None or not row[field].strip() for field in REQUIRED_COLUMNS):
                raise DataError(f"Clean data line {line_number} has a missing value.")

            event: dict[str, object] = {
                field: row[field].strip() for field in REQUIRED_COLUMNS
            }
            event_id = str(event["event_id"])
            if event_id in seen_ids:
                raise DataError(f"Clean data line {line_number} repeats {event_id}.")
            seen_ids.add(event_id)
            try:
                capacity = int(str(event["capacity"]))
            except ValueError as error:
                raise DataError(
                    f"Clean data line {line_number} has a non-numeric capacity."
                ) from error
            if capacity <= 0:
                raise DataError(f"Clean data line {line_number} has a non-positive capacity.")
            event["capacity"] = capacity
            events.append(event)
    return events


class Handler(BaseHTTPRequestHandler):
    server_version = "CA5Events/1.0"

    def send_json(self, status: int, payload: object) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - inherited HTTP method name
        path = urlparse(self.path).path

        if path == "/":
            body = INDEX_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/api/events":
            try:
                events = load_events()
            except FileNotFoundError:
                self.send_json(
                    503,
                    {
                        "error": "Clean data is not ready",
                        "expected": "data/clean/events.csv",
                    },
                )
                return
            except DataError as error:
                self.send_json(
                    422,
                    {
                        "error": "Clean data failed service checks",
                        "detail": str(error),
                        "next": "Run the supplied validator before starting the service.",
                    },
                )
                return
            self.send_json(
                200,
                {
                    "source": "data/clean/events.csv",
                    "count": len(events),
                    "events": events,
                },
            )
            return

        if path.startswith("/api/"):
            self.send_json(
                404,
                {
                    "error": "API endpoint not found",
                    "hint": "Check the endpoint path in the support ticket and Bash script.",
                },
            )
            return

        self.send_json(404, {"error": "Page not found"})


def main() -> None:
    port_text = os.environ.get("PORT", "8000")
    try:
        port = int(port_text)
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise SystemExit(f"PORT must be a whole number from 1 to 65535; received {port_text!r}.")

    try:
        server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    except OSError as error:
        raise SystemExit(f"Could not start the service on port {port}: {error}") from error

    print(f"Events service listening on http://0.0.0.0:{port}")
    print("Press Ctrl+C to stop the service.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping events service.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()


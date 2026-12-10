#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "submission"

RAW_CHECK = ROOT / "scripts" / "check_raw_sources.py"
DATA_VALIDATOR = ROOT / "scripts" / "validate_data.py"
HANDOVER_VALIDATOR = ROOT / "scripts" / "validate_handover.py"
API_CHECK = ROOT / "scripts" / "check_api.sh"
APP = ROOT / "app.py"

WORKING_JSON = ROOT / "data" / "working" / "source-update.json"
CLEAN_CSV = ROOT / "data" / "clean" / "events.csv"
HANDOVER = ROOT / "evidence" / "handover.md"

HANDOVER_LABELS = [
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

EXPECTED_JSON_SOURCE = "Harbourview booking desk"
EXPECTED_JSON_RECEIVED = "2026-11-28"
EXPECTED_UPDATES = [
    {"event_name": "Data Clinic", "field": "status", "correct_value": "Confirmed"},
    {"event_name": "Cloud Q&A", "field": "capacity", "correct_value": 15},
    {"event_name": "Git Lab", "field": "event_id", "correct_value": "EVT-105"},
]

ARTIFACT_PATHS = [
    ".devcontainer/devcontainer.json",
    "CHECKPOINTS.md",
    ".github/ISSUE_TEMPLATE/cloud-data-support-ticket.md",
    "app.py",
    "data/raw/events-raw.csv",
    "data/raw/source-update-raw.json",
    "data/working/source-update.json",
    "data/clean/events.csv",
    "docs/service-contract.md",
    "docs/submission-snapshot.md",
    "evidence/handover-template.md",
    "evidence/handover.md",
    "scripts/check_api.sh",
    "scripts/check_raw_sources.py",
    "scripts/create_submission_snapshot.py",
    "scripts/validate_data.py",
    "scripts/validate_handover.py",
    "static/index.html",
]

SEPARATE_REQUIREMENTS = [
    "live vi operation and explanation of modes",
    "live Git CLI status, staged diff, commit, push and verification sequence",
    "live demonstration-service process and port 8000 evidence",
    "live final submission-snapshot command and observed result",
    "student narration and technical understanding",
    "repository privacy and lecturer collaborator access",
    "private Codespaces port visibility",
    "GitHub Issue comments, linked commit and closure state",
    "demonstration-service shutdown",
    "responsible final Codespace shutdown",
    "video length, clarity and six-section timestamp list",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Create a CA5 practice diagnostic or final submission snapshot. "
            "You must explicitly choose a mode."
        ),
        epilog=(
            "Examples:\n"
            "  python3 scripts/create_submission_snapshot.py --practice\n"
            "  python3 scripts/create_submission_snapshot.py --final"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument(
        "--practice",
        action="store_true",
        help="Create a non-submittable class diagnostic; incomplete final evidence is allowed.",
    )
    modes.add_argument(
        "--final",
        action="store_true",
        help="Run the final completeness checks and create the Moodle submission ZIP.",
    )
    if len(sys.argv) == 1:
        parser.print_usage(sys.stderr)
        parser.exit(
            2,
            "ERROR: Please include one mode: --practice for class diagnostics or "
            "--final for the Moodle submission snapshot.\n",
        )
    return parser.parse_args()


def run_command(
    command: list[str], *, cwd: Path = ROOT, timeout: int = 30
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(command, 127, "", f"{type(error).__name__}: {error}")


def command_text(result: subprocess.CompletedProcess[str]) -> str:
    parts = []
    if result.stdout:
        parts.append(result.stdout.rstrip())
    if result.stderr:
        parts.append("STDERR:\n" + result.stderr.rstrip())
    return "\n".join(parts) + ("\n" if parts else "")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_labelled_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    entries: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if ":" not in line:
            continue
        label, value = line.split(":", 1)
        label = label.strip()
        if label in HANDOVER_LABELS:
            entries[label] = value.strip()
    return entries


def safe_student_id(value: str) -> str:
    value = value.strip()
    if not re.fullmatch(r"\d{5}", value):
        return "UNKNOWN"
    return value


def github_url(value: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(value)
    except ValueError:
        return False
    return parsed.scheme == "https" and parsed.netloc.lower() == "github.com" and bool(parsed.path.strip("/"))


def github_path_parts(value: str) -> list[str]:
    if not github_url(value):
        return []
    try:
        parsed = urllib.parse.urlparse(value)
    except ValueError:
        return []
    return [part for part in parsed.path.strip("/").split("/") if part]


def handover_identity(
    student_id: str, repository_url: str, issue_url: str
) -> dict[str, bool]:
    repository_parts = github_path_parts(repository_url)
    issue_parts = github_path_parts(issue_url)
    repository_shape = len(repository_parts) == 2
    repository_name = (
        repository_shape
        and repository_parts[1].removesuffix(".git").lower() == f"ca5-{student_id}".lower()
    )
    issue_shape = (
        len(issue_parts) == 4
        and issue_parts[2].lower() == "issues"
        and issue_parts[3].isdigit()
    )
    issue_matches_repository = (
        repository_shape
        and issue_shape
        and [part.lower() for part in issue_parts[:2]]
        == [part.removesuffix(".git").lower() for part in repository_parts]
    )
    return {
        "student_id_is_five_digits": student_id != "UNKNOWN",
        "repository_url_shape": repository_shape,
        "repository_name_matches_student_id": bool(repository_name),
        "issue_url_shape": issue_shape,
        "issue_matches_repository": issue_matches_repository,
    }


def updates_match_expected(updates: object) -> bool:
    if not isinstance(updates, list) or len(updates) != len(EXPECTED_UPDATES):
        return False
    try:
        actual = sorted(json.dumps(item, sort_keys=True) for item in updates)
        expected = sorted(json.dumps(item, sort_keys=True) for item in EXPECTED_UPDATES)
    except (TypeError, ValueError):
        return False
    return actual == expected


def sanitise_remote(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if value.startswith("git@github.com:"):
        return value
    try:
        parsed = urllib.parse.urlsplit(value)
    except ValueError:
        return "unparseable remote"
    if not parsed.scheme or not parsed.hostname:
        return value
    host = parsed.hostname
    if parsed.port:
        host += f":{parsed.port}"
    return urllib.parse.urlunsplit((parsed.scheme, host, parsed.path, parsed.query, ""))


def normalise_repo_url(value: str) -> str:
    value = sanitise_remote(value).rstrip("/")
    if value.endswith(".git"):
        value = value[:-4]
    if value.startswith("git@github.com:"):
        value = "https://github.com/" + value.removeprefix("git@github.com:")
    return value


def student_id_from_repository_url(value: str) -> str:
    normalised = normalise_repo_url(value)
    try:
        parsed = urllib.parse.urlsplit(normalised)
    except ValueError:
        return "UNKNOWN"
    if parsed.hostname and parsed.hostname.lower() != "github.com":
        return "UNKNOWN"
    parts = [part for part in parsed.path.strip("/").split("/") if part]
    if len(parts) != 2:
        return "UNKNOWN"
    match = re.fullmatch(r"ca5-(\d{5})", parts[1], flags=re.IGNORECASE)
    return match.group(1) if match else "UNKNOWN"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def locate_bash() -> str | None:
    candidates: list[str] = []
    if os.name == "nt":
        candidates.extend(
            [
                r"C:\Program Files\Git\bin\bash.exe",
                r"C:\Program Files\Git\usr\bin\bash.exe",
            ]
        )
    found = shutil.which("bash")
    if found:
        candidates.append(found)
    return next((candidate for candidate in candidates if Path(candidate).exists()), None)


def request(url: str) -> tuple[int, bytes, str]:
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, response.read(), response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        return error.code, error.read(), error.headers.get("Content-Type", "")


def add_check(
    checks: list[dict[str, Any]],
    check_id: str,
    label: str,
    status: str,
    summary: str,
    evidence_file: str,
) -> None:
    checks.append(
        {
            "id": check_id,
            "label": label,
            "status": status,
            "summary": summary,
            "evidence_file": evidence_file,
        }
    )


def write_text(base: Path, relative: str, content: str) -> None:
    path = base / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def collect_git() -> tuple[dict[str, Any], str]:
    git = shutil.which("git")
    if not git:
        return {"available": False}, "Git executable was not found.\n"

    def call(*args: str) -> subprocess.CompletedProcess[str]:
        return run_command([git, "-C", str(ROOT), *args])

    inside = call("rev-parse", "--is-inside-work-tree")
    if inside.returncode != 0:
        return {"available": True, "inside_work_tree": False}, command_text(inside)

    branch = call("branch", "--show-current")
    head = call("rev-parse", "HEAD")
    status = call("status", "--porcelain=v1")
    remote = call("remote", "get-url", "origin")
    upstream = call("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
    sync = call("rev-list", "--left-right", "--count", "HEAD...@{upstream}")
    handover_commit = call("log", "-1", "--format=%H", "--", "evidence/handover.md")
    log = call("log", "-5", "--date=iso-strict", "--format=%H%x09%cI%x09%s")

    ahead: int | None = None
    behind: int | None = None
    if sync.returncode == 0:
        parts = sync.stdout.strip().split()
        if len(parts) == 2 and all(part.isdigit() for part in parts):
            ahead, behind = map(int, parts)

    remote_value = sanitise_remote(remote.stdout) if remote.returncode == 0 else ""
    commits = []
    if log.returncode == 0:
        for line in log.stdout.splitlines():
            parts = line.split("\t", 2)
            if len(parts) == 3:
                commits.append({"hash": parts[0], "committed_at": parts[1], "subject": parts[2]})

    data: dict[str, Any] = {
        "available": True,
        "inside_work_tree": True,
        "branch": branch.stdout.strip() if branch.returncode == 0 else "",
        "head": head.stdout.strip() if head.returncode == 0 else "",
        "working_tree_clean": status.returncode == 0 and not status.stdout.strip(),
        "status_porcelain": status.stdout.splitlines() if status.returncode == 0 else [],
        "remote": remote_value,
        "upstream": upstream.stdout.strip() if upstream.returncode == 0 else "",
        "ahead": ahead,
        "behind": behind,
        "handover_commit": handover_commit.stdout.strip() if handover_commit.returncode == 0 else "",
        "recent_commits": commits,
    }

    details = [
        f"Branch: {data['branch']}",
        f"HEAD: {data['head']}",
        f"Remote: {data['remote']}",
        f"Upstream: {data['upstream']}",
        f"Ahead/behind: {data['ahead']}/{data['behind']}",
        f"Handover commit: {data['handover_commit']}",
        "Working tree status:",
        status.stdout.rstrip() if status.stdout.strip() else "(clean)",
        "Recent commits:",
        log.stdout.rstrip() if log.stdout.strip() else "(none)",
    ]
    return data, "\n".join(details) + "\n"


def collect_runtime() -> tuple[dict[str, Any], str]:
    result: dict[str, Any] = {
        "service_started": False,
        "service_stopped": False,
        "api_status": None,
        "api_count": None,
        "api_events": [],
        "dashboard_status": None,
        "dashboard_title_found": False,
        "bash_exit_code": None,
    }
    details: list[str] = []

    if not APP.exists():
        return result, "app.py is missing.\n"

    port = free_port()
    environment = os.environ.copy()
    environment["PORT"] = str(port)
    process = subprocess.Popen(
        [sys.executable, str(APP)],
        cwd=ROOT,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    result["service_started"] = True

    try:
        ready = False
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if process.poll() is not None:
                break
            try:
                status, _, _ = request(f"http://127.0.0.1:{port}/")
                if status == 200:
                    ready = True
                    break
            except OSError:
                pass
            time.sleep(0.15)

        if not ready:
            details.append("The temporary local service did not become ready.")
        else:
            api_status, api_bytes, content_type = request(f"http://127.0.0.1:{port}/api/events")
            result["api_status"] = api_status
            result["api_content_type"] = content_type
            try:
                api_body = json.loads(api_bytes.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError):
                api_body = {"unparsed_body": api_bytes.decode("utf-8", errors="replace")}
            result["api_count"] = api_body.get("count") if isinstance(api_body, dict) else None
            result["api_events"] = api_body.get("events", []) if isinstance(api_body, dict) else []

            dashboard_status, dashboard_bytes, _ = request(f"http://127.0.0.1:{port}/")
            dashboard_text = dashboard_bytes.decode("utf-8", errors="replace")
            result["dashboard_status"] = dashboard_status
            result["dashboard_title_found"] = "Harbourview events" in dashboard_text

            bash = locate_bash()
            if bash:
                bash_result = run_command([bash, API_CHECK.as_posix(), str(port)])
                result["bash_exit_code"] = bash_result.returncode
                details.extend(
                    [
                        f"Bash command: bash scripts/check_api.sh {port}",
                        command_text(bash_result).rstrip(),
                    ]
                )
            else:
                details.append("Bash was not found; the supplied API check could not run.")

            details.extend(
                [
                    f"API status: {api_status}",
                    f"API count: {result['api_count']}",
                    f"Dashboard status: {dashboard_status}",
                    f"Dashboard title found: {result['dashboard_title_found']}",
                    "API body:",
                    json.dumps(api_body, indent=2, ensure_ascii=False),
                ]
            )
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        result["service_stopped"] = process.poll() is not None
        if process.stdout:
            remaining = process.stdout.read()
            if remaining:
                details.extend(["Service output:", remaining.rstrip()])
    return result, "\n".join(details) + "\n"


def copy_artifacts(build_root: Path) -> list[dict[str, Any]]:
    manifest: list[dict[str, Any]] = []
    for relative_text in ARTIFACT_PATHS:
        source = ROOT / relative_text
        if not source.is_file():
            continue
        destination = build_root / "artifacts" / relative_text
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        manifest.append(
            {
                "path": relative_text,
                "bytes": source.stat().st_size,
                "sha256": sha256(source),
            }
        )
    return manifest


def create_zip(build_root: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(build_root.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(build_root).as_posix())


def main() -> int:
    args = parse_args()
    mode = "practice" if args.practice else "final"
    generated = datetime.now(timezone.utc)
    timestamp = generated.strftime("%Y%m%d_%H%M%SZ")
    checks: list[dict[str, Any]] = []
    signals: dict[str, Any] = {}

    git_signal, git_output = collect_git()
    handover_fields = parse_labelled_file(HANDOVER)
    handover_student_id = safe_student_id(handover_fields.get("Student ID", ""))
    repository_student_id = student_id_from_repository_url(str(git_signal.get("remote", "")))
    student_id = (
        handover_student_id
        if handover_student_id != "UNKNOWN"
        else repository_student_id
    )

    with tempfile.TemporaryDirectory(prefix="ca5-snapshot-") as temp_name:
        build_root = Path(temp_name) / "snapshot"
        checks_dir = build_root / "checks"
        checks_dir.mkdir(parents=True)

        raw_result = run_command([sys.executable, str(RAW_CHECK)])
        raw_output = command_text(raw_result)
        write_text(build_root, "checks/01_protected_sources.txt", raw_output)
        raw_pass = raw_result.returncode == 0
        signals["protected_sources"] = {"pass": raw_pass, "exit_code": raw_result.returncode}
        add_check(
            checks,
            "protected_sources",
            "Protected raw sources",
            "PASS" if raw_pass else "FAIL",
            "Both protected sources are unchanged." if raw_pass else "A protected source is missing or changed.",
            "checks/01_protected_sources.txt",
        )

        working_json_signal: dict[str, Any] = {"exists": WORKING_JSON.exists(), "valid": False}
        json_details = ""
        if WORKING_JSON.exists():
            try:
                parsed = json.loads(WORKING_JSON.read_text(encoding="utf-8-sig"))
                updates = parsed.get("updates", []) if isinstance(parsed, dict) else []
                facts_match = updates_match_expected(updates)
                working_json_signal.update(
                    {
                        "valid": isinstance(parsed, dict) and isinstance(updates, list),
                        "source": parsed.get("source") if isinstance(parsed, dict) else None,
                        "received": parsed.get("received") if isinstance(parsed, dict) else None,
                        "update_count": len(updates) if isinstance(updates, list) else None,
                        "facts_match_supplied_source": facts_match,
                        "updates": updates if isinstance(updates, list) else [],
                    }
                )
                json_details = json.dumps(parsed, indent=2, ensure_ascii=False) + "\n"
            except (OSError, UnicodeError, json.JSONDecodeError) as error:
                json_details = f"JSON validation failed: {error}\n"
        else:
            json_details = "data/working/source-update.json does not exist.\n"
        json_pass = (
            bool(working_json_signal.get("valid"))
            and working_json_signal.get("source") == EXPECTED_JSON_SOURCE
            and working_json_signal.get("received") == EXPECTED_JSON_RECEIVED
            and working_json_signal.get("facts_match_supplied_source") is True
        )
        signals["working_json"] = working_json_signal
        write_text(build_root, "checks/02_working_json.txt", json_details)
        add_check(
            checks,
            "working_json",
            "Repaired working JSON",
            "PASS" if json_pass else "FAIL",
            "The working JSON is valid and contains the three supplied update facts." if json_pass else "The working JSON is missing, invalid or does not match the supplied update facts.",
            "checks/02_working_json.txt",
        )

        csv_result = run_command([sys.executable, str(DATA_VALIDATOR), str(CLEAN_CSV)])
        csv_output = command_text(csv_result)
        row_count: int | None = None
        if CLEAN_CSV.exists():
            try:
                with CLEAN_CSV.open(newline="", encoding="utf-8-sig") as handle:
                    row_count = sum(1 for _ in csv.DictReader(handle))
            except (OSError, UnicodeError, csv.Error):
                row_count = None
        csv_pass = csv_result.returncode == 0
        signals["clean_csv"] = {
            "exists": CLEAN_CSV.exists(),
            "valid": csv_pass,
            "record_count": row_count,
            "sha256": sha256(CLEAN_CSV) if CLEAN_CSV.is_file() else None,
        }
        write_text(build_root, "checks/03_clean_csv.txt", csv_output)
        add_check(
            checks,
            "clean_csv",
            "Clean CSV",
            "PASS" if csv_pass else "FAIL",
            "The clean CSV passes with five records." if csv_pass else "The clean CSV is absent or does not pass the supplied validator.",
            "checks/03_clean_csv.txt",
        )

        if HANDOVER.exists():
            handover_result = run_command([sys.executable, str(HANDOVER_VALIDATOR), str(HANDOVER)])
            handover_output = command_text(handover_result)
            handover_pass = handover_result.returncode == 0
            handover_status = "PASS" if handover_pass else "FAIL"
            handover_summary = (
                "The final handover contains all required entries."
                if handover_pass
                else "The final handover is incomplete or structurally invalid."
            )
        elif args.practice:
            handover_output = "Practice mode: evidence/handover.md is correctly reserved for the recording.\n"
            handover_pass = False
            handover_status = "SKIP"
            handover_summary = "The final handover is intentionally absent in practice mode."
        else:
            handover_output = "evidence/handover.md does not exist.\n"
            handover_pass = False
            handover_status = "FAIL"
            handover_summary = "The final handover is missing."

        repo_url = handover_fields.get("Repository URL", "")
        issue_url = handover_fields.get("Issue URL", "")
        identity_signal = handover_identity(student_id, repo_url, issue_url)
        identity_pass = all(identity_signal.values())
        if not args.practice and handover_pass and not identity_pass:
            handover_status = "FAIL"
            handover_summary = "The handover exists, but its student ID or GitHub URLs are invalid."
            handover_pass = False
        signals["handover"] = {
            "exists": HANDOVER.exists(),
            "valid": handover_pass,
            "fields": handover_fields,
            "identity_checks": identity_signal,
        }
        write_text(build_root, "checks/04_handover.txt", handover_output)
        add_check(
            checks,
            "handover",
            "Final handover",
            handover_status,
            handover_summary,
            "checks/04_handover.txt",
        )

        runtime_signal, runtime_output = collect_runtime()
        signals["runtime"] = runtime_signal
        write_text(build_root, "checks/05_runtime_api_dashboard.txt", runtime_output)
        api_pass = (
            runtime_signal.get("service_started") is True
            and runtime_signal.get("service_stopped") is True
            and runtime_signal.get("api_status") == 200
            and runtime_signal.get("api_count") == 5
            and runtime_signal.get("bash_exit_code") == 0
        )
        dashboard_pass = (
            runtime_signal.get("dashboard_status") == 200
            and runtime_signal.get("dashboard_title_found") is True
        )
        add_check(
            checks,
            "api_runtime",
            "Snapshot temporary-service API and Bash check",
            "PASS" if api_pass else "FAIL",
            "The supplied check received HTTP 200 with five events." if api_pass else "The API, Bash check or temporary service lifecycle did not pass.",
            "checks/05_runtime_api_dashboard.txt",
        )
        add_check(
            checks,
            "dashboard_runtime",
            "Snapshot temporary-service dashboard route",
            "PASS" if dashboard_pass else "FAIL",
            "The dashboard route returned the supplied page." if dashboard_pass else "The dashboard route could not be verified.",
            "checks/05_runtime_api_dashboard.txt",
        )

        handover_repo_normalised = normalise_repo_url(repo_url)
        remote_normalised = normalise_repo_url(str(git_signal.get("remote", "")))
        repo_match = bool(handover_repo_normalised and remote_normalised) and handover_repo_normalised == remote_normalised
        git_signal["handover_repository_matches_remote"] = repo_match
        signals["git"] = git_signal
        write_text(build_root, "checks/06_git_repository.txt", git_output)
        repository_name_pass = (
            repository_student_id != "UNKNOWN"
            and repository_student_id == student_id
        )
        signals["repository_identity"] = {
            "remote_student_id": repository_student_id,
            "reported_student_id": student_id,
            "repository_name_matches_ca5_student_id": repository_name_pass,
        }
        add_check(
            checks,
            "repository_identity",
            "Repository name and student ID",
            "PASS" if repository_name_pass else "FAIL",
            (
                f"The origin repository is named ca5-{student_id}."
                if repository_name_pass
                else "The origin repository must be named ca5- followed by the same five-digit student ID."
            ),
            "checks/06_git_repository.txt",
        )
        git_pass = (
            git_signal.get("inside_work_tree") is True
            and git_signal.get("working_tree_clean") is True
            and bool(git_signal.get("remote"))
            and bool(git_signal.get("upstream"))
            and git_signal.get("ahead") == 0
            and git_signal.get("behind") == 0
        )
        if not args.practice:
            git_pass = git_pass and bool(git_signal.get("handover_commit")) and repo_match
        add_check(
            checks,
            "git_repository",
            "Git repository state",
            "PASS" if git_pass else "FAIL",
            "The repository is clean and synchronized with its remote." if git_pass else "The repository is dirty, unsynchronized, missing its handover commit or mismatched with the handover URL.",
            "checks/06_git_repository.txt",
        )

        manifest = copy_artifacts(build_root)
        failed = [check for check in checks if check["status"] == "FAIL"]
        overall = (
            "PRACTICE_COMPLETE" if args.practice and not failed else
            "PRACTICE_NEEDS_WORK" if args.practice else
            "READY" if not failed else
            "NOT_READY"
        )

        report: dict[str, Any] = {
            "schema_version": "1.3",
            "tool_version": "1.3.0",
            "assessment": "Core Skills CA5",
            "snapshot_mode": mode,
            "generated_at_utc": generated.isoformat(),
            "student_id": student_id,
            "overall_status": overall,
            "checks": checks,
            "signals": signals,
            "artifact_manifest": manifest,
            "requirements_to_verify_separately": SEPARATE_REQUIREMENTS,
            "privacy_note": (
                "The snapshot collects only named CA5 project artifacts and local check results. "
                "It does not collect environment variables, shell history, tokens or unrelated files."
            ),
            "student_notice": (
                "This snapshot checks only the named technical items shown. It may not detect every "
                "problem. Use the CA5 brief and checklist to verify all requirements before submission."
            ),
        }

        summary_lines = [
            "Core Skills CA5 Submission Snapshot",
            f"Mode: {mode}",
            f"Generated (UTC): {generated.isoformat()}",
            f"Student ID: {student_id}",
            f"Overall status: {overall}",
            "",
            "Snapshot scope: only the named technical items below are checked. The script may not",
            "detect every problem. Use the CA5 brief and checklist to verify all requirements.",
            "",
            "Named technical checks:",
        ]
        summary_lines.extend(
            f"[{check['status']}] {check['label']}: {check['summary']}" for check in checks
        )
        summary_lines.extend(["", "Requirements the student must verify separately before submission:"])
        summary_lines.extend(f"- {item}" for item in SEPARATE_REQUIREMENTS)
        summary_lines.extend(
            [
                "",
        "This snapshot supports verification.",
            ]
        )

        write_text(build_root, "SUMMARY.txt", "\n".join(summary_lines) + "\n")
        write_text(
            build_root,
            "report.json",
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        )

        if args.practice:
            filename = f"CA5_Practice_Diagnostic_{timestamp}.zip"
        elif overall == "READY":
            filename = f"CA5_Submission_{student_id}_{timestamp}.zip"
        else:
            filename = f"CA5_NOT_READY_{student_id}_{timestamp}.zip"
        output_path = OUTPUT_DIR / filename
        create_zip(build_root, output_path)

    print("\n".join(summary_lines))
    print()
    print(f"Snapshot ZIP: {output_path}")
    print(f"File fingerprint (SHA-256): {sha256(output_path)}")
    if args.practice:
        print("Practice diagnostic only: do not upload this ZIP to Moodle.")
        return 0
    if overall != "READY":
        print("Do not submit a NOT_READY ZIP. Fix the failed checks and run the script again.")
        return 1
    print("READY: upload this ZIP to Moodle without renaming or modifying it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


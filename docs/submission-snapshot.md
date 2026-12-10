# CA5 submission snapshot

The supplied snapshot script records a consistent technical view of the completed CA5 repository. This snapshot supports verification.

## Practice mode in class

Near the CAP-3 checkpoint, run:

```bash
python3 scripts/create_submission_snapshot.py --practice
```

The resulting `CA5_Practice_Diagnostic_...zip` shows which technical checks currently pass. The final handover may be skipped in this mode. Do not upload a practice ZIP to Moodle.

The snapshot checks only the named technical items shown. It can point out missing or undetected evidence, but it may miss other problems. Use the CA5 brief and checklist to verify all requirements.

## Final mode

After the final handover has been committed and pushed, the GitHub Issue has been completed, and the demonstration service has been stopped, run this as the final technical command in the recording:

```bash
python3 scripts/create_submission_snapshot.py --final
```

The script deliberately refuses to run without one of the two mode arguments. This prevents an accidental practice run from being mistaken for the final snapshot.

The script:

1. verifies both protected sources;
2. reads and checks the working JSON;
3. runs the supplied CSV and handover validators;
4. starts a temporary local service on a free port;
5. runs the Bash API check and requests the API and dashboard;
6. stops its temporary service;
7. records a limited Git status and recent commit summary;
8. copies only named CA5 artifacts;
9. creates a ZIP in `submission/`.

A successful final file begins `CA5_Submission_`. A file beginning `CA5_NOT_READY_` contains useful diagnostics but must not be submitted. Fix the reported problems and run the script again.

Keep the recording running until the script finishes and its `READY` status and generated filename are visible. Then download the ZIP without renaming or modifying it and stop the Codespace.

The script intentionally does not collect environment variables, shell history, credentials, tokens, the `.git` directory or unrelated files.

## Contents of the ZIP

- `SUMMARY.txt`: a short human-readable result;
- `report.json`: structured results and observable project signals;
- `checks/`: exact output or summaries from each technical check;
- `artifacts/`: selected CA5 files with a SHA-256 manifest in `report.json`.

SHA-256 is a digital fingerprint used to verify that a packaged file has not changed.

The script cannot inspect every CA5 requirement. The student must separately verify the required live actions, narration, GitHub access, Issue state, private-port visibility, shutdown actions and Moodle submission details against the brief and checklist.


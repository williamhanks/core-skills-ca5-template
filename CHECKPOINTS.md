# CA5 workspace checkpoints

This is one continuous project. Do not make separate “classwork” and “CA5” copies.
The checkpoints below show what should persist in the repository after each phase.

## Starting state

- The protected files in `data/raw/` are unchanged.
- `data/working/source-update.json` does not exist.
- `data/clean/events.csv` does not exist.
- The supplied Bash check does not yet pass.
- `evidence/handover.md` does not exist.

## CAP-1 checkpoint — workspace and evidence sources

- The private repository and support Issue exist.
- The lecturer has repository access.
- The Codespace has been opened and the starting state inspected.
- Both protected raw sources still pass the raw-source check.

## CAP-2 checkpoint — validated data

- `data/working/source-update.json` exists as a separate repaired copy and parses as valid JSON.
- `data/clean/events.csv` passes the supplied validator.
- The working JSON and clean CSV agree with the source-update facts.
- Both protected raw sources still pass the raw-source check.
- `evidence/handover.md` is still absent. It is reserved for the recorded final verification.

## CAP-3 checkpoint — working system and saved progress

- The Bash API check agrees with the supplied service contract and passes.
- The private dashboard shows five events.
- A progress commit has been pushed.
- The support Issue contains a concise progress comment and states the next action.
- `python3 scripts/create_submission_snapshot.py --practice` has been run once; its practice ZIP is not submitted.

## Home recording checkpoint — final evidence and handover

- `evidence/handover.md` has been created from its template and completed using `vi`.
- The handover checker passes.
- The raw-source, JSON, CSV, API and dashboard checks have been rerun live.
- One corrected event has been traced from the source update through the clean CSV, API and dashboard.
- The final handover change has been inspected, staged, committed, pushed and verified with Git CLI.
- The final Issue comment links the commit; the Issue is closed only after all checks pass.
- The demonstration service has been stopped.
- `python3 scripts/create_submission_snapshot.py --final` has run as the final technical command; its `READY` result and generated filename were shown in the recording.
- The ZIP has been downloaded without renaming or modification.
- The Codespace has been stopped after the ZIP was downloaded.


# Cloud Data Support Ticket — Starter Repository

This single repository supports both the Week 12 CAP work and the Core Skills CA5 capstone. Keep working in the same repository: the class checkpoints create genuine progress, while the final handover and live verification are completed during the recording.

Official template: `https://github.com/williamhanks/core-skills-ca5-template`. Create a private repository named `ca5-<StudentID>` from that template and invite the lecturer account `williamhanks` as a collaborator.

Read the assessment brief, create the supplied support Issue and inspect `CHECKPOINTS.md` before changing the project. The Issue describes the problem and acceptance checks; the files themselves contain the evidence needed to decide the repairs.

## Expected starting state

- Both protected files in `data/raw/` must remain unchanged.
- The raw source-update JSON contains a syntax fault. Its repaired working copy does not exist yet.
- The clean CSV does not exist, so the CSV validator cannot pass yet.
- The supplied Bash check requests a path that does not match the service contract and therefore receives HTTP 404.
- `evidence/handover.md` does not exist. It is reserved for the recorded final verification.

You should not need to edit `app.py`, `scripts/validate_data.py`, `scripts/check_raw_sources.py`, `scripts/validate_handover.py` or `static/index.html`. Those are supplied system components rather than construction tasks.

## Project map

```text
CHECKPOINTS.md                       class-to-home phase boundary
data/raw/events-raw.csv              protected event source
data/raw/source-update-raw.json      protected update source containing a syntax fault
data/working/                        repaired source-update working copy
data/clean/                          corrected event working copy
docs/service-contract.md             API method, path, status and response contract
evidence/handover-template.md        final handover template
scripts/check_raw_sources.py         protected-source check
scripts/validate_data.py             clean-CSV validator
scripts/validate_handover.py         final-handover structure check
scripts/check_api.sh                 Bash API check containing one controlled fault
scripts/create_submission_snapshot.py practice/final diagnostic ZIP builder
submission/                          ignored output location for generated ZIPs
static/index.html                    supplied dashboard
app.py                               supplied local service and JSON API
```

## Supplied checks

Confirm that the protected sources are unchanged:

```bash
python3 scripts/check_raw_sources.py
```

Validate the repaired working JSON:

```bash
python3 -m json.tool data/working/source-update.json
```

The validator expects the path to the working CSV:

```bash
python3 scripts/validate_data.py data/clean/events.csv
```

The service uses port 8000:

```bash
python3 app.py
```

Run the API check in another terminal after the service starts:

```bash
bash scripts/check_api.sh 8000
```

The final handover checker expects the path to the completed note:

```bash
python3 scripts/validate_handover.py evidence/handover.md
```

Near the class checkpoint, create a practice diagnostic:

```bash
python3 scripts/create_submission_snapshot.py --practice
```

After every final task is complete, create the Moodle submission snapshot:

```bash
python3 scripts/create_submission_snapshot.py --final
```

The script requires either `--practice` or `--final`; running it without a mode only displays an error and the two valid commands. Read `docs/submission-snapshot.md` before the final run. Do not submit a practice or `NOT_READY` ZIP.

These commands run supplied checks. They do not make the repair decisions or prove that a written explanation is accurate.

## Safety

- Keep `data/raw/events-raw.csv` unchanged.
- Keep `data/raw/source-update-raw.json` unchanged; repair a copy in `data/working/`.
- Keep the forwarded port private.
- Do not add tokens, passwords or personal data to the repository.
- Stop the service and Codespace when finished.


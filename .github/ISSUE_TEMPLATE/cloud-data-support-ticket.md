---
name: Cloud data support ticket
about: Track the CA5 data, API and dashboard repair
title: "CA5 support ticket — replace with student ID"
labels: ""
assignees: ""
---

## Reported problem

The community-events dashboard is not ready for handover:

- the raw CSV contains three data-quality problems;
- the protected source-update JSON contains a syntax fault and cannot yet be used as evidence;
- the Bash API check returns HTTP 404 rather than the successful response in the service contract;
- the final handover note has not yet been created.

## Evidence sources

Preserve both files in `data/raw/`. Create working copies and use the repaired source-update JSON as the authority for the three CSV corrections. Compare the Bash check with `docs/service-contract.md` rather than guessing an endpoint.

Record what each failed check establishes. Do not change a protected source merely to make a validator pass.

## Acceptance checks

- [ ] Both raw source files preserved
- [ ] Repaired working JSON created separately and validated
- [ ] Separate clean CSV created using the three authoritative updates
- [ ] Clean CSV passes the supplied validator
- [ ] API check repaired and returns `200 OK`
- [ ] JSON response contains five corrected events
- [ ] Dashboard opens through the private forwarded port
- [ ] Progress commit pushed and progress comment added
- [ ] `evidence/handover.md` created with `vi`, completed and structurally verified during recording
- [ ] Final focused change committed and pushed with Git CLI during recording
- [ ] Final comment links the commit and summarises the passed checks

## Progress note

Add a short comment after the class checkpoint. State the checks that pass and the next action reserved for the recording.

## Closure rule

Close this Issue manually only after every support-ticket acceptance check above has been verified. The submission snapshot is the later packaging/checking step and is not part of Issue closure.


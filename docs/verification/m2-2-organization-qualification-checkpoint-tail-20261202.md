# M2-2 Organization qualification checkpoint + tail replay

## Scope and status

This run validates the existing Organization qualification input contract across a durable checkpoint, later revocation event, process reopen, and historical `as_of_tick` reads. It does not add an application-level producer or close M2-2/U7.

The test change was present in the working tree at base HEAD `2e76141dc60402b40e011a8206e2d79e77bcf2cd`. The run therefore validates that exact worktree state, including the uncommitted test change. It is not evidence for a committed slice or a different branch tip.

## Environment and command

- Python: `3.12.2`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `TEMP` and `TMP`: run-local directory on F: `F:\paralls-verification\thread-a\org-qualification-checkpoint-tail-20261202-rerun-01\temp`
- Test command: `D:\Temp\paralls-g0-py312\Scripts\python.exe -m pytest -q backend/tests/test_organization_qualification_runtime.py`
- Result: exit code `0`, `33 passed, 2 warnings in 0.33s`
- `git diff --check`: exit code `0`
- P-1 scan of staged additions: `added_lines=121 patterns_scanned=5 credential_pattern_hits=0`. Raw scan output: `F:\paralls-verification\thread-a\org-qualification-checkpoint-tail-20261202-rerun-01\p1-scan.log`.

Raw output is under `F:\paralls-verification\thread-a\org-qualification-checkpoint-tail-20261202-rerun-01\`: `environment.log`, `pytest.log`, `exit-code.txt`, `call-sites.log`, `test-file-sha256.txt`, `base-head.txt`, and `git-status.txt`.

## Covered behavior

The checkpoint captures a committed qualification grant. A later revocation is committed as tail data. After closing and reopening the durable event store, full replay and checkpoint + tail replay produce equal state, source revision vector, and applied event IDs. The query allows the subject at tick 19 and denies at tick 20, the revocation's effective start.

## Static call-site evidence

The run-local `call-sites.log` was produced by `rg -n "OrganizationQualificationAuthority|qualification_at\(|qualification_stream\(" backend/app backend/tests`.

- Runtime definitions are in `backend/app/gameplay/organization_qualification_runtime.py` (`qualification_stream` at 61, `qualification_at` at 111, `OrganizationQualificationAuthority` at 141).
- Calls are found in `backend/tests/test_organization_qualification_runtime.py`.
- No application-layer command assembly call to `record` or consumer call to `qualification_at` was found under `backend/app`.
- This is a source search, not runtime production-path evidence.

## Acceptance classification

- **Verified**: Organization qualification focused runtime suite, durable reopen, checkpoint + tail equivalence, and historical grant/revoke boundary.
- **Static only**: absence of application-layer production assembly, based on the recorded `rg` scan.
- **Not verified**: production command assembly, B-owned positive `GameplayReadAs`, selector/session/authoritative-clock wiring, cross-role/cross-faction isolation, historical reader behavior, expired/unknown reader behavior, B reader durable reopen and checkpoint + tail replay, full backend, frozen selections, Harness all, production Gate, deployment, live Unreal transport, and complete siege.
- M2-2/U7 remains incomplete.

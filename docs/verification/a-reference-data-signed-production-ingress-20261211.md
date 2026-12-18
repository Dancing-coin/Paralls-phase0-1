# ReferenceData signed production ingress

Date: 2026-12-11  
Status: implemented and verified in the mixed A worktree

## Contract

The production API accepts a signed `ReferenceDatasetCommandReceipt` at `/api/v2/information/reference-data-command`. The signer must be explicitly configured under `REFERENCE_DATA_AUTHORITY_SECRETS_JSON`, keyed by its authority reference. The runtime maps the verified receipt to principal and source `authority:reference_data`, then calls the existing `ReferenceDataAuthority` register/correct/revoke writer.

The signed command catalog accepts canonical Pack names `information.register_dataset`, `information.correct_dataset`, and `information.revoke_dataset`, plus the existing runtime input names `reference_data.register`, `reference_data.correct`, and `reference_data.revoke`. The signature covers authority and receipt identity, command, idempotency key, expected revision, cause/correlation, submission time, and the complete typed dataset payload or dataset reference. Wrong signatures reject before writes. The existing event names, payloads, authority-only event visibility, lifecycle rules, idempotency receipts, and stream CAS remain in force. Successful commands dispatch their `world.reference_data.scoped_projection` outbox entries.

Dataset reads remain authority-only through the existing `ReferenceDataAuthority.view_for` path. This change does not add a `GameplayReadAs` dataset mapping.

## Changed paths

- `backend/app/gameplay/reference_data_runtime.py`: signed receipt contract, canonical-byte signature check, command mapping and domain submission.
- `backend/app/gameplay/m6_5_siege_runtime.py`: constructs the ReferenceData authority with the dedicated signer map.
- `backend/app/config.py`: loads `REFERENCE_DATA_AUTHORITY_SECRETS_JSON` with the existing secret-map validation requiring secrets of at least 32 characters.
- `backend/app/main.py`: signed production route and post-commit outbox dispatch. Current unified A-thread ownership of `main.py` is recorded in `docs/v2-coordination/BOUNDARIES.md` and `PROTOCOL.md`.
- `backend/tests/test_infra_reference_data_license_admission.py` and `backend/tests/test_information_production_wiring.py`: signer, canonical/legacy command names, exact retry, tampered signature, stale CAS, route, authority-only visibility, and outbox dispatch.
- `docs/verification/selection/reference_data.json` and `docs/verification/selection/information-owner-closure.json`: add ingress tests to the regression selections.

## Verification

Environment: Python `3.12.2`, SQLite `3.43.1`, `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`, and `app.__file__` at `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`. Pytest temp and output root: `F:\paralls-verification\thread-a\a-reference-data-signed-ingress-20261211-03\`.

| Check | Result | Scope |
|---|---|---|
| Focused pytest | `32 passed, 6 warnings`, exit `0` | ReferenceData lifecycle, signed ingress, Information route, Pack registration |
| ReferenceData frozen/current selection | `18 selected, 0 problems, 0 improvements`, exit `0` | Signed writer aliases, bad-signature zero write, stale-revision zero write |
| Information Owner closure selection | `6 selected, 0 problems, 0 improvements`, exit `0` | Valid route commit/outbox dispatch and invalid-signature zero write |
| Route behavior | Included in focused suite and Information Owner selection | FastAPI `TestClient` and in-memory EventStore with production schema registry |

Raw focused output and selection reports are under `F:\paralls-verification\thread-a\a-reference-data-signed-ingress-20261211-03\`. Frozen-baseline full suite and Harness `all` were not run for this unit.

## Remaining gaps

- **Verified at mixed A-worktree scope:** receipt validation, separate signer configuration path, signed route, canonical and legacy command names, exact idempotent retry, stale-CAS and invalid-signature zero writes, authority-only event output and outbox dispatch.
- **Static:** deployment must provide `REFERENCE_DATA_AUTHORITY_SECRETS_JSON` for authorized signers. No production secret or deployment manifest was configured or inspected in this unit.
- **Unverified:** external deployment with a real signer, durable store close/reopen through the HTTP route, actor-facing dataset reads (not added here), clean checkout, isolated commit, integration, full backend, Harness `all`, and M8.
- The signed external command enters the existing Information Owner writer directly. This unit does not claim an L5 reaction for dataset lifecycle commands.

No commit, push, merge, integration change, or user-data cleanup was performed.

## Durable-reopen and configuration verification refresh

The signed writer was additionally exercised through `DurableGameplayEventStore`: register, close, reopen with the same EventSchema registry, replay the exact signed receipt, and read the authority view. The original event was returned as `duplicate_replayed`; no second event was written. Configuration reload also proves the dedicated signer map is read from `REFERENCE_DATA_AUTHORITY_SECRETS_JSON`.

## Route-level durable-store reopen follow-up — 2026-12-11

The signed HTTP route was additionally exercised through `TestClient` with a `DurableGameplayEventStore`. After the first `new_commit`, the SQLite store was closed and reopened, the runtime was rebuilt with the same signer, and the exact same receipt was submitted through the route again. The endpoint returned HTTP `200` with `duplicate_replayed`; one original event remained and its ID was unchanged. Exact environment and raw probe evidence are in `docs/verification/a-reference-data-http-durable-reopen-20261211.md` and `F:/paralls-verification/thread-a/a-reference-data-http-durable-reopen-20261211-01/`.

This is a route + durable-store reopen within one Python process and `TestClient`. A production ASGI process restart, deployed signer configuration, clean checkout, integration, full backend, Harness `all`, and M8 remain unverified.

Final focused command now includes `test_config_runtime_modes.py` and returned `59 passed, 6 warnings`, exit `0`. ReferenceData selection now has 20 nodes and returned `20/0/0`; Information Owner closure remains `6/0/0`. Python `3.12.2`, SQLite `3.43.1`, and A-worktree `app.__file__` were checked. Raw output is under `F:/paralls-verification/thread-a/a-reference-data-durable-ingress-final-20261211-02/`.

This closes the unit-level durable reopen gap. External deployment signer configuration, clean checkout, isolated commit, integration, full backend, Harness `all`, and M8 remain unverified.

## Current selection rerun — 2026-12-11

After the manifest reached its final 20-node form, both current selections were rerun from the A mixed worktree with the frozen comparison runner. Python was `3.12.2`, SQLite was `3.43.1`, and `app.__file__` resolved inside this worktree.

- `reference_data.json`: `selected=20 problems=0 improvements=0`, exit `0`.
- `information-owner-closure.json`: `selected=6 problems=0 improvements=0`, exit `0`.
- Commands used `docs/verification/absorb-main-3bf3418e/compare_selection.py` against this A worktree. Raw logs and exit files are under `F:/paralls-verification/thread-a/a-reference-data-final-current-20261211-01/`.
- `TEMP`, `TMP`, and `TMPDIR` pointed to `F:/paralls-verification/thread-a/tmp-a-reference-data-final-current-20261211-01/`. No D-drive temporary output was used.

This is current mixed-worktree selection evidence. It does not establish clean checkout, isolated commit, deployment, HTTP-process restart/reopen, integration, full backend, Harness `all`, or M8.

The current focused rerun also exercised the four relevant modules directly:

```powershell
$env:PYTHONPATH='F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend'
F:\codex-temp\thread-a-python312\Scripts\python.exe -m pytest -q backend/tests/test_infra_reference_data_license_admission.py backend/tests/test_information_production_wiring.py backend/tests/test_config_runtime_modes.py backend/tests/test_reference_data_pack.py
```

Result: `59 passed, 6 warnings`, exit `0`. The imported `app` path was printed immediately before pytest and resolved to the A worktree. `TEMP`, `TMP`, and `TMPDIR` pointed to `F:/paralls-verification/thread-a/tmp-a-reference-data-focused-current-20261211-01/`. The raw log and exit code are in `F:/paralls-verification/thread-a/a-reference-data-focused-current-20261211-01/`.

A fresh docs Harness run after H-A-787 returned all six docs checks proved, `overall_docs_passed=True`, `overall_harness_passed=True`, cleanup passed, exit `0`. Export: `F:/paralls-verification/thread-a/a-reference-data-ledger-final-docs-20261211-01/`; raw CLI output: `F:/paralls-verification/thread-a/tmp-a-reference-data-ledger-final-docs-20261211-01/harness-docs.log`.

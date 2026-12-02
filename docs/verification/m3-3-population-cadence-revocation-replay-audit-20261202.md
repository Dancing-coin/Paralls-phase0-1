# M3-3 Population cadence revocation replay audit

## Scope and classification

- Audited A-tip `1be39679a48c9391637bad4341ecf169f9f86738` on 2026-12-02.
- The Organization historical qualification contract requested in the latest B feedback is already present as `gameplay.organization.membership_qualification_recorded@1`. Its status and current test evidence are recorded in `m2-2-organization-qualification-contract-status-20261202.md`.
- This audit covers the cadence-revocation idempotent retry branch in `backend/app/population_continuity/runtime_publication.py`. The runtime is not assigned in `docs/v2-coordination/BOUNDARIES.md`, so this is static review only and no code or tests were changed.

## Static findings

- `RuntimeCadencePublisher.revoke_cadence` builds the expected event payload, reads the prior result with `get_by_idempotency`, loads the first committed event when present, and compares only that event payload before returning `duplicate_replayed` (`runtime_publication.py:52-106`). The success branch does not call `replay_duplicate` or verify the transaction, idempotency digest, complete event vector, event type, command identity, or resulting stream revisions.
- The shared `replay_duplicate` helper performs those receipt, transaction, payload-digest, event-vector, and event-identity checks (`owner_runtime_base.py:44-110`). Other gameplay writers use this helper. This difference is a candidate M3-3 consistency gap.
- Durable snapshot loading validates transaction/result/event consistency (`event_store.py:894-916`), which rejects several persisted corruption forms before the runtime can read them. This does not verify the revocation writer's direct retry branch against a deliberately altered in-memory result or monkeypatched store response.
- Existing tests cover an exact duplicate, a changed payload, invalid caller principal, and durable effects of revocation. They do not exercise a malformed duplicate receipt. The runtime file and the related main assembly are outside A's declared ownership, so fixing this candidate requires an ownership decision first.

## Verified commands and raw output

Environment was verified with `D:\Temp\paralls-g0-py312\Scripts\python.exe`.

```text
python=3.12.2
sqlite=3.43.1
app=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py
```

Focused command

```powershell
& $python312 -m pytest -q backend/tests/test_population_durable_cadence_recovery.py backend/tests/test_inventory_cadence_revocation_commit.py
```

Result

```text
35 passed, 2 warnings in 3.76s
exit code 0
```

Raw output is in `F:/paralls-verification/thread-a/m3-3-cadence-revocation-audit-20261202-1be39679/`.

## Status

- Verified: the two focused existing test files pass at this A tip, and Python, SQLite, and the imported `app` path match the required environment.
- Static only: direct retry validation differs from the shared `replay_duplicate` contract, and the existing test cases do not cover malformed retry receipts.
- Unverified: behavior with a forged or damaged in-memory receipt, and any correction to the unassigned runtime or its assembly.
- This audit does not complete M3-3, M2-2/U7, or Architecture v2.

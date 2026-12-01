# M3-3 Organization replay current-tip audit

## Scope

- Branch: `thread-a/ownership-bond-followup-20261121`
- Tip: `51ccee42a5929ab4271d8876401df423b37f608d`
- A-owned Organization/qualification and adjacent Facility/holdings/package migration paths only.
- Shared storage, common-boundary, B-owned, and unassigned paths were not modified.

## Evidence

The static scan is retained at `F:/paralls-verification/thread-a/m3-3-organization-replay-current-20261202-51ccee42/replay-scan.log`.

```text
rg -n "get_by_idempotency|get_idempotency_record|replay_duplicate" \
  backend/app/gameplay/organization_government_runtime.py \
  backend/app/gameplay/facility_integrity_runtime.py \
  backend/app/gameplay/holdings_runtime.py \
  backend/app/gameplay/package_migration_runtime.py
```

All discovered Organization duplicate paths either call `replay_duplicate` before returning a duplicate result or delegate to a method that does so. The Facility integrity `get_idempotency_record` call is a new-command precheck before `apply_delta`, whose committed duplicate path is covered by the shared helper. Holdings and package migration call the helper directly.

Focused tests were run with Python `3.12.2`, `PYTHONPATH` set to the A worktree backend, and output under `F:/paralls-verification/thread-a/m3-3-organization-replay-current-20261202-51ccee42/`.

```text
pytest -q \
  backend/tests/test_organization_government_operations.py \
  backend/tests/test_organization_window_copy_isolation.py \
  backend/tests/test_organization_qualification_runtime.py \
  backend/tests/test_inf4v_production_work_contribution_acceptance.py \
  backend/tests/test_infra_organization_branch_scenario.py
```

Result: `60 passed, 2 warnings in 1.50s`.

## Classification

- **已验证**: focused Organization and qualification replay-related tests.
- **仅静态**: complete call-site classification and absence of a new bypass in the scanned files.
- **未覆盖**: full repository M3-3, common-boundary and B-owned runtimes, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege.

No production code change was warranted by this audit. It does not claim M3-3 or Architecture v2 completion.

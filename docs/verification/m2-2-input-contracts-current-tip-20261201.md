# M2-2 authoritative input contracts current-tip verification

## Baseline

- Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `342b6d03cb5965323538959d3ee3fcee3a5f3bc7`
- Python: `3.12.2` from `D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe`
- SQLite: `3.43.1`
- Import check: `app.__file__` resolved to `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- Raw output: `F:\\paralls-verification\\thread-a\\m2-2-input-contracts-current-tip-20261201-01\\`

## Verification

The combined focused run used the current A worktree and returned `82 passed, 6 warnings`.

```text
PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend
D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe -m pytest -q \\
  backend/tests/test_organization_qualification_runtime.py \\
  backend/tests/test_facility_gate_layered_runtime.py \\
  backend/tests/test_place_passability_runtime.py \\
  backend/tests/test_siege_physical_input_runtime.py
82 passed, 6 warnings
```

This run verifies the Organization qualification writer and historical reader, Facility/Production source and revision contracts, signed Presence input, passability persistence, rejection zero-write paths, idempotent replay, and durable reopen tests that are present in the selected files.

## Delivered contracts

- Organization qualification contract: `docs/verification/m2-2-organization-qualification-20261201.md`, implementation commit `8512c572`, contract/evidence commit `dc2add1c`.
- Facility/Production to Presence contract: `docs/verification/m2-2-facility-presence-source-contract-20261201.md`, implementation commit `900945b0`.
- The Organization stream uses `gameplay.organization.membership_qualification_recorded@1` with role/faction selectors, half-open effective ticks, source stream/revision, predecessor linkage, durable receipt validation, and `unknown` on missing or corrupt history.
- Presence consumes the signed Facility/Production inputs and Place passability chain with pinned source revisions and event time. Missing historical time remains unavailable rather than inferred.

## Remaining scope

- B still owns the positive `GameplayReadAs` adapter for Morale and Presence, selector evaluation, session binding, cross-role and cross-faction reads, expired qualification behavior, and qualification checkpoint plus tail replay.
- This evidence does not verify production Gate values, a full backend run, Harness all, deployment, live Unreal transport, or the complete siege.
- M1-3 scheduler work remains blocked on the M1-5 temporal-process contract, scheduler ownership, cadence, revision/threshold/pause/handoff/version boundaries, and non-zero rate-bearing Pool declarations. No scheduler semantics were inferred here.

## Conclusion level

- Focused input contracts: **已验证**.
- Contract-to-`GameplayReadAs` positive reader: **未覆盖，待 B 接线**.
- Full Architecture v2 or M2-2/U7: **未完成**.

## Current A-tip recheck | 2026-12-01

- HEAD: `7d252d1c44f93acb9a250e822a00d84342614421` before this evidence update.
- Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under this A worktree were rechecked.
- Corrected focused command:

```text
PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend
D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe -m pytest -q \\
  backend/tests/test_organization_qualification_runtime.py \\
  backend/tests/test_facility_gate_layered_runtime.py \\
  backend/tests/test_place_passability_runtime.py \\
  backend/tests/test_presence_owner_admission.py \\
  backend/tests/test_population_presence_replay_participant.py
85 passed, 6 warnings in 4.07s
```

- Raw output: `F:\\paralls-verification\\thread-a\\m2-2-authoritative-contracts-current-tip-20261201-02\\` (`environment.log`, `focused.log`).
- An initial command referenced the nonexistent `test_facility_presence_source_contract.py` and collected no tests. The corrected command above is the only result counted.
- This recheck covers the Organization qualification and Facility/Presence input tests at the current A tip. It does not implement or verify B-owned positive `GameplayReadAs`, cross-role/cross-faction reads, expiration through the subject reader, or qualification checkpoint + tail reconstruction. M2-2/U7 remains incomplete.

## Final A-tip direct verification | 2026-12-01

- A branch HEAD: `2d38f92350720aeed0b33af60f889a7acdba1be4`.
- Environment: Python `3.12.2`, SQLite `3.43.1`, `app.__file__` resolved to `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`.
- Command, from the A worktree root with `PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`:

```text
D:\\Temp\\paralls-g0-py312\\Scripts\\python.exe -m pytest -q --disable-warnings \\
  backend/tests/test_pool_runtime.py \\
  backend/tests/test_morale_refold_runtime.py \\
  backend/tests/test_organization_qualification_runtime.py \\
  backend/tests/test_facility_gate_layered_runtime.py \\
  backend/tests/test_place_passability_runtime.py \\
  backend/tests/test_presence_owner_admission.py \\
  backend/tests/test_population_presence_replay_participant.py
112 passed, 6 warnings in 5.01s
```

- Raw output, command, and environment: `F:\\paralls-verification\\thread-a\\a-owned-input-contracts-final-20261201-2d38f923\\`.
- This confirms A-owned qualification and Facility/Presence input behavior at the current tip, including the Organization authoritative-tick boundary and selected replay participant tests. It does not verify B's subject-facing positive reader, full backend, Harness all, production Gate values, deployment, live Unreal transport, or complete siege. M2-2/U7 remains incomplete.

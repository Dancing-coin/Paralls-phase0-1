# LifeState stewarded Owner and generic Machine package path

Date: 2026-12-11

## Scope and state

- A branch: `thread-a/ownership-bond-followup-20261121`.
- A HEAD: `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5`.
- Verification target: mixed, uncommitted A worktree.
- Python `3.12.2`; SQLite `3.43.1`.
- `PYTHONPATH=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`.
- `app.__file__=F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- Raw evidence roots: `F:\paralls-verification\thread-a\lifestate-stewarded-machine-red-20261211-01\` and `...\lifestate-stewarded-machine-green-20261211-02\` / `...-03\` / `...-04\`.

## Change

- The registered LifeState Owner declaration is `stewarded`, with no Resolver. Its Machine FactType is loaded from `machine_def/life_state@1`, and the test evaluates a real generic `evaluate_machine_transition` decision.
- The pack manifest no longer loads `life_state_transition@1` as an Owner Resolver. The prior resolver descriptor is preserved byte-for-byte at `docs/verification/life-state-transition-resolver-v1-retired-20261211.yaml`, SHA-256 `C72FC157BC2B6E119762513D1A3E4B9ECF70796345239D611400FB728F4BFD`. The runtime compatibility adapter and its `life_state_transition_invalid` error code remain available.
- EventSchema alias `life_state@v1`, existing LifeState v1/v2 event registrations, and persisted event meaning are unchanged.
- The Owner registry declaration uses domain `lifestate`, `default_scope="character"`, reads Body health, denies writes to Body health and Presence, and carries `inv_death_requires_basis` plus `inv_health_zero_not_dead`. The scope is inferred from the FactType's `entity_ref` identity. The read/deny patterns reflect the formal invariants and existing runtime ownership boundary. These declaration fields have not been independently approved as a detailed authority-scope contract.
- Generic Owner activation now includes stewarded declarations when a loaded package contains their owned FactTypes and no Owner-owned Resolver models. Bond activation remains supported. This allows a data/Machine-only stewarded package to receive declaration checks without classifying its Machine state graph as an Owner Resolver.

## TDD and verification

RED command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\lifestate-stewarded-machine-red-20261211-01\pytest-temp backend/tests/test_life_state_rule_pack.py
```

Raw result: the new generic-Machine/stewarded test failed with `resolver_implementation_unknown`, while the legacy adapter test passed. This demonstrated that the Pack still registered a code-backed Owner model. A subsequent GREEN attempt exposed an undeclared retired file in the strict Pack directory. The original descriptor was archived as above and removed from the Pack directory, after which the final run passed.

Final focused command:

```powershell
F:\codex-temp\thread-a-python312\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp F:\paralls-verification\thread-a\lifestate-stewarded-machine-green-20261211-02\pytest-temp backend/tests/test_life_state_rule_pack.py backend/tests/test_machine_runtime.py backend/tests/test_owner_declaration_registry.py backend/tests/test_rule_pack_validator.py backend/tests/test_gameplay_event_schema_registry.py
```

Raw result: `210 passed, 2 warnings in 4.82s`, exit code `0`. Full output and exit code are under the `green-20261211-02` root.

The updated LifeState selection returned `selected=13 problems=0 improvements=0`, exit `0`. The frozen M5-3 package-migration selection returned `23/0/0`, and shared-replay returned `990/0/0`, both exit `0` (selected/problems/improvements). Outputs are under `green-20261211-03` and `green-20261211-04` respectively.

## Coverage and limits

- Verified in the mixed A worktree: stewarded declaration registration for the LifeState Pack, generic Machine transition evaluation, the legacy adapter error code, EventSchema alias lookup, rule-pack admission, package migration selection and shared replay selection.
- This does not implement a generic durable Machine writer, condition-revision scheduling, Machine checkpoint/tail consumption, LifeState private production read enforcement, or a migration of existing project-visible LifeState events/readers.
- The retained runtime adapter still performs current LifeState writes. The change is a bounded Pack/Owner classification correction, not completion of M4-1, M1-6, target-two success standards 1/2, or M8.
- Full backend, Harness all, clean checkout, integration and M8 were not run after this change. No commit, push, merge, or ref update occurred.

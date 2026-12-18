# M5-5 H7 Machine commit transition append-candidate trace

Date 2026-12-14  
Scope `commit_machine_transition` at `machine_runtime.py:273` and its event-selection inputs, application callers, schema registrations, and Pack mappings.  
Classification current-source, caller, and registry trace.

## Source and caller mapping

`commit_machine_transition` evaluates the caller-supplied Machine inputs and persists the selected event in one `AtomicEventBatch`. A true condition selects `gameplay.machine.transitioned@2`. An unknown condition selects `gameplay.machine.pending@1`. A non-reentrant terminal state selects `gameplay.machine.locked@1`. A false condition returns `unchanged` before append.

The current `backend/app` scan found no caller to `commit_machine_transition`. Its calls occur in `backend/tests/test_machine_runtime.py`. The API is a durable writer surface, while current app composition provides no production invocation evidence. `replay_machine_events` and `MachineStateProjector` references consume the three event types and were not counted as additional writers.

## Registry and candidate evidence

The current Stormnight EventSchema registry declares `gameplay.machine.pending@1` with digest `sha256:machine:pending:v1` and `gameplay.machine.locked@1` with digest `sha256:machine:locked:v1`. The `machine@v1` registry alias includes both names. All six governed-contract catalog partitions have zero exact event matches. Exact Pack FactType searches have no mapping for either event. The schema alias does not establish a canonical domain Owner, FactType, stream, producer capability, visibility, or projection scope.

Added the two events as `unmapped` schema-only writer candidates with canonical mapping fields unset. Updated the existing `gameplay.machine.transitioned` candidate to include this generic writer and reader evidence. Its `semantic-ruling-required` status and blank canonical mapping fields remain in place because Facility Gate and LifeState already have distinct schema-v2 producer paths for that event key.

Append snapshot `20261214-26` retains 271 unique rows and changes only `gameplay/machine_runtime.py:273` from `20261214-25`. The paired owner-input snapshot retains the 342 prior candidates and adds two, for 344 unique event names across 26 columns. Six-partition distinct-contract counts remain reconciled with no mismatches. Status counts are 14 `canonical-evidence`, 157 `contract-only`, and 173 `unmapped`. Generic/helper append-resolution rows decrease from 32 to 31.

## Verification

The focused command covered `test_machine_runtime.py`, `test_gameplay_event_schema_registry.py`, `test_facility_gate_layered_runtime.py`, `test_life_state_case_death_caller.py`, and `test_life_state_replay_participant.py`. It returned `113 passed, 6 warnings` on Python 3.12. The initial invocation could not create pytest's basetemp because its parent directory did not exist. After creating the current-run external directory, the same test selection passed.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `1856ae178f2348e28967acb342adb82c`. Final `git diff --check` passed and `.harness` remained clean.

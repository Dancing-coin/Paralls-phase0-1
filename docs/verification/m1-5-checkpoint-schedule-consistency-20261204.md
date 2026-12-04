# M1-5 Process checkpoint schedule consistency follow-up

## Change

- Code commit `0c865a2934862510cd6002ef38a6ca933075d281` rejects restored Process checkpoints that mix temporal and legacy step history, or retain `next_tick` when completed steps have no scheduled tick metadata.
- Test and selection commit `ebaedfd4972b98fa4de333a94708cd19dcd68547` isolates both invalid checkpoint shapes. The mixed-history case has no `next_tick`, while a separate case verifies that legacy completed steps cannot carry one.
- Historical checkpoints without temporal fields remain readable.

## Verification

- Environment: Python `3.12.2`, SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`.
- RED: the new `test_checkpoint_rejects_next_tick_with_legacy_completed_steps` failed on parent `ee9a2453` with `Failed: DID NOT RAISE ValueError`. Raw output: `F:\paralls-verification\thread-a\m1-5-checkpoint-schedule-consistency-red-20261204-01\red.log` and `F:\paralls-verification\thread-a\m1-5-checkpoint-legacy-nexttick-red-20261204-01\pytest.log`.
- GREEN: Process, Pool, Morale refold and Organization qualification test files returned `117 passed, 2 warnings`. Raw output: `F:\paralls-verification\thread-a\m1-5-checkpoint-nexttick-green-20261204-01\pytest.log`.
- Registered Process selection returned `selected=12 problems=0 improvements=0`. Raw output directory: `F:\paralls-verification\thread-a\m1-5-process-selection-20261204-02\`; command output: `F:\paralls-verification\thread-a\m1-5-process-selection-20261204-02.log`.
- The five frozen selections at code commit `0c865a29` returned `24/12/87/56/990`, each with zero problems and improvements. Raw outputs: `F:\paralls-verification\thread-a\m1-5-checkpoint-schedule-consistency-frozen-20261204-01\`.
- All 129 registered manifests were run serially at code commit `0c865a29`. The raw-log audit found 129 summaries and 803 selected occurrences with zero problems and improvements. The wrapper's final summary write failed due to a PowerShell argument error, so the aggregate was reconstructed from the raw logs. Raw outputs: `F:\paralls-verification\thread-a\m1-5-checkpoint-schedule-consistency-all-registered-20261204-01\`.
- Full backend at code commit `0c865a29` returned `5 failed, 11,114 passed, 2 skipped, 2 xfailed, 227 warnings`, exit code 1. Four failures matched known categories: missing `tokenizers`, two Godot parser probes, and Population cold-ready resource bounds. The fifth recovery-measurement failure was caused by inherited `GIT_CONFIG_VALUE_0`; after removing inherited `GIT_CONFIG_*` variables, that focused recovery test returned `1 passed, 2 warnings`. Raw output: `F:\paralls-verification\thread-a\m1-5-checkpoint-schedule-consistency-full-20261204-01\full.log`.
- P-1 scanned five credential-pattern families across the A branch delta before its first push and across the later evidence/coordination additions; both runs reported zero hits. Raw outputs: `F:\paralls-verification\thread-a\m1-5-p1-scan-20261204-03\p1-scan.log` and `F:\paralls-verification\thread-a\m1-5-p1-scan-20261204-05\p1-scan.log`.

The full backend result is merged-state evidence for code commit `0c865a29`. It does not represent the test/selection-only commit `ebaedfd4` as an independently verified code slice. M1-5 remains incomplete. Production scheduler/tick authority, Status temporal inputs, and domain Process adoption remain open.

## B Morale interface blockers

The current A branch also contains both reported interface fixes. Pool initialization accepts optional `event_time`, includes a supplied value in the idempotency digest, and persists it. Morale forwards the casualty event time into first-time Pool initialization. Organization qualification accepts the registered hierarchical reference `organization:garrison:east@1` while rejecting malformed variants and preserving durable reopen/read behavior. Relevant commits are `d2db862f`, `4b2caed1`, `7a191ebd`, and `7fa0ea22`. These fixes are on the A branch. The current `integration` tree still lacks the Pool/Morale runtime dependency closure, so B cannot use the timestamp path from that baseline yet.

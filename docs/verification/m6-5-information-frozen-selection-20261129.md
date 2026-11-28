# M6-5 Information checkpoint-tail frozen-selection recheck

## Baseline

- A branch: `thread-a/ownership-bond-followup-20261121`
- Code tip: `53def9d5b173598fcfdb7202942e92b2559cd56f`
- Python: `3.12.2` from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `PYTHONPATH` pointed to this worktree's `backend`.
- `TEMP` and `TMP` pointed to `F:\paralls-verification\thread-a\information-a-tip-frozen-20261129-tmp-01`.
- No source files changed during the run.

## Verification

The B delivery at `e185cfa8a97bac5c8336eff9d15fd7f7fac9f5d9` was already present on A as patch-equivalent code and tests. No cherry-pick or merge was performed.

Ran `docs/verification/absorb-main-3bf3418e/compare_selection.py` at the A tip for the Information selection and all five frozen selections. The script ran the G0 runner serially in batches of 40.

| Selection | Selected | Problems | Improvements | Exit |
|---|---:|---:|---:|---:|
| `siege_information` | 26 | 0 | 0 | 0 |
| `ownership` | 24 | 0 | 0 | 0 |
| `modifier` | 12 | 0 | 0 | 0 |
| `equipment` | 87 | 0 | 0 | 0 |
| `inventory` | 56 | 0 | 0 | 0 |
| `shared-replay` | 990 | 0 | 0 | 0 |

The exact summary lines were `selected=26 problems=0 improvements=0`, `selected=24 problems=0 improvements=0`, `selected=12 problems=0 improvements=0`, `selected=87 problems=0 improvements=0`, `selected=56 problems=0 improvements=0`, and `selected=990 problems=0 improvements=0`.

Raw logs and per-batch JSON/JUnit results are under `F:\paralls-verification\thread-a\information-a-tip-frozen-20261129-01\` in the corresponding selection directories.

## Limits

- This verifies the Information selection and the frozen five selections at this A code tip. It is not a full backend run.
- No production Gate profile, deployment target, live Unreal transport, or complete siege execution was available for this run.
- M6-5 remains in progress. These results do not establish production readiness or v2 completion.

## Information consumer receipt hardening increment

- Implementation commit: `98273465` (`fix(information): validate durable read receipts`).

The initial A-tip comparison above preceded two new regression cases. Static inspection found that the Information read path compared delivery and knowledge transaction event IDs but did not compare the complete event vector and transaction receipt. Two RED tests reproduced private knowledge being returned after the persisted transaction copy's payload was changed while the event index retained the original event.

`InformationAuthority._has_committed_delivery` and `read_knowledge_for_recipient` now use `replay_duplicate` to validate the durable result, transaction, event vector, command identity, and event type before trusting the chain. The change does not modify event schemas, payloads, Owners, or storage core.

- RED commands targeted `test_information_knowledge_read_rejects_delivery_transaction_event_mismatch` and `test_information_knowledge_read_rejects_knowledge_transaction_event_mismatch`; each returned one expected failure because the corrupt chain was accepted.
- Focused tests covering `test_siege_information_runtime.py`, `test_information_production_wiring.py`, and `test_information_replay_checkpoint.py` returned `34 passed, 6 warnings`, exit 0.
- Updated `m3-3-information-knowledge-replay` selection: `selected=3 problems=0 improvements=0`.
- Updated `siege_information` selection: `selected=28 problems=0 improvements=0`.
- Frozen selections at the updated code tip: Ownership `24`, Modifier `12`, Equipment `87`, Inventory `56`, shared-replay `990`; each had zero problems and improvements.
- Raw RED output: `F:\paralls-verification\thread-a\information-delivery-read-red-20261129-01\red.log` and `F:\paralls-verification\thread-a\information-knowledge-transaction-red-20261129-01\red.log`.
- Focused output: `F:\paralls-verification\thread-a\information-receipt-consumer-focused-20261129-01\focused.log`.
- Updated selection output: `F:\paralls-verification\thread-a\information-receipt-consumer-selections-20261129-01\`.

This is focused-test and selection evidence, not a full backend run. The earlier unmodified-tip selection output remains in `F:\paralls-verification\thread-a\information-a-tip-frozen-20261129-01\`.

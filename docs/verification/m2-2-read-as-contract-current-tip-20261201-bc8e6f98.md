# M2-2 `read_as` current-tip evidence at `bc8e6f98`

## Baseline and environment

- A branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `bc8e6f983291e6502801cd162fb9bb25b7d16205`
- Python: `3.12.2`, from `D:\Temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`

## Direct verification in the A worktree

The two registered selection files were run directly from the A worktree's `backend` directory, with pytest cache disabled.

| Selection | Result | Raw output |
|---|---|---|
| `m2-2-information-recipient-read-contract.json` | `7 passed, 6 warnings`, exit 0 | `F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-bc8e6f98-20261201-03/information-selection.txt` |
| `m2-2-read-as-next-batch.json` | `5 passed, 6 warnings`, exit 0 | `F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-bc8e6f98-20261201-03/boundary-selection.txt` |
| Focused runtime files | `75 passed, 6 warnings`, exit 0 | `F:/paralls-verification/thread-a/m2-2-read-as-contract-current-tip-bc8e6f98-20261201-01/pytest.txt` |

The focused runtime command covered `test_siege_information_runtime.py`, `test_websocket_connection_context.py`, `test_information_replay_checkpoint.py`, and `test_m6_5_siege_runtime.py`.

## Frozen comparator result

The required `compare_selection.py` invocation used `F:/codex-temp/paralls-merge-baseline-20261119-m` as the comparison repository. That repository is at `3bf3418e404af69f98f367acdaa2a59c8d4cdb20` and does not contain the selected Information or Morale/Presence test files. The comparator therefore returned:

- Information: `selected=7 problems=8 improvements=0`, with all seven nodes reported `passed -> missing` and one collection mismatch.
- Morale/Presence boundary: `selected=5 problems=6`, with all five nodes reported `passed -> missing` and one collection mismatch.

This is a baseline coverage mismatch, not a current A-worktree test failure. The raw comparator outputs are `F:/paralls-verification/thread-a/m2-2-information-bc8e6f98-20261201-01/` and `F:/paralls-verification/thread-a/m2-2-boundary-bc8e6f98-20261201-01/`. The comparator results are recorded as **未核实** for frozen baseline comparison. The direct A-worktree selection results above are the verified results for this tip.

## Evidence levels and remaining inputs

- **已验证**: Information `fact:information:siege:report` and `fact:information:siege:report_knowledge` recipient-private reads, session actor binding, authoritative clock, historical delivery/knowledge behavior, durable checkpoint plus tail replay, and Morale/Presence reader-unavailable zero-write boundaries.
- **仅静态**: FactType/Owner/scope/visibility/selector/EventSchema matrix, producer/reader/replay call-site inventory, and the `rg`/AST evidence in `m2-2-read-as-next-batch-contract-20261130.md`.
- **待 Owner 输入**: Organization's historical faction/role qualification stream with event schema, effective tick interval, source stream/revision, receipt, and checkpoint/tail contract. Facility/Production's historical breach/impact time and source revision contract, plus Presence passability and subject-qualification contract.
- **未覆盖**: Positive Morale/Presence readers, qualification reconstruction, cross-role/cross-faction and expired-qualification positive reads, qualification-reader checkpoint plus tail replay, frozen five-group migration selections, full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege.

M2-2/U7 remains partially blocked on the stated Owner inputs. This evidence does not claim Architecture v2 completion, a passing full suite, or merge readiness. `integration`, `main`, the external documentation repository, runtime files, storage-core files, and the pre-existing untracked `Godot/` directory were not modified.

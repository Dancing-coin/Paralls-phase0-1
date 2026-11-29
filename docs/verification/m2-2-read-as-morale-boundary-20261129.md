# M2-2 read_as bounded continuation

- Baseline A tip: `ce26e049a63bc398e3d0876b775703e0a6c108ee`
- Work branch: `thread-b/m2-2-morale-read-20261129`
- Conclusion: partial fail-closed boundary and Information regression. Morale positive read is blocked by missing Organization temporal qualification stream. Presence remains unavailable pending authoritative breach source. No production read_as behavior was added.
- Python: 3.12.2. SQLite: 3.43.1. `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-b-information-replay-parent-20261127\backend\app\__init__.py`. `PYTHONPATH`, pytest basetemp, and logs were directed to the F-drive worktree/evidence directories.

## Contract results

- Morale declaration is Native Owner `Morale`, pool primitive, resolver `morale_refold@1`, and `gameplay.pool@1`. The M6-5 archive compiles the declaration with its parent Facility pack.
- `GameplayReadAs` is currently constructed with only `INFORMATION_PACK.registry`. It therefore cannot read Morale or Presence. Two named regressions use the actual compiled M6-5 declaration and require `read_as_fact_type_reader_unavailable` plus an unchanged event-store snapshot for both candidates.
- This keeps the present deny behavior explicit. It does not fake Morale qualification or add a second state source.
- Information `read_as` and durable checkpoint-tail behavior remain included as regression controls.

## Verification

Raw logs from the initial run: `F:/paralls-verification/thread-b/m2-2-morale-read-20261129-01/`.

| Check | Result |
| --- | --- |
| Five-file Information/Morale/Pool/Facility focused set at `67ba5322b5a668545cf3ce40ef42d89819fa217b` | 110 passed, 6 warnings |
| Registered `m2-2-read-as-next-batch` selection | `selected=5 problems=0 improvements=0` |
| Frozen selections | Ownership 24, Modifier 12, Equipment 87, Inventory 56, shared-replay 990; every group `problems=0 improvements=0` |

Raw output for the final run is `F:/paralls-verification/thread-b/m2-2-morale-read-20261129-02/`; it contains the focused pytest log, all six comparison summaries, per-batch runner output, and the F-drive pytest temporary trees. An earlier comparison used stale parameterized node IDs and returned `selected=5 problems=6` with a collection mismatch. The two reader-unavailable cases were changed to ordinary named tests and the selection was updated to those node IDs before the final comparison.

The selection records only exercised contract boundaries. A's 11 proposed M1..M8/P1/I1..I2 vectors are not all implemented or claimed.

## Blockers and next work

Request `R-B-001` asks Organization for the replayable, effective-world-tick qualification stream described in A's contract. Until it exists, Morale cross-faction and historical qualification cannot be positively established. Presence remains blocked on a Facility/Production-owned breach source and time contract.

This slice does not complete M2-2 or U7. Full backend, Harness all, D6 workload, production Gate values, live Unreal transport, and complete siege execution were not run.

# M2-2 `read_as` current-tip evidence (2026-12-01)

## Contract delivered to B

The executable contract is `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`. It defines the current supported Information batch, gated Morale and Presence candidates, Owner/scope/visibility/selector/EventSchema, historical qualification requirements, result codes, replay semantics, call-site evidence, and the minimum vectors in the two registered selections.

The current positive support list remains `fact:information:siege:report` and `fact:information:siege:report_knowledge`. Morale and Presence remain unavailable until their authoritative historical qualification and source-time contracts arrive. No unregistered Owner or production Gate value was inferred.

## Current-tip verification

| Check | Result |
|---|---|
| Information recipient-private selection | `selected=7 problems=0 improvements=0` |
| Morale/Presence unavailable boundary selection | `selected=5 problems=0 improvements=0` |
| Deduplicated focused pytest | `10 passed, 6 warnings` |
| Environment | Python 3.12.2, SQLite 3.43.1, `app.__file__` under A worktree |

Raw output is under `F:/paralls-verification/thread-a/m2-2-current-tip-20261201-28c67e5e/`. The run used the A worktree backend on `PYTHONPATH`, F-drive pytest basetemp, and `PYTHONDONTWRITEBYTECODE=1`.

## Evidence levels

- **已验证**: Information recipient isolation, bound actor/session, authoritative clock, historical delivery/knowledge, durable checkpoint + tail replay, and the Morale/Presence reader-unavailable zero-write boundaries.
- **仅静态**: the FactType matrix and the limited `rg` producer/reader/replay scan in `rg.log`.
- **待 Owner 输入**: Organization's `as_of_tick` faction/role qualification stream and Facility/Production's historical breach/impact time and revision contract.
- **未覆盖**: positive Morale/Presence readers, cross-role and cross-faction historical qualification, expired qualification positive reads, qualification-reader checkpoint + tail replay, frozen five-group selections, full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege.

M2-2/U7 remains blocked. This evidence does not claim Architecture v2 completion or a passing full suite.


# Pool checkpoint bounded measurement plan

## Goal and authority

Continue M1-3 from H-A-571 at parent7e24e9afb24bce870634466b3b2bde3cca948d15. The existing checkpoint plan explicitly leaves performance unmeasured. Measure existing APIs at256 and1024 events without changing runtime, event or acceptance contracts. Existing architecture, sequence and data-flow diagrams remain in [the checkpoint implementation plan](m1-3-pool-checkpoint-plan-a-20261207.md).

## Execution

- [x] Generate histories through PoolAuthorityService.initialize/adjust in memory and SQLite with stable alternating legal adjustments. Verify Python3.12.2/current A import/SQLite and existing F-only temp.
- [x] At256/1024 source events, reopen SQLite, compare continuous projection with a checkpoint at75% of history and with the normal store adapter. Measure25 repeated reads after warmup for each path with exact expected projection assertions.
- [x] Export full persistent snapshots before/after reads and compare for zero writes. Save the checkpoint explicitly between store baseline and checkpoint readings. Reject a conflicting derived checkpoint with the existing error contract.
- [x] Record individual samples, median and nearest-rank p95, checkpoint creation duration, source and environment. Profile checkpoint store reads at1024 events. Retain executable measurement script and raw output on F outside Git.
- [x] Review and commit docs-only plan/evidence/board/handoff/daily, push A, verify remote equality and protected refs. Distinguish measured API timings from D6 production acceptance,4096-event behavior and end-to-end Morale/transport performance.

## Limits

This measurement has two history sizes and one bounded legal adjustment pattern. Reservations, thresholds and malformed source combinations retain their previous functional evidence. No runtime optimization, automatic checkpoint scheduling, production D6 limit, assertion relaxation, full regression rerun or new Owner is authorized by this measurement. Exact source-identity checks apply before/after execution. Existing U7/U9 failures remain attached to their own commits.

Published evidence commit `0ed91230b608bea64a9f47914f087a7d81b164cf`. Remote equality and protected-reference equality are recorded in the external delivery.json.

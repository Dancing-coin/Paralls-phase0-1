# M2-2 Morale reader report reconciliation at A tip

- A worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- A branch: `thread-a/ownership-bond-followup-20261121`
- A code tip: `f441ace467b4364a57bd97411a7ef5dfd718eb36`
- Python: `3.12.2` from `F:\codex-temp\paralls-g0-py312\Scripts\python.exe`
- SQLite: `3.43.1`
- Import: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- Verification date: `2026-12-06` Asia/Shanghai

## A-side verification

The current A-side registered read-as selection was run with `PYTHONPATH` set to the A worktree `backend`:

```text
selected=14 problems=0 improvements=0
```

Raw output is in `F:\paralls-verification\thread-a\morale-b-report-reconciliation-a-f441ace-20261206-01\`. The selection covers Information recipient-private reads, Morale and Presence historical qualification boundaries, durable reopen, checkpoint-tail reconstruction, bound actor scope, and authoritative clock routes.

This is combined current-tree evidence. It does not prove that B's reader commit and A's production route were tested together in one B checkout.

## B delivery reviewed

B report `F:\codex-temp\paralls-v2-thread-b-information-replay-20261127\docs\verification\m2-2-b-morale-read-as-20261206.md` identifies:

- dependency `89e9e5f7`
- reader `5d5f25660303ea785dae9bed4e3d20786180b07e`
- focused result `176 passed, 6 warnings`
- Morale selection `selected=9 problems=0 improvements=0`
- frozen selections `24/12/87/56/990`, all zero problems and improvements
- durable reopen and generic checkpoint-plus-tail replay equivalence

Those values are B-worktree evidence. B explicitly leaves production Morale transport, session/actor binding on its reader baseline, U9, full backend, Harness `all`, deployment, live Unreal, complete siege, and checkpoint-backed Pool projection outside coverage.

## U1-U10 status for this reconciliation

| Item | Status | Evidence or remaining work |
|---|---|---|
| U1 contract | 已验证输入 | `docs/verification/m2-2-read-as-next-batch-contract-20261129.md` and the B report |
| U2 Owner/FactType semantics | 已验证焦点 | A selection and B composed registry tests |
| U3 authoritative facts | 部分验证 | Timestamped Pool and Organization qualification inputs are available. Production authenticated qualification issuance remains unverified. |
| U4 EventSchema/P-3 | 已验证焦点 | Existing Pool and qualification schemas are registered. No new event type was added in this reconciliation. |
| U5 rules package | 已验证焦点 | M6-5 composed Morale and Information registries are covered by B's focused tests. |
| U6 read paths | 部分验证 | A has bound `morale_read` route coverage. B's reader checkout did not include that route. |
| U7 read_as | 部分验证 | Positive, role/faction isolation, expiry, revoke, durable reopen, and generic checkpoint-tail behavior are reported by B. Combined route plus reader remains outstanding. |
| U8 replay | 部分验证 | Generic checkpoint-tail/full replay equivalence is reported. Checkpoint-backed Pool projection is not established. |
| U9 probe | 未做 | Authenticated production Morale read transport is still required. |
| U10 evidence | 已验证本轮记录 | This file, the A selection output, and the B report are linked above. |

## Required B follow-up

B needs to produce one shared-baseline verification containing both A's production `morale_read` route and B's reader assembly. The report must state the exact applied base SHA and reader SHA, then run and record:

1. production message-to-reader transport with session actor binding and authoritative clock
2. selector acceptance and rejection
3. cross-role and cross-faction isolation
4. historical granted, revoked, expired, and unknown qualification states
5. durable reopen
6. checkpoint plus tail reader equivalence
7. whether checkpoint-backed Pool projection is required by the accepted contract

No additional A input dependency is currently identified for this reader reconciliation. Presence remains a separate source/time contract. M2-2/U7 remains open until the combined B verification is complete.

## Conclusion levels

- **已验证**: A current read-as selection and environment, plus the B report's stated focused and frozen results as separately attributed evidence.
- **仅静态**: cross-worktree reconciliation and the conclusion that B's old checkout lacks A's production route.
- **未核实**: one shared checkout running the combined route and reader, U9, full backend, Harness `all`, deployment, live Unreal, complete siege, and checkpoint-backed Pool projection.

# Organization historical qualification integration gate

## Integrated scope

The integration candidate is based on `810a46c1249918c09b42fa1fe0c12d7d784579d2` and contains only A's four declared dependency commits, in order:

1. `5dedfaf88347d7c00eb40cf823f7aeb98f7c70ee` adds optional committed `GameplayEvent.event_time` with persistence compatibility coverage.
2. `86255953277080142e7404a10d1548db1f305987` adds durable transaction/receipt validation to the shared `replay_duplicate` helper.
3. `239d3a96e80201eee0796ec0a5bd39a394601dfb` adds the Organization qualification authority, event schema, registration, P-3 assertion, tests, and selection.
4. `b6c3e4f768efea021dd1dc64ffa6ea71874f16a6` preserves existing domain replay errors for callers that do not request explicit shared receipt checks.

The resulting code candidate before this evidence commit was `95b649f7dde982b19d386670f46384e7ce378c78`. The eight changed paths match A's declared scope. No other A branch commits were included. No baseline failure-node contract was changed, so P-2 required no claim.

## Verification

- Python `3.12.2`; SQLite `3.43.1`; `app.__file__` resolved to `F:\codex-temp\paralls-v2-thread-b-debt-contract-20261121\backend\app\__init__.py`.
- `PYTHONPATH` pointed to the integration candidate's `backend`. `TEMP`, `TMP`, `TMPDIR`, and `PYTHONPYCACHEPREFIX` were directed to the F-drive verification directory. Environment output: `F:/paralls-verification/merge/organization-qualification-20261203/environment.log`.
- Focused command covered Organization qualification, EventStore persistence, Credential runtime/schema/fence/write-cutover, and Credential-to-LandRight revision tests. Result: `94 passed, 2 warnings`, exit code 0. Raw output: `F:/paralls-verification/merge/organization-qualification-20261203/focused.log`.
- Registered Organization qualification selection: `33/0/0` at the exact code candidate SHA above.
- Frozen Ownership/Modifier/Equipment/Inventory/shared-replay selections: `24/12/87/56/990`, all with zero problems and improvements.
- `git diff --check` passed. The initial P-1 scan of the 791 code/selection additions and the final P-1 scan of all 829 additions both found zero credential-pattern hits. The final raw scan is `F:/paralls-verification/merge/organization-qualification-20261203/p1-final.log`.
- Raw comparison output is under `F:/paralls-verification/merge/organization-qualification-20261203/`.

## Limits

- Full backend and Harness all were not run. This gate follows the selected verification depth for the isolated delivery.
- The work establishes the Organization qualification fact/history API. It does not establish production command assembly or an authenticated Organization-authority context.
- B can use `qualification_at(store, organization_ref, subject_ref, selector, as_of_tick, authoritative_tick)` for the Morale reader after integration. Presence remains blocked on its authoritative source and time contract.
- This does not complete M2-2/U7, M3-3, or Architecture v2.

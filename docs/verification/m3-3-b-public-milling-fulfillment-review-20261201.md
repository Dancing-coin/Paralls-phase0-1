# M3-3 B public milling fulfillment replay delivery review

- Reviewed B evidence commit `49dbf8013b90d565822c2abb4f84195809b69d19` and implementation commit `af68af743633e8bdd28ecc81da755215da462bd5` independently. The implementation changes `ContractAuthorityService.fulfill_public_milling_session_by_policy` and its tests only. It is not present in the current A tip, and this review did not merge or cherry-pick the B change.
- The implementation calls shared `replay_duplicate` before returning a duplicate result. It checks the persisted transaction, ordered event IDs, event types, sequence range, and resulting stream revisions, then checks the completion event's fulfillment request digest. Invalid references and changed intent reject through the existing append rejection path. Event schema and normal write behavior are unchanged by this commit.

## Fresh verification at `af68af74`

- Temporary detached worktree: `F:/codex-temp/a-review-b49dbf801-20261201/`.
- Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under that temporary worktree were verified.
- `python -m pytest -q backend/tests/test_inf2al_public_milling_session.py` returned `7 passed, 2 warnings`.
- The registered selection from `49dbf801` returned `selected=3 problems=0 improvements=0`.
- Frozen Ownership, Modifier, Equipment, Inventory, and shared-replay selections returned `24/12/87/56/990`, each with `problems=0 improvements=0`.
- The SQLite durable-reopen probe replayed an intact receipt, rejected a persisted result with a missing second event reference, and kept the event list and full store snapshot unchanged.
- Raw output: `F:/paralls-verification/thread-a/b-m3-3-public-milling-review-20261201-01/`.

## Review scope and status

- Verified: focused public milling tests, the registered selection, all five frozen selections, and the SQLite durable-reopen probe at the referenced B code commit.
- Static review: the change is limited to public milling fulfillment replay and does not alter event types, schema, or the normal append path.
- Not covered by this slice: other `replay_duplicate` corruption branches beyond the missing and wrong second event references, the full backend suite, Harness all, production Gate values, deployment, live Unreal transport, or complete siege execution.
- This review accepts the evidence for this M3-3 increment only. M3-3 and Architecture v2 remain incomplete. No A code was changed and no integration or main branch was modified.

## Reproduction correction

- The first fresh selection comparison referenced a JSON file absent from the implementation commit `af68af74`, because the selection file was added by the later evidence commit `49dbf801`. That attempt did not run a comparison. The corrected comparison used the selection JSON from `49dbf801` against the `af68af74` temporary worktree and returned zero differences.

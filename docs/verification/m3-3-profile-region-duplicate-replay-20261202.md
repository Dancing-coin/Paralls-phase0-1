# M3-3 Profile region assignment duplicate replay

## Scope

This increment covers `ProfileActivationAuthority.assign_profile_region` in
`backend/app/population_continuity/activation.py`. An exact retry previously
checked the current activation and Ecology stream heads before checking the
persisted idempotency result. Once either stream advanced, a valid retry could
be rejected as `revision_conflict`.

The command now reconstructs its expected recipe and validates an existing
receipt through `replay_duplicate` before checking current heads for a new
append. New commands retain the existing activation and Ecology revision
fences. A corrupted result revision vector is rejected with
`owner_replay_transaction_mismatch` and zero writes.

## Verification

- Python: `3.12.2`
- SQLite: `3.43.1`
- `app.__file__`: `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`
- Command: `python -m pytest -q backend/tests/test_infra_activation_profile_region_assignment.py backend/tests/test_population_continuity.py backend/tests/test_character_activation_lease.py`
- Result: `71 passed, 2 warnings, exit 0`
- Raw final output: `F:/paralls-verification/thread-a/assign-profile-region-replay-20261202/final.log`
- First diagnostic run: the new stale-head retry case passed. One corruption assertion expected the wrong error code. It was corrected to the shared helper's observed `owner_replay_transaction_mismatch`; the final focused run passed.

The regression advances the population stream with a second valid assignment,
then retries the first command and asserts `duplicate_replayed` without advancing
the global sequence. Existing tests cover same-head exact duplicate, stale
activation/source revisions, changed idempotency reuse, malformed Ecology
evidence, and zero-write rejection.

## Status

- **Verified**: the three focused test files above, including exact retry after
  stream advancement and corruption rejection without writes.
- **Static only**: the change uses the existing shared `replay_duplicate`
  contract and leaves the common event store untouched.
- **Not run**: full backend, frozen selection comparisons, Harness all,
  production Gate values, deployment, live Unreal transport, and complete
  siege. This increment does not complete M3-3, M2-2/U7, or Architecture v2.

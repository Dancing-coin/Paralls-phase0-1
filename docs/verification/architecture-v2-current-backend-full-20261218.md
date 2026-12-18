# Current A backend full regression — 2026-12-18

## Scope and result

Ran the full backend test suite from the active A worktree after the earlier Harness `all` attempt stopped inside the Phase 0 timeout. The environment-clean direct invocation used the existing Anaconda Python 3.13.5 environment because the D-drive Python 3.12 environment lacked `tokenizers`, which an externally backed calibration test requires when its evidence files are present.

The full suite passed with `12,084 passed, 2 skipped, 2 xfailed, 249 warnings` in 2,910.90 seconds. Exit code was `0`. Pytest log SHA-256 is `1D6D4EE1DD23BA7985123C8FEB9FE830D205138211C6E577D60F68F1590AD76C` at `G:/paralls-verification/thread-a/architecture-v2-current-full-backend-anaconda-20261218-01/pytest.log`.

## Source stability and environment

The run used Python 3.13.5, pytest 8.3.4, and tokenizers 0.20.3. Inherited `GIT_CONFIG_*` variables were removed from the pytest process. `TEMP`, `TMP`, and pytest `--basetemp` were placed under the G-drive evidence root.

The aggregate content fingerprints before and after execution match:

| Scope | Files | SHA-256 |
| --- | ---: | --- |
| `backend/app` | 1,849 | `f2c49ae152c9b2579f3a001254c6e4121b0c41674bf1279bb78e0a2bf5bfdc80` |
| `backend/tests` | 3,523 | `d227a2c26bda16e8d6455018b6ae8ed1c12b07d3ed682c3b83df4e78f43fb0cc` |

The matching source-before and source-after files are retained beside the full log. Their SHA-256 is `66C706CF12D9BDFB26D3AECC5B6D51E787403AF6A97101130ABF3D76E5C8B6B8`. The focused rerun of the external calibration budget node also passed (`1 passed in 1.48s`), with log SHA-256 `3F5A57D191FBF8E77384EA110A620D86013D4B1CDD5EB21B8D28D561404E8D55` at `G:/paralls-verification/thread-a/architecture-v2-current-full-backend-clean-20261218-01/calibration-focused-anaconda.log`. The prior Python 3.12 run returned `12,083 passed, 1 failed, 2 skipped, 2 xfailed` because that environment could not import `tokenizers`; its failure is retained separately and does not represent a code assertion mismatch.

## H7 Economy source reconciliation

The four source files in H-A-1500/H-A-1543 still match their recorded SHA-256 fingerprints. H-A-1543 already traces all eleven nonliteral append-forwarding paths to their current bounded callers. The 92-literal scan is a source-surface inventory, while the 68-name append/Owner-input reconciliation remains the persisted-event candidate set. The 47 `contract-only`, 21 `unmapped`, five authority-input, two semantic-ruling, and C-A-003 shared append-boundary statuses remain unchanged. Dynamic `settle_` command metadata and the `wage_` outbox filter add no persisted event candidate.

This recheck closes no canonical Owner/FactType mapping, production reachability claim, authority input, semantic ruling, or shared append-boundary decision. It changed no Economy runtime, schema, Pack, test, or external candidate snapshot.

## Verification boundary

The full backend result is current A-worktree evidence with stable `backend/app` and `backend/tests` fingerprints. It does not convert the earlier Harness `all` failure/incomplete result into a pass and does not prove all Harness profiles, integration, clean-checkout acceptance, or Architecture v2 completion.

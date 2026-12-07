# M5-5 current-tip registered and frozen selections

## Baseline and environment

- Branch: `thread-a/ownership-bond-followup-20261121`
- Source HEAD: `e2eb345298438664809c03f57832ddc2042f612f`
- Worktree: `F:/codex-temp/paralls-v2-thread-a-bond-20261121`
- Python: `D:/python/python.exe`, version `3.12.2`
- SQLite: `3.43.1`
- `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`
- `app.__file__=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`

## Registered M5-5 selections

Each manifest was run with `docs/verification/absorb-main-3bf3418e/compare_selection.py` in a new output directory. Results are `selected/problems/improvements`.

| Manifest | Result | Conclusion |
|---|---:|---|
| `m5-5-diagnostic-dedup.json` | `5/0/0` | 已验证 |
| `m5-5-facttype-refold.json` | `38/0/0` | 已验证 |
| `m5-5-independent-diagnostics.json` | `8/0/0` | 已验证 |
| `m5-5-owner-declaration-rules.json` | `2/0/0` | 已验证 |
| `m5-5-principal-selector-registration.json` | `6/0/0` | 已验证 |
| `m5-5-process-kind.json` | `3/0/0` | 已验证 |
| `m5-5-temporal-effects.json` | `3/0/0` | 已验证 |

Raw logs: `F:/paralls-verification/thread-a/m55-current-tip-selections-20261208-02/`.

The manifests use their recorded expected heads. This proves the registered selection comparisons at this checkout and does not prove the complete M5-5 contract.

## Frozen five selections

| Selection | Result | Conclusion |
|---|---:|---|
| `ownership.json` | `24/0/0` | 已验证 |
| `modifier.json` | `12/0/0` | 已验证 |
| `equipment.json` | `87/0/0` | 已验证 |
| `inventory.json` | `56/0/0` | 已验证 |
| `shared-replay.json` | `990/0/0` | 已验证 |

Raw logs: `F:/paralls-verification/thread-a/m55-frozen-five-current-tip-20261208-01/`.

Total frozen selection size is 1,169 nodes. These are selection results, not a full backend regression.

## Scope and remaining work

- Verified: the seven registered M5-5 selection comparisons and the frozen five selection comparisons at the stated A tip.
- Static only: H7 direct EventStore principal enforcement remains blocked by the shared storage-core boundary. The H1-H12 coverage audit records its evidence.
- Unverified: full backend, Harness all, U7/U9 completion, integration transplant, deployment, live Unreal, complete siege, and production M5-5 H7 enforcement.
- B Morale reports remain separate until B publishes a reachable combined SHA with the required production binding and Pool replay evidence.

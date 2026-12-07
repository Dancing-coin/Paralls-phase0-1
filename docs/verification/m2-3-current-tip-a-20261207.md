# M2-3 current-tip closure check

- Worktree: `F:\codex-temp\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- HEAD: `f51a3af4eeeb64fba38a10f095ff2bcc5d81029e`
- Python: `D:\python\python.exe`, Python 3.12.2. The previously named `D:\Temp\paralls-g0-py312\Scripts\python.exe` no longer exists.
- `PYTHONPATH`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend`
- `app.__file__`: `F:\codex-temp\paralls-v2-thread-a-bond-20261121\backend\app\__init__.py`
- SQLite: 3.43.1

## Focused tests

Command:

```text
D:\python\python.exe -m pytest -q backend/tests/test_morale_source_revision_read.py backend/tests/test_information_source_report_read.py backend/tests/test_siege_information_runtime.py backend/tests/test_morale_refold_runtime.py backend/tests/test_morale_read_as.py
```

Result: `75 passed, 1 warning` in 4.06s, exit 0.

## Frozen and registered selections

The M2-3 manifests and frozen regression selections were run with `docs/verification/absorb-main-3bf3418e/compare_selection.py`. Raw output is under `F:\paralls-verification\thread-a\m23-current-tip-20261207-01\`.

| Selection | Result | Status |
|---|---:|---|
| `m2-3-information-source-report.json` | `selected=13 problems=0 improvements=0` | 已验证 |
| `m2-3-morale-source-revision.json` | `selected=11 problems=0 improvements=0` | 已验证 |
| Ownership | `selected=24 problems=0 improvements=0` | 已验证 |
| Modifier | `selected=12 problems=0 improvements=0` | 已验证 |
| Equipment | `selected=87 problems=0 improvements=0` | 已验证 |
| Inventory | `selected=56 problems=0 improvements=0` | 已验证 |
| Shared replay | 未完成。比较器在 live runner 阶段无结果，等待约 90 秒后按 Ctrl-C 停止 | 未验证 |

## Scope and limits

- The current HEAD still contains `ef2ca8bd`, `a2e7c8c0`, `b403ada9` and `7d60bf76`.
- This validates the A-owned Information source-report read, Morale source-revision read, checkpoint/tail recovery vectors and the four frozen domain selections at current tip.
- B-owned GameplayReadAs session/actor binding and delivery-aware principal propagation are not revalidated here.
- Pool-specific full event-stream consumption, complete U7/U9, production Gate configuration, Presence direct authority, deployment, live Unreal and full siege remain unverified.
- This evidence describes the merged A worktree state. It does not prove that the individual M2-3 commits can be cherry-picked independently.

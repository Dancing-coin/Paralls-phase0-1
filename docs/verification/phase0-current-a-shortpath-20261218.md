# Phase 0 current-A short-path Harness verification

Date: 2026-12-18

## Result

The `phase0` Harness profile passed from A revision `794a83a01c5d6d0d498c1549e9ba5c0cc9b370b5+dirty:d9079aad225cf7077163a22433517896c753631ab382b4e301733b0718195f5b` using Python `C:\Anaconda3\python.exe`, Godot `D:\godot\Godot_v4.6.3-stable_win64_console.exe`, and the short G-drive temporary root `G:\p0-20261218-02`.

- Harness run ID `94c2070828f74b40b243d764aa1abb66`.
- `overall_strict_phase0_passed=True`.
- `backend_tests=proved`.
- All phase0 checks are `proved`, including `character_agent_execution_contract` and `character_agent_execution_consumer`.
- Harness cleanup passed and exit code was `0`.

## Backend evidence

The exported backend test log completed without failures. The prior long-path run reported seven failures only in nested embodied-evidence fixtures. A focused rerun of those fourteen cases under the same short temporary root returned `14 passed, 26 deselected in 13.87s`. The full short-path phase0 run then passed, establishing that the earlier failures were caused by the long temporary path reaching the Windows path limit while creating `report.json.tmp`.

## Retained evidence

- Exported evidence `G:/paralls-verification/thread-a/current-phase0-shortpath-20261218-01/`
- Harness report SHA-256 `1c62ef31656ef4f346415c8c3def533823ea14d4661da362ed69e053c09417e7`
- Phase report SHA-256 `6537b3ad66c2558756ac09ead58a2c6c4e39610dfdd13c28dc653d7927bc1f55`
- Phase report Markdown SHA-256 `4a6cba4de7292b88ce0cc5787f43eaf6f835177e359cfdf7743a5cd8d9697093`
- Backend JUnit SHA-256 `c09f6e2970cfbc7064549d5e7e2f7823dd64e04ef33da534a5c287d01c86c76a`

No runtime or test source changed for this verification.

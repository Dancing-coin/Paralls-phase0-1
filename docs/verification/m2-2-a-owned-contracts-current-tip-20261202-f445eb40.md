# M2-2 A-owned input contracts current-tip recheck

## Scope

- Worktree: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121`
- Branch: `thread-a/ownership-bond-followup-20261121`
- Tip: `f445eb405d85282af01c34e6269790363f6deb22`
- Python: `3.12.2` from `F:\\codex-temp\\thread-a-python312\\Scripts\\python.exe`
- `app.__file__`: `F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend\\app\\__init__.py`
- SQLite: `3.43.1`

## Command and result

With `PYTHONPATH=F:\\codex-temp\\paralls-v2-thread-a-bond-20261121\\backend`, the A-owned input and replay contract tests were run with output under `F:\\paralls-verification\\thread-a\\m2-2-a-owned-contracts-recheck-20261202-f445eb40\\`.

```text
python -m pytest -q --basetemp=F:\\paralls-verification\\thread-a\\m2-2-a-owned-contracts-recheck-20261202-f445eb40\\pytest-temp \\
  backend/tests/test_morale_refold_runtime.py \\
  backend/tests/test_organization_qualification_runtime.py \\
  backend/tests/test_place_passability_runtime.py \\
  backend/tests/test_pool_runtime.py \\
  backend/tests/test_soul_presence_sources.py
```

Result: `79 passed, 2 warnings in 1.61s`.

## Status

- **已验证**: Organization qualification validity intervals, authoritative-tick boundary, Morale/Pool refold, Place passability, and Presence source replay tests at the current A tip.
- **仅静态**: The B branch audit and the mapping from these inputs to a subject-facing `GameplayReadAs` reader.
- **未覆盖**: B-owned positive Morale/Presence reader, cross-role/cross-faction selector behavior, expiry reads, durable reopen through the reader, checkpoint plus tail reader reconstruction, production Gate values, full backend, Harness all, deployment, live Unreal transport, and complete siege.

The remote `origin/thread-b/m2-2-morale-read-20261129` remains at `8e83b7c63a135cf274e00d0220a9f05a802b39ed`. Its tip changes coordination documents only and contains no positive Morale/Presence `GameplayReadAs` implementation. No B code was cherry-picked. This evidence does not claim M2-2/U7, M3-3, or Architecture v2 completion.

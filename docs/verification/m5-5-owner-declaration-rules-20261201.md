# M5-5 Owner declaration rules increment (2026-12-01)

## Scope

This increment enforces two registry rules already required by the Owner declaration contract.

- An Owner declaration must contain at least one invariant.
- A declared write pattern must not overlap a declared deny pattern.

The change is limited to `fact_type_registry.py`, its focused regression tests, and the registered two-node selection. It does not add an Owner, change a FactType, or alter persisted events.

## Verification

| Check | Result | Evidence |
|---|---|---|
| Python/import environment | Python 3.12.2, SQLite 3.43.1, `app.__file__` under this A worktree | `F:/paralls-verification/thread-a/m5-5-owner-rules-20261201-28c67e5e/environment.log` |
| Focused registry tests | `15 passed, 2 warnings` | `F:/paralls-verification/thread-a/m5-5-owner-rules-20261201-28c67e5e/pytest.log` |
| M5-5 added-rule selection | `selected=2 problems=0 improvements=0` | `F:/paralls-verification/thread-a/m5-5-owner-rules-20261201-28c67e5e/selection.log` |

The focused tests and selection used this worktree's `backend`, F-drive pytest basetemp, and disabled pytest cache. No full backend or Harness all run was performed for this increment.

## Status

- **已验证**: the two rejection rules and their focused regression tests.
- **仅静态**: compatibility with declarations outside the focused registry suite.
- **未覆盖**: full backend, Harness all, production Gate values, deployment, and live Unreal transport.


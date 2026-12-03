# M2-2 Organization qualification hierarchical reference support

## Scope

Code commit `7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b` permits colon-separated non-empty path segments in `QualificationKey.organization_ref`. It accepts the registered `organization:garrison:east@1` while continuing to reject whitespace, empty segments, missing versions and multiple `@` separators.

## Verification

| Check | Result |
|---|---|
| RED | Before repair, creating a qualification for `organization:garrison:east@1` raised a Pydantic pattern mismatch. Raw output: `F:/paralls-verification/thread-a/m2-2-pool-init-time-org-ref-red-20261203-01/red.log`. |
| Exact-commit focused suite | `backend/tests/test_organization_qualification_runtime.py`: `40 passed, 2 warnings`, exit 0. This includes durable reopen for the garrison organization and six malformed-reference cases. Raw output: `F:/paralls-verification/thread-a/m2-2-organization-ref-7fa0ea22-20261203-01/focused.log`. |
| Registered selection | `m2-2-organization-hierarchical-ref.json`: `selected=1 problems=0 improvements=0`. |
| Frozen selections | Ownership/Modifier/Equipment/Inventory/shared-replay returned `24/12/87/56/990`, each with zero problems and improvements. Raw outputs: `F:/paralls-verification/thread-a/m2-2-organization-ref-7fa0ea22-20261203-02/`. |
| Environment | Python `3.12.2`, SQLite `3.43.1`, and `app.__file__` under the detached A worktree at the exact code commit were verified. Pytest temp files and raw output were on F:. Environment: `F:/paralls-verification/thread-a/m2-2-organization-ref-7fa0ea22-20261203-01/environment.log`. |
| P-1 | Five credential-pattern families scanned across code, tests, selection and documentation additions: `credential_pattern_hits=0`. Output: `F:/paralls-verification/thread-a/m2-2-organization-ref-7fa0ea22-20261203-02/p1-scan-final.log`. |
| Full backend / Harness all | Not run. |

## Coverage limits

The regression verifies qualification submission, stream stability and historical reading after SQLite reopen using the exact registered organization ref. It does not implement or verify the B-owned Morale writer or positive `GameplayReadAs` route. M2-2/U7 remains incomplete.

The code slice is independently revertible with `git revert 7fa0ea2269a33225d8f6c65d6e67eb9f1f5f894b`.

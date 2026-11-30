# M2-2 `read_as` current-tip evidence at `767b0c00`

## Contract

The executable contract is `docs/verification/m2-2-read-as-next-batch-contract-20261130.md`. It covers the Information recipient-private batch, gated Morale and Presence candidates, FactType/Owner/scope/visibility/selector/EventSchema, historical qualification requirements, result codes, replay semantics, call-site evidence, and the minimum vectors available to thread B.

## Fresh verification

Environment was run from the A worktree with `PYTHONPATH=F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend`.

| Check | Result |
|---|---|
| Python | `3.12.2` |
| SQLite | `3.43.1` |
| `app.__file__` | `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py` |
| Information recipient-private selection | `selected=7 problems=0 improvements=0`, exit 0 |
| Morale/Presence unavailable boundary selection | `selected=5 problems=0 improvements=0`, exit 0 |
| Deduplicated focused pytest | `10 passed, 6 warnings`, exit 0 |
| Raw output | `F:/paralls-verification/thread-a/m2-2-current-tip-767b0c00-20261201-02/` |

The two selection runs used `docs/verification/absorb-main-3bf3418e/compare_selection.py` and newly created output directories. The focused tests covered Information projection, actor/session binding, authoritative clock, historical delivery and knowledge, durable checkpoint plus tail replay, and the current Morale/Presence unavailable boundaries.

## Evidence levels and handoff

- **已验证**: the two Information recipient-private FactTypes and the Morale/Presence reader-unavailable zero-write boundaries.
- **仅静态**: the FactType matrix and bounded `rg`/AST producer, reader, replay, and call-site evidence in the executable contract.
- **待 Owner 输入**: Organization's historical faction/role qualification stream and Facility/Production's historical breach/impact time, revision, passability, and subject-qualification contract.
- **未覆盖**: positive Morale/Presence readers, qualification reconstruction, cross-role or cross-faction historical reads, expired qualification positive reads, qualification-reader checkpoint plus tail replay, frozen five-group selections, full backend, Harness all, production Gate values, deployment, live Unreal transport, and complete siege.

M2-2/U7 remains blocked on the stated Owner inputs. This record does not claim Architecture v2 completion or a passing full suite.

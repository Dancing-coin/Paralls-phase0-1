# A plan filename repair evidence

## Scope and source

- Source `637bcf2b2fb29365026532709721be94f726835d`, parent `679645a8cc578b26fdbd19b6dbd783e86bafd687`. Source commit changes 12 logical files with 30 insertions and 5 deletions, including six 100% renames.
- Decision under standing A authorization was to use the canonical plan filename convention already recognized by the existing docs checker. External links using the six old filenames need the mapping below.
- Python 3.12.2, SQLite 3.43.1, app import `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. The committed-stage environment log records verification before pytest.
- Raw evidence root `F:/paralls-verification/thread-a/docs-plan-names-a-20261207-01/`. All current temp and raw exports are on F.

## Rename map

All paths are under `docs/superpowers/plans/`. Both checkout-byte preservation and committed Git blob identity were checked. The Git blob identity comparison was repeated against the source commit during this evidence write.

| Prior basename | Current basename | Git blob |
|---|---|---|
| `2026-11-24-m6-5-impact-gate-layered-execution.md` | `2026-11-24-m6-5-impact-gate-layered-execution-implementation-plan.md` | identical |
| `2026-11-24-m6-5-information-report-source.md` | `2026-11-24-m6-5-information-report-source-implementation-plan.md` | identical |
| `2026-11-25-m5-3-package-migration.md` | `2026-11-25-m5-3-package-migration-implementation-plan.md` | identical |
| `2026-11-29-architecture-v2-morale-owner-declaration.md` | `2026-11-29-architecture-v2-morale-owner-declaration-implementation-plan.md` | identical |
| `2026-12-02-architecture-v2-process-core.md` | `2026-12-02-architecture-v2-process-core-implementation-plan.md` | identical |
| `2026-12-02-production-process-adapter.md` | `2026-12-02-production-process-adapter-implementation-plan.md` | identical |

The initial read-only probe compared Git blobs with Windows checkout line endings and stopped before mutation. The corrected probe recorded checkout and Git hashes separately. `rename-map.json` retains both forms and the five explicit reference-update paths. Historical bare-filename tables retain their original context.

## Commands and observed outcomes

Use the pinned interpreter and `PYTHONPATH` equal to this checkout's backend. Every command below writes a separate raw log or export.

| Stage | Command | Observed result | Raw evidence |
|---|---|---|---|
| Parent reproduction | `python -m pytest scripts/verification/tests/test_docs_checks.py -q --basetemp F:/t/a-dn1207/red` | 1 failed, 3 passed in 0.28s, exit 1 | red.log, red.json |
| Precommit naming changes | `python -m pytest scripts/verification/tests/test_docs_checks.py -q --basetemp F:/t/a-dn1207/green` | 4 passed in 0.22s, exit 0 | green.log, green.json |
| Precommit docs | `python scripts/verification/harness.py --profile docs --python-exe <pinned-python> --export-evidence <raw>/docs-export` | overall_harness_passed=true, exit 0, cleanup passed | harness-docs.log, docs-export/ |
| Committed source tests | `python -m pytest scripts/verification/tests/test_docs_checks.py -q --basetemp F:/t/a-dn1207/committed` | 4 passed in 0.22s, exit 0 | committed-tests.log, committed-tests.json |
| Committed source docs | `python scripts/verification/harness.py --profile docs --python-exe <pinned-python> --export-evidence <raw>/committed-docs-export` | six checks proved, overall_harness_passed=true, exit 0, cleanup passed | committed-harness-docs.log, committed-docs-export/ |
| Committed source broad probe | `python scripts/verification/harness.py --profile all --python-exe <pinned-python> --export-evidence <raw>/all-export` | overall_harness_passed=false, exit 1, cleanup passed | committed-harness-all.log, all-export/ |

Parent failure was `test_evaluate_docs_proves_index_plan_and_profile_freshness`, with `superpowers_specs_have_plans=missing`.

Tracked files were clean at the committed-source run. Harness includes inherited untracked paths and reports `637bcf2b2fb29365026532709721be94f726835d+dirty:83b9e4c75c902999576cbb691da9e5c3880031fd0b27760d7361bbe280b36289`. This is the committed tracked source in that retained working environment. It does not establish clean-detached-checkout equivalence. Both Harness runs share that revision identity. The docs run id is `829b888be09f4eff84db8fd145453aaa` and all run id is `cf7070d575ed485a957be14689622940`.

## Broad profile outcomes

| Profile | Status | Exit | Detail |
|---|---|---|---|
| docs | passed | 0 |  |
| boundaries | passed | 0 |  |
| drift | passed | 0 |  |
| backend-contract | passed | 0 |  |
| godot-project | passed | 0 |  |
| character-agent-execution | blocked | 1 | Godot executable not found. Set GODOT_EXE or pass --godot-exe. |

`GODOT_EXE` was unset. The sixth profile reports `Godot executable not found. Set GODOT_EXE or pass --godot-exe.` It attempted no child command. This records the environment precondition failure only. Character-agent implementation changes are outside this A unit. The 74 remaining profiles were not executed and their exact names are retained in `all-export/harness-run-report.json`.

H-A-552's six-plan docs discovery defect is resolved in this environment. U9 remains blocked. Full backend and registered/frozen selections were not rerun for this documentation-only unit. Prior full `5 failed, 11270 passed, 2 skipped, 2 xfailed, 245 warnings` belongs to source `e6702a14`, with its own attribution limits in `m1-3-pool-checkpoint-a-20261207.md`.

## DoD applicability and evidence levels

| Item | State | Evidence or limit |
|---|---|---|
| U1 | static | Documentation maintenance preserves the existing Owner boundary |
| U2 | static | Existing design text and six plan Git blobs preserved |
| U3 | static, unchanged | No persisted event or schema changes |
| U4 | not performed, out of scope | No new runtime mechanism |
| U5 | not performed, out of scope | No runtime behavior edit |
| U6 | bounded verified | Five explicit repository reference files repaired, six plan blobs identical |
| U7 | not performed | No additional reader/privacy acceptance in this unit |
| U8 | not performed | No performance measurement |
| U9 | partial verified, blocked | Four docs tests and six docs checks pass, all stops at Godot environment precondition |
| U10 | static | Source is docs-only and can be reverted as a documentation unit, actual revert/transplant unexecuted |
| U11 | not applicable | Documentation-only unit reuses four existing docs nodes and adds no domain selection |

## Ownership, retention and delivery

Source precommit review matched the explicit path set. Six staged blobs matched the old blobs. `git diff --cached --check` passed. Five-class added-line scan had zero hits. The P-1 output includes columns for file/line, rule, hash prefix, whether public and disposition. Zero rows require no public-base determination. Evidence-commit review is recorded separately in `evidence-precommit.json`.

Harness-owned cleanup passed in both committed runs. Automatic approval review rejected removal of this unit's owned `F:/t/a-dn1207` before execution with `blocked by policy`. It remains on F and no retry occurred. Older cleanup denials and inherited untracked paths remain recorded in earlier evidence.

No additional B factual input is needed for this naming repair. B publication and delivery-aware principal propagation remain B-owned. Complete U7/U9, production configuration, Presence observation authority, live Unreal/deployment/full siege, and the previously recorded Process policy dependencies retain their separate limits.

A-only publication and protected-ref comparison are recorded after push in external `delivery.json`. The external formal documentation repository remains read-only.

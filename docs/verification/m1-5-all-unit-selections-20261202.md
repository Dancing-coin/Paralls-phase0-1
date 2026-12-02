# M1-5 all registered selections and M2-2 path repair

## Inputs and verified results

**已验证** tested HEAD `433952b592ca16128e780c78eaf463842ea4b35a`. The original 95-file run completed before tracked edits. `head.log`, `selection-manifest.json` and per-selection logs preserve the exact input and selection hashes. Across the 95 files there are 686 selected node occurrences, with overlap between files.

Python is `D:/Temp/paralls-g0-py312/Scripts/python.exe`, exactly 3.12.2, SQLite 3.43.1. Before every selection command, `app.__file__` was verified as `F:/codex-temp/paralls-v2-thread-a-bond-20261121/backend/app/__init__.py`. `PYTHONPATH` points to this worktree backend. TEMP/TMP and caches are on F. `PYTHONDONTWRITEBYTECODE=1`. Invalid inherited `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_*` and `GIT_CONFIG_VALUE_*` were removed in the test shell only.

Original raw evidence is `F:/paralls-verification/thread-a/m1-5-all-unit-selections-20261202-433952b5-r1/`. The original wrapper exit code is 1, with 93 selections exiting 0 and two collection-path failures. `nonzero-selections.json` records both failures. The baseline runner executes from `backend/`, so its node paths must start with `tests/`.

| Selection | Initial selected/problems/improvements | Cause and repair | Fresh selected/problems/improvements |
|---|---|---|---|
| m2-2-facility-presence-source-contract | 112/115/0, exit 1 | 112 missing paths `backend/test_*.py` changed to `tests/test_*.py`; three empty batches produced collection-set mismatches | 112/0/0, exit 0 |
| m2-2-organization-qualification | 31/32/0, exit 1 | 31 missing paths `backend/tests/test_*.py` changed to `tests/test_*.py`; one empty batch produced collection-set mismatch | 31/0/0, exit 0 |

Fresh repair evidence is `F:/paralls-verification/thread-a/m1-5-selection-path-repair-20261202-433952b5-r1/`. The corrected state is an uncommitted metadata-only change atop tested HEAD. Both files retain their original `head` provenance, node membership, outcome expectations and failure contracts. Every corrected node was collected and executed in the fresh comparison. No test assertions or baseline failure contract was changed.

Fresh repair runs used `PYTEST_ADDOPTS=-p no:cacheprovider`. Original runs disabled cacheprovider and also passed cache_dir, causing an additional unknown-option warning. The repair removes that unused option. Test outcome comparison is unchanged.

## Commands

From the A worktree root, with the environment above verified before each command, run the following for every JSON under `docs/verification/selection/` in filename order. Each output path must be new.

```powershell
& 'D:/Temp/paralls-g0-py312/Scripts/python.exe' docs/verification/absorb-main-3bf3418e/compare_selection.py --repo . --selection docs/verification/selection/<name>.json --output F:/paralls-verification/thread-a/<run-id>/<name>
```

The same command was then run only for the two repaired selections, using the fresh repair directory above. The 93 unaffected original selection results retain their original HEAD and input hashes.

## Complete registered-selection results

| Selection | Original result | Fresh repair result |
|---|---|---|
| m1-1-bond-expiry | `selected=12 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m1-1-land-right-credential-compatibility | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m1-2-holdings | `selected=24 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m1-3-pool-domain-owner | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m1-3-pool | `selected=50 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m1-5-process-checkpoint | `selected=37 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-event-schema-index | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-event-schema-ref-resolution | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-event-schema-ref-retention | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-facility-presence-event-time | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-facility-presence-source-contract | `selected=112 problems=115 improvements=0`, exit 1 | `selected=112 problems=0 improvements=0`, exit 0 |
| m2-2-facttype-event-mapping | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-facttype-identity | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-facttype-instance | `selected=5 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-information-read-as | `selected=3 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-information-recipient-read-contract | `selected=7 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-information-report-read | `selected=5 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-morale-event-time | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m2-2-organization-qualification | `selected=31 problems=32 improvements=0`, exit 1 | `selected=31 problems=0 improvements=0`, exit 0 |
| m2-2-read-as-next-batch | `selected=5 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-2-store-read-snapshot | `selected=7 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-action-window-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-domain-acceptance-marker-replay | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-domain-marker-legacy-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-facility-presence-replay | `selected=7 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-government-drought-advisory-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-government-failed-inspection-promotion-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-government-inspection-promotion-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-government-policy-registration-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-government-public-milling-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-government-public-notice-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-government-settle-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-government-treasury-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-information-knowledge-replay | `selected=3 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-information-report-reader-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-information-report-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-investigation-conflict-resolve-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-life-state-case-death-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-morale-refold-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-municipal-ack-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-municipal-certificate-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-operating-window-batch-replay | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-operating-window-replay | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-organization-grain-intake-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-organization-lifecycle-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-organization-membership-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-organization-project-execution-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-organization-role-assignment-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-organization-supply-promotion-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-physical-input-replay | `selected=4 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-public-milling-activity-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-public-project-ack-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-public-workshop-activity-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-quest-evidence-resolve-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-r2-shared-owner-replay | `selected=9 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-scripted-mystery-case-replay | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-social-delivery-replay | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-social-handshake-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-social-knowledge-public-milling-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-social-private-follow-on-replay | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-social-resolve-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-soul-life-source-replay | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-stormnight-legacy-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-weather-front-fanout-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-weather-front-single-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-work-contribution-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-work-order-fulfillment-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m3-3-world-death-replay | `selected=1 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-1-aggregation-models | `selected=6 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-1-command-catalog | `selected=14 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-1-cost-bindings | `selected=5 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-1-entity-types | `selected=5 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-1-impact-profiles | `selected=7 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-1-pool-definitions | `selected=9 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-2-parent-pack | `selected=8 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-3-package-migration | `selected=23 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-5-facttype-refold | `selected=38 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-5-owner-declaration-rules | `selected=2 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-5-principal-selector-registration | `selected=6 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-5-process-kind | `selected=3 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m5-5-temporal-effects | `selected=3 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-1-l5-dispatch-runtime | `selected=5 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-1-reaction | `selected=14 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-2-pipeline | `selected=8 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-3-workflow | `selected=8 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-4-play-pattern | `selected=12 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-5-facility-integrity | `selected=5 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-5-gate-profile-contract | `selected=19 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-5-impact-gate-layered-execution | `selected=29 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-5-information-report-source | `selected=25 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-5-organization-roster | `selected=3 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-5-place-output-types | `selected=3 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-5-presence-passability | `selected=8 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| m6-5-production-wiring | `selected=6 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |
| siege_information | `selected=28 problems=0 improvements=0`, exit 0 | Not rerun; input unchanged |

## Other regression evidence

**已验证，分别记录** the five frozen selections for code commit `7191eb44` returned ownership/modifier/equipment/inventory/shared-replay `selected=24/12/87/56/990`, each `problems=0 improvements=0`. The backend/packs trees are unchanged between that code commit and tested documentation HEAD `433952b5`. Raw evidence and commands are in `m1-5-process-checkpoint-20261202.md`. These five were not rerun in the 95-file batch.

**已验证，合并状态全量** code HEAD `7191eb44` returned `4 failed, 11007 passed, 2 skipped, 2 xfailed, 227 warnings`, exit 1. The exact failures and environment differences are in the checkpoint evidence. The selection repairs only change node paths. Full backend was not rerun for this metadata unit. Full backend acceptance remains unmet.

## Unit status and boundaries

| DoD | Status |
|---|---|
| U1 | 仅静态. Formal Process mapping and production-adapter audit remain in the linked Process design/evidence. |
| U2 | 未做. This unit changes selection metadata only. |
| U3 | 未做. No authorization or command path changes. |
| U4 | 未做. No receipt or revision changes. |
| U5 | 已验证 by registered replay selections at the recorded snapshot; production adapter replay remains unimplemented. |
| U6 | 未做. No EventSchema or graph-subscription changes. |
| U7 | 未做. Positive Morale/Presence read_as remains B work. |
| U8 | 未做. No production migration or save conversion. |
| U9 | 已验证. 95 registered selections completed, followed by two corrected-selection runs; full backend retains four failures. |
| U10 | Evidence, board, handoff and daily updated; merge gates remain pending. |
| U11 | 已验证. Two registered A input-contract selections repaired without changing expected outcomes. |

**仅静态** node-prefix diagnosis follows the actual baseline-runner working directory. The repair is independently reversible as a metadata commit. No runtime, persistent event, test assertion, shared storage file, integration or main change is included.

**未覆盖** Harness all, production Gate values, deployment, live Unreal transport and complete siege. **未做** Process domain adapters, production command/receipt authority, temporal scheduling, Pool settlement and three concrete family migrations. M1-5 and Architecture v2 remain incomplete. No new project-owner decision is required for these path corrections.

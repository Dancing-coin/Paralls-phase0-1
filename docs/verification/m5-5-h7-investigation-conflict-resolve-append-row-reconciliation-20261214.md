# M5-5 H7 InvestigationConflict resolve append-row reconciliation

Date: 2026-12-14  
Scope: `InvestigationConflictAuthority.resolve` at `investigation_conflict.py:486` and the adjacent BakeryTheft replay and batch-forwarding append rows at `bakery_theft_slice.py:191,530`.  
Classification: current-source writer, replay, and append-forwarding trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## P5 event selection

`InvestigationConflictAuthority.resolve` validates the request and caller-supplied owner fragments, creates a P5 primary `OwnerAuthorizedFragment`, builds a batch from that fragment plus the passed fragments, and appends it. The P5 primary fragment always writes `gameplay.investigation.observation_resolved` and `gameplay.conflict.attempt_resolved`. It also writes `gameplay.conflict.alarm_raised` only when the `owner_fragments` tuple is non-empty, which sets the `adverse` outcome in the current implementation.

`_build_batch` forwards event specs from `owner_fragments`. Their event names are selected by the fragment source and checked against the injected P5 policy registry. They are not additional events selected by the P5 primary fragment. For example, the test fixture supplies `gameplay.status_tag.applied` as a status fragment. This trace does not count forwarded fragment events as P5 producer candidates.

The P5 test registry declares v1 schema pins `schema:p5:investigation:observation-resolved`, `schema:p5:conflict:attempt-resolved`, and `schema:p5:conflict:alarm-raised`. These are injected P5 policy-registry inputs. The current central Stormnight EventSchema factory has no exact registration for the three events, and the test fixtures do not establish app-level registration. The six governed-contract catalog partitions and exact Pack searches also have no matches. The three candidates remain `unmapped`, with canonical fields unset.

## Replay and integrated-slice append rows

`BakeryTheftInvestigationSlice.replay_checkpoint_tail` at line 191 reads previously committed transactions after a verified checkpoint and appends each batch into an ephemeral prefix store to rebuild projection state. These are replay inputs, not new writer event selections.

`BakeryTheftInvestigationSlice._resolve_conflict_component` at line 530 runs `resolve` against a copied preview store, then copies the prepared transaction into the current store after preview success. `_ordered_conflict_batch` changes event order only. It adds, removes, or selects no event types. This row forwards the primary P5 events and any validated owner fragments from the preview transaction. The current `backend/app` tree has no caller to `BakeryTheftInvestigationSlice` outside its own methods, and its current direct callers are tests.

The only current `backend/app` call to `InvestigationConflictAuthority.resolve` is the BakeryTheft preview path. No production application invocation of the slice was found. The direct authority method remains a separately callable writer surface whose app-level use is not established.

`InvestigationConflictAuthority.view_for`, `replay_full`, and `replay_checkpoint_tail` consume investigation and conflict events. Other events flow to its consequences projection. These reads do not add producers.

## Snapshot reconciliation

Append snapshot `20261214-39` carries forward all 271 rows from `20261214-38`. It updates the dynamic `investigation_conflict.py:486` row and classifies `bakery_theft_slice.py:191` as replay-only and `:530` as a batch forwarder with no independent event selector. Rows with blank `resolved_event_literals` decrease from 53 to 52.

The paired owner-input snapshot grows from 370 to 373 unique event candidates, with zero distinct-contract-count mismatches across six partitions. Status counts are 14 `canonical-evidence`, 175 `contract-only`, and 184 `unmapped`.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-39/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-39/owner-input-template.csv`

## Verification and limits

The focused selection covered `test_p5_investigation_conflict.py`, `test_p5_bakery_theft_slice.py`, `test_stormnight_cross_owner_replay.py`, and `test_gameplay_event_schema_registry.py`. It returned `54 passed, 2 warnings` on Python 3.12.2. The repository `run_scope` cleaned the run, exit `0`, ID `26b240b5fea94ac7a0b0bf011f787f98`.

Harness `docs` passed all six checks and cleanup, exit `0`, run ID `4f1f104a285b476c9ae850d629e22133`. `git diff --check` passed with existing CRLF notices and `.harness` remained free of run artifacts. This trace classifies three append rows and adds three P5-owned event candidates. It does not establish production invocation of the BakeryTheft slice, canonical Owner/FactType mapping, producer capability, shared append-boundary enforcement, the remaining append inventory, full backend, Harness `all`, integration, deployment, or M8.

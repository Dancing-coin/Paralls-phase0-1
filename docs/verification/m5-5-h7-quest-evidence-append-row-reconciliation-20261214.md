# M5-5 H7 Quest evidence append-row reconciliation

Date: 2026-12-14  
Scope: QuestEvidenceAuthority.record_scripted_mystery_evidence at quest_evidence.py:107 and its adjacent Stormnight handoff fallback append row.  
Classification: current-source writer, fallback, replay, and registry trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Writer and caller mapping

QuestEvidenceAuthority.record_scripted_mystery_evidence validates the case, clue, discoverer, and evidence-stream revision. It then places the fixed _EVIDENCE_EVENT value in a one-event batch and appends it. The current app path runs through main.py's Stormnight realtime service, StormnightRealtimeSessionService, StormnightOwnerHandoffService.record_quest_evidence, and its injected QuestEvidenceAuthority.

The adjacent StormnightOwnerHandoffService._append row supports direct fallback writes from fixed social and quest APIs. The current scenario and realtime service constructors inject the Social and Quest authorities, so these fallback calls are not selected by those app paths. The quest fallback selects the same gameplay.quest.evidence_registered event and adds no unique event candidate.

ScriptedMysteryCaseAuthority reads the event for its case projection and replay. BakeryTheft references are fixture/replay evidence. Those occurrences do not select additional persisted event types.

## Registry and candidate evidence

The central Stormnight EventSchema factory registers gameplay.quest.evidence_registered@1 with digest sha256:stormnight-quest-evidence-v1. The P5 policy registry separately pins schema:p5:stormnight:evidence. These registry entries have distinct roles.

An exact search found zero matches in the six governed-contract catalog partitions and no exact Pack FactType mapping. The candidate remains unmapped. Canonical Owner, FactType, primitive, stream identity, projection scope, visibility, producer capability, and transaction participants remain unset.

## Snapshot reconciliation

Append snapshot 20261214-40 carries forward the 271 source keys from 20261214-39. It resolves the Quest authority row and the adjacent handoff fallback row. Blank resolved_event_literals rows decrease from 52 to 50.

The paired owner-input snapshot grows from 373 to 374 unique events. Status counts are 14 canonical-evidence, 175 contract-only, and 185 unmapped. The Quest candidate records its exact factory version and digest while leaving canonical fields unset.

- F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-40/append-payload-classification.csv
- F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-40/owner-input-template.csv

## Verification and limits

The focused Quest evidence, Stormnight handoff, realtime session, BakeryTheft slice, cross-owner replay, and EventSchema tests returned 67 passed, 1 warning on Python 3.12. The first invocation from the backend subdirectory could not import the backend package. Rerunning the same selection from the worktree root passed.

Harness docs passed all six checks and cleanup, with run ID a8e9fb2388c14e53a52260dd696f6f3a. git diff --check passed with existing CRLF conversion notices. No run artifacts appeared under .harness.

This trace resolves two append rows and adds one unique event candidate. It does not close the remaining append inventory, canonical Owner or FactType mapping, producer capability, shared append-boundary enforcement, full backend verification, Harness all, integration, deployment, or M8.

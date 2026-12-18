# M5-5 H7 Soul Effect Authority append-row reconciliation

Date: 2026-12-14  
Scope: `SoulEffectAuthority.settle` at `backend/app/gameplay/soul_effect_runtime.py:244`, its operation/family event selection, direct callers, projection/replay readers, and registry/catalog evidence.  
Classification: current-source append-batch trace. No runtime, schema, Pack, Owner declaration, or shared append-boundary code changed.

## Append selection and caller paths

`settle` selects exactly one event by the registered effect family. Binding operations `bind` and `unbind` select `soul.effect.binding.changed`; curse operations `curse` and `lift_curse` select `soul.effect.curse.changed`. Both use schema version 1 as supplied by the batch builder. The binding stream is `gameplay:soul:effect:{world_ref}:{target_ref}` and the curse stream adds `:curse`. The appended event has `authority_only` visibility.

The authority validates its registered policy, expected stream revision, actor and target incarnation anchors, Presence state, link, grant, protection precedence, vulnerability, and pinned source revisions before append. Failed admission and source-cut checks reject without writing. Exact idempotency retries validate and return the previous event. `projection`, fact-state inspection, original receipt validation, and the world replay participant consume these events. A current `backend/app` search found no construction or call to `SoulEffectAuthority`; direct writes are covered by the authority tests.

## Registry evidence and mapping boundary

Exact source searches found no central EventSchema registration, exact match in any of the six governed-contract catalog partitions, or exact Pack FactType mapping for either event. Both candidates remain `unmapped`. Canonical Owner, FactType, primitive, schema identity, stream mapping, projection scope, visibility mapping, producer capability, and transaction participants remain unset. The local authority principal, registration policy, and source stream do not establish those canonical mappings.

## Snapshot reconciliation

Append snapshot `20261214-53` carries forward all 271 source keys from `20261214-52` and updates only `soul_effect_runtime.py:244`. The paired owner-input snapshot grows from 408 to 410 unique event candidates, adding the two effect-family events. Status counts are 19 `canonical-evidence`, 175 `contract-only`, and 216 `unmapped`. No duplicate event keys were found.

- `F:/paralls-verification/thread-a/m55-h7-event-crosswalk-current-20261214-53/append-payload-classification.csv`
- `F:/paralls-verification/thread-a/h7-current-canonical-registry-coverage-20261214-53/owner-input-template.csv`

## Verification and limits

`test_soul_effect_owner.py` and `test_world_replay_checkpoint_application.py` returned `58 passed, 5 warnings`. Harness `docs` and final diff checks are recorded in the A board. Full backend, Harness `all`, shared append-boundary enforcement, canonical H7 identity closure, integration, deployment, and Architecture v2 acceptance remain open.

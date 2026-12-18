# M5-5 H7 SocialFactAuthority append candidates

Date: 2026-12-13  
Scope: resolve four dynamic append sites in `SocialFactAuthority`, classify their event candidates and reconcile the external H7 owner-input template.  
Classification: static source, caller, registry, contract-catalog, Pack, reader/replay audit with focused tests. No runtime implementation changed.

## Append-site classification

The four `event_specs` append sites resolve to three persisted event names:

| Writer method | Event | Source evidence |
| --- | --- | --- |
| `record_scripted_mystery_statement` | `gameplay.social.knowledge_observed` | One event is built from `_KNOWLEDGE_EVENT`. `StormnightOwnerHandoffService.record_social_statement` delegates to this API when the authority is supplied. The event is consumed by the scripted-mystery recipient view and replay/checkpoint reconstruction. |
| `record_completed_handshake_shared_experience` | `gameplay.social.handshake_shared_experience_recorded` | Emits two actor-private participant events from a validated completed handshake. The exact governed contract is `inf:social-handshake-shared-experience@1`. The EventSchema is explicitly declared, but no exact Stormnight factory registration or Pack FactType mapping was found. No higher-level production app caller was found in the searched source tree. |
| `record_public_milling_notice_social_acknowledgment` | `gameplay.social.public_milling_notice_acknowledged` | Emits two actor-private participant events under `inf:social-public-milling-notice-acknowledgment@1`. The EventSchema is explicitly declared, but no exact Stormnight factory registration or Pack FactType mapping was found. |
| `_record_private_follow_on_generic` | `gameplay.social.public_milling_notice_acknowledged` | The closed generic family `private_follow_on@1` adapts through `SocialFactAuthority.settle_private_follow_on` and has contract `inf:private-follow-on@1`. It writes the same participant stream family and event name as the direct public-milling acknowledgment path. |

The public-milling paths share the recipient view and event identity while carrying different payload/provenance fields. The generic path adds source-family, marker, participant-binding, package and content provenance, and pins a different catalog reference. Available evidence does not determine whether these are provenance variants of one canonical fact or require distinct event identities and migration reads. The H7 row preserves both contract references and leaves the semantic choice for owner ruling.

## Registry and owner-input reconciliation

- `gameplay.social.knowledge_observed` has an exact Stormnight EventSchema factory registration (`v1`, `sha256:stormnight-social-knowledge-v1`), no exact governed contract and no exact Pack FactType mapping. It is `canonical-evidence` in the template solely for exact factory registration.
- `gameplay.social.handshake_shared_experience_recorded` has an explicit EventSchema declaration (`v1`, `sha256:963801afdb239c431578691d933c51e120dd02dd36f0c2c460f894ecec5b1810`), one exact governed contract and no exact factory or Pack mapping. It is `contract-only`.
- `gameplay.social.public_milling_notice_acknowledged` has an explicit EventSchema declaration (`v1`, `sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`), two distinct exact governed contract references and no exact factory or Pack mapping. It is `contract-only` pending the owner ruling on the shared event identity.
- Canonical Owner, FactType, primitive, stream identity, scope, visibility mapping and producer capability remain blank for all three candidates.

The owner-input template now contains 195 unique event rows across 26 columns, with 6 `canonical-evidence`, 113 `contract-only` and 76 `unmapped`. The four matching rows in the external `append-payload-classification.csv` now contain the resolved event names. The 267-site inventory itself remains at 267 rows.

## Readers and replay

`scripted_mystery_statement_view` reads the knowledge event through recipient visibility filtering. `handshake_shared_experience_view_for` reads the handshake event for an individual participant. `public_milling_notice_social_acknowledgment_view_for` reads both public-milling writer paths through the same participant-scoped projection. Replay checkpoint/participant reconstruction references these SocialFactAuthority readers. These read and replay paths establish consumption only and were not counted as writer evidence.

## Verification

- `test_p5_social_knowledge.py`, `test_inf4ai_p5_actor_private_expression.py`, `test_inf4ao_public_milling_social_ack.py`, `test_private_follow_on_family.py` and `test_3d_scripted_mystery_action_replay.py` returned `56 passed, 5 warnings`.
- The external CSV has 195 unique event names, 26 columns and status counts `6/113/76`. Exact candidate contract counts are `0/1/2` for knowledge, handshake and public-milling acknowledgment, respectively. The exact Stormnight factory probe is present only for the knowledge event.
- Focused test output: `F:/paralls-verification/thread-a/h7-social-fact-authority-tests-20261213-01/pytest.log`; exit code `0`.
- Full 267-call writer-family closure, canonical mappings, the public-milling event identity ruling and the shared append-boundary capability ruling remain open.

# M5-5 H7 learning authority append-candidate trace

Date: 2026-12-14  
Scope: resolve `character_agent/skills/learning_authority.py:243` and reconcile its event and source-declared schema evidence with the current H7 candidate registry.  
Classification: current-source and app-caller audit with focused tests.

## Source mapping

`RegisteredLearningAuthority.settle` validates the request and its source evidence, then appends `_batch(request, caller_principal, rule)`. `_batch` builds exactly one fixed `gameplay.character.skill_learned` event on the actor-specific learning stream with `actor_private:{actor_id}` visibility. Duplicate requests validate and return the existing receipt without another append.

The source class declares `EventSchemaRegistration(EVENT, 1, "sha256:character-skill-learned-v1")`. This declaration is source evidence only. The current `create_stormnight_event_schema_registry()` does not register the event. Exact joins across `contracts`, `organization_government_social_platform_contracts`, `inventory_platform_contracts`, `ecology_platform_contracts`, `economy_platform_contracts`, and `closed_family_contracts` found no matching contract. The exact Pack FactType search found no mapping.

The main application constructs `RegisteredLearningAuthority` with `rules=()` for runtime snapshot reads. `CharacterAgentRuntime._learning_snapshot`, `RegisteredLearningAuthority.read_snapshot`, and `read_proposal_revision` are readers. Replay participant `_learning_participant` reconstructs the snapshot through `read_snapshot`. The current `backend/app` search found no caller to the writer method `settle`. The legacy `SkillLearningSettlement` projects an already committed authority event and does not call `settle`.

The owner-input candidate remains `unmapped` with `decision_status=schema-only-evidence`. The source-declared event name, version, and digest are recorded. Canonical Owner, FactType, primitive, stream pattern, identity contract, projection scope, visibility mapping, producer capability, and transaction participants remain unset.

## Reconciliation and verification

Append snapshot `20261214-12` retains 271 unique source rows and resolves only `character_agent/skills/learning_authority.py:243` from `20261214-11`. The paired owner-input snapshot `20261214-12` has 304 unique candidates across 26 columns. Six-partition contract-count reconciliation found zero mismatches. Status counts are 11 `canonical-evidence`, 155 `contract-only`, and 138 `unmapped`. The generic/helper append-resolution count fell from 49 to 48.

Focused `test_registered_learning_authority.py`, `test_esm_learning_disclosure.py`, and `test_character_skill_settlement_integration.py` returned `59 passed, 2 warnings` on Python 3.12.

The H7 source-row mapping for `RegisteredLearningAuthority.settle` is complete. Open H7 questions include canonical ownership, authenticated producer capability, common append-boundary enforcement, and the remaining source rows. Full backend verification, Harness `all`, and M8 are also outstanding.

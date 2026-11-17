"""Shared read-only admission of visible character targets from owner sources.

Both the social (spatial) catalog and the communication catalog derive their
descriptors from the same admission: same scene instance and revision, visible
with a source lineage, alive under the canonical participant reader, and with
current spatial evidence for both actors. Keeping it in one function means the
two catalogs cannot drift apart.
"""

from dataclasses import dataclass

from app.gameplay.canonical_combat_authority import CanonicalCombatTargetReader


def canonical_character_ref(actor):
    value = actor if isinstance(actor, str) else ""
    return value if value.startswith("character:") else "character:" + value


@dataclass(frozen=True)
class AdmittedCharacterTarget:
    actor: str
    target: str
    raw_target: str
    lineage: list
    neutral: dict
    revisions: dict
    context: dict
    admission_context: dict
    actor_evidence: object
    target_evidence: object


def admit_visible_character_targets(*, store, source, scopes, timeline, snapshot,
                                    include_present=False):
    """Read current participants; catalogs default to private visual admission.

    Expression delivery can also use current source-backed presence. The default
    path and its evidence remain identical for the social and target catalogs.
    """
    timeline = timeline()
    if timeline is None or timeline.status != "active":
        return []
    actor = canonical_character_ref(snapshot.actor_id)
    actor_scope = scopes.get(snapshot.actor_id)
    if actor_scope is None or any(getattr(actor_scope, name) != getattr(snapshot, name)
                                  for name in ("room_id", "scene_id", "zone_id")):
        return []
    reader = CanonicalCombatTargetReader(store=store)
    admitted = []
    targets = set(snapshot.visible_target_refs)
    if include_present:
        targets = {target.removeprefix("character:") for target in targets} | set(scopes)
    for raw_target in sorted(targets):
        target = canonical_character_ref(raw_target)
        if target == actor:
            continue
        lineage = snapshot.visible_target_sources.get(raw_target, [])
        visible_ref = raw_target
        if include_present and target in snapshot.visible_target_refs:
            visible_ref = target
            lineage = snapshot.visible_target_sources.get(target, [])
        visible = (visible_ref in snapshot.visible_target_refs and bool(lineage)
                   and all(isinstance(ref, str) and ref.strip() for ref in lineage))
        if not visible and not include_present:
            continue
        target_scope = scopes.get(raw_target.removeprefix("character:"))
        if target_scope is None or any(getattr(target_scope, name) != getattr(snapshot, name)
                                       for name in ("room_id", "scene_id", "zone_id")):
            continue
        if (target_scope.scene_instance_id != actor_scope.scene_instance_id
                or target_scope.scene_revision != actor_scope.scene_revision):
            continue
        neutral = reader.resolve_current_participants(
            actor_ref=actor, target_ref=target, world_ref=timeline.world_scope_ref,
            timeline_ref=timeline.timeline_id, eligible_life_states=frozenset({"alive"}),
        )
        if neutral is None:
            continue
        try:
            actor_evidence = source.read(actor_id=snapshot.actor_id, room_id=snapshot.room_id,
                scene_id=snapshot.scene_id, scene_instance_id=actor_scope.scene_instance_id,
                zone_id=snapshot.zone_id, scene_revision=actor_scope.scene_revision)
            target_evidence = source.read(actor_id=raw_target.removeprefix("character:"),
                room_id=snapshot.room_id, scene_id=snapshot.scene_id,
                scene_instance_id=target_scope.scene_instance_id, zone_id=snapshot.zone_id,
                scene_revision=target_scope.scene_revision)
        except (KeyError, TypeError, ValueError):
            continue
        if not visible:
            lineage = [actor_evidence.event_ref, target_evidence.event_ref]
        revisions = dict(neutral["source_revisions"])
        revisions.update(actor_evidence.read_stream_revisions)
        revisions.update(target_evidence.read_stream_revisions)
        context = dict(neutral, visual_lineage=list(lineage), execution_scope={
            "room_id": snapshot.room_id, "scene_id": snapshot.scene_id,
            "zone_id": snapshot.zone_id, "scene_instance_id": actor_scope.scene_instance_id,
            "scene_revision": actor_scope.scene_revision,
        }, spatial_source_refs=[actor_evidence.event_ref, target_evidence.event_ref],
            spatial_admission_digests=[actor_evidence.admission_digest, target_evidence.admission_digest])
        admitted.append(AdmittedCharacterTarget(
            actor=actor, target=target, raw_target=raw_target, lineage=lineage, neutral=neutral,
            revisions=revisions, context=context,
            admission_context={key: value for key, value in context.items() if key != "spatial_source_refs"},
            actor_evidence=actor_evidence, target_evidence=target_evidence))
    return admitted

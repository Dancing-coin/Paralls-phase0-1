"""Real source-backed audience fixtures; cap must sort before truncation, never broadcast."""
from types import SimpleNamespace

import pytest

from app.character_agent.execution.communication_target_catalog import CharacterCommunicationTargetCatalog
from app.character_agent.reasoning.l1_perception import CharacterAgentL1Service
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.models.character_perceived import CharacterPerceivedEvent
from app.services.embodied_controller_auth_service import EmbodiedControllerAuthService, EmbodiedControllerEnrollment
from app.world_runtime.embodied_spatial_source import EmbodiedSpatialScope, EmbodiedSpatialSource, EmbodiedSpatialSample


def make_audience(actors, *, scope_changes=None):
    """Registered neutral v1 sources, authenticated fresh spatial samples, real L1."""
    store = GameplayEventStore()
    auth = EmbodiedControllerAuthService()
    clock = [1000]
    scopes = []
    for i, actor in enumerate(actors):
        for stream, event_type, principal, payload in (
            ("presence:world:demo", "population.presence.spawned", "population.presence_authority",
             {"world_ref":"world:demo","timeline_ref":"timeline:main","character_ref":actor,"incarnation":1}),
            (f"gameplay:character:life:{actor}", "gameplay.character.life_state_changed", "authority:character:life-state",
             {"world_ref":"world:demo","timeline_ref":"timeline:main","actor_ref":f"character:{actor}","to_state":"alive"}),
        ):
            key = f"source:{actor}:{event_type}"
            result = store.append_batch(build_atomic_event_batch(command_id=key, principal_ref=principal,
                stream_id=stream, expected_revision=store.get_stream_head(stream),
                event_specs=((event_type,payload),),idempotency_key=key,causation_id=key,correlation_id=key))
            assert result.committed
        values = dict(actor_id=actor,room_id="r",scene_id="s",zone_id="z",scene_instance_id="s:1",
            scene_revision=1,source_ref="deployment:s@1",spawn_position=(float(i),0.,0.),
            bounds_min=(-10.,-2.,-10.),bounds_max=(10.,4.,10.),max_speed_mps=4.,
            physics_ticks_per_second=60,max_age_ms=500)
        values.update((scope_changes or {}).get(actor, {}))
        scopes.append(EmbodiedSpatialScope(**values))
    source = EmbodiedSpatialSource(store=store,auth=auth,scopes=scopes,clock_ms=lambda:clock[0])
    for scope in scopes:
        actor = scope.actor_id
        token = auth.create_trusted_local_launch_credential(actor_id=actor,
            controller_instance_id=actor,issued_at=0,expires_at=100)
        binding = auth.bind_controller(EmbodiedControllerEnrollment(credential_kind="trusted_local_launch",
            credential=token,actor_id=actor,controller_instance_id=actor,protocol_version=1),
            remote_host="127.0.0.1",now=1,connection_ref=f"network:{actor}").binding
        source.accept(EmbodiedSpatialSample(actor_id=actor,room_id=scope.room_id,scene_id=scope.scene_id,
            zone_id=scope.zone_id,scene_instance_id=scope.scene_instance_id,scene_revision=scope.scene_revision,
            connection_epoch=binding.connection_epoch,physics_tick=1,position=scope.spawn_position),
            connection_ref=f"network:{actor}")
    timeline = SimpleNamespace(status="active",world_scope_ref="world:demo",timeline_id="timeline:main")
    catalog = CharacterCommunicationTargetCatalog(store=store,source=source,scopes=scopes,timeline=lambda:timeline)
    l1 = CharacterAgentL1Service()
    snapshots = {}
    for actor in actors:
        other = next(a for a in actors if a != actor)
        snapshots[actor] = l1.apply_character_perceived_event(CharacterPerceivedEvent(
            actor_id=actor,room_id="r",scene_id="s",zone_id="z",producer_ts=10,
            percept_channel="visual",target_actor_id=other,perceived_summary="another character",
            source_candidate_event_id=f"percept:{actor}:{other}:10"))
    return catalog, snapshots, store, source, scopes, clock, auth, timeline


@pytest.mark.parametrize(("count","limit","expected","truncated"), [
    (1,4,["char_b"],()),
    (4,4,["char_b","char_c","char_d","char_e"],()),
    (5,4,["char_b","char_c","char_d","char_e"],("char_f",)),
    (3,1,["char_b"],("char_c","char_d")),
])
def test_public_receivers_are_sorted_and_bounded(count,limit,expected,truncated):
    actors = ["char_a", *reversed([f"char_{chr(ord('b')+i)}" for i in range(count)])]
    catalog, snapshots, *_ = make_audience(actors)
    audience = catalog.resolve_receivers(snapshots["char_a"],intent="speak_public",target_ref="",limit=limit)
    assert [a.raw_target for a in audience.receivers] == expected
    assert audience.truncated == truncated


def test_private_target_does_not_deliver_to_other_present_roles():
    catalog,snapshots,*_ = make_audience(["char_a","char_b","char_c"])
    audience = catalog.resolve_receivers(snapshots["char_a"],intent="share_info",target_ref="char_c",limit=1)
    assert [a.raw_target for a in audience.receivers] == ["char_c"]


def test_public_same_scene_does_not_cross_scene_revision():
    catalog,snapshots,*_ = make_audience(["char_a","char_b","char_c"],
        scope_changes={"char_c":{"scene_revision":2}})
    audience = catalog.resolve_receivers(snapshots["char_a"],intent="speak_public",target_ref="")
    assert [a.raw_target for a in audience.receivers] == ["char_b"]


def test_public_canonical_alias_does_not_count_same_receiver_twice():
    catalog,snapshots,*_ = make_audience(["char_a","char_b","char_c"])
    snapshot=snapshots["char_a"]
    snapshot.visible_target_refs=["character:char_b"]
    snapshot.visible_target_sources={"character:char_b":["visual:a:b"]}
    audience=catalog.resolve_receivers(snapshot,intent="speak_public",target_ref="")
    assert [a.raw_target for a in audience.receivers] == ["char_b","char_c"]

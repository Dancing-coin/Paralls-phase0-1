from app.models.character_perceived import CharacterPerceivedEvent
from app.models.candidate_percept import CandidatePerceptEvent
from app.services.per_character_percept_filter import filter_candidate_for_actor


def test_character_perceived_event_shape() -> None:
    event = CharacterPerceivedEvent(
        event_type="character_perceived_event",
        actor_id="char_a",
        percept_channel="visual",
        producer_ts=101,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        perceived_summary="char_c is looking at char_a",
        source_candidate_event_id="cand:101",
        clarity_score=0.85,
        certainty_score=0.65,
    )

    payload = event.model_dump()

    assert payload["event_type"] == "character_perceived_event"
    assert payload["actor_id"] == "char_a"
    assert payload["perceived_summary"] == "char_c is looking at char_a"
    assert payload["source_actor_id"] == ""
    assert payload["target_actor_id"] == ""
    assert payload["distance_m"] is None
    assert payload["clarity_score"] == 0.85
    assert payload["certainty_score"] == 0.65


def test_filter_candidate_for_matching_actor_returns_character_perceived_event() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="visual",
        source_fact_family="visual_fact",
        source_fact_type="fixed_gaze_on_target",
        producer_ts=300,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_actor_id="char_a",
        audience_scope="candidate",
        observability={"visual": True},
        causation_id="vf:300",
        correlation_id="vf:300",
    )

    perceived = filter_candidate_for_actor(candidate, actor_id="char_c")

    assert perceived is not None
    assert perceived.actor_id == "char_c"
    assert perceived.percept_channel == "visual"
    assert perceived.source_actor_id == "char_c"
    assert perceived.target_actor_id == "char_a"
    assert perceived.clarity_score == 1.0
    assert perceived.certainty_score == 1.0


def test_source_identity_distinguishes_fact_types_at_the_same_tick() -> None:
    common = {
        "percept_channel": "spatial",
        "source_fact_family": "spatial_access_fact",
        "producer_ts": 102,
        "room_id": "room_demo",
        "scene_id": "scene_demo",
        "zone_id": "zone_focus",
        "source_actor_id": "char_b",
        "target_object_id": "obj_letter",
        "target_ref": "obj_letter",
        "sample_ref_id": "sample:letter",
        "subject_ref": "character:char_b",
    }
    unreachable = CandidatePerceptEvent(
        **common, source_fact_type="target_unreachable",
    )
    affordance_changed = CandidatePerceptEvent(
        **common, source_fact_type="interaction_affordance_changed",
    )
    other_target = CandidatePerceptEvent(
        **{
            **common,
            "target_object_id": "obj_door",
            "target_ref": "obj_door",
        },
        source_fact_type="target_unreachable",
    )
    other_sample = CandidatePerceptEvent(
        **{**common, "sample_ref_id": "sample:other"},
        source_fact_type="target_unreachable",
    )
    other_subject = CandidatePerceptEvent(
        **{**common, "subject_ref": "character:char_c"},
        source_fact_type="target_unreachable",
    )

    first = filter_candidate_for_actor(unreachable, actor_id="char_b")
    second = filter_candidate_for_actor(affordance_changed, actor_id="char_b")
    third = filter_candidate_for_actor(other_target, actor_id="char_b")
    fourth = filter_candidate_for_actor(other_sample, actor_id="char_b")
    fifth = filter_candidate_for_actor(other_subject, actor_id="char_b")
    replay = filter_candidate_for_actor(unreachable, actor_id="char_b")

    assert all(event is not None for event in (first, second, third, fourth, fifth, replay))
    assert first is not None and second is not None and third is not None
    assert fourth is not None and fifth is not None and replay is not None
    assert first.source_candidate_event_id != second.source_candidate_event_id
    assert first.source_candidate_event_id != third.source_candidate_event_id
    assert first.source_candidate_event_id != fourth.source_candidate_event_id
    assert first.source_candidate_event_id != fifth.source_candidate_event_id
    assert first.source_candidate_event_id == replay.source_candidate_event_id


def test_filter_candidate_for_non_matching_actor_returns_none() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="visual",
        source_fact_family="visual_fact",
        source_fact_type="fixed_gaze_on_target",
        producer_ts=301,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_actor_id="char_a",
        audience_scope="candidate",
        observability={"visual": True},
        causation_id="vf:301",
        correlation_id="vf:301",
    )

    perceived = filter_candidate_for_actor(candidate, actor_id="char_b")

    assert perceived is None


def test_visual_candidate_is_not_delivered_to_its_target_actor() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="visual",
        source_fact_family="visual_fact",
        source_fact_type="fixed_gaze_on_target",
        producer_ts=302,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_actor_id="char_a",
        audience_scope="candidate",
        observability={"visual": True},
        causation_id="vf:302",
        correlation_id="vf:302",
    )

    assert filter_candidate_for_actor(candidate, actor_id="char_a") is None


def test_filter_drops_visual_candidate_when_actor_is_not_facing_target() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="visual",
        source_fact_family="visual_fact",
        source_fact_type="fixed_gaze_on_target",
        producer_ts=500,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_actor_id="char_a",
        audience_scope="candidate",
        observability={"visual": True},
        causation_id="vf:500",
        correlation_id="vf:500",
    )

    perceived = filter_candidate_for_actor(
        candidate,
        actor_id="char_c",
        context={
            "is_facing_target": False,
            "distance_m": 2.0,
            "privacy_band": "local",
            "current_zone_id": "zone_focus",
        },
    )

    assert perceived is None


def test_filter_keeps_visual_candidate_when_actor_is_facing_target() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="visual",
        source_fact_family="visual_fact",
        source_fact_type="fixed_gaze_on_target",
        producer_ts=501,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_actor_id="char_a",
        audience_scope="candidate",
        observability={"visual": True},
        causation_id="vf:501",
        correlation_id="vf:501",
    )

    perceived = filter_candidate_for_actor(
        candidate,
        actor_id="char_c",
        context={
            "is_facing_target": True,
            "distance_m": 2.0,
            "privacy_band": "local",
            "current_zone_id": "zone_focus",
        },
    )

    assert perceived is not None
    assert perceived.actor_id == "char_c"
    assert perceived.clarity_score == 1.0
    assert perceived.certainty_score == 1.0
    assert perceived.distance_m == 2.0


def test_filter_returns_private_event_with_quality_scores() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="visual",
        source_fact_family="visual_fact",
        source_fact_type="fixed_gaze_on_target",
        producer_ts=610,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_actor_id="char_a",
        audience_scope="candidate",
        observability={"visual": True},
        causation_id="vf:610",
        correlation_id="vf:610",
    )

    perceived = filter_candidate_for_actor(
        candidate,
        actor_id="char_c",
        context={
            "is_facing_target": True,
            "distance_m": 2.0,
            "attention_focus": "char_c",
        },
    )

    assert perceived is not None
    payload = perceived.model_dump()
    assert "clarity_score" in payload
    assert "certainty_score" in payload
    assert payload["clarity_score"] == 1.0
    assert payload["certainty_score"] == 1.0


def test_filter_reduces_certainty_for_distant_candidate() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="visual",
        source_fact_family="visual_fact",
        source_fact_type="fixed_gaze_on_target",
        producer_ts=611,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_actor_id="char_a",
        audience_scope="candidate",
        observability={"visual": True},
        causation_id="vf:611",
        correlation_id="vf:611",
    )

    perceived = filter_candidate_for_actor(
        candidate,
        actor_id="char_c",
        context={
            "is_facing_target": True,
            "distance_m": 6.0,
            "attention_focus": "char_c",
        },
    )

    assert perceived is not None
    assert perceived.clarity_score == 1.0
    assert perceived.certainty_score == 0.6
    assert perceived.distance_m == 6.0


def test_filter_accepts_targeted_auditory_candidate_for_matching_actor() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="auditory",
        source_fact_family="auditory_fact",
        source_fact_type="speaker_active",
        producer_ts=700,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_a",
        target_actor_id="char_b",
        audience_scope="candidate",
        observability={"auditory": True},
        causation_id="aud:700",
        correlation_id="aud:700",
    )

    perceived = filter_candidate_for_actor(
        candidate,
        actor_id="char_b",
        context={
            "distance_m": 2.0,
        },
    )

    assert perceived is not None
    assert perceived.actor_id == "char_b"
    assert perceived.percept_channel == "auditory"
    assert perceived.perceived_summary == "auditory_fact/speaker_active"


def test_filter_accepts_olfactory_candidate_and_preserves_environment_target() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="olfactory",
        source_fact_family="olfactory_fact",
        source_fact_type="odor_state_changed",
        producer_ts=701,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_environment_id="env_lamp",
        audience_scope="candidate",
        observability={"auditory": False, "visual": False},
        causation_id="olf:701",
        correlation_id="olf:701",
    )

    perceived = filter_candidate_for_actor(candidate, actor_id="char_c", context={"distance_m": 1.0})

    assert perceived is not None
    assert perceived.percept_channel == "olfactory"
    assert perceived.target_environment_id == "env_lamp"
    assert perceived.perceived_summary == "olfactory_fact/odor_state_changed"


def test_filter_preserves_tactile_intensity_and_expiry_on_the_recipient_percept() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="tactile",
        source_fact_family="tactile_fact",
        source_fact_type="contact_started",
        producer_ts=702,
        clock_domain="godot_ticks",
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_actor_id="char_a",
        tactile_intensity_band="light",
        tactile_expires_at=1202,
    )

    perceived = filter_candidate_for_actor(candidate, actor_id="char_a")

    assert perceived is not None
    assert perceived.actor_id == "char_a"
    assert perceived.tactile_intensity_band == "light"
    assert perceived.tactile_expires_at == 1202
    assert perceived.clock_domain == "godot_ticks"


def test_tactile_without_actor_target_is_private_to_its_source_actor() -> None:
    candidate = CandidatePerceptEvent(
        percept_channel="tactile",
        source_fact_family="tactile_fact",
        source_fact_type="contact_started",
        producer_ts=705,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        source_actor_id="char_c",
        target_object_id="obj_letter",
    )

    assert filter_candidate_for_actor(candidate, actor_id="char_c") is not None
    assert filter_candidate_for_actor(candidate, actor_id="char_a") is None


def test_character_perceived_event_serialization_keeps_legacy_shape_and_roundtrips_tactile_fields() -> None:
    legacy = CharacterPerceivedEvent(
        actor_id="char_a",
        percept_channel="visual",
        producer_ts=703,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        perceived_summary="char_c is looking at char_a",
        source_candidate_event_id="cand:703",
    )
    tactile = CharacterPerceivedEvent(
        actor_id="char_a",
        percept_channel="tactile",
        producer_ts=704,
        room_id="room_demo",
        scene_id="scene_demo",
        zone_id="zone_focus",
        perceived_summary="contact received",
        source_candidate_event_id="cand:704",
        tactile_intensity_band="light",
        tactile_expires_at=1204,
    )

    legacy_payload = legacy.model_dump(mode="json")
    tactile_payload = tactile.model_dump(mode="json")
    restored = CharacterPerceivedEvent.model_validate(tactile_payload)

    assert "tactile_intensity_band" not in legacy_payload
    assert "tactile_expires_at" not in legacy_payload
    assert restored.tactile_intensity_band == "light"
    assert restored.tactile_expires_at == 1204
    assert restored.model_dump(mode="json") == tactile_payload

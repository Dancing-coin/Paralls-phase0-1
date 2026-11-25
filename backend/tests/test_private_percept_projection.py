import pytest

from app.character_agent.models.private_percept_projection import (
    TactilePerceptForPlayerProjection,
    project_tactile_percept_for_player,
)


def _percept(**updates):
    payload = {
        "actor_id": "char_a",
        "source": "tactile-perception-owner",
        "captured_at": 40,
        "producer_ts": 41,
        "revision": "tactile:4",
        "freshness": "current",
        "visibility": "actor_private",
        "uncertainty": "known",
        "subject_ref": "object:hidden",
        "summary": "a contact occurred",
        "intensity_band": "light",
        "knowability": "known",
        "clock_domain": "simulation",
        "expires_at": 50,
    }
    payload.update(updates)
    return TactilePerceptForPlayerProjection.model_validate(payload)


def test_projection_returns_only_actor_felt_intensity_and_knowability():
    projection = project_tactile_percept_for_player(
        _percept(), viewer_actor_id="char_a", now=49, clock_domain="simulation",
    )

    assert projection is not None
    assert projection.model_dump(mode="json") == {
        "intensity_band": "light",
        "knowability": "known",
    }


@pytest.mark.parametrize(
    ("updates", "now", "clock_domain", "viewer_actor_id"),
    [
        ({}, 49, "simulation", "char_b"),
        ({}, 50, "simulation", "char_a"),
        ({}, 40, "simulation", "char_a"),
        ({"freshness": "stale"}, 49, "simulation", "char_a"),
        ({"freshness": "unknown"}, 49, "simulation", "char_a"),
        ({}, 49, "wall", "char_a"),
    ],
)
def test_projection_hides_foreign_stale_expired_or_wrong_clock_percepts(
    updates, now, clock_domain, viewer_actor_id,
):
    assert project_tactile_percept_for_player(
        _percept(**updates), viewer_actor_id=viewer_actor_id,
        now=now, clock_domain=clock_domain,
    ) is None


def test_projection_preserves_unknown_instead_of_guessing_intensity():
    projection = project_tactile_percept_for_player(
        _percept(intensity_band="unknown", knowability="unknown", uncertainty="unknown"),
        viewer_actor_id="char_a", now=49, clock_domain="simulation",
    )

    assert projection is not None
    assert projection.intensity_band == "unknown"
    assert projection.knowability == "unknown"


def test_projection_rejects_unregistered_intensity_values():
    with pytest.raises(ValueError):
        _percept(intensity_band="object:hidden")


def test_projection_contract_does_not_accept_extra_private_evidence_fields():
    with pytest.raises(ValueError):
        _percept(private_evidence_ref="evidence:hidden")


def test_runtime_exposes_only_authorized_current_tactile_projection(tmp_path):
    from app.character_agent.storage.session_store import CharacterAgentSessionStore
    from test_cognition_completion_revision import perceived, runtime

    rt = runtime(session_store=CharacterAgentSessionStore(database_path=tmp_path / "session.db"))
    try:
        event = perceived(actor="char_a", ts=41).model_copy(update={
            "percept_channel": "tactile",
            "target_object_id": "object:hidden",
            "source_candidate_event_id": "tactile:secret",
            "tactile_intensity_band": "light",
            "tactile_expires_at": 50,
            "clock_domain": "simulation",
        })
        rt.ingest_character_perceived_event(event)
        projection = rt.get_player_tactile_projection(viewer_actor_id="char_a", now=49, clock_domain="simulation")
        assert projection.model_dump(mode="json") == {"intensity_band": "light", "knowability": "known"}
        assert rt.get_player_tactile_projection(viewer_actor_id="char_b", now=49, clock_domain="simulation") is None
        assert rt.get_player_tactile_projection(viewer_actor_id="char_a", now=50, clock_domain="simulation") is None
        assert rt.get_player_tactile_projection(viewer_actor_id="char_a", now=49, clock_domain="different") is None
    finally:
        rt.close()


def test_runtime_uses_capture_clock_for_tactile_ttl(tmp_path):
    from app.character_agent.storage.session_store import CharacterAgentSessionStore
    from app.models.raw_fact import RawFactEvent
    from app.services.candidate_percept_service import compile_candidate_percepts
    from app.services.per_character_percept_filter import filter_candidate_for_actor
    from test_cognition_completion_revision import runtime

    raw = RawFactEvent.model_validate({
        "fact_family": "tactile_fact", "fact_type": "contact_started",
        "producer_ts": 350, "monotonic_tick": 4000, "clock_domain": "fixture_ms",
        "ttl_ms": 30, "room_id": "room_demo", "scene_id": "scene_demo", "zone_id": "zone_focus",
        "source": {"system": "fixture", "actor_id": "char_a"}, "targets": {"object_id": "obj:private"},
        "world": {"state_after": "light"},
    })
    [candidate] = compile_candidate_percepts(raw)
    event = filter_candidate_for_actor(candidate, actor_id="char_a")
    assert event is not None
    rt = runtime(session_store=CharacterAgentSessionStore(database_path=tmp_path / "session.db"))
    try:
        rt.ingest_character_perceived_event(event)
        query = dict(viewer_actor_id="char_a", clock_domain="fixture_ms")
        assert rt.get_player_tactile_projection(now=3999, **query) is None
        projection = rt.get_player_tactile_projection(now=4029, **query)
        assert projection is not None
        assert projection.model_dump(mode="json") == {"intensity_band": "light", "knowability": "known"}
        assert rt.get_player_tactile_projection(now=4030, **query) is None
    finally:
        rt.close()


def test_runtime_prefers_newest_tactile_capture_in_viewer_clock():
    from test_cognition_completion_revision import perceived, runtime

    rt = runtime()
    try:
        for source, producer_ts, capture_tick, intensity, ttl in (
            ('new-capture', 350, 4010, 'unknown', 10),
            ('late-old-capture', 351, 4000, 'light', 30),
        ):
            event = perceived(ts=producer_ts).model_copy(update={
                'percept_channel': 'tactile',
                'target_object_id': 'object:private',
                'source_candidate_event_id': source,
                'tactile_intensity_band': intensity,
                'tactile_expires_at': producer_ts + ttl,
                'monotonic_tick': capture_tick,
                'clock_domain': 'simulation',
            })
            rt.ingest_character_perceived_event(event)

        query = dict(viewer_actor_id='char_a', clock_domain='simulation')
        assert rt.get_player_tactile_projection(now=4009, **query).intensity_band == 'light'
        result = rt.get_player_tactile_projection(now=4015, **query)
        assert result.model_dump(mode='json') == {'intensity_band': 'unknown', 'knowability': 'unknown'}
        assert rt.get_player_tactile_projection(now=4020, **query) is None
    finally:
        rt.close()


def test_newer_undated_contact_hides_only_the_same_subject():
    from test_cognition_completion_revision import perceived, runtime

    rt = runtime()
    try:
        for source, subject, capture_tick, expiry in (
            ("initial", "object:private", 4000, 380),
            ("unrelated", "object:other", 4005, 362),
            ("newer_without_ttl", "object:private", 4010, None),
        ):
            event = perceived(ts=350 + capture_tick - 4000).model_copy(update={
                "percept_channel": "tactile",
                "target_object_id": subject,
                "source_candidate_event_id": source,
                "tactile_intensity_band": "light",
                "tactile_expires_at": expiry,
                "monotonic_tick": capture_tick,
                "clock_domain": "simulation",
            })
            rt.ingest_character_perceived_event(event)
        query = dict(viewer_actor_id="char_a", clock_domain="simulation")
        assert rt.get_player_tactile_projection(now=4009, **query).intensity_band == "light"
        assert rt.get_player_tactile_projection(now=4011, **query).intensity_band == "light"
        assert rt.get_player_tactile_projection(now=4012, **query) is None
    finally:
        rt.close()


def test_evicted_tactile_reading_cannot_revive_superseded_late_contact():
    from test_cognition_completion_revision import perceived, runtime

    rt = runtime()
    try:
        for producer_ts, capture_tick, expiry in ((350, 4010, None), (351, 4000, 381)):
            rt.ingest_character_perceived_event(perceived(ts=producer_ts).model_copy(update={
                "percept_channel": "tactile",
                "target_object_id": "object:private",
                "source_candidate_event_id": f"contact:{producer_ts}",
                "tactile_intensity_band": "light",
                "tactile_expires_at": expiry,
                "monotonic_tick": capture_tick,
                "clock_domain": "simulation",
            }))
        query = dict(viewer_actor_id="char_a", clock_domain="simulation", now=4011)
        assert rt.get_player_tactile_projection(**query) is None

        for producer_ts in range(352, 359):
            rt.ingest_character_perceived_event(perceived(ts=producer_ts).model_copy(update={
                "source_candidate_event_id": f"unrelated:{producer_ts}",
                "target_object_id": "object:unrelated",
            }))

        assert rt.get_player_tactile_projection(**query) is None
    finally:
        rt.close()

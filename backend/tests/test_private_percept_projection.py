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

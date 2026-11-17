"""Catch relation-policy drift between descriptors and execution audience resolution."""
from app.character_agent.models.social_memory import CharacterSocialMemoryRecord
from app.character_agent.execution.communication_target_catalog import CharacterCommunicationTargetCatalog
from test_character_social_target_catalog import social_catalog  # noqa: F401


def relation(actor="char_a", target="char_b", trust=0.2):
    return CharacterSocialMemoryRecord(memory_id=f"social:{actor}:{target}", actor_id=actor,
        entity_id=target, trust_baseline=trust, suspicion_baseline=0.0, intimacy=0.0,
        dependency=0.0, unresolved_tension=0.0, source_event_id="social:observed:1", producer_ts=10)


def catalog_for(fixture, records=()):
    _, _, store, source, scopes, _, _, timeline = fixture
    return CharacterCommunicationTargetCatalog(store=store, source=source, scopes=scopes,
        timeline=lambda: timeline, social_memories=lambda actor: records,
        private_talk_threshold=lambda actor: 0.66)


def test_low_relation_filters_only_private_candidate(social_catalog):
    _, snapshot, *_ = social_catalog
    catalog = catalog_for(social_catalog, [relation()])
    descriptors = catalog.project_character_targets(snapshot)
    assert [d["supported_intents"] for d in descriptors] == [["share_info"], ["withhold"]]
    assert catalog.resolve_receivers(snapshot, intent="speak_private", target_ref="char_b").receivers == ()


def test_unknown_relation_keeps_existing_three_descriptors(social_catalog):
    from test_expression_loop_candidates import _comm_catalog
    _, snapshot, *_ = social_catalog
    assert catalog_for(social_catalog).project_character_targets(snapshot) == _comm_catalog(social_catalog).project_character_targets(snapshot)
    audience = catalog_for(social_catalog).resolve_receivers(snapshot, intent="speak_private", target_ref="char_b")
    assert [a.raw_target for a in audience.receivers] == ["char_b"]
    assert audience.eligibility["char_b"].reason_code == "relation_unknown"


def test_reverse_or_unattributed_relationship_is_not_speaker_trust(social_catalog):
    _, snapshot, *_ = social_catalog
    for records in ([relation(actor="char_b", target="char_a")],
                    [relation().model_copy(update={"source_event_id":"", "source_event_refs":[]})]):
        audience = catalog_for(social_catalog, records).resolve_receivers(snapshot, intent="speak_private", target_ref="char_b")
        assert [a.raw_target for a in audience.receivers] == ["char_b"]
        assert audience.eligibility["char_b"].relation_tier == "unknown"


def test_current_relation_is_read_again_at_receipt_generation(social_catalog):
    _, snapshot, *_ = social_catalog
    records = [relation(trust=0.9)]
    catalog = catalog_for(social_catalog, records)
    assert len(catalog.project_character_targets(snapshot)) == 3
    records[:] = [relation(trust=0.1)]
    audience = catalog.resolve_receivers(snapshot, intent="speak_private", target_ref="char_b")
    assert not audience.receivers
    assert audience.eligibility["char_b"].reason_code == "relation_threshold_unmet"


def test_public_audience_includes_source_backed_present_nonvisible_listener(social_catalog):
    _, snapshot, *_ = social_catalog
    snapshot.visible_target_refs = []
    snapshot.visible_target_sources = {}
    catalog = catalog_for(social_catalog)
    assert catalog.project_character_targets(snapshot) == []
    audience = catalog.resolve_receivers(snapshot, intent="speak_public", target_ref="")
    assert [a.raw_target for a in audience.receivers] == ["char_b"]

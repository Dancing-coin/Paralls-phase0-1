"""Catch missing auditory delivery, text/audio divergence, and receiver-policy bypass."""
import importlib.util

import pytest

from app.config import Settings
from app.services.tts_service import TTSService
from app.models.character_perceived import CharacterPerceivedEvent
from test_character_social_target_catalog import social_catalog  # noqa: F401
from test_expression_loop_p3_catalog import catalog_for, relation


class CapturingStubTTS:
    def __init__(self):
        self.calls = []
        self.stub = TTSService(configuration=Settings(tts_mode="stub"))

    def synthesize(self, actor, text):
        self.calls.append((actor, text))
        return self.stub.synthesize(actor, text)


def setup_delivery(fixture, monkeypatch, records=()):
    import app.main as main
    name = "app.services.character_expression_delivery"
    assert importlib.util.find_spec(name) is not None, "P3 expression delivery is missing"
    module = __import__(name, fromlist=["CharacterExpressionDelivery"])
    main.reset_runtime_state()
    runtime = main.character_agent_runtime
    _, snapshot, *_ = fixture
    runtime._l1.apply_character_perceived_event(CharacterPerceivedEvent(
        actor_id="char_a",room_id="r",scene_id="s",zone_id="z",producer_ts=10,
        percept_channel="visual",perceived_summary="another character",
        target_actor_id="char_b",source_candidate_event_id="percept:private:a:10"))
    service = module.CharacterExpressionDelivery(runtime=runtime, catalog=catalog_for(fixture, records),
        perceived_input=main.character_perceived_input_service)
    monkeypatch.setattr(main, "character_expression_delivery", service, raising=False)
    tts = CapturingStubTTS()
    monkeypatch.setattr(main.character_service,"tts",tts)
    return main, tts, service


def speak(main, intent="share_info", text="我有一件事需要告诉你。", target="char_b", ts=10):
    return main._handle_character_agent_speech_action(actor_id="char_a", producer_ts=ts,
        action={"request_type":intent,"actor_id":"char_a","target_actor_id":target,
                "content":text,"room_id":"r"})


@pytest.mark.parametrize(("intent", "text", "target"), [
    ("share_info","我有一件事需要告诉你。","char_b"),
    ("speak_private","我有件事想单独和你谈谈。","char_b"),
    ("withhold","这件事我暂时不能告诉你。","char_b"),
    ("speak_public","各位，请听我说。",""),
])
def test_stub_audio_is_followed_by_same_text_in_targeted_percept(social_catalog, monkeypatch, intent, text, target):
    main, tts, _ = setup_delivery(social_catalog, monkeypatch)
    response = speak(main,intent,text,target)
    percept = main.character_perceived_input_service.get_latest("char_b")
    assert response.audio.contract == "tts_audio.v1" and response.audio.mode == "stub"
    assert percept is not None
    assert percept.perceived_summary == f'char_a对你说："{text}"'
    assert tts.calls == [("char_a",text)]
    assert percept.source_actor_id == "char_a" and percept.target_actor_id == "char_b"
    assert percept.percept_channel == "auditory"
    assert percept.source_ref_lineage[0].startswith("character_speech:")
    assert main.character_perceived_input_service.get_latest("char_a") is None
    records = [e for e in main.character_agent_runtime.get_session_timeline("char_b")
               if e["event_type"] == "character_perceived_event"]
    assert len(records) == 1 and records[0]["payload"]["summary"] == percept.perceived_summary


@pytest.mark.parametrize("case", ["scene", "not_alive", "no_evidence", "relation"])
def test_ineligible_listener_receives_no_percept(social_catalog, monkeypatch, case):
    main, _, service = setup_delivery(social_catalog, monkeypatch,
        [relation()] if case == "relation" else ())
    _, _, store, _, scopes, clock, auth, _ = social_catalog
    if case == "scene":
        service.catalog._scopes["char_b"] = scopes[1].model_copy(update={"scene_instance_id":"other"})
    elif case == "not_alive":
        from app.gameplay.settlement_plan import build_atomic_event_batch
        stream = "gameplay:character:life:char_b"
        result = store.append_batch(build_atomic_event_batch(command_id="test:death",
            principal_ref="authority:character:life-state",stream_id=stream,
            expected_revision=store.get_stream_head(stream),idempotency_key="test:death",
            causation_id="test:death",correlation_id="test:death",event_specs=((
                "gameplay.character.life_state_changed",{"actor_ref":"character:char_b",
                "world_ref":"world:demo","timeline_ref":"timeline:main","to_state":"dead"}),)))
        assert result.committed
    elif case == "no_evidence":
        auth.revoke_controller_epoch(controller_instance_id="char_b",connection_epoch=1)
    speak(main, "speak_private" if case == "relation" else "share_info")
    assert main.character_perceived_input_service.get_latest("char_b") is None
    assert not [e for e in main.character_agent_runtime.get_session_timeline("char_b")
                if e["event_type"] == "character_perceived_event"]


def test_rejected_text_and_failed_tts_never_produce_percept(social_catalog, monkeypatch):
    from app.character_agent.expression.utterance_safety import UtteranceRejected
    main, tts, _ = setup_delivery(social_catalog,monkeypatch)
    with pytest.raises(UtteranceRejected):
        speak(main,text="model cognition unavailable")
    assert tts.calls == []
    assert main.character_perceived_input_service.get_latest("char_b") is None
    def fail(*_):
        raise RuntimeError("stub synthesis failed")
    monkeypatch.setattr(tts,"synthesize",fail)
    with pytest.raises(RuntimeError,match="stub synthesis failed"):
        speak(main)
    assert main.character_perceived_input_service.get_latest("char_b") is None


def test_duplicate_speech_action_does_not_append_second_receiver_percept(social_catalog, monkeypatch):
    main, _, _ = setup_delivery(social_catalog,monkeypatch)
    speak(main)
    speak(main)
    events=[e for e in main.character_agent_runtime.get_session_timeline("char_b")
            if e["event_type"] == "character_perceived_event"]
    assert len(events) == 1


def test_same_action_retry_keeps_original_percept_when_visual_evidence_advances(social_catalog, monkeypatch):
    main, _, _ = setup_delivery(social_catalog,monkeypatch)
    speak(main)
    original = main.character_perceived_input_service.get_latest("char_b").model_dump()
    snapshot = main.character_agent_runtime.get_private_snapshot("char_a")
    snapshot.visible_target_sources["char_b"] = ["visual:a:b:later"]
    speak(main)
    assert main.character_perceived_input_service.get_latest("char_b").model_dump() == original
    assert len([e for e in main.character_agent_runtime.get_session_timeline("char_b")
        if e["event_type"] == "character_perceived_event"]) == 1


def test_same_action_cannot_rewrite_the_recorded_spoken_text(social_catalog, monkeypatch):
    main, _, _ = setup_delivery(social_catalog,monkeypatch)
    speak(main)
    with pytest.raises(ValueError,match="speech_percept_idempotency_conflict"):
        speak(main,text="我们稍后再谈。")
    assert main.character_perceived_input_service.get_latest("char_b").perceived_summary == 'char_a对你说："我有一件事需要告诉你。"'


def test_public_replay_does_not_add_receiver_who_qualifies_after_first_delivery(social_catalog, monkeypatch):
    from test_expression_loop_p3_audience import make_audience
    main, _, delivery = setup_delivery(social_catalog, monkeypatch)
    catalog, _, _, _, scopes, *_ = make_audience(["char_a", "char_b", "char_c"])
    original = catalog._scopes["char_c"]
    catalog._scopes["char_c"] = original.model_copy(update={"scene_revision": 2})
    delivery.catalog = catalog

    speak(main, intent="speak_public", text="各位，请听我说。", target="")
    assert main.character_perceived_input_service.get_latest("char_b") is not None
    assert main.character_perceived_input_service.get_latest("char_c") is None

    catalog._scopes["char_c"] = original
    speak(main, intent="speak_public", text="各位，请听我说。", target="")

    assert main.character_perceived_input_service.get_latest("char_c") is None
    assert len([row for row in main.character_agent_runtime.get_session_timeline("char_c")
        if row["event_type"] == "character_perceived_event"]) == 0


def test_public_replay_keeps_empty_first_audience_empty(social_catalog, monkeypatch):
    from test_expression_loop_p3_audience import make_audience
    main, _, delivery = setup_delivery(social_catalog, monkeypatch)
    catalog, _, _, _, scopes, *_ = make_audience(["char_a", "char_b", "char_c"])
    original = dict(catalog._scopes)
    catalog._scopes["char_b"] = original["char_b"].model_copy(update={"scene_revision": 2})
    catalog._scopes["char_c"] = original["char_c"].model_copy(update={"scene_revision": 2})
    delivery.catalog = catalog

    speak(main, intent="speak_public", text="各位，请听我说。", target="")
    assert main.character_perceived_input_service.get_latest("char_b") is None
    assert main.character_perceived_input_service.get_latest("char_c") is None


def test_partial_public_delivery_replay_recovers_only_frozen_receivers(social_catalog, monkeypatch):
    from test_expression_loop_p3_audience import make_audience
    main, _, delivery = setup_delivery(social_catalog, monkeypatch)
    catalog, *_ = make_audience(["char_a", "char_b", "char_c"])
    delivery.catalog = catalog
    runtime = main.character_agent_runtime
    original_record = runtime.record_character_perceived_event_without_cognition

    def fail_after_first_receiver(event):
        if event.actor_id == "char_c":
            raise RuntimeError("receiver write interrupted")
        original_record(event)

    monkeypatch.setattr(runtime, "record_character_perceived_event_without_cognition", fail_after_first_receiver)
    with pytest.raises(RuntimeError, match="receiver write interrupted"):
        speak(main, intent="speak_public", text="各位，请听我说。", target="")

    assert main.character_perceived_input_service.get_latest("char_b") is not None
    assert main.character_perceived_input_service.get_latest("char_c") is None
    monkeypatch.setattr(runtime, "record_character_perceived_event_without_cognition", original_record)
    monkeypatch.setattr(delivery.catalog, "resolve_receivers", lambda *_args, **_kwargs:
                        (_ for _ in ()).throw(AssertionError("replay re-resolved its audience")))

    speak(main, intent="speak_public", text="各位，请听我说。", target="")

    assert main.character_perceived_input_service.get_latest("char_b") is not None
    assert main.character_perceived_input_service.get_latest("char_c") is not None
    assert len([row for row in runtime.get_session_timeline("char_b")
        if row["event_type"] == "character_perceived_event"]) == 1
    assert len([row for row in runtime.get_session_timeline("char_c")
        if row["event_type"] == "character_perceived_event"]) == 1

    speak(main, intent="speak_public", text="各位，请听我说。", target="")

    assert main.character_perceived_input_service.get_latest("char_b").perceived_summary == 'char_a对你说："各位，请听我说。"'
    assert main.character_perceived_input_service.get_latest("char_c").perceived_summary == 'char_a对你说："各位，请听我说。"'
    assert len([row for row in runtime.get_session_timeline("char_b")
        if row["event_type"] == "character_perceived_event"]) == 1
    assert len([row for row in runtime.get_session_timeline("char_c")
        if row["event_type"] == "character_perceived_event"]) == 1


def test_replay_repairs_input_projection_after_percept_record_was_written(social_catalog, monkeypatch):
    main, _, _ = setup_delivery(social_catalog, monkeypatch)
    service = main.character_perceived_input_service
    apply = service.apply_character_perceived_event

    def fail_projection(_event):
        raise RuntimeError("input projection interrupted")

    monkeypatch.setattr(service, "apply_character_perceived_event", fail_projection)
    with pytest.raises(RuntimeError, match="input projection interrupted"):
        speak(main)

    assert service.get_latest("char_b") is None
    assert len([row for row in main.character_agent_runtime.get_session_timeline("char_b")
        if row["event_type"] == "character_perceived_event"]) == 1

    monkeypatch.setattr(service, "apply_character_perceived_event", apply)
    speak(main)

    assert service.get_latest("char_b") is not None
    assert len([row for row in main.character_agent_runtime.get_session_timeline("char_b")
        if row["event_type"] == "character_perceived_event"]) == 1


def test_replay_does_not_rewind_newer_receiver_input_projection(social_catalog, monkeypatch):
    main, _, _ = setup_delivery(social_catalog, monkeypatch)
    speak(main)
    newer = CharacterPerceivedEvent(actor_id="char_b", room_id="r", scene_id="s", zone_id="z",
        producer_ts=99, percept_channel="visual", perceived_summary="a later observation",
        source_candidate_event_id="percept:later")
    main.character_perceived_input_service.apply_character_perceived_event(newer)

    speak(main)

    latest = main.character_perceived_input_service.get_latest("char_b")
    assert latest is not None
    assert latest.producer_ts == 99
    assert latest.perceived_summary == "a later observation"


@pytest.mark.parametrize("limit", [0,9])
def test_receiver_limit_configuration_rejects_out_of_range_values(limit):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Settings(character_speech_receiver_limit=limit)


def test_production_cap_records_truncation_and_does_not_deliver_extra_percept(social_catalog, monkeypatch, caplog):
    from test_expression_loop_p3_audience import make_audience
    main, _, delivery = setup_delivery(social_catalog,monkeypatch)
    delivery.catalog, *_ = make_audience(["char_a","char_c","char_b"])
    monkeypatch.setattr(main.settings,"character_speech_receiver_limit",1)
    caplog.set_level("INFO",logger="app.services.character_expression_delivery")
    speak(main,intent="speak_public",text="各位，请听我说。",target="")
    assert main.character_perceived_input_service.get_latest("char_b") is not None
    assert main.character_perceived_input_service.get_latest("char_c") is None
    assert "receiver=char_c reason=receiver_limit_exceeded" in caplog.text


def test_public_dialogue_projection_hides_internal_receiver_plan():
    from app.main import _public_actor_observatory_message

    message = {
        "message_type": "character_agent_debug_event",
        "payload": {
            "stage": "dialogue_writeback",
            "detail": {
                "spoken_content": "各位，请听我说。",
                "expression_delivery_plan": {
                    "receivers": [{"actor_id": "char_b"}],
                    "eligibility": {"char_b": {"relation_tier": "unknown"}},
                },
            },
        },
    }

    public = _public_actor_observatory_message(message)

    assert public["payload"]["detail"]["spoken_content"] == "各位，请听我说。"
    assert "expression_delivery_plan" not in public["payload"]["detail"]

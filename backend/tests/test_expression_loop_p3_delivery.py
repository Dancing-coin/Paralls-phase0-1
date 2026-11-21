"""Catch missing auditory delivery, text/audio divergence, and receiver-policy bypass."""
import importlib.util
from time import monotonic

import pytest

from app.character_agent.execution.l4_executor import CharacterAgentL4Executor
from app.character_agent.models.speech_content import ShareInfoContentProposal
from app.character_agent.models.turn_context import CharacterTurnContext
from app.config import Settings
from app.services.tts_service import TTSService
from app.models.character_perceived import CharacterPerceivedEvent
from test_character_social_target_catalog import social_catalog  # noqa: F401
from test_expression_loop_p3_catalog import catalog_for, relation
from test_character_execution_contract import _decision, _interpretation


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
        percept_channel="visual",perceived_summary="char_b is visible nearby",
        target_actor_id="char_b",source_candidate_event_id="percept:private:a:10"))
    from test_character_agent_activation_handoff import active_dialogue_decision
    handle, receipt = runtime.begin_actor_activation(
        "char_a",
        active_dialogue_decision().model_copy(update={"actor_id": "char_a"}),
        producer_ts=10,
        deadline_monotonic=monotonic() + 60.0,
    )
    assert handle is not None and receipt.committed
    service = module.CharacterExpressionDelivery(runtime=runtime, catalog=catalog_for(fixture, records))
    monkeypatch.setattr(main, "character_expression_delivery", service, raising=False)
    tts = CapturingStubTTS()
    monkeypatch.setattr(main.character_service,"tts",tts)
    return main, tts, service


def speak(main, intent="share_info", text="附近还有一名角色", target="char_b", ts=10):
    runtime = main.character_agent_runtime
    now = monotonic()
    turn = CharacterTurnContext.begin(
        actor_id="char_a",
        source_event_ref=f"event:speech:{ts}",
        producer_ts=ts,
        causation_id=f"speech:{ts}",
        correlation_id=f"speech:{ts}",
        input_revision_vector={"session:char_a": 3},
        memory_revision_vector={"memory:char_a": 4},
        policy_revision="policy:char_a:1",
        snapshot_revision=5,
        branch_id="branch:main",
    )
    decision = _decision().model_copy(update={
        "actor_id": "char_a",
        "selected_intent": intent,
        "semantic_action_id": f"action:{intent}",
        "target_refs": [] if intent == "speak_public" else [target],
    })
    snapshot = runtime.get_private_snapshot("char_a")
    interpretation = _interpretation().model_copy(update={"actor_id": "char_a"})
    proposal = None
    available_source_refs = set()
    available_recipient_relevance_refs = set()
    if intent == "share_info":
        proposal = ShareInfoContentProposal(
            proposal_id=f"speech:{ts}",
            actor_id="char_a",
            target_actor_id=target,
            producer="ordinary_model",
            task_ref=f"dialogue_generation:{ts}",
            model_ref=None,
            text=text,
            claim_kind="perceived_fact",
            source_refs=("percept:private:a:10",),
            recipient_relevance_refs=("goal:char_b:exit",),
            revision_pins=({"revision_ref": "session:char_a", "revision": 3},),
            created_at_monotonic=now,
            expires_at_monotonic=now + 30.0,
        )
        available_source_refs = {"percept:private:a:10"}
        available_recipient_relevance_refs = {"goal:char_b:exit"}
    lease = runtime._speech_lease_for_turn("char_a", decision, turn)
    contract = CharacterAgentL4Executor().build_execution_contract(
        snapshot,
        interpretation,
        decision,
        turn,
        share_info_proposal=proposal,
        available_source_refs=available_source_refs,
        available_recipient_relevance_refs=available_recipient_relevance_refs,
        now_monotonic=now,
        speech_lease=lease,
    )
    action = main._semantic_action_from_execution_contract(contract)
    action["room_id"] = "r"
    return main._handle_character_agent_speech_action(
        actor_id="char_a",
        producer_ts=ts,
        action=action,
        execution_contract=contract,
    )


def response_record(main):
    records = [row["payload"] for row in main.character_agent_runtime.get_session_timeline("char_a")
               if row["event_type"] == "character_agent_dialogue_response"]
    assert records
    return records[-1]


@pytest.mark.parametrize(("intent", "text", "target"), [
    ("share_info","我观察到附近还有一名角色。","char_b"),
    ("speak_private","我有件事想单独和你谈谈。","char_b"),
    ("withhold","这件事我暂时不能告诉你。","char_b"),
    ("speak_public","各位，请听我说。",""),
])
def test_stub_audio_freezes_audience_without_claiming_perception(social_catalog, monkeypatch, intent, text, target):
    main, tts, _ = setup_delivery(social_catalog, monkeypatch)
    response = speak(main,intent, target=target)
    assert response.audio.contract == "tts_audio.v1" and response.audio.mode == "stub"
    assert tts.calls == [("char_a",text)]
    record = response_record(main)
    assert record["expression_delivery_plan"]["contract"] == "character_expression_delivery.v1"
    assert "char_b" in [item["actor_id"] for item in record["expression_delivery_plan"]["receivers"]]
    assert main.character_perceived_input_service.get_latest("char_b") is None
    assert main.character_perceived_input_service.get_latest("char_a") is None
    records = [e for e in main.character_agent_runtime.get_session_timeline("char_b")
               if e["event_type"] == "character_perceived_event"]
    assert records == []


def test_tts_synthesis_does_not_claim_receiver_perception(social_catalog, monkeypatch):
    main, tts, _ = setup_delivery(social_catalog, monkeypatch)

    response = speak(main, intent="speak_private")

    assert response.audio.contract == "tts_audio.v1"
    assert tts.calls == [("char_a", "我有件事想单独和你谈谈。")]
    assert main.character_perceived_input_service.get_latest("char_b") is None
    assert not [
        event for event in main.character_agent_runtime.get_session_timeline("char_b")
        if event["event_type"] == "character_perceived_event"
    ]


@pytest.mark.parametrize("case", ["scene", "not_alive", "no_evidence", "relation"])
def test_speech_does_not_synthesize_receiver_perception(social_catalog, monkeypatch, case):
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


def test_duplicate_speech_action_reuses_the_synthesized_response(social_catalog, monkeypatch):
    main, tts, _ = setup_delivery(social_catalog,monkeypatch)
    speak(main)
    speak(main)
    assert tts.calls == [("char_a", "我观察到附近还有一名角色。")]


def test_same_action_retry_keeps_original_percept_when_visual_evidence_advances(social_catalog, monkeypatch):
    main, tts, _ = setup_delivery(social_catalog,monkeypatch)
    speak(main)
    original_plan = response_record(main)["expression_delivery_plan"]
    snapshot = main.character_agent_runtime.get_private_snapshot("char_a")
    snapshot.visible_target_sources["char_b"] = ["visual:a:b:later"]
    speak(main)
    assert response_record(main)["expression_delivery_plan"] == original_plan
    assert tts.calls == [("char_a", "我观察到附近还有一名角色。")]
    assert main.character_perceived_input_service.get_latest("char_b") is None


def test_same_action_cannot_rewrite_the_recorded_spoken_text(social_catalog, monkeypatch):
    main, tts, _ = setup_delivery(social_catalog,monkeypatch)
    speak(main)
    with pytest.raises(ValueError,match="speech_percept_idempotency_conflict"):
        speak(main,text="我们稍后再谈。")
    assert tts.calls == [("char_a", "我观察到附近还有一名角色。")]


def test_public_replay_does_not_add_receiver_who_qualifies_after_first_delivery(social_catalog, monkeypatch):
    from test_expression_loop_p3_audience import make_audience
    main, _, delivery = setup_delivery(social_catalog, monkeypatch)
    catalog, _, _, _, scopes, *_ = make_audience(["char_a", "char_b", "char_c"])
    original = catalog._scopes["char_c"]
    catalog._scopes["char_c"] = original.model_copy(update={"scene_revision": 2})
    delivery.catalog = catalog

    speak(main, intent="speak_public", target="")
    initial_receivers = [item["actor_id"] for item in response_record(main)["expression_delivery_plan"]["receivers"]]
    assert "char_b" in initial_receivers
    assert "char_c" not in initial_receivers

    catalog._scopes["char_c"] = original
    speak(main, intent="speak_public", target="")

    replay_receivers = [item["actor_id"] for item in response_record(main)["expression_delivery_plan"]["receivers"]]
    assert replay_receivers == initial_receivers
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

    speak(main, intent="speak_public", target="")
    assert response_record(main)["expression_delivery_plan"]["receivers"] == []
    assert main.character_perceived_input_service.get_latest("char_b") is None
    assert main.character_perceived_input_service.get_latest("char_c") is None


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
    speak(main,intent="speak_public",target="")
    plan = response_record(main)["expression_delivery_plan"]
    assert [item["actor_id"] for item in plan["receivers"]] == ["char_b"]
    assert plan["truncated"] == ["char_c"]
    assert main.character_perceived_input_service.get_latest("char_b") is None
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

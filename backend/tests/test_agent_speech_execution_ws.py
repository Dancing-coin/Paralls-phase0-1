from threading import Event
from time import monotonic, time

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.character_agent.execution.l4_executor import CharacterAgentL4Executor
from app.character_agent.expression.utterance_safety import UtteranceRejected
from app.services.dialogue_continuation import DialogueProviderSlots, PreparedDialogueJob
from test_character_agent_activation_handoff import active_dialogue_decision
from test_model_speech_lifecycle import (
    _decision, _interpretation, _share_info_proposal, _snapshot, _speech_lease, _turn,
)


@pytest.mark.parametrize("cancel_before_completion, retry_while_pending", [
    (False, False), (True, False), (False, True),
])
def test_canonical_speech_tts_wait_leaves_the_runtime_owner_available(
    monkeypatch, cancel_before_completion, retry_while_pending,
):
    monkeypatch.delenv("CHARACTER_GRAPH_REQUIRE_CONTINUITY", raising=False)
    monkeypatch.setattr(main, "settings", main.settings.model_copy(update={
        "heavenly_graph_path": ":memory:", "character_graph_memory_heavy_actor_ids": (),
    }))
    main.reset_runtime_state()
    started, release = Event(), Event()
    with TestClient(main.component_app, client=("127.0.0.1", 47112)) as client:
        runtime = main.character_agent_runtime
        execution = main.runtime_execution

        def prepare_contract():
            now = monotonic()
            deadline = now + 30
            handle, receipt = runtime.begin_actor_activation(
                "char_b", active_dialogue_decision().model_copy(update={"actor_id": "char_b"}),
                producer_ts=10, deadline_monotonic=deadline,
            )
            assert handle is not None and receipt.committed
            decision = _decision().model_copy(update={"selected_intent": "share_info",
                "semantic_action_id": "action:speak", "target_refs": ["char_a"]})
            contract = CharacterAgentL4Executor().build_execution_contract(
                _snapshot(), _interpretation(), decision, _turn(),
                share_info_proposal=_share_info_proposal(created_at_monotonic=now, expires_at_monotonic=deadline),
                available_source_refs={"percept:messenger"},
                available_recipient_relevance_refs={"goal:char_a:exit"}, now_monotonic=now,
                speech_lease=_speech_lease(expires_at_monotonic=deadline, activation_token=handle.token),
            )
            assert "char_b" not in runtime._recovery_blocked_actor_ids
            runtime._append_session_event(actor_id="char_b", event_type="character_agent_execution_request",
                producer_ts=10, payload=contract.model_dump(mode="json"))
            runtime.verify_recorded_execution_contract(contract)
            return contract, handle

        contract, handle = execution.submit(prepare_contract).result(2)
        calls = []
        synthesize = main.character_service.tts.synthesize

        def blocked_synthesis(actor_id, content):
            calls.append((actor_id, content))
            started.set()
            assert release.wait(6)
            return synthesize(actor_id, content)

        monkeypatch.setattr(main.character_service.tts, "synthesize", blocked_synthesis)
        with client.websocket_connect("/ws") as websocket:
            now = int(time())
            credential = main.websocket_session_auth_service.create_trusted_local_launch_credential(
                principal_ref="player", allowed_actor_refs=("character:char_b",), issued_at=now, expires_at=now+60,
            )
            websocket.send_json({"message_type": "websocket_session_bind", "payload": {
                "credential_kind": "trusted_local_launch", "credential": credential, "protocol_version": 1,
            }})
            assert websocket.receive_json()["payload"]["accepted"]
            assert websocket.receive_json()["message_type"] == "websocket_session_bound"
            websocket.send_json({"message_type": "character_agent_execution", "payload": contract.model_dump(mode="json")})
            try:
                assert started.wait(3), websocket.receive_json()["payload"].get("error")
                assert execution.submit(lambda: runtime.activation_lock_is_active("char_b")).result(1)
                if retry_while_pending:
                    websocket.send_json({
                        "message_type": "character_agent_execution",
                        "payload": contract.model_dump(mode="json"),
                    })
                websocket.send_json({"message_type": "transport_barrier", "payload": {"request_id": "while-speaking", "producer_ts": 11}})
                if retry_while_pending:
                    duplicate = websocket.receive_json()
                    assert duplicate["payload"].get("error_code") == "speech_synthesis_pending"
                barrier = websocket.receive_json()
                assert barrier["payload"]["route"] == "transport_barrier"
                assert not release.is_set()
                if cancel_before_completion:
                    execution.submit(lambda: runtime.finish_actor_activation(handle, reason="cancelled")).result(1)
            finally:
                release.set()
            ack = websocket.receive_json()["payload"]
            assert ack["accepted"] is not cancel_before_completion

            def count_responses():
                return sum(row["event_type"] == "character_agent_dialogue_response"
                           for row in runtime.get_session_timeline("char_b"))

            if cancel_before_completion:
                assert ack["error_code"] == "speech_lease_activation_invalid"
                assert execution.submit(count_responses).result(1) == 0
                return

            def receive_response():
                while True:
                    message = websocket.receive_json()
                    if message["message_type"] == "ack":
                        assert message["payload"]["accepted"], message["payload"]
                    if message["message_type"] == "dialogue_response":
                        return message["payload"]

            first = receive_response()
            assert first["content"] == "我怀疑信使已经抵达。"
            monkeypatch.setattr(main._dialogue_provider_slots, "acquire", lambda: None)
            websocket.send_json({"message_type": "character_agent_execution", "payload": contract.model_dump(mode="json")})
            assert receive_response() == first
            assert len(calls) == 1
            assert execution.submit(count_responses).result(1) == 1


def test_disconnected_speech_keeps_reservation_until_worker_exits():
    pool = DialogueProviderSlots()
    release, started, callbacks_done = Event(), Event(), Event()
    job = PreparedDialogueJob("utterance-1", "utterance-1", "tts", "char_a", b"{}")

    def run(*_):
        started.set()
        assert release.wait(2)

    slot = pool.acquire_speech(job)
    assert slot is not None
    future = slot.submit(job, None, Event(), lambda _: None, runner=run)
    try:
        assert started.wait(2)
        slot.close()
        future.add_done_callback(lambda _: callbacks_done.set())
        with pytest.raises(UtteranceRejected, match="speech_synthesis_pending"):
            pool.acquire_speech(job)
    finally:
        release.set()
        future.result(2)
    assert callbacks_done.wait(2)
    replacement = pool.acquire_speech(job)
    assert replacement is not None
    replacement.close()

from concurrent.futures import ThreadPoolExecutor

import pytest

from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime


def _response_payload():
    return {
        "actor_id": "char_b",
        "target_actor_id": "char_a",
        "request_id": "speech-request-1",
        "idempotency_key": "speech-request-1",
        "content": "信使已经抵达。",
        "audio": {"mode": "stub", "status": "stub", "provider": "test", "voice_id": "char_b"},
        "expression_delivery_plan": {
            "contract": "character_expression_delivery.v1",
            "action_ref": "speech-request-1",
            "intent": "share_info",
            "room_id": "room_demo",
            "scene_id": "scene_demo",
            "zone_id": "zone_demo",
            "receivers": [
                {
                    "actor_id": "char_a",
                    "target_ref": "character:char_a",
                    "lineage": ["audience:char_a"],
                }
            ],
            "eligibility": {},
            "truncated": [],
        },
    }


def _receipt(stage, *, receipt_id="engine-receipt-1", receiver_actor_id="char_a"):
    return {
        "speech_ref": "speech-request-1",
        "speaker_actor_id": "char_b",
        "receiver_actor_id": receiver_actor_id,
        "stage": stage,
        "receipt_id": receipt_id,
        "producer_ts": 20,
    }


def test_playback_receipts_are_ordered_idempotent_and_persistent_without_claiming_perception(tmp_path):
    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    runtime.record_dialogue_response(
        actor_id="char_b", producer_ts=10, payload=_response_payload(),
    )

    started = runtime.record_speech_playback_receipt(_receipt("playback_started"))
    assert runtime.record_speech_playback_receipt(_receipt("playback_started")) == started
    completed = runtime.record_speech_playback_receipt(_receipt(
        "playback_completed", receipt_id="engine-receipt-2",
    ))
    runtime.close()

    restored = CharacterAgentRuntime(storage_root=tmp_path)
    timeline = restored.get_session_timeline("char_b")
    playback_events = [
        event for event in timeline
        if event["event_type"] == "character_agent_speech_playback_receipt"
    ]

    assert [event["payload"]["stage"] for event in playback_events] == [
        "playback_started", "playback_completed",
    ]
    assert playback_events[-1] == completed
    assert restored.record_speech_playback_receipt(_receipt("playback_started")) == started
    with pytest.raises(ValueError, match="speech_playback_receipt_conflict"):
        restored.record_speech_playback_receipt(_receipt(
            "playback_started", receipt_id="different-engine-receipt",
        ))
    assert not any(
        event["event_type"] == "character_perceived_event"
        for event in restored.get_session_timeline("char_a")
    )
    restored.close()


def test_playback_receipt_requires_frozen_audience_and_started_before_terminal(tmp_path):
    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    runtime.record_dialogue_response(
        actor_id="char_b", producer_ts=10, payload=_response_payload(),
    )
    before = runtime.get_session_timeline("char_b")

    with pytest.raises(ValueError, match="speech_playback_receiver_not_admitted"):
        runtime.record_speech_playback_receipt(_receipt(
            "playback_started", receiver_actor_id="char_c",
        ))
    with pytest.raises(ValueError, match="speech_playback_transition_invalid"):
        runtime.record_speech_playback_receipt(_receipt("playback_completed"))

    assert runtime.get_session_timeline("char_b") == before
    runtime.close()


def test_concurrent_playback_receipt_retry_appends_once(tmp_path):
    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    runtime.record_dialogue_response(
        actor_id="char_b", producer_ts=10, payload=_response_payload(),
    )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(
            lambda _: runtime.record_speech_playback_receipt(_receipt("playback_started")),
            range(16),
        ))

    assert len({result["event_id"] for result in results}) == 1
    assert sum(
        event["event_type"] == "character_agent_speech_playback_receipt"
        for event in runtime.get_session_timeline("char_b")
    ) == 1
    runtime.close()

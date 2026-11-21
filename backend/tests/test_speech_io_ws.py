import base64
import io
import wave

import pytest
from fastapi.testclient import TestClient

from app import main
from app.models.player_input import DialogueAudioSubmit, DialogueSubmit
from app.services.asr_service import ASRProviderError, ASRResult
from test_ws_protocol import _reset_runtime_state_with_local_character_model


def make_audio(channels=1):
    data = io.BytesIO()
    with wave.open(data, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b"\0" * 320 * channels)
    return base64.b64encode(data.getvalue()).decode()


def payload():
    return {"player_id": "p1", "room_id": "room_demo", "actor_id": "char_c",
            "target_actor_id": "char_a", "intent_type": "dialogue_audio_submit",
            "producer_ts": 123, "request_id": "audio-request-123",
            "audio_base64": make_audio(), "audio_format": "wav",
            "sample_rate_hz": 16000, "language_hint": "zh-CN"}


class FakeASR:
    def __init__(self, configuration):
        pass
    def transcribe(self, **kwargs):
        return ASRResult(text="Hello", provider="deepseek_http", duration_ms=10, request_id="fake-request",
                         language=None, model=None, language_hint_applied=False, elapsed_ms=1)


def test_audio_submission_reuses_dialogue_and_reports_metadata(monkeypatch):
    _reset_runtime_state_with_local_character_model()
    monkeypatch.setattr(main, "ASRService", FakeASR)
    audio = DialogueAudioSubmit(**payload())
    dialogue, result = main._audio_submit_to_dialogue(audio)
    expected = DialogueSubmit(**{**payload(), "intent_type": "dialogue_submit", "content": "Hello"})
    assert main._dialogue_submit_to_character_perceived_event(dialogue) == main._dialogue_submit_to_character_perceived_event(expected)
    assert result.language_hint_applied is False
    seen = []
    debug = []
    monkeypatch.setattr(main, "_publish_debug_event", lambda event: debug.append(event))
    original = main._dialogue_submit_to_character_perceived_event
    def capture(event):
        perceived = original(event)
        seen.append(perceived)
        return perceived
    monkeypatch.setattr(main, "_dialogue_submit_to_character_perceived_event", capture)
    with TestClient(main.component_app).websocket_connect("/ws") as websocket:
        websocket.send_json({"message_type": "player_input", "payload": payload()})
        ack = websocket.receive_json()
        assert ack["message_type"] == "ack"
        assert ack["payload"]["accepted"] is True
        assert ack["payload"]["transcript"] == "Hello"
        assert ack["payload"]["language_hint_applied"] is False
        while websocket.receive_json()["message_type"] != "dialogue_stream_start":
            pass
        assert seen == [original(expected)]
        assert all("Hello" not in str(event) for event in debug)


@pytest.mark.parametrize("change", [{"audio_base64": ""}, {"audio_base64": "not-base64!"}, {"audio_base64": make_audio(2)}, {"sample_rate_hz": 24000}])
def test_audio_invalid_input_rejected_before_provider(monkeypatch, change):
    monkeypatch.setattr(main, "ASRService", lambda *a: pytest.fail("unexpected provider"))
    with pytest.raises(ASRProviderError):
        main._audio_submit_to_dialogue(DialogueAudioSubmit(**(payload() | change)))


def test_audio_provider_failure_returns_reason(monkeypatch):
    _reset_runtime_state_with_local_character_model()
    class Failed:
        def __init__(self, configuration):
            pass
        def transcribe(self, **kwargs):
            raise ASRProviderError("provider_request_failed")
    monkeypatch.setattr(main, "ASRService", Failed)
    with TestClient(main.component_app).websocket_connect("/ws") as websocket:
        websocket.send_json({"message_type": "player_input", "payload": payload()})
        ack = websocket.receive_json()
        assert ack["payload"]["accepted"] is False
        assert ack["payload"]["error_code"] == "provider_request_failed"

"""Exit safety: ordinary free dialogue survives; internal diagnostics never reach TTS."""
import json
from threading import Event
from types import SimpleNamespace

import pytest

from app.character_agent.expression.utterance_safety import UtteranceRejected, utterance_rejection_reason
from app.models.dialogue_audio import DialogueAudio
from app.models.player_input import DialogueSubmit
from app.services.character_service import CharacterService
from app.services.dialogue_continuation import PreparedDialogueJob, run_dialogue_provider


STRONG = (
    "cognition_unavailable", "continuity_floor", "local_only_stub",
    "model cognition unavailable", "continuity floor", "reasoning_trace", "owner_route",
)
NORMAL = [
    "各位，请听我说。", "我有件事想单独谈谈。", "信使已经到了。", "今天先休息。",
    "你好，朋友。", "请在门口等我。", "现在是十点半。", "他住在巴黎。",
    "我们一起走吧。", "这件事稍后再说。",
    "I have an unknown friend", "I am not truncated", "Fallback plan, sir",
    "He lives in Paris:France", "Meet at 10:30", "None of us knew.",
    "She is a good candidate.", "The diagnostic test was useful.",
    "We need a fallback plan.", "The message was truncated yesterday.",
    "Unknown roads can be beautiful.", "None shall pass!", "I prefer this candidate.",
    "Please read chapter:two.", "Time: 12:45.", "Hello, friend.",
    "The letter has not moved.", "I saw something move near the desk.",
    "There is no news today.", "Please wait by the gate.",
    "这里的 unknown 是普通英文。", "我选这个 candidate。", "他说 none of us knew。",
    "请准备 fallback plan。", "这个诊断叫 diagnostic test。", "文本并未 truncated。",
    "地址是 Paris:France。", "约好 10:30 见。", "你好，John。", "收到，thank you。",
    "从 A:B 到 C:D。", "Plan B: wait here.", "名单上写着 candidate Alice。",
    "他说 I am not truncated，然后离开。",
]


def event():
    return DialogueSubmit(player_id="p1", actor_id="char_c", target_actor_id="char_a",
                          room_id="room_demo", producer_ts=10, content="你好", request_id="exit-test")


class TTS:
    def __init__(self):
        self.calls = []

    def synthesize(self, actor, content):
        self.calls.append((actor, content))
        return DialogueAudio(mode="stub", status="stub", provider="test", voice_id="test")


def service(text, tts):
    result = CharacterService(dialogue_service=SimpleNamespace(_gateway=SimpleNamespace(
        complete_prepared_request=lambda _: {"content": text, "tone": "neutral"})), tts_service=tts)
    result.prepare_dialogue = lambda _: b"{}"
    return result


def worker(text, tts):
    job = PreparedDialogueJob("ticket", "token", "tts", "char_a",
        json.dumps({"actor_id": "char_a", "content": text}).encode())
    return json.loads(run_dialogue_provider(job, tts, Event(), lambda _: None))


@pytest.mark.parametrize("text", NORMAL)
def test_normal_free_dialogue_is_not_misclassified(text):
    # Adding a weak-word or generic colon check to free text must fail this test.
    assert utterance_rejection_reason(text, policy="free_text") is None


@pytest.mark.parametrize("exit_name", ["direct", "service", "continuation"])
@pytest.mark.parametrize("text", NORMAL)
def test_free_dialogue_exits_preserve_normal_text(exit_name, text, monkeypatch):
    tts = TTS()
    if exit_name == "direct":
        import app.main as main
        main.reset_runtime_state()
        monkeypatch.setattr(main.character_service, "tts", tts)
        response = main._direct_dialogue_response(event(), text)
        assert response.content == text
    elif exit_name == "service":
        assert service(text, tts).handle_dialogue(event()).content == text
    else:
        assert "output" in worker(text, tts)
    assert tts.calls == [("char_a", text)]


@pytest.mark.parametrize("exit_name", ["direct", "service", "continuation"])
@pytest.mark.parametrize("marker", STRONG)
def test_strong_markers_never_reach_tts(exit_name, marker, monkeypatch, caplog):
    text = f"prefix {marker.upper()} suffix"
    tts = TTS()
    reason = f"forbidden_marker:{marker}"
    if exit_name == "continuation":
        result = worker(text, tts)
        assert result == {"no_speech": True, "reason": reason}
    else:
        if exit_name == "direct":
            import app.main as main
            main.reset_runtime_state()
            monkeypatch.setattr(main.character_service, "tts", tts)
            call = lambda: main._direct_dialogue_response(event(), text)
        else:
            call = lambda: service(text, tts).handle_dialogue(event())
        with pytest.raises(UtteranceRejected) as caught:
            call()
        assert caught.value.reason_code == reason
        assert caught.value.speech_status == "no_speech"
    assert not tts.calls
    assert any(getattr(row, "reason_code", None) == reason for row in caplog.records)


def test_two_level_marker_tables_are_locked():
    from app.character_agent.expression.utterance_safety import STRONG_UTTERANCE_MARKERS, WEAK_UTTERANCE_MARKERS
    assert STRONG_UTTERANCE_MARKERS == STRONG
    assert WEAK_UTTERANCE_MARKERS == ("diagnostic", "fallback", "truncated", "unknown", "none", "candidate")


@pytest.mark.parametrize("word", ["unknown", "none", "fallback", "candidate", "truncated", "diagnostic"])
def test_template_policy_keeps_weak_restrictions(word):
    assert utterance_rejection_reason(word) == f"forbidden_marker:{word}"


def test_player_rejection_uses_existing_error_ack(monkeypatch):
    import app.main as main
    main.reset_runtime_state()
    monkeypatch.setattr(main, "_dialogue_direct_content", lambda _: "OWNER_ROUTE")
    tts = TTS()
    monkeypatch.setattr(main.character_service, "tts", tts)
    monkeypatch.setattr(main, "_activate_character_for_player_input",
                        lambda _, cognition_callback: cognition_callback())
    messages = main._handle_envelope(main.Envelope(message_type="player_input", payload=event().model_dump()))
    assert len(messages) == 1
    assert messages[0]["message_type"] == "ack"
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "forbidden_marker:owner_route"
    assert "no_speech" in messages[0]["payload"]["error_message"]
    assert not tts.calls


def test_legacy_rejection_has_no_success_ack_or_dialogue_response(monkeypatch):
    import app.main as main
    main.reset_runtime_state()
    tts = TTS()
    monkeypatch.setattr(main.character_service, "tts", tts)
    messages = main._handle_envelope(main.Envelope(message_type="character_agent_execution", payload={
        "actor_id": "char_a", "producer_ts": 10, "action_request_bundle": {"requested_actions": [
            {"request_type": "speak_public", "actor_id": "char_a", "content": "OWNER_ROUTE"},
        ]},
    }))
    assert len(messages) == 1 and messages[0]["message_type"] == "ack"
    assert messages[0]["payload"]["accepted"] is False
    assert messages[0]["payload"]["error_code"] == "forbidden_marker:owner_route"
    assert not tts.calls


def test_continuation_rejection_releases_activation_and_replays_without_response():
    from app.services.dialogue_continuation import DialogueCoordinator, _PendingDialogue
    from time import monotonic
    releases, responses = [], []
    runtime = SimpleNamespace(activation_is_current=lambda *_: True,
        _capture_cognition_pin=lambda _: (),
        finish_actor_activation=lambda handle, reason: releases.append(reason) or SimpleNamespace(lock_released=True))
    owner = DialogueCoordinator(runtime=runtime, character_service=None, auth=None,
        begin_activation=None, prepare_cognition=None, speech_content=None,
        finish_response=lambda r: responses.append(r), prepare_execution=None)
    owner.connect("connection")
    job = PreparedDialogueJob("ticket", "token", "tts", "char_a", b"{}")
    handle = SimpleNamespace(actor_id="char_a", lock_ref="lock", token="activation")
    turn = _PendingDialogue(event(), handle, "connection", (), monotonic()+60, job=job)
    owner._pending["ticket"] = turn
    result_json = b'{"no_speech": true, "reason": "forbidden_marker:owner_route"}'
    result = owner.advance(job, result_json)
    assert result.status == "failed"
    assert result.reason == "no_speech:forbidden_marker:owner_route"
    assert result.messages_json == b"[]"
    assert releases == [result.reason] and not responses and not owner._pending
    assert owner.advance(job, result_json).replayed

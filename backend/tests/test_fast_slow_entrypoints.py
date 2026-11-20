from types import SimpleNamespace

from app import main
from app.character_agent.runtime.cognition_continuation import CognitionAdvance
from app.models.player_input import DialogueSubmit
from test_character_dialogue_streaming import _dialogue_envelope
from test_cognition_completion_revision import perceived


def test_raw_character_perception_enters_parallel_decision_path(monkeypatch):
    captured = {}
    runtime = SimpleNamespace(prepare_cognition_job=lambda **kwargs: captured.update(kwargs) or
        CognitionAdvance('zero_write', reason='test'), activation_is_current=lambda *_: True)
    coordinator = SimpleNamespace(_connection_current=lambda *_: True)
    monkeypatch.setattr(main, 'character_agent_runtime', runtime, raising=False)
    monkeypatch.setattr(main, '_get_dialogue_coordinator', lambda: coordinator)

    main._prepare_transport_cognition('connection-1', 'ingest_character_perceived_event',
        '{"actor_id":"char_a","producer_ts":300}', ())

    assert captured['parallel_decision'] is True


def test_dialogue_perception_enters_parallel_decision_path(monkeypatch):
    captured = {}
    runtime = SimpleNamespace(prepare_cognition_job=lambda **kwargs: captured.update(kwargs) or
        CognitionAdvance('zero_write', reason='test'), activation_is_current=lambda *_: True)
    event = DialogueSubmit(**_dialogue_envelope()['payload'])
    monkeypatch.setattr(main, 'character_agent_runtime', runtime, raising=False)
    monkeypatch.setattr(main, '_publish_debug_event', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(main, 'event_trace', SimpleNamespace(record=lambda *_args, **_kwargs: None), raising=False)
    monkeypatch.setattr(main, '_is_agent_dialogue_target', lambda _actor_id: True)
    monkeypatch.setattr(main, '_dialogue_submit_to_character_perceived_event', lambda _event: perceived())
    monkeypatch.setattr(main, 'character_perceived_input_service', SimpleNamespace(
        apply_character_perceived_event=lambda _event: None), raising=False)
    monkeypatch.setattr(main, '_dialogue_cascade_depth', lambda _event: 0)

    main._prepare_dialogue_cognition(event, SimpleNamespace(
        deadline_monotonic=1000, lock_ref='', token=''), lambda *_: None)

    assert captured['parallel_decision'] is True

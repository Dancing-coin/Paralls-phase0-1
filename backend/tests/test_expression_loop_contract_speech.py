"""Keep internal summaries out of speech hints, including non-speaking contracts."""
import pytest

from app.character_agent.execution.l4_executor import CharacterAgentL4Executor
from app.character_agent.models.speech_lease import SpeechLease
from test_character_execution_contract import _decision, _interpretation, _snapshot, _turn


NON_SPEAKING_INTENTS = (
    "observe", "观察", "observe_target", "attention_shift", "self_protect", "approach",
    "follow_target", "inspect_object", "use_object", "withdraw", "seek_private_distance",
    "break_contact", "finish_use", "short_punch", "unarmed_punch", "sword_slash",
    "ask_probe", "pause", "defer", "stay_silent",
)


def speech_projections(executor, interpretation, decision):
    turn = _turn()
    plan = executor.build_execution_plan(
        snapshot=_snapshot(), interpretation=interpretation, decision=decision,
    )
    speech_lease = None
    now_monotonic = None
    if decision.selected_intent in {"speak_public", "speak_private", "share_info", "withhold"}:
        audience_scope = "public" if decision.selected_intent == "speak_public" else "target"
        target_actor_id = (
            None if audience_scope == "public"
            else decision.target_refs[0].removeprefix("character:")
        )
        now_monotonic = 10.0
        speech_lease = SpeechLease(
            request_id=f"execution:{turn.turn_id}",
            actor_id=decision.actor_id,
            target_actor_id=target_actor_id,
            expires_at_monotonic=20.0,
            activation_token="contract-test",
            audience_scope=audience_scope,
        )
    hints = executor.build_execution_contract(
        _snapshot(), interpretation, decision, turn,
        now_monotonic=now_monotonic,
        speech_lease=speech_lease,
    ).model_dump(mode="json")["allowed_realization_hints"]
    return (
        (plan["speech_channel"], plan["presentation_plan"]["speech_state"]),
        (hints["expression_plan"]["speech_channel"], hints["presentation"]["speech_state"]),
    )


@pytest.mark.parametrize("intent", NON_SPEAKING_INTENTS)
def test_non_speaking_contract_keeps_explicit_empty_speech_hints(intent):
    interpretation = _interpretation().model_copy(update={"interpreted_summary": "ctx"})
    decision = _decision().model_copy(update={"selected_intent": intent, "target_refs": ["char_a"]})
    for channel, state in speech_projections(CharacterAgentL4Executor(), interpretation, decision):
        # Indexing locks key presence as well as emptiness. The presentation
        # projection has two speech keys; refusal belongs to speech_channel.
        for key in ("utterance_request", "utterance_template_id", "rejection_reason_code"):
            assert channel[key] == ""
        for key in ("utterance_request", "utterance_template_id"):
            assert state[key] == ""


@pytest.mark.parametrize("intent", ["speak_public", "speak_private", "share_info", "withhold"])
def test_speaking_contract_takes_composer_output_and_never_summary(intent, monkeypatch):
    from app.character_agent.expression.utterance_composer import UtteranceComposition

    composition = UtteranceComposition("这是来自表达模板的台词。", "test_composer_source", None)
    monkeypatch.setattr("app.character_agent.execution.l4_executor.compose_utterance", lambda **_: composition)
    interpretation = _interpretation().model_copy(update={"interpreted_summary": "ctx"})
    decision = _decision().model_copy(update={"selected_intent": intent, "target_refs": ["char_a"]})
    for channel, state in speech_projections(CharacterAgentL4Executor(), interpretation, decision):
        for projection in (channel, state):
            assert projection["utterance_request"] == composition.utterance
            assert projection["utterance_request"] != interpretation.interpreted_summary
            assert projection["utterance_template_id"] == composition.template_id
        assert channel["rejection_reason_code"] == ""

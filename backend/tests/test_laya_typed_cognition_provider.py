import pytest

from app.character_agent.gateway.laya_provider import LayaSystemOneProvider
from app.character_agent.gateway.model_gateway import CharacterModelGateway
from app.character_agent.gateway.model_provider import CharacterModelProvider
from app.character_agent.models.typed_cognition import ScoreRequest
from test_cognition_completion_revision import runtime


def _context(task_kind):
    context = {
        "actor_id": "char_a",
        "source_refs": ["percept:1"],
        "read_set": {"character": 4},
        "created_at": 10,
        "expires_at": 30,
        "state": "The actor sees a closed window.",
    }
    if task_kind == "noul":
        context.update(proposition="The window is open.", polarity="affirmative")
    else:
        context.update(target_field="fear", prior_value=0.25)
    return context


def _reply(kind, answer):
    return {
        "answers": {kind: {"type": kind, **answer}},
        "usage": {
            "input_tokens": 84, "output_tokens": 0, "state_tokens": 35,
            "state_tokens_dropped": 0, "truncated": False, "truncated_questions": [],
        },
    }


def _complete(monkeypatch, kind, context, reply):
    packets = []

    def post(_adapter, payload):
        packets.append(payload)
        return reply

    monkeypatch.setattr(LayaSystemOneProvider, "_post", post)
    monkeypatch.setenv("CHARACTER_LAYA_ENDPOINT", "http://localhost:9999")
    gateway = CharacterModelGateway(provider=CharacterModelProvider(provider_kind="laya"))
    request = gateway.prepare_run_request(task_kind=kind, context=context, route_override="laya")
    return gateway.complete_prepared_request(gateway.freeze_prepared_request(request)), packets


def test_independent_noul_preserves_proposition_and_probability(monkeypatch):
    context = _context("noul")
    output, [wire] = _complete(monkeypatch, "noul", context, _reply("noul", {"noul": 0.1444}))
    assert wire["questions"] == {
        "noul": {"type": "noul", "instructions": context["proposition"]},
    }
    assert output["probability_true"] == 0.1444
    assert output["request"] == context
    assert output["usage"]["input_tokens"] == 84
    assert output["provider_revision"] == LayaSystemOneProvider.PROVIDER_REVISION
    assert "selected_intent" not in output


def test_typed_request_keeps_host_pins_immutable():
    request = ScoreRequest.model_validate(_context("score"))

    with pytest.raises(TypeError):
        request.read_set["character"] = 5
    assert request.source_refs == ("percept:1",)
    assert request.model_dump(mode="json") == _context("score")


def test_typed_request_rejects_duplicate_evidence():
    context = {**_context("score"), "source_refs": ["percept:1", "percept:1"]}
    with pytest.raises(ValueError, match="duplicate evidence"):
        ScoreRequest.model_validate(context)


def test_typed_gateway_rejects_completion_bound_to_another_actor(monkeypatch):
    provider = CharacterModelProvider(provider_kind="laya")
    gateway = CharacterModelGateway(provider=provider)
    context = _context("noul")
    request = gateway.prepare_run_request(task_kind="noul", context=context, route_override="laya")
    monkeypatch.setattr(provider, "complete", lambda _: {
        "task_kind": "noul", "request": {**context, "actor_id": "char_b"},
        "probability_true": 0.99,
    })

    with pytest.raises(ValueError, match="typed cognition completion provenance"):
        gateway.complete_prepared_request(gateway.freeze_prepared_request(request))


def test_typed_gateway_binds_completion_to_request_before_provider_call(monkeypatch):
    provider = CharacterModelProvider(provider_kind="laya")
    gateway = CharacterModelGateway(provider=provider)
    request = gateway.prepare_run_request(task_kind="noul", context=_context("noul"), route_override="laya")

    def complete(payload):
        payload["context"]["read_set"]["character"] = 5
        return {"task_kind": "noul", "request": payload["context"]}

    monkeypatch.setattr(provider, "complete", complete)
    with pytest.raises(ValueError, match="typed cognition completion provenance"):
        gateway.complete_prepared_request(gateway.freeze_prepared_request(request))


@pytest.mark.parametrize("changes", [
    {"probability_true": True},
    {"probability_true": 1.01},
    {"provider_revision": "another-checkpoint"},
    {"dynamic_state_delta": {"fear": 0.9}},
])
def test_typed_gateway_rejects_invalid_completion_with_matching_request(monkeypatch, changes):
    provider = CharacterModelProvider(provider_kind="laya")
    gateway = CharacterModelGateway(provider=provider)
    request = gateway.prepare_run_request(task_kind="noul", context=_context("noul"), route_override="laya")
    output = {
        "task_kind": "noul", "request": request["context"],
        "provider_revision": LayaSystemOneProvider.PROVIDER_REVISION,
        "probability_true": 0.5, "usage": _reply("noul", {"noul": 0.5})["usage"],
        "latency_ms": 10.0,
        **changes,
    }
    monkeypatch.setattr(provider, "complete", lambda _: output)

    with pytest.raises(ValueError, match="typed cognition completion"):
        gateway.complete_prepared_request(gateway.freeze_prepared_request(request))


def test_score_preserves_noninteger_expectation_and_distribution(monkeypatch):
    scale = ["no fear", "mild fear", "noticeable fear", "strong fear", "overwhelming fear"]
    probabilities = {"0": 0.1026, "1": 0.7774, "2": 0.1034, "3": 0.0106, "4": 0.0061}
    reply = _reply("score", {"score": 1.0402, "legend": dict(zip(probabilities, scale)),
                             "probabilities": probabilities})

    output, [wire] = _complete(monkeypatch, "score", _context("score"), reply)

    assert wire["questions"]["score"]["criteria"] == scale
    assert wire["state"] == "Prior fear of char_a (0–1): 0.25.\nThe actor sees a closed window."
    assert output["score"] == 1.0402
    assert output["probabilities"] == probabilities
    assert output["request"]["target_field"] == "fear"


@pytest.mark.parametrize(
    "masses,score,error",
    [
        ([0.0, 0.0, 0.0, 0.0, 0.0], 0.0, "probability mass"),
        ([0.0, 0.5, 0.5, 0.5, 0.0], 3.0, "probability mass"),
        ([0.0, 1.0, 0.0, 0.0, 0.0], 2.0, "expectation"),
    ],
)
def test_score_rejects_inconsistent_distribution(monkeypatch, masses, score, error):
    scale = ["no fear", "mild fear", "noticeable fear", "strong fear", "overwhelming fear"]
    reply = _reply("score", {
        "score": score,
        "legend": {str(index): label for index, label in enumerate(scale)},
        "probabilities": {str(index): value for index, value in enumerate(masses)},
    })

    with pytest.raises(ValueError, match=error):
        _complete(monkeypatch, "score", _context("score"), reply)


@pytest.mark.parametrize("value", [True, "0.2", float("nan"), -0.1, 1.1, None])
def test_invalid_noul_answer_is_rejected(monkeypatch, value):
    with pytest.raises(ValueError, match="laya typed response invalid"):
        _complete(monkeypatch, "noul", _context("noul"), _reply("noul", {"noul": value}))


@pytest.mark.parametrize("usage", [None, {"truncated": True}, {"state_tokens_dropped": 1}])
def test_typed_uses_existing_usage_validation(monkeypatch, usage):
    reply = _reply("noul", {"noul": 0.1444})
    if usage is None:
        del reply["usage"]
    else:
        reply["usage"].update(usage)
    with pytest.raises(ValueError, match="laya response (usage invalid|was truncated)"):
        _complete(monkeypatch, "noul", _context("noul"), reply)


def test_score_missing_prior_state_never_calls_provider(monkeypatch):
    context = _context("score")
    del context["prior_value"]
    with pytest.raises(ValueError, match="prior_value"):
        _complete(monkeypatch, "score", context, {})


@pytest.mark.parametrize("target_field", ["fear", "stress_load"])
@pytest.mark.parametrize("prior_value", [-0.01, 1.01])
def test_score_rejects_prior_state_outside_owner_scale(monkeypatch, target_field, prior_value):
    context = {**_context("score"), "target_field": target_field, "prior_value": prior_value}
    with pytest.raises(ValueError, match="prior_value"):
        _complete(monkeypatch, "score", context, {})


def test_typed_request_preserves_character_owner_revision_digests(monkeypatch):
    rt = runtime()
    try:
        pins = dict(rt._capture_cognition_pin("char_a"))
        context = {**_context("score"), "read_set": pins}
        scale = ["no fear", "mild fear", "noticeable fear", "strong fear", "overwhelming fear"]
        probabilities = {"0": 0.0, "1": 1.0, "2": 0.0, "3": 0.0, "4": 0.0}
        reply = _reply("score", {"score": 1.0, "legend": dict(zip(probabilities, scale)),
                                 "probabilities": probabilities})

        output, [wire] = _complete(monkeypatch, "score", context, reply)

        assert output["request"]["read_set"] == pins
        assert "timeline" not in wire["state"]
    finally:
        rt.close()


def test_noul_preserves_negative_polarity_without_complementing_probability(monkeypatch):
    context = _context("noul")
    context.update(proposition="The window is closed.", polarity="negative")
    output, [wire] = _complete(monkeypatch, "noul", context, _reply("noul", {"noul": 0.7}))
    assert wire["questions"]["noul"]["instructions"] == context["proposition"]
    assert output["request"]["polarity"] == "negative"
    assert output["probability_true"] == 0.7


@pytest.mark.parametrize("input_tokens, output_tokens", [(8193, 0), (84, 1)])
def test_typed_rejects_usage_outside_the_encoder_budget(monkeypatch, input_tokens, output_tokens):
    reply = _reply("noul", {"noul": 0.7})
    reply["usage"].update(input_tokens=input_tokens, output_tokens=output_tokens)
    with pytest.raises(ValueError, match="laya typed response outside input or output budget"):
        _complete(monkeypatch, "noul", _context("noul"), reply)


@pytest.mark.parametrize(
    "field,size,error",
    [("proposition", 270, "head exceeds"), ("state", 8192, "exceeded before transport")],
)
def test_typed_preflights_pinned_encoder_tokens_before_transport(monkeypatch, field, size, error):
    provider = LayaSystemOneProvider(
        endpoint="http://localhost:9999",
        option_tokenizer=lambda text: list(range(len(text.split()))),
        tokenizer_sha256="sha256:fixture",
    )
    monkeypatch.setattr(provider, "_post", lambda _: pytest.fail("invalid request reached transport"))
    context = {**_context("noul"), field: "word " * size}
    with pytest.raises(ValueError, match=error):
        provider.complete({"task_kind": "noul", "context": context})

import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
from app.character_agent.storage.session_store import CharacterAgentSessionStore
from app.config import Settings
from app.models.character_agent_runtime import CharacterSuggestionPacket
from app.services.websocket_session_auth_service import WebSocketConnectionContext, WebSocketSessionBinding
from app.services.dialogue_continuation import DialogueProviderSlots
from app.services.runtime_execution import RuntimeExecution
from app.character_agent.services.cognition_driver import CharacterCognitionDriver
from app.ws_protocol import Envelope
from app import main
from test_cognition_completion_revision import perceived


def _runtime(tmp_path: Path) -> CharacterAgentRuntime:
    return CharacterAgentRuntime(session_store=CharacterAgentSessionStore(tmp_path))


def test_configured_suggestion_deadline_is_persisted_on_the_actual_turn(tmp_path, monkeypatch):
    graph_path = tmp_path / "runtime.sqlite3"
    settings = Settings(heavenly_graph_path=str(graph_path), character_suggestion_ttl_seconds=15)
    monkeypatch.setattr("app.character_agent.runtime.runtime_loop.time", lambda: 1000.0)
    state = main.build_runtime_state(settings)
    rt = state.character_agent_runtime
    try:
        rt.set_control_mode("char_a", "player_priority_assisted")
        rt.ingest_character_perceived_event(perceived(ts=300))
        (packet,) = rt.drain_suggestion_packets("char_a")
        assert packet.expires_at_server_epoch_s == 1015
    finally:
        state.close()

    restored = CharacterAgentRuntime(session_store=CharacterAgentSessionStore(database_path=graph_path))
    try:
        assert restored.expire_pending_suggestions(now_server_epoch_s=1014) == ()
        (receipt,) = restored.expire_pending_suggestions(now_server_epoch_s=1015)
        assert receipt.suggestion_ref == packet.suggestion_ref
        assert receipt.expires_at_server_epoch_s == 1015
        assert receipt.status == "expired"
        assert restored.expire_pending_suggestions(now_server_epoch_s=1030) == ()
    finally:
        restored.close()


def test_default_suggestion_deadline_uses_reviewable_server_policy(tmp_path, monkeypatch):
    graph_path = tmp_path / "default-runtime.sqlite3"
    monkeypatch.setattr("app.character_agent.runtime.runtime_loop.time", lambda: 2000.0)
    state = main.build_runtime_state(Settings(heavenly_graph_path=str(graph_path)))
    runtime = state.character_agent_runtime
    try:
        runtime.set_control_mode("char_a", "player_priority_assisted")
        runtime.ingest_character_perceived_event(perceived(ts=301))
        (packet,) = runtime.drain_suggestion_packets("char_a")
        assert packet.expires_at_server_epoch_s == 2030

        restored = CharacterAgentRuntime(
            session_store=CharacterAgentSessionStore(database_path=graph_path),
        )
        try:
            assert restored.expire_pending_suggestions(now_server_epoch_s=2029) == ()
            (receipt,) = restored.expire_pending_suggestions(now_server_epoch_s=2030)
            assert receipt.suggestion_ref == packet.suggestion_ref
            assert receipt.status == "expired"
        finally:
            restored.close()
    finally:
        state.close()


def _packet(
    runtime: CharacterAgentRuntime,
    *,
    expires_at: int | None = 200,
    candidate_revision_pins: dict[str, object] | None = None,
    actor_id: str = "char_a",
    suggestion_ref: str = "suggestion-1",
) -> dict[str, object]:
    packet = CharacterSuggestionPacket(
        actor_id=actor_id,
        control_mode="player_priority_assisted",
        producer_ts=100,
        causation_id="cause:suggestion-1",
        correlation_id="corr:suggestion-1",
        recommended_intents=["observe"],
    )
    payload = packet.model_dump(exclude_none=True)
    payload.update({
        "suggestion_ref": suggestion_ref,
        "source_cognition_task_ref": "cognition-job-1",
        "expires_at_server_epoch_s": expires_at,
        "candidate_id": "observe",
        "candidate_digest": "candidate:digest-1",
        "candidate_revision_pins": candidate_revision_pins or {"policy_digest": "policy:1"},
    })
    runtime._append_session_event(
        actor_id=str(payload["actor_id"]),
        event_type="character_agent_suggestion_packet",
        producer_ts=int(payload["producer_ts"]),
        payload=payload,
    )
    return payload


def _decision(*, actor_id: str = "char_a", decision: str = "rejected") -> dict[str, str]:
    payload = {
        "actor_id": actor_id,
        "suggestion_ref": "suggestion-1",
        "decision": decision,
        "request_id": "request:1",
    }
    if decision == "accepted":
        payload["candidate_id"] = "observe"
    return payload


def test_rejection_is_a_durable_idempotent_terminal_with_no_action_side_effects(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    before = runtime._session_store.event_count("char_a")

    receipt = runtime.resolve_suggestion_decision(_decision(), now_server_epoch_s=150)
    replay = runtime.resolve_suggestion_decision(_decision(), now_server_epoch_s=150)

    assert receipt == replay
    assert receipt.status == "rejected"
    assert runtime._session_store.event_count("char_a") == before + 1
    event_types = [entry["event_type"] for entry in runtime.get_session_timeline("char_a")]
    assert event_types.count("character_agent_suggestion_lifecycle") == 1
    assert "character_agent_execution_request" not in event_types
    assert "character_agent_dialogue_response" not in event_types
    assert "dynamic_state_event" not in event_types


def test_accept_after_expiry_records_expired_without_revalidation_or_action(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime, expires_at=150)
    decision = _decision(decision="accepted")

    receipt = runtime.resolve_suggestion_decision(decision, now_server_epoch_s=150)

    assert receipt.status == "expired"
    assert receipt.reason == "suggestion_expired"
    assert not [
        entry for entry in runtime.get_session_timeline("char_a")
        if entry["event_type"] == "character_agent_execution_request"
    ]
    before_replay = runtime._session_store.event_count("char_a")

    replay = runtime.resolve_suggestion_decision(decision, now_server_epoch_s=160)

    assert replay == receipt
    assert runtime._session_store.event_count("char_a") == before_replay


def test_expiry_sweep_commits_only_due_packets_and_replays_after_reopen(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    expired_packet = _packet(runtime, expires_at=150)
    runtime._pending_suggestions.append(CharacterSuggestionPacket.model_validate(expired_packet))
    _packet(runtime, expires_at=151, actor_id="char_b", suggestion_ref="suggestion-2")
    _packet(runtime, expires_at=None, actor_id="char_c", suggestion_ref="suggestion-3")

    expired = runtime.expire_pending_suggestions(now_server_epoch_s=150)

    assert [(receipt.actor_id, receipt.suggestion_ref, receipt.status) for receipt in expired] == [
        ("char_a", "suggestion-1", "expired"),
    ]
    assert runtime._session_store.read_receipt(
        "char_b", kind="character_suggestion_pending", key="suggestion-2",
    )["status"] == "pending"
    assert runtime._session_store.read_receipt(
        "char_c", kind="character_suggestion_pending", key="suggestion-3",
    )["status"] == "pending"
    assert [event["event_type"] for event in runtime.get_session_timeline("char_a")].count(
        "character_agent_suggestion_lifecycle"
    ) == 1
    assert runtime.drain_suggestion_packets("char_a") == []

    event_count = runtime._session_store.event_count("char_a")
    runtime._session_store.close()
    reopened = _runtime(tmp_path)

    assert reopened.expire_pending_suggestions(now_server_epoch_s=150) == ()
    assert reopened._session_store.event_count("char_a") == event_count
    terminal = reopened._session_store.read_receipt(
        "char_a", kind="character_suggestion_terminal", key="suggestion-1",
    )
    assert terminal["status"] == "expired"
    assert "request_id" not in terminal


def test_cognition_driver_sweeps_expired_suggestion_packets(tmp_path: Path) -> None:
    execution = RuntimeExecution()
    slots = DialogueProviderSlots()
    runtime = execution.submit(lambda: _runtime(tmp_path)).result(3)
    execution.submit(lambda: _packet(runtime, expires_at=150)).result(3)
    coordinator = SimpleNamespace(
        runtime=runtime,
        admissions=SimpleNamespace(list_pending=lambda **_: ()),
    )

    async def owner_call(command):
        return await asyncio.wrap_future(execution.submit(command))

    async def poll_once():
        driver = CharacterCognitionDriver(
            coordinator=coordinator,
            owner_call=owner_call,
            slots=slots,
            begin_activation=lambda _: None,
            on_completed=lambda *_: None,
            clock=lambda: 150,
        )
        try:
            await driver.poll()
        finally:
            await driver.close()

    try:
        asyncio.run(poll_once())
        terminal = execution.submit(lambda: runtime._session_store.read_receipt(
            "char_a", kind="character_suggestion_terminal", key="suggestion-1",
        )).result(3)
        assert terminal is not None
        assert terminal["status"] == "expired"
        assert "request_id" not in terminal
    finally:
        slots._executor.shutdown(wait=True)
        execution.submit(runtime.close).result(3)
        execution.stop()


def test_expiry_sweep_racing_player_decision_commits_one_terminal_receipt(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    competing_runtime = _runtime(tmp_path)
    _packet(runtime, expires_at=150)

    with ThreadPoolExecutor(max_workers=2) as pool:
        sweep_future = pool.submit(runtime.expire_pending_suggestions, now_server_epoch_s=150)
        decision_future = pool.submit(
            competing_runtime.resolve_suggestion_decision,
            _decision(),
            now_server_epoch_s=150,
        )
        swept = sweep_future.result()
        decided = decision_future.result()

    assert decided.status == "expired"
    assert len(swept) in {0, 1}
    assert [event["event_type"] for event in runtime.get_session_timeline("char_a")].count(
        "character_agent_suggestion_lifecycle"
    ) == 1


def test_accept_without_an_owner_expiry_policy_is_zero_write(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime, expires_at=None)
    before = runtime._session_store.event_count("char_a")

    with pytest.raises(ValueError, match="suggestion_expiry_unconfigured"):
        runtime.resolve_suggestion_decision(
            _decision(decision="accepted"), now_server_epoch_s=150,
        )

    assert runtime._session_store.event_count("char_a") == before


def test_concurrent_duplicate_rejection_commits_one_terminal_receipt(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    competing_runtime = _runtime(tmp_path)
    _packet(runtime)

    with ThreadPoolExecutor(max_workers=2) as pool:
        receipts = list(pool.map(lambda worker: worker.resolve_suggestion_decision(
            _decision(), now_server_epoch_s=150,
        ), (runtime, competing_runtime)))

    assert receipts[0] == receipts[1]
    assert [entry["event_type"] for entry in runtime.get_session_timeline("char_a")].count(
        "character_agent_suggestion_lifecycle"
    ) == 1


def test_foreign_actor_lookup_is_indistinguishable_from_missing_suggestion(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    before = runtime._session_store.event_count("char_a")

    with pytest.raises(ValueError, match="suggestion_not_found"):
        runtime.resolve_suggestion_decision(
            _decision(actor_id="char_b"), now_server_epoch_s=150,
        )

    assert runtime._session_store.event_count("char_a") == before
    assert runtime._session_store.event_count("char_b") == 0


def test_acceptance_requires_a_matching_l3_l4_revalidation_receipt(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    before = runtime._session_store.event_count("char_a")

    receipt = runtime.resolve_suggestion_decision(
        _decision(decision="accepted"),
        now_server_epoch_s=150,
        acceptance_revalidator=lambda packet: {
            "valid": True,
            "l3_revalidated": True,
            "l4_revalidated": True,
            "candidate_id": packet.candidate_id,
            "candidate_digest": packet.candidate_digest,
            "candidate_revision_pins": packet.candidate_revision_pins,
            "execution_contract_digest": "sha256:contract-1",
        },
    )

    assert receipt.status == "accepted"
    assert receipt.l3_revalidated is True
    assert receipt.l4_revalidated is True
    assert receipt.accepted_candidate_id == "observe"
    assert receipt.revalidated_candidate_digest == "candidate:digest-1"
    assert receipt.revalidated_candidate_revision_pins == {"policy_digest": "policy:1"}
    assert receipt.execution_contract_digest == "sha256:contract-1"
    assert runtime._session_store.event_count("char_a") == before + 1
    event_types = [entry["event_type"] for entry in runtime.get_session_timeline("char_a")]
    assert "character_agent_execution_request" not in event_types
    assert "dynamic_state_event" not in event_types


def test_accepted_decision_replay_does_not_repeat_l3_l4_revalidation(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    calls = 0

    def revalidate(packet):
        nonlocal calls
        calls += 1
        return {
            "valid": True,
            "l3_revalidated": True,
            "l4_revalidated": True,
            "candidate_id": packet.candidate_id,
            "candidate_digest": packet.candidate_digest,
            "candidate_revision_pins": packet.candidate_revision_pins,
            "execution_contract_digest": "sha256:contract-1",
        }

    decision = _decision(decision="accepted")
    first = runtime.resolve_suggestion_decision(
        decision, now_server_epoch_s=150, acceptance_revalidator=revalidate,
    )
    runtime._session_store.close()

    recovered = _runtime(tmp_path)
    replay = recovered.resolve_suggestion_decision(
        decision, now_server_epoch_s=160, acceptance_revalidator=revalidate,
    )

    event_count = recovered._session_store.event_count("char_a")
    with pytest.raises(ValueError, match="suggestion_candidate_mismatch"):
        recovered.resolve_suggestion_decision(
            {**decision, "candidate_id": "different-candidate"},
            now_server_epoch_s=160,
            acceptance_revalidator=revalidate,
        )
    assert recovered._session_store.event_count("char_a") == event_count

    assert first == replay
    assert first.status == "accepted"
    assert first.revalidated_candidate_digest == "candidate:digest-1"
    assert first.revalidated_candidate_revision_pins == {"policy_digest": "policy:1"}
    assert calls == 1
    assert [entry["event_type"] for entry in recovered.get_session_timeline("char_a")].count(
        "character_agent_suggestion_lifecycle"
    ) == 1
    terminal = recovered._session_store.read_receipt(
        "char_a", kind="character_suggestion_terminal", key="suggestion-1",
    )
    assert terminal is not None
    assert terminal["revalidated_candidate_digest"] == "candidate:digest-1"
    assert terminal["revalidated_candidate_revision_pins"] == {"policy_digest": "policy:1"}


def test_acceptance_without_revalidator_stays_pending_and_writes_nothing(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    before = runtime._session_store.event_count("char_a")

    with pytest.raises(ValueError, match="suggestion_revalidation_unavailable"):
        runtime.resolve_suggestion_decision(
            _decision(decision="accepted"), now_server_epoch_s=150,
        )

    assert runtime._session_store.event_count("char_a") == before
    assert runtime._session_store.read_receipt(
        "char_a", kind="character_suggestion_pending", key="suggestion-1",
    ) is not None
    assert runtime._session_store.read_receipt(
        "char_a", kind="character_suggestion_terminal", key="suggestion-1",
    ) is None


def test_acceptance_revalidation_must_match_the_frozen_candidate_and_contract(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)

    receipt = runtime.resolve_suggestion_decision(
        _decision(decision="accepted"),
        now_server_epoch_s=150,
        acceptance_revalidator=lambda _: {
            "valid": True,
            "l3_revalidated": True,
            "l4_revalidated": True,
            "candidate_id": "withdraw",
        },
    )

    assert receipt.status == "superseded"
    assert receipt.reason == "suggestion_revalidation_failed"
    assert receipt.execution_contract_digest is None


@pytest.mark.parametrize(
    ("candidate_digest", "revision_pins"),
    [
        ("candidate:stale", {"policy_digest": "policy:1"}),
        ("candidate:digest-1", {"policy_digest": "policy:stale"}),
    ],
)
def test_acceptance_revalidation_must_match_frozen_candidate_digest_and_revision_pins(
    tmp_path: Path,
    candidate_digest: str,
    revision_pins: dict[str, object],
) -> None:
    runtime = _runtime(tmp_path)
    packet = _packet(runtime)

    receipt = runtime.resolve_suggestion_decision(
        _decision(decision="accepted"),
        now_server_epoch_s=150,
        acceptance_revalidator=lambda _: {
            "valid": True,
            "l3_revalidated": True,
            "l4_revalidated": True,
            "candidate_id": packet["candidate_id"],
            "candidate_digest": candidate_digest,
            "candidate_revision_pins": revision_pins,
            "execution_contract_digest": "sha256:contract-1",
        },
    )

    assert receipt.status == "superseded"
    assert receipt.reason == "suggestion_revalidation_failed"
    assert receipt.execution_contract_digest is None


def test_opposite_terminal_decision_is_a_zero_write_conflict(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    runtime.resolve_suggestion_decision(_decision(), now_server_epoch_s=150)
    before = runtime._session_store.event_count("char_a")

    with pytest.raises(ValueError, match="suggestion_terminal_conflict"):
        runtime.resolve_suggestion_decision(
            _decision(decision="accepted"),
            now_server_epoch_s=150,
            acceptance_revalidator=lambda _: {
                "valid": True,
                "l3_revalidated": True,
                "l4_revalidated": True,
                "candidate_id": "observe",
                "execution_contract_digest": "sha256:contract-1",
            },
        )

    assert runtime._session_store.event_count("char_a") == before


def test_newer_suggestion_supersedes_an_older_pending_suggestion(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    newer = CharacterSuggestionPacket(
        actor_id="char_a",
        control_mode="player_priority_assisted",
        producer_ts=120,
        causation_id="cause:suggestion-2",
        correlation_id="corr:suggestion-2",
        suggestion_ref="suggestion-2",
        expires_at_server_epoch_s=220,
        recommended_intents=["withdraw"],
    )
    runtime._append_session_event(
        actor_id="char_a",
        event_type="character_agent_suggestion_packet",
        producer_ts=120,
        payload=newer.model_dump(exclude_none=True),
    )

    receipt = runtime.resolve_suggestion_decision(_decision(), now_server_epoch_s=150)

    assert receipt.status == "superseded"
    assert receipt.reason == "newer_suggestion_exists"
    assert runtime._session_store.event_count("char_a") == 3

    replay = runtime.resolve_suggestion_decision(_decision(), now_server_epoch_s=160)

    assert replay == receipt
    assert runtime._session_store.event_count("char_a") == 3


def test_pending_and_terminal_receipts_recover_after_sqlite_reopen(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    runtime._session_store.close()

    reopened = _runtime(tmp_path)
    pending = reopened._session_store.read_receipt(
        "char_a", kind="character_suggestion_pending", key="suggestion-1",
    )
    assert pending is not None
    rejected = reopened.resolve_suggestion_decision(_decision(), now_server_epoch_s=150)
    reopened._session_store.close()

    recovered = _runtime(tmp_path)
    replay = recovered.resolve_suggestion_decision(_decision(), now_server_epoch_s=160)

    assert replay == rejected
    assert replay.status == "rejected"
    assert recovered._session_store.event_count("char_a") == 2


def test_committed_terminal_replays_after_response_projection_failure(tmp_path: Path) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)

    def fail_projection(_):
        raise RuntimeError("response interrupted")

    runtime._project_session_event = fail_projection

    with pytest.raises(RuntimeError, match="response interrupted"):
        runtime.resolve_suggestion_decision(_decision(), now_server_epoch_s=150)

    runtime._session_store.close()
    recovered = _runtime(tmp_path)
    receipt = recovered.resolve_suggestion_decision(_decision(), now_server_epoch_s=160)

    assert receipt.status == "rejected"
    assert recovered._session_store.event_count("char_a") == 2


def test_websocket_suggestion_rejection_uses_character_runtime_owner(tmp_path: Path, monkeypatch) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime, expires_at=None)
    monkeypatch.setattr(main, "character_agent_runtime", runtime, raising=False)

    response = main._handle_envelope(Envelope(
        message_type="character_agent_suggestion_decision",
        payload=_decision(),
    ))

    assert response[0]["message_type"] == "character_agent_suggestion_decision_result"
    assert response[0]["payload"]["receipt"]["status"] == "rejected"
    assert runtime._session_store.event_count("char_a") == 2


def test_websocket_accept_without_l3_l4_owner_stays_pending(tmp_path: Path, monkeypatch) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    monkeypatch.setattr(main, "character_agent_runtime", runtime, raising=False)
    context = WebSocketConnectionContext(
        remote_host="127.0.0.1",
        observed_at=150,
        connection_ref="direct_handler",
    )

    response = main._handle_envelope(
        Envelope(
            message_type="character_agent_suggestion_decision",
            payload=_decision(decision="accepted"),
        ),
        connection_context=context,
    )

    assert response[0]["message_type"] == "character_agent_suggestion_decision_result"
    assert response[0]["payload"] == {
        "recorded": False,
        "error_code": "suggestion_revalidation_unavailable",
    }
    assert runtime._session_store.event_count("char_a") == 1
    assert runtime._session_store.read_receipt(
        "char_a", kind="character_suggestion_pending", key="suggestion-1",
    ) is not None


def test_websocket_suggestion_decision_enforces_bound_actor_scope(tmp_path: Path, monkeypatch) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    monkeypatch.setattr(main, "character_agent_runtime", runtime, raising=False)
    binding = WebSocketSessionBinding(
        session_ref="session:player-1",
        principal_ref="player:1",
        allowed_actor_refs=("character:char_b",),
        lease_expires_at=200,
    )
    context = WebSocketConnectionContext(
        remote_host="127.0.0.1",
        observed_at=150,
        connection_ref="connection:1",
        binding=binding,
    )
    monkeypatch.setattr(
        main,
        "websocket_session_auth_service",
        type("Auth", (), {"resolve_binding": staticmethod(lambda _: binding)})(),
        raising=False,
    )

    response = main._handle_envelope(
        Envelope(message_type="character_agent_suggestion_decision", payload=_decision()),
        connection_context=context,
    )

    assert response[0]["message_type"] == "ack"
    assert response[0]["payload"]["error_message"] == "suggestion_actor_scope_denied"
    assert runtime._session_store.event_count("char_a") == 1


def test_websocket_suggestion_decision_rejects_zero_expiry_session_lease(tmp_path: Path, monkeypatch) -> None:
    runtime = _runtime(tmp_path)
    _packet(runtime)
    monkeypatch.setattr(main, "character_agent_runtime", runtime, raising=False)
    binding = WebSocketSessionBinding(
        session_ref="session:player-1",
        principal_ref="player:1",
        allowed_actor_refs=("character:char_a",),
        lease_expires_at=0,
    )
    context = WebSocketConnectionContext(
        remote_host="127.0.0.1",
        observed_at=0,
        connection_ref="connection:1",
        binding=binding,
    )
    monkeypatch.setattr(
        main,
        "websocket_session_auth_service",
        type("Auth", (), {"resolve_binding": staticmethod(lambda _: binding)})(),
        raising=False,
    )

    response = main._handle_envelope(
        Envelope(message_type="character_agent_suggestion_decision", payload=_decision()),
        connection_context=context,
    )

    assert response[0]["message_type"] == "ack"
    assert response[0]["payload"]["error_message"] == "suggestion_session_stale"
    assert runtime._session_store.event_count("char_a") == 1

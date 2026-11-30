"""真实子入站的第一阶段恢复，不能重新执行 Siming 感知入口。"""
import json

import pytest

from app.character_agent.runtime.runtime_loop import CharacterAgentRuntime
from app.character_agent.services.cognition_admission import CharacterCognitionAdmissionService
from app.gameplay.event_store import GameplayEventStore
from app.population_continuity.activation import ProfileActivationAuthority
from test_character_agent_activation_handoff import active_dialogue_decision
from test_character_cognition_admission import request
from test_cognition_completion_revision import source_args


def setup(root, *, trial_attention=False):
    from app.character_agent.services.cognition_coordinator import CharacterCognitionCoordinator
    from app.character_agent.services.attention_ledger import AttentionLedgerOwner
    rt = CharacterAgentRuntime(storage_root=root)
    rt.set_activation_authority(ProfileActivationAuthority(registry=rt._profile_registry, store=GameplayEventStore()))
    admissions = CharacterCognitionAdmissionService(store=rt._session_store, assert_owner=rt._assert_cognition_owner,
        validate_source=lambda _: None, activation_is_current=rt.activation_is_current)
    payload = source_args(rt, 'ingest_siming_output')['payload'].model_dump(mode='json')
    payload.update(pressure_hint='uncertain', salience_boost=.99)
    child = admissions.admit(**{**request(), 'source_kind': 'ingest_siming_output', 'payload': payload,
        'delivery_id': payload['delivery_id'], 'producer_ts': payload['producer_ts']})
    handle, receipt = rt.begin_actor_activation('char_a', active_dialogue_decision(), producer_ts=300)
    assert receipt.committed
    policy = dict(policy_revision="trial:v1", capacity=8.0,
                  max_concurrent_tasks=2, recovery_units_per_minute=1.0) if trial_attention else None
    attention_owner = AttentionLedgerOwner(
        store=rt._session_store,
        resource_policy=policy,
        work_receipt_validator=lambda actor, job, ref: bool(
            rt._session_store.read_receipt(actor, kind="cognition_stage", key=ref)
            and ref == job + "/effects"
        ),
    )
    return rt, admissions, CharacterCognitionCoordinator(
        runtime=rt, admissions=admissions, attention_owner=attention_owner,
        **({"ordinary_attention_profile_revision": "profile:trial"} if trial_attention else {}),
    ), child, handle


def test_durable_l2_attention_settles_once_with_original_effects_across_reopen(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle = setup(tmp_path, trial_attention=True)
    key = child.child_key
    coordinator.begin_entry(key, activation=handle, now=110.0)
    coordinator.resume_entry(key, activation=handle, now=111.0)
    coordinator.prepare_l2(key, activation=handle, now=112.0)
    reservation = coordinator.attention_owner.read_reservation("char_a", key + "/l2")
    assert reservation["task_class"] == "l2_full"
    assert reservation["reserved_cost"] == 2.0
    coordinator.accept_l2(key, activation=handle, now=113.0, output={
        "interpreted_summary": "The player asks for an explanation.",
        "interpretation_type": "dialogue",
        "salience_score": 0.5,
        "ambiguity_level": "low",
        "risk_level": "low",
        "opportunity_level": "low",
    })
    coordinator.freeze_l2(key, activation=handle, now=114.0)
    original_settle = coordinator.attention_owner.settle
    def fail_settlement(**_):
        raise OSError("settlement unavailable")

    monkeypatch.setattr(coordinator.attention_owner, "settle", fail_settlement)
    before = rt._session_store.event_count("char_a")
    with pytest.raises(OSError, match="settlement unavailable"):
        coordinator.resume_l2(key, activation=handle, now=115.0)
    assert rt._session_store.event_count("char_a") == before
    assert rt._session_store.read_receipt("char_a", kind="cognition_stage", key=key + "/l2/effects") is None
    monkeypatch.setattr(coordinator.attention_owner, "settle", original_settle)
    coordinator.resume_l2(key, activation=handle, now=116.0)
    committed_count = rt._session_store.event_count("char_a")
    rt.close()

    rt, _, coordinator, _, handle = setup(tmp_path, trial_attention=True)
    try:
        coordinator.resume_l2(key, activation=handle, now=117.0)
        settled = coordinator.attention_owner.read_reservation("char_a", key + "/l2")
        assert settled["status"] == "completed"
        assert settled["spent_cost"] == 2.0
        assert settled["work_receipt_ref"] == key + "/l2/effects"
        assert rt._session_store.event_count("char_a") == committed_count
    finally:
        rt.close()


def test_durable_l2_cancel_releases_attention_without_charging(tmp_path):
    rt, _, coordinator, child, handle = setup(tmp_path, trial_attention=True)
    try:
        key = child.child_key
        coordinator.begin_entry(key, activation=handle, now=110.0)
        coordinator.resume_entry(key, activation=handle, now=111.0)
        coordinator.prepare_l2(key, activation=handle, now=112.0)
        coordinator.cancel(key, activation=handle, now=113.0, reason="new input")
        reservation = coordinator.attention_owner.read_reservation("char_a", key + "/l2")
        assert reservation["status"] == "cancelled"
        assert reservation["spent_cost"] is None
        assert reservation["released_cost"] == 2.0
    finally:
        rt.close()


def test_durable_l2_rejects_reservation_after_attention_policy_changes(tmp_path):
    rt, admissions, coordinator, child, handle = setup(tmp_path, trial_attention=True)
    key = child.child_key
    try:
        coordinator.begin_entry(key, activation=handle, now=110.0)
        coordinator.resume_entry(key, activation=handle, now=111.0)
        pending = coordinator.prepare_l2(key, activation=handle, now=112.0)
        coordinator.accept_l2(key, activation=handle, now=113.0, output={
            "interpreted_summary": "A request for an explanation.",
            "interpretation_type": "dialogue", "salience_score": 0.5,
            "ambiguity_level": "low", "risk_level": "low", "opportunity_level": "low",
        })
        coordinator.freeze_l2(key, activation=handle, now=114.0)
        owner = coordinator.attention_owner
        owner.resource_policy = owner.resource_policy.model_copy(update={"policy_revision": "trial:v2"})
        writes = admissions.store._connection.total_changes

        with pytest.raises(ValueError, match="attention_policy_revision_stale"):
            coordinator.validate_l2_attention_pending(pending, now=115.0)
        with pytest.raises(ValueError, match="attention_policy_revision_stale"):
            coordinator.resume_l2(key, activation=handle, now=115.0)

        assert admissions.store._connection.total_changes == writes
        assert admissions.store.read_receipt("char_a", kind="cognition_stage", key=key + "/l2/effects") is None
    finally:
        rt.close()


def test_durable_l2_cannot_open_provider_stage_when_attention_slots_are_full(tmp_path):
    rt, admissions, coordinator, child, handle = setup(tmp_path, trial_attention=True)
    try:
        owner = coordinator.attention_owner
        for suffix in ("a", "b"):
            owner.admit(actor_id="char_a", job_id=f"other:{suffix}", source_ref=f"source:{suffix}",
                        task_class="deep_reasoning", profile_revision="profile:trial",
                        policy_revision="trial:v1", priority="normal", effort="high",
                        now=109.0, expires_at=120.0)
        key = child.child_key
        coordinator.begin_entry(key, activation=handle, now=110.0)
        ready = coordinator.resume_entry(key, activation=handle, now=111.0)
        before = rt._session_store.event_count("char_a")
        with pytest.raises(ValueError, match="attention_concurrent_task_limit"):
            coordinator.prepare_l2(key, activation=handle, now=112.0)
        assert admissions.read_progress(key) == ready
        assert rt._session_store.event_count("char_a") == before
        assert owner.read_reservation("char_a", key + "/l2") is None
    finally:
        rt.close()


def test_large_frozen_context_is_stored_once_and_reopened_without_expanding_progress(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    original = rt._freeze_siming_l2_request
    captured = {}
    def freeze(actor, frame):
        request, context = original(actor, frame)
        context['diagnostic_history'] = [{'ordinal': i, 'text': '完整冻结内容' * 80} for i in range(1200)]
        captured.update(context)
        return request, context
    monkeypatch.setattr(rt, '_freeze_siming_l2_request', freeze)
    pending = coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    assert len(pending.model_dump_json().encode()) < 100_000
    assert rt._cognition_frame_value(pending.frame, 'context') == captured
    assert 'context' not in pending.frame
    assert len(rt._session_store.list_receipts('char_a', 'cognition_frame')) == 1
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    monkeypatch.setattr(rt, '_freeze_siming_l2_request', lambda *_: pytest.fail('must use the frozen context'))
    restored = coordinator.prepare_l2(child.child_key, activation=handle, now=113.)
    assert restored == pending
    assert rt._cognition_frame_value(restored.frame, 'context') == captured
    rt.close()


@pytest.mark.parametrize('reopen', [False, True])
def test_entry_commit_and_reopen_preserve_original_prefix_and_frozen_after(tmp_path, monkeypatch, reopen):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    expected = rt._plan_siming_entry(child.payload)
    started = coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    assert started.status == 'commit_started'
    assert rt.get_session_timeline('char_a') == []
    original = admissions.advance_progress
    def fail_ready(**kwargs):
        if kwargs['status'] == 'stage_ready':
            raise OSError('after effect before progress')
        return original(**kwargs)
    monkeypatch.setattr(admissions, 'advance_progress', fail_ready)
    with pytest.raises(OSError, match='after effect'):
        coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    saved = rt.get_session_timeline('char_a')
    assert [{key: row[key] for key in ('event_type', 'producer_ts', 'payload')} for row in saved] == expected['events']
    if reopen:
        rt.close()
        rt, admissions, coordinator, child, handle = setup(tmp_path)
    else:
        monkeypatch.setattr(admissions, 'advance_progress', original)
    monkeypatch.setattr(rt, '_plan_siming_entry', lambda *_: pytest.fail('must not replan'))
    monkeypatch.setattr(rt._l1, 'apply_siming_output', lambda *_: pytest.fail('must not replay perception'))
    ready = coordinator.resume_entry(child.child_key, activation=handle, now=112.)
    assert ready.status == 'stage_ready' and ready.frame == started.plan['after']
    assert rt.get_session_timeline('char_a') == saved
    assert rt.get_private_snapshot('char_a').model_dump(mode='json') == expected['after']['private_snapshot']
    assert rt._supervision_states['char_a'].model_dump(mode='json') == expected['after']['supervision_state']
    assert rt._wake_up_signals['char_a'] == expected['after']['wake_up']
    assert len(rt.get_unresolved_tensions('char_a')) == 1
    writes = rt._session_store._connection.total_changes
    assert coordinator.resume_entry(child.child_key, activation=handle, now=113.) == ready
    assert rt._session_store._connection.total_changes == writes
    rt.close()


def test_entry_requires_current_activation_and_source_before_any_stage_write(tmp_path):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    writes = rt._session_store._connection.total_changes
    with pytest.raises(ValueError, match='activation_invalid'):
        coordinator.begin_entry(child.child_key, activation=None, now=110.)
    assert admissions.read_progress(child.child_key) is None
    admissions._validate_source = lambda _: (_ for _ in ()).throw(ValueError('source_revoked'))
    with pytest.raises(ValueError, match='source_revoked'):
        coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    assert rt._session_store._connection.total_changes == writes
    rt.close()

@pytest.mark.parametrize('failure', ['expired', 'source', 'revision'])
def test_entry_resume_rejects_new_effects_on_expiry_revocation_or_original_cas_conflict(tmp_path, failure):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    if failure == 'source':
        admissions._validate_source = lambda _: (_ for _ in ()).throw(ValueError('source_revoked'))
    if failure == 'revision':
        rt._append_session_event('char_a', 'external_observation', 301, {'summary': 'later fact'})
    before = rt.get_session_timeline('char_a')
    pin = rt._capture_cognition_pin('char_a')
    with pytest.raises(ValueError):
        coordinator.resume_entry(child.child_key, activation=handle, now=201. if failure == 'expired' else 111.)
    assert rt.get_session_timeline('char_a') == before
    assert rt._capture_cognition_pin('char_a') == pin
    assert admissions.read_progress(child.child_key).status == 'commit_started'
    rt.close()


def test_entry_existing_effect_cannot_install_old_after_over_later_session_head(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    started = coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    plan = started.plan
    rt._session_store.commit_cognition_stage(actor_id='char_a', key=f'{child.child_key}/entry',
        expected_revision=plan['expected_revision'], events=plan['events'], before=plan['before'], after=plan['after'])
    rt._finish_session_projections('char_a')
    rt._append_session_event('char_a', 'external_observation', 301, {'summary': 'later fact'})
    monkeypatch.setattr(rt, '_install_cognition_entry_after', lambda *_: pytest.fail('must not rewind after state'))
    with pytest.raises(ValueError, match='cognition_stage_head_changed'):
        coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    rt.close()

@pytest.mark.parametrize('effect_exists', [False, True])
def test_entry_never_overwrites_background_change_even_with_original_effect_receipt(tmp_path, effect_exists):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    started = coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    if effect_exists:
        plan = started.plan
        rt._session_store.commit_cognition_stage(actor_id='char_a', key=f'{child.child_key}/entry',
            expected_revision=plan['expected_revision'], events=plan['events'], before=plan['before'], after=plan['after'])
        rt._finish_session_projections('char_a')
    rt.set_background_mode('char_a', 'off')
    assert rt.activation_is_current(handle.lock_ref, handle.token)
    before = rt.get_session_timeline('char_a')
    with pytest.raises(ValueError, match='cognition_entry_stale_pin'):
        coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    assert rt.get_background_mode('char_a') == 'off'
    assert rt.get_session_timeline('char_a') == before
    rt.close()


def test_second_entry_restores_frozen_after_from_original_stage_receipt_on_startup(tmp_path, monkeypatch):
    rt, admissions, coordinator, first, handle = setup(tmp_path)
    coordinator.begin_entry(first.child_key, activation=handle, now=110.)
    coordinator.resume_entry(first.child_key, activation=handle, now=111.)
    payload = dict(first.payload, delivery_id='second:delivery', message_id='second:message', producer_ts=301)
    second = admissions.admit(**{**request(), 'source_kind': 'ingest_siming_output', 'payload': payload,
        'delivery_id': payload['delivery_id'], 'producer_ts': 301})
    started = coordinator.begin_entry(second.child_key, activation=handle, now=112.)
    original = admissions.advance_progress
    def fail_ready(**kwargs):
        if kwargs['status'] == 'stage_ready':
            raise OSError('second entry after effect')
        return original(**kwargs)
    monkeypatch.setattr(admissions, 'advance_progress', fail_ready)
    with pytest.raises(OSError, match='second entry'):
        coordinator.resume_entry(second.child_key, activation=handle, now=113.)
    events = rt.get_session_timeline('char_a')
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    ready = coordinator.resume_entry(second.child_key, activation=handle, now=114.)
    assert ready.frame == started.plan['after'] and ready.status == 'stage_ready'
    assert rt.get_session_timeline('char_a') == events
    assert rt.get_private_snapshot('char_a').model_dump(mode='json') == started.plan['after']['entry_after']['private_snapshot']
    rt.close()


def test_live_missing_l1_is_not_treated_as_startup_restore_permission(tmp_path):
    rt, admissions, coordinator, first, handle = setup(tmp_path)
    coordinator.begin_entry(first.child_key, activation=handle, now=110.)
    coordinator.resume_entry(first.child_key, activation=handle, now=111.)
    payload = dict(first.payload, delivery_id='second:delivery', message_id='second:message', producer_ts=301)
    second = admissions.admit(**{**request(), 'source_kind': 'ingest_siming_output', 'payload': payload,
        'delivery_id': payload['delivery_id'], 'producer_ts': 301})
    started = coordinator.begin_entry(second.child_key, activation=handle, now=112.)
    plan = started.plan
    rt._session_store.commit_cognition_stage(actor_id='char_a', key=f'{second.child_key}/entry',
        expected_revision=plan['expected_revision'], events=plan['events'], before=plan['before'], after=plan['after'])
    rt._finish_session_projections('char_a')
    rt._l1._snapshots.pop('char_a')
    with pytest.raises(ValueError, match='cognition_entry_stale_pin'):
        coordinator.resume_entry(second.child_key, activation=handle, now=113.)
    assert rt.get_private_snapshot('char_a') is None
    rt.close()


def test_l2_request_is_durable_before_dispatch_and_reopens_without_repreparing(tmp_path, monkeypatch):
    import json
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    pending = coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    assert pending.stage == 'l2' and pending.status == 'provider_pending'
    log = rt.get_session_timeline('char_a')[-1]
    assert log['event_type'] == 'l2_reasoning_request' and log['payload'] == json.loads(pending.request_json)
    saved = rt.get_session_timeline('char_a')
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    monkeypatch.setattr(rt._l2, 'prepare_siming_output', lambda *_args, **_kwargs: pytest.fail('must not prepare frozen request again'))
    again = coordinator.prepare_l2(child.child_key, activation=handle, now=113.)
    assert again == pending and rt.get_session_timeline('char_a') == saved
    accepted = coordinator.accept_l2(child.child_key, activation=handle, now=114., output={'interpretation_type': 'observation'})
    assert accepted.status == 'result_ready'
    assert accepted.request_json == pending.request_json
    writes = rt._session_store._connection.total_changes
    assert coordinator.accept_l2(child.child_key, activation=handle, now=115., output={'interpretation_type': 'observation'}) == accepted
    assert rt._session_store._connection.total_changes == writes
    rt.close()


def test_l2_request_and_pending_rollback_allow_retry_without_partial_log(tmp_path):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    ready = coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    before = rt.get_session_timeline('char_a')
    rt._session_store._connection.execute("CREATE TRIGGER reject_pending BEFORE UPDATE ON character_session_cognition_heads BEGIN SELECT RAISE(ABORT,'provider_pending_failure'); END")
    with pytest.raises(Exception, match='provider_pending_failure'):
        coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    assert rt.get_session_timeline('char_a') == before
    assert admissions.read_progress(child.child_key) == ready
    assert rt._session_store.read_receipt('char_a', kind='cognition_stage', key=f'{child.child_key}/l2/request') is None
    assert rt._session_store.list_receipts('char_a', 'cognition_frame') == {}
    rt._session_store._connection.execute('DROP TRIGGER reject_pending')
    pending = coordinator.prepare_l2(child.child_key, activation=handle, now=113.)
    assert pending.status == 'provider_pending' and len(rt.get_session_timeline('char_a')) == len(before) + 1
    rt.close()


@pytest.mark.parametrize('changed_actor', ['char_a', 'char_b'])
def test_l2_completion_keeps_actor_local_strict_pins(tmp_path, changed_actor):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    pending = coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    rt.set_background_mode(changed_actor, 'off')
    writes = rt._session_store._connection.total_changes
    if changed_actor == 'char_a':
        with pytest.raises(ValueError, match='cognition_provider_stale_pin'):
            coordinator.accept_l2(child.child_key, activation=handle, now=113., output={})
        assert admissions.read_progress(child.child_key) == pending
        assert rt._session_store._connection.total_changes == writes
    else:
        assert coordinator.accept_l2(child.child_key, activation=handle, now=113., output={}).status == 'result_ready'
    rt.close()


def test_durable_siming_entry_preserves_degraded_cadence_without_starting_l2(tmp_path):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    rt.set_runtime_cadence_policy(degraded_mode=True, cognition_interval_ms=1000)
    rt._last_cognition_tick_ms['char_a'] = 300
    payload = dict(child.payload, delivery_id='deferred:delivery', producer_ts=301, salience_boost=0.)
    child = admissions.admit(**{**request(), 'source_kind': 'ingest_siming_output', 'payload': payload,
        'delivery_id': payload['delivery_id'], 'producer_ts': 301})
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    completed = coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    assert completed.status == 'completed' and completed.frame['cadence']['deferred'] is True
    assert rt._last_cognition_tick_ms['char_a'] == 300
    assert all(row['event_type'] != 'l2_reasoning_request' for row in rt.get_session_timeline('char_a'))
    from test_cognition_completion_revision import runtime
    sync = runtime()
    sync.set_runtime_cadence_policy(degraded_mode=True, cognition_interval_ms=1000)
    sync._last_cognition_tick_ms['char_a'] = 300
    advance = sync.prepare_cognition_job(source_kind='ingest_siming_output', payload=payload)
    assert advance.status == 'completed' and advance.result == []
    assert [row['event_type'] for row in sync.get_session_timeline('char_a')] == [row['event_type'] for row in rt.get_session_timeline('char_a')]
    sync.close()
    rt.close()


def test_l2_effect_plan_and_apply_reopen_without_repeating_cognition_events(tmp_path, monkeypatch):
    from test_character_agent_cognition_writeback import _PositiveAffectStubL2
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    coordinator.accept_l2(child.child_key, activation=handle, now=113., output={})
    interpretation = _PositiveAffectStubL2().map_reasoning_output(actor_id='char_a', output={})
    monkeypatch.setattr(rt._l2, 'map_reasoning_output', lambda **_: interpretation)
    before = rt.get_session_timeline('char_a')
    planned = coordinator.freeze_l2(child.child_key, activation=handle, now=114.)
    assert planned.status == 'commit_started' and rt.get_session_timeline('char_a') == before
    assert [event['event_type'] for event in planned.plan['events']] == [
        'knowledge_belief_event', 'social_cognition_event', 'higher_order_belief_event',
        'dynamic_state_event', 'character_interpretation_event']
    original = admissions.advance_progress
    def fail_ready(**kwargs):
        if kwargs['stage'] == 'l2' and kwargs['status'] == 'stage_ready':
            raise OSError('after cognition effect')
        return original(**kwargs)
    monkeypatch.setattr(admissions, 'advance_progress', fail_ready)
    with pytest.raises(OSError, match='after cognition effect'):
        coordinator.resume_l2(child.child_key, activation=handle, now=115.)
    assert rt.get_dynamic_state_record('char_a').storage_dump()['affect_state']['trust'] == .6
    saved = rt.get_session_timeline('char_a')
    assert len(saved) == len(before) + 5
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    monkeypatch.setattr(rt._l2, 'map_reasoning_output', lambda **_: pytest.fail('must not remap accepted result'))
    ready = coordinator.resume_l2(child.child_key, activation=handle, now=116.)
    assert ready.status == 'stage_ready' and ready.frame == planned.plan['after']
    assert rt.get_session_timeline('char_a') == saved
    assert rt.get_dynamic_state_record('char_a').storage_dump()['affect_state']['trust'] == .6
    assert rt.get_goal_state_history('char_a') == []
    rt.close()


def test_l3_request_preserves_initial_context_and_reopens_without_prepare(tmp_path, monkeypatch):
    from app.character_agent.planning.l3_planner import PreparedCharacterIntentPlan
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    l2 = coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    output = rt._l2._gateway.complete_prepared_request(l2.request_json.encode())
    coordinator.accept_l2(child.child_key, activation=handle, now=113., output=output)
    coordinator.freeze_l2(child.child_key, activation=handle, now=114.)
    ready = coordinator.resume_l2(child.child_key, activation=handle, now=115.)
    saved = rt.get_session_timeline('char_a')
    pending = coordinator.prepare_l3(child.child_key, activation=handle, now=116.)
    prepared = PreparedCharacterIntentPlan.from_json_value(rt._cognition_frame_value(pending.frame, 'l3_prepared'))
    assert prepared.request_json.decode() == pending.request_json
    assert pending.frame['context_ref'] == ready.frame['context_ref']
    assert rt._l3._consumed_behavior_policy_ids == set()
    assert rt.get_session_timeline('char_a') == saved
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    monkeypatch.setattr(rt._l3, 'prepare_intent_plan', lambda **_: pytest.fail('must not prepare L3 again'))
    assert coordinator.prepare_l3(child.child_key, activation=handle, now=117.) == pending
    assert rt.get_session_timeline('char_a') == saved
    rt.close()


def test_l3_pending_rejects_consumed_original_policy(tmp_path, monkeypatch):
    from app.character_agent.planning.l3_planner import PreparedCharacterIntentPlan
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    rt._session_append_event(actor_id='char_a', event_type='character_policy_candidate_event', producer_ts=1,
        payload={'status': 'candidate_only', 'candidate_id': 'pending-policy',
            'policy_type': 'recovery_policy', 'failed_intent': 'approach'})
    # 使用原完整 memory API 的真实候选，固定在 L2 初始 context 内进入 L3。
    monkeypatch.setattr(rt, 'get_memory_record_bundle', rt.get_memory_bundle)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    l2 = coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    coordinator.accept_l2(child.child_key, activation=handle, now=113.,
        output=rt._l2._gateway.complete_prepared_request(l2.request_json.encode()))
    coordinator.freeze_l2(child.child_key, activation=handle, now=114.)
    coordinator.resume_l2(child.child_key, activation=handle, now=115.)
    pending = coordinator.prepare_l3(child.child_key, activation=handle, now=116.)
    prepared = PreparedCharacterIntentPlan.from_json_value(rt._cognition_frame_value(pending.frame, 'l3_prepared'))
    assert prepared.behavior_policy['candidate_id'] == 'pending-policy'
    rt._l3.finish_intent_plan(prepared, rt._l3._gateway.complete_prepared_request(prepared.request_json))
    writes = rt._session_store._connection.total_changes
    with pytest.raises(ValueError, match='cognition_provider_stale_pin'):
        coordinator.prepare_l3(child.child_key, activation=handle, now=117.)
    assert rt._session_store._connection.total_changes == writes
    assert admissions.read_progress(child.child_key) == pending
    rt.close()


@pytest.mark.parametrize('with_policy', [False, True])
def test_l3_goal_plan_applies_once_after_reopen(tmp_path, monkeypatch, with_policy):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    if with_policy:
        rt._session_append_event(actor_id='char_a', event_type='character_policy_candidate_event', producer_ts=1,
            payload={'status': 'candidate_only', 'candidate_id': 'committed-policy',
                'policy_type': 'recovery_policy', 'failed_intent': 'approach'})
        monkeypatch.setattr(rt, 'get_memory_record_bundle', rt.get_memory_bundle)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    l2 = coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    coordinator.accept_l2(child.child_key, activation=handle, now=113.,
        output=rt._l2._gateway.complete_prepared_request(l2.request_json.encode()))
    coordinator.freeze_l2(child.child_key, activation=handle, now=114.)
    coordinator.resume_l2(child.child_key, activation=handle, now=115.)
    l3 = coordinator.prepare_l3(child.child_key, activation=handle, now=116.)
    coordinator.accept_l3(child.child_key, activation=handle, now=117.,
        output=rt._l3._gateway.complete_prepared_request(l3.request_json.encode()))
    before = rt.get_session_timeline('char_a')
    planned = coordinator.freeze_l3(child.child_key, activation=handle, now=118.)
    assert rt.get_session_timeline('char_a') == before
    assert [row['event_type'] for row in planned.plan['events']] == ['goal_state_event']
    assert rt._l3._consumed_behavior_policy_ids == set()
    original = admissions.advance_progress
    def fail_ready(**kwargs):
        if kwargs['stage'] == 'l3' and kwargs['status'] == 'stage_ready':
            raise OSError('after goal effect')
        return original(**kwargs)
    monkeypatch.setattr(admissions, 'advance_progress', fail_ready)
    with pytest.raises(OSError, match='after goal effect'):
        coordinator.resume_l3(child.child_key, activation=handle, now=119.)
    saved = rt.get_session_timeline('char_a')
    goal = rt.get_goal_state('char_a')
    assert len(saved) == len(before) + 1 and len(rt.get_goal_state_history('char_a')) == 1
    assert rt._l3._consumed_behavior_policy_ids == ({'committed-policy'} if with_policy else set())
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    assert rt._l3._consumed_behavior_policy_ids == ({'committed-policy'} if with_policy else set())
    monkeypatch.setattr(rt._l3, 'plan_intent_completion', lambda *_: pytest.fail('must not replan accepted L3'))
    ready = coordinator.resume_l3(child.child_key, activation=handle, now=120.)
    assert ready.status == 'stage_ready' and ready.frame == planned.plan['after']
    assert rt.get_session_timeline('char_a') == saved and rt.get_goal_state('char_a') == goal
    assert len(rt.get_goal_state_history('char_a')) == 1
    rt.close()


@pytest.mark.parametrize('with_policy', [False, True])
def test_assisted_persists_third_model_request_and_original_suggestion(tmp_path, monkeypatch, with_policy):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    rt.set_control_mode('char_a', 'player_priority_assisted')
    if with_policy:
        rt._session_append_event(actor_id='char_a', event_type='character_policy_candidate_event', producer_ts=1,
            payload={'status': 'candidate_only', 'candidate_id': 'assisted-policy',
                'policy_type': 'recovery_policy', 'failed_intent': 'approach'})
        monkeypatch.setattr(rt, 'get_memory_record_bundle', rt.get_memory_bundle)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    calls = []
    for stage in ('l2', 'l3'):
        pending = getattr(coordinator, 'prepare_'+stage)(child.child_key, activation=handle, now=112.)
        output = rt._l2._gateway.complete_prepared_request(pending.request_json.encode())
        if stage == 'l3':
            # 本例验证成功模型的第三请求；本地gateway默认floor应走单独降级用例。
            output['planning_status'] = 'model'
        calls.append(stage)
        getattr(coordinator, 'accept_'+stage)(child.child_key, activation=handle, now=113., output=output)
        getattr(coordinator, 'freeze_'+stage)(child.child_key, activation=handle, now=114.)
        getattr(coordinator, 'resume_'+stage)(child.child_key, activation=handle, now=115.)
    pending = coordinator.prepare_suggestion(child.child_key, activation=handle, now=116.)
    assert pending.stage == 'suggestion' and pending.status == 'provider_pending'
    assert pending.frame['context_ref']['origin_stage'] == 'l2'
    assert pending.frame['l3_prepared_ref']['origin_stage'] == 'suggestion'
    assert pending.frame['suggestion_context_ref']['origin_stage'] == 'suggestion'
    assert len(rt._session_store.list_receipts('char_a', 'cognition_frame')) == 4
    saved = rt.get_session_timeline('char_a')
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    rt.set_control_mode('char_a', 'player_priority_assisted')
    monkeypatch.setattr(rt._l3, 'prepare_intent_plan', lambda **_: pytest.fail('must not prepare third request again'))
    assert coordinator.prepare_suggestion(child.child_key, activation=handle, now=117.) == pending
    assert rt.get_session_timeline('char_a') == saved
    output = rt._l3._gateway.complete_prepared_request(pending.request_json.encode())
    calls.append('suggestion')
    coordinator.accept_suggestion(child.child_key, activation=handle, now=118., output=output)
    planned = coordinator.freeze_suggestion(child.child_key, activation=handle, now=119.)
    assert rt.get_session_timeline('char_a') == saved
    assert [row['event_type'] for row in planned.plan['events']] == ['character_agent_suggestion_packet']
    completed = coordinator.resume_suggestion(child.child_key, activation=handle, now=120.)
    assert completed.status == 'completed' and calls == ['l2', 'l3', 'suggestion']
    assert rt.get_session_timeline('char_a')[-1]['payload'] == completed.frame['suggestion']
    assert completed.frame['commands'] == [] and admissions.list_pending() == ()
    writes = rt._session_store._connection.total_changes
    assert coordinator.resume_suggestion(child.child_key, activation=handle, now=121.) == completed
    assert rt._session_store._connection.total_changes == writes
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    assert rt._l3._consumed_behavior_policy_ids == ({'assisted-policy'} if with_policy else set())
    assert rt.get_session_timeline('char_a')[-1]['payload'] == completed.frame['suggestion']
    rt.close()

@pytest.mark.parametrize('stale_actor_pin', [False, True])
def test_suggestion_acceptance_revalidates_original_l3_and_l4_without_executing(
        tmp_path, monkeypatch, stale_actor_pin):
    from types import SimpleNamespace

    from app import main
    from app.models.character_agent_runtime import CharacterSuggestionPacket
    from app.services.websocket_session_auth_service import WebSocketConnectionContext
    from app.ws_protocol import Envelope

    rt, admissions, coordinator, child, handle = setup(tmp_path)
    rt.set_control_mode('char_a', 'player_priority_assisted')
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    for stage in ('l2', 'l3'):
        pending = getattr(coordinator, 'prepare_'+stage)(child.child_key, activation=handle, now=112.)
        output = rt._l2._gateway.complete_prepared_request(pending.request_json.encode())
        if stage == 'l3':
            output['planning_status'] = 'model'
        getattr(coordinator, 'accept_'+stage)(child.child_key, activation=handle, now=113., output=output)
        getattr(coordinator, 'freeze_'+stage)(child.child_key, activation=handle, now=114.)
        getattr(coordinator, 'resume_'+stage)(child.child_key, activation=handle, now=115.)

    pending = coordinator.prepare_suggestion(child.child_key, activation=handle, now=116.)
    output = rt._l3._gateway.complete_prepared_request(pending.request_json.encode())
    coordinator.accept_suggestion(child.child_key, activation=handle, now=117., output=output)
    original_suggestion_from_plan = rt._suggestion_from_plan

    def suggestion_with_explicit_test_expiry(*args, **kwargs):
        packet = original_suggestion_from_plan(*args, **kwargs)
        return packet.model_copy(update={'expires_at_server_epoch_s': 200})

    monkeypatch.setattr(rt, '_suggestion_from_plan', suggestion_with_explicit_test_expiry)
    coordinator.freeze_suggestion(child.child_key, activation=handle, now=118.)
    completed = coordinator.resume_suggestion(child.child_key, activation=handle, now=119.)
    packet = CharacterSuggestionPacket.model_validate(completed.frame['suggestion'])
    monkeypatch.setattr(main, 'character_agent_runtime', rt, raising=False)
    monkeypatch.setattr(
        main, '_character_cognition_driver', SimpleNamespace(coordinator=coordinator), raising=False,
    )
    if stale_actor_pin:
        rt.set_background_mode('char_a', 'off')
    before = rt.get_session_timeline('char_a')

    response = main._handle_envelope(
        Envelope(message_type='character_agent_suggestion_decision', payload={
            'actor_id': 'char_a',
            'suggestion_ref': packet.suggestion_ref,
            'decision': 'accepted',
            'request_id': 'request:accept-1',
            'candidate_id': packet.candidate_id,
        }),
        connection_context=WebSocketConnectionContext(
            remote_host='127.0.0.1', observed_at=150, connection_ref='direct_handler',
        ),
    )

    receipt = response[0]['payload']['receipt']
    assert response[0]['payload']['recorded'] is True, response[0]['payload']
    if stale_actor_pin:
        assert receipt['status'] == 'superseded'
        assert receipt['reason'] == 'suggestion_revision_stale'
    else:
        assert receipt['status'] == 'accepted'
        assert receipt['l3_revalidated'] is True
        assert receipt['l4_revalidated'] is True
        assert receipt['revalidated_candidate_digest'] == packet.candidate_digest
        assert receipt['revalidated_candidate_revision_pins'] == packet.candidate_revision_pins
        assert receipt['execution_contract_digest']
    timeline = rt.get_session_timeline('char_a')
    assert len(timeline) == len(before) + 1
    assert timeline[-1]['event_type'] == 'character_agent_suggestion_lifecycle'
    assert not any(row['event_type'] in {
        'character_agent_execution_request', 'dynamic_state_event', 'character_agent_dialogue_response',
    } for row in timeline[len(before):])
    assert admissions.read_progress(child.child_key).status == 'completed'
    rt.close()

def test_auto_execution_plan_matches_original_without_writes(tmp_path):
    from app.models.character_agent_runtime import CharacterInterpretation
    from app.models.character_agent_runtime import CharacterIntentDecision
    from app.character_agent.models.private_world_snapshot import CharacterPrivateWorldSnapshot
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    for stage in ('l2', 'l3'):
        pending = getattr(coordinator, 'prepare_'+stage)(child.child_key, activation=handle, now=112.)
        output = rt._l2._gateway.complete_prepared_request(pending.request_json.encode())
        getattr(coordinator, 'accept_'+stage)(child.child_key, activation=handle, now=113., output=output)
        getattr(coordinator, 'freeze_'+stage)(child.child_key, activation=handle, now=114.)
        ready = getattr(coordinator, 'resume_'+stage)(child.child_key, activation=handle, now=115.)
    before = rt._capture_cognition_pin('char_a')
    writes = rt._session_store._connection.total_changes
    planned = rt._plan_execution_effects(ready.frame)
    assert rt._capture_cognition_pin('char_a') == before
    assert rt._session_store._connection.total_changes == writes
    payload = ready.frame['normalized_payload']
    actual = rt._record_execution_plan('char_a', child.producer_ts,
        CharacterPrivateWorldSnapshot.model_validate(ready.frame['entry_after']['private_snapshot']),
        CharacterInterpretation.model_validate(ready.frame['interpretation']),
        CharacterIntentDecision.model_validate(ready.frame['decision']),
        causation_id=str(payload.get('causation_id', '') or ''),
        correlation_id=str(payload.get('correlation_id', '') or ''))
    # Durable children now carry canonical turn identity and the authoritative
    # execution contract.  The direct compatibility projection intentionally
    # keeps those fields out, so compare the shared planning payload and verify
    # the durable-only contract separately.
    durable_only_keys = {
        'turn_id', 'causation_id', 'correlation_id',
        'authority_request_ref', 'execution_contract',
    }
    durable_projection = {
        key: value for key, value in planned['execution_plan'].items()
        if key not in durable_only_keys
    }
    assert durable_projection == actual
    durable_plan = planned['execution_plan']
    assert durable_plan['turn_id'] == 'turn:char_a:siming:300'
    assert durable_plan['authority_request_ref'] == 'authority-request:turn:char_a:siming:300'
    assert durable_plan['execution_contract']['actor_ref'] == 'character:char_a'
    assert planned['continuity'] == rt.get_runtime_continuity_state('char_a')
    assert planned['commands'] == [item.model_dump(mode='json') for item in rt.filter_commands_for_actor(
        'char_a', rt._l4.build_commands_from_execution_plan(durable_plan))]
    durable_event = planned['events'][0]
    stored_event = rt.get_session_timeline('char_a')[-1]
    assert {key: durable_event[key] for key in ('event_type', 'producer_ts')} == {
        key: stored_event[key] for key in ('event_type', 'producer_ts')}
    durable_event_payload = {
        key: value for key, value in durable_event['payload'].items()
        if key not in durable_only_keys and key != 'presentation_plan'
    }
    stored_event_payload = {
        key: value for key, value in stored_event['payload'].items()
        if key != 'presentation_plan'
    }
    assert durable_event_payload == stored_event_payload
    rt.close()


def test_composite_execution_without_live_capability_projection_is_zero_write(tmp_path):
    from time import time
    from test_composite_action_plan import _plan
    from app.models.character_agent_runtime import CharacterInterpretation, CharacterIntentDecision
    from app.character_agent.models.private_world_snapshot import CharacterPrivateWorldSnapshot

    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    snapshot = CharacterPrivateWorldSnapshot(
        actor_id="char_a", room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus",
        producer_ts=100, updated_at=100,
    )
    interpretation = CharacterInterpretation(
        actor_id="char_a", interpreted_summary="protect the player", interpretation_type="social_signal",
        salience_score=0.8, ambiguity_level="low", risk_level="low", opportunity_level="medium",
    )
    decision = CharacterIntentDecision(
        actor_id="char_a", selected_intent="self_protect", persona_passed=True,
        logic_passed=True, gain_loss_passed=True, rationale="use the reviewed proposal",
        deep_action_proposal_ref="deep-job:action",
        deep_action_proposal_expires_at=time() + 60,
        deep_base_candidate_id="self_protect",
        composite_action_plan=_plan(),
    )
    before = runtime._session_store.event_count("char_a")

    plan = runtime._record_execution_plan(
        "char_a", 100, snapshot, interpretation, decision,
    )

    assert plan["execution_status"] == "admission_rejected"
    assert plan["execution_rejection_reason"] == "deep_composite_capability_snapshot_unavailable"
    assert runtime._session_store.event_count("char_a") == before
    runtime.close()


def test_l3_request_consumes_valid_deep_composite_from_original_receipt(tmp_path, monkeypatch):
    import hashlib
    from app.character_agent.models.cognition_proposal import CognitionProposal
    from app.character_agent.models.deep_cognition import (
        DeepActionProposal,
        DeepCognitionProposal,
        DeepHypothesisComparison,
    )
    from app.character_agent.models.goal_runtime import CharacterActiveGoalFrame
    from app.character_agent.models.private_world_snapshot import CharacterPrivateWorldSnapshot
    from app.models.character_agent_runtime import CharacterInterpretation

    runtime = CharacterAgentRuntime(storage_root=tmp_path)
    actor_id = "char_a"
    interpretation = CharacterInterpretation(
        actor_id=actor_id, interpreted_summary="protect the player", interpretation_type="social_signal",
        salience_score=0.8, ambiguity_level="low", risk_level="low", opportunity_level="medium",
    )
    read_set = dict(runtime._capture_cognition_pin(actor_id))
    digest = hashlib.sha256(json.dumps(read_set, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    from test_composite_action_plan import _plan
    plan = _plan().model_copy(update={"actor_id": actor_id})
    deep_proposal = DeepCognitionProposal(
        proposal_id="proposal:deep:1", job_id="job:deep:1", actor_id=actor_id,
        source_refs=("event:1",), base_read_set=read_set, read_set_digest=digest,
        evidence_refs=("event:1",), hypothesis_comparison=(DeepHypothesisComparison(
            hypothesis="The current situation calls for protection.",
            supporting_evidence_refs=("event:1",), disposition="retain",
        ),), subjective_assessments=(),
        interpretation=interpretation, active_goal_frame=CharacterActiveGoalFrame(primary_goal="protect"),
        strategy_reassessment="retain the current strategy",
        action_proposals=(DeepActionProposal(
            proposal_id="action:1", semantic_action="self_protect",
            capability_refs=tuple(step.capability_ref for step in plan.steps),
            step_refs=tuple(step.step_id for step in plan.steps), evidence_refs=("event:1",),
            composite_plan=plan,
        ),),
    )
    identity = CognitionProposal(
        proposal_id=deep_proposal.proposal_id, actor_id=actor_id, source_refs=("event:1",),
        producer="deep_model", task_class="deep_reasoning", base_read_set=read_set,
        read_set_digest=digest, created_at=1.0, expires_at=9_999_999_999.0,
        interpretation=interpretation.model_dump(mode="json"),
    )
    runtime._session_store.save_receipt(actor_id, kind="cognition_deep_proposal", key="job:deep:1", receipt={
        "proposal": identity.model_dump(mode="json"),
        "deep_proposal": deep_proposal.model_dump(mode="json"),
    })
    stale_read_set = {**read_set, "timeline": "stale"}
    stale_digest = hashlib.sha256(
        json.dumps(stale_read_set, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    stale_identity = identity.model_copy(update={
        "proposal_id": "proposal:deep:stale",
        "base_read_set": stale_read_set,
        "read_set_digest": stale_digest,
    })
    stale_proposal = deep_proposal.model_copy(update={
        "proposal_id": "proposal:deep:stale",
        "job_id": "job:deep:stale",
        "base_read_set": stale_read_set,
        "read_set_digest": stale_digest,
    })
    runtime._session_store.save_receipt(
        actor_id, kind="cognition_deep_proposal", key="job:deep:stale", receipt={
            "proposal": stale_identity.model_dump(mode="json"),
            "deep_proposal": stale_proposal.model_dump(mode="json"),
        },
    )
    captured = {}
    monkeypatch.setattr(runtime._l3, "prepare_intent_plan", lambda **kwargs: captured.update(kwargs))
    snapshot = CharacterPrivateWorldSnapshot(
        actor_id=actor_id, room_id="room_demo", scene_id="scene_demo", zone_id="zone_focus",
        producer_ts=100, updated_at=100,
    )
    context = {
        "memory_bundle": {}, "working_memory_state": {}, "current_goal_state": {},
        "goal_state_history": [], "supervision_state": {}, "unresolved_tensions": [],
        "background_agenda_state": [],
    }

    runtime._prepare_siming_l3_request(actor_id, snapshot, interpretation, context)

    assert captured["deep_action_proposals"][0]["proposal_ref"] == "job:deep:1"
    assert len(captured["deep_action_proposals"]) == 1
    assert captured["deep_action_proposals"][0]["action_proposal"]["composite_plan"] == plan.model_dump(mode="json")
    mismatched_proposal = deep_proposal.model_copy(update={"job_id": "job:deep:1"})
    runtime._session_store.save_receipt(
        actor_id, kind="cognition_deep_proposal", key="job:receipt-other", receipt={
            "proposal": identity.model_dump(mode="json"),
            "deep_proposal": mismatched_proposal.model_dump(mode="json"),
        },
    )
    with pytest.raises(ValueError, match="deep_proposal_receipt_identity_mismatch"):
        runtime._prepare_siming_l3_request(actor_id, snapshot, interpretation, context)
    runtime.close()


def test_durable_composite_execution_freezes_plan_through_original_l4_owner(tmp_path):
    from time import time
    from unittest.mock import patch
    from test_composite_action_plan import _plan, _projection
    from app.models.character_agent_runtime import CharacterInterpretation, CharacterIntentDecision
    from app.character_agent.models.private_world_snapshot import CharacterPrivateWorldSnapshot

    rt, _, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    for stage in ("l2", "l3"):
        pending = getattr(coordinator, "prepare_" + stage)(child.child_key, activation=handle, now=112.)
        output = rt._l2._gateway.complete_prepared_request(pending.request_json.encode())
        getattr(coordinator, "accept_" + stage)(child.child_key, activation=handle, now=113., output=output)
        getattr(coordinator, "freeze_" + stage)(child.child_key, activation=handle, now=114.)
        ready = getattr(coordinator, "resume_" + stage)(child.child_key, activation=handle, now=115.)
    original_decision = CharacterIntentDecision.model_validate(ready.frame["decision"])
    composite = _plan()
    decision = original_decision.model_copy(update={
        "deep_action_proposal_ref": "deep-child:composite-action",
        "deep_action_proposal_expires_at": time() + 60,
        "deep_base_candidate_id": original_decision.candidate_id,
        "composite_action_plan": composite,
    })
    frame = dict(ready.frame, decision=decision.model_dump(mode="json"))
    rt.set_action_capability_reader(lambda actor_id: (_projection(), 10, 0))
    writes = rt._session_store._connection.total_changes

    planned = rt._plan_execution_effects(frame)

    assert rt._session_store._connection.total_changes == writes
    assert planned["execution_plan"]["execution_contract"]["composite_action_plan"] == composite.model_dump(mode="json")
    assert planned["execution_plan"]["execution_contract"]["deep_action_proposal_ref"] == "deep-child:composite-action"
    assert planned["execution_plan"]["execution_contract"]["deep_action_proposal_expires_at"] == decision.deep_action_proposal_expires_at
    assert planned["events"][0]["event_type"] == "character_agent_execution_request"
    from app.character_agent.models.character_execution import CharacterExecutionContract
    contract = CharacterExecutionContract.model_validate(
        planned["execution_plan"]["execution_contract"]
    )
    rt._append_session_event(
        actor_id="char_a", event_type="character_agent_execution_request",
        producer_ts=child.producer_ts,
        payload={"execution_contract": contract.model_dump(mode="json")},
    )
    before_offer = rt._session_store.event_count("char_a")
    expiry = decision.deep_action_proposal_expires_at
    with patch("app.character_agent.runtime.runtime_loop.time", return_value=expiry):
        try:
            rt.offer_execution_dispatch(contract, process_epoch="process:1", now_ms=10)
        except ValueError as error:
            assert str(error) == "deep_composite_proposal_expired"
        else:
            raise AssertionError("expired Deep composite was offered for dispatch")
    assert rt._session_store.event_count("char_a") == before_offer
    with patch("app.character_agent.runtime.runtime_loop.time", return_value=expiry - 1):
        offered = rt.offer_execution_dispatch(contract, process_epoch="process:1", now_ms=10)
    with patch("app.character_agent.runtime.runtime_loop.time", return_value=expiry + 1):
        replayed = rt.offer_execution_dispatch(contract, process_epoch="process:1", now_ms=10)
    assert replayed == offered
    assert rt._session_store.event_count("char_a") == before_offer + 1
    rt.close()

def test_execution_effects_resume_original_commands_after_reopen(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    for stage in ('l2', 'l3'):
        pending = getattr(coordinator, 'prepare_'+stage)(child.child_key, activation=handle, now=112.)
        getattr(coordinator, 'accept_'+stage)(child.child_key, activation=handle, now=113.,
            output=rt._l2._gateway.complete_prepared_request(pending.request_json.encode()))
        getattr(coordinator, 'freeze_'+stage)(child.child_key, activation=handle, now=114.)
        getattr(coordinator, 'resume_'+stage)(child.child_key, activation=handle, now=115.)
    before = rt.get_session_timeline('char_a')
    planned = coordinator.freeze_execution(child.child_key, activation=handle, now=116.)
    assert rt.get_session_timeline('char_a') == before
    assert planned.plan['after']['commands']
    original_save = admissions.store.save_runtime_state
    def fail_continuity(*args, **kwargs):
        raise OSError('continuity transaction')
    monkeypatch.setattr(admissions.store, 'save_runtime_state', fail_continuity)
    with pytest.raises(OSError, match='continuity transaction'):
        coordinator.resume_execution(child.child_key, activation=handle, now=117.)
    assert rt.get_session_timeline('char_a') == before
    assert admissions.store.read_receipt('char_a', kind='cognition_stage', key=f'{child.child_key}/execution/effects') is None
    monkeypatch.setattr(admissions.store, 'save_runtime_state', original_save)
    original = admissions.advance_progress
    def crash(**kwargs):
        if kwargs['stage'] == 'execution' and kwargs['status'] == 'completed':
            raise OSError('after execution effect')
        return original(**kwargs)
    monkeypatch.setattr(admissions, 'advance_progress', crash)
    with pytest.raises(OSError, match='after execution effect'):
        coordinator.resume_execution(child.child_key, activation=handle, now=117.)
    saved = rt.get_session_timeline('char_a')
    continuity = rt.get_runtime_continuity_state('char_a')
    assert len(saved) == len(before)+1
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    assert rt.get_runtime_continuity_state('char_a') == continuity
    monkeypatch.setattr(rt, '_plan_execution_effects', lambda *_: pytest.fail('no new execution plan'))
    completed = coordinator.resume_execution(child.child_key, activation=handle, now=118.)
    assert completed.status == 'completed' and completed.frame == planned.plan['after']
    assert rt.get_session_timeline('char_a') == saved and admissions.list_pending() == ()
    assert rt.get_runtime_continuity_state('char_a') == continuity
    rt.close()

def test_background_wake_uses_private_snapshot_and_completes_original_agenda(tmp_path):
    rt, admissions, coordinator, seed, handle = setup(tmp_path)
    rt._l1.apply_siming_output(rt._plan_siming_entry(seed.payload)['normalized_payload'])
    rt.set_background_cognition_enabled(True)
    rt.set_background_mode('char_a', 'active')
    rt._refresh_weak_supervision_state(actor_id='char_a', producer_ts=9999, reason_summary='background enabled')
    child = admissions.admit(**{**request(), 'delivery_id': 'wake',
        'source_kind': 'run_background_cognition_tick', 'payload': {}, 'producer_ts': 10000})
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    entry_ready = coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    assert entry_ready.status == 'stage_ready', entry_ready.frame.get('background_result')
    for stage in ('l2', 'l3'):
        pending = getattr(coordinator, 'prepare_'+stage)(child.child_key, activation=handle, now=112.)
        request_context = json.loads(pending.request_json)['context']
        turn = rt._cognition_frame_value(pending.frame, 'context')['turn_context']
        assert turn['source_event_ref'] == child.child_key
        assert request_context['cognition_policy']['turn_id'] == turn['turn_id'] == request_context['turn_id']
        assert request_context['cognition_policy']['envelope_digest'] == request_context['capability_envelope']['envelope_digest']
        if stage == 'l2':
            frozen_contract = request_context
        else:
            assert request_context['cognition_policy'] == frozen_contract['cognition_policy']
            assert request_context['capability_envelope'] == frozen_contract['capability_envelope']
        getattr(coordinator, 'accept_'+stage)(child.child_key, activation=handle, now=113.,
            output=rt._l2._gateway.complete_prepared_request(pending.request_json.encode()))
        getattr(coordinator, 'freeze_'+stage)(child.child_key, activation=handle, now=114.)
        ready = getattr(coordinator, 'resume_'+stage)(child.child_key, activation=handle, now=115.)
    assert ready.status == 'completed' and ready.frame['commands'] == []
    assert ready.frame['background_result']['ran'] is True
    events = rt.get_session_timeline('char_a')
    assert events[-1]['event_type'] == 'character_background_cognition_event'
    assert not any(event['event_type'] in {'siming_output_event', 'character_agent_execution_request'} for event in events)
    agenda = rt.get_background_agenda_state('char_a')
    assert agenda and rt._last_background_tick_ms['char_a'] == 10000
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    assert rt.get_background_agenda_state('char_a') == agenda
    assert rt._last_background_tick_ms['char_a'] == 10000
    assert admissions.read_progress(child.child_key).status == 'completed'
    rt.close()

@pytest.mark.parametrize('blocked', ['disabled', 'off', 'missing_snapshot'])
def test_background_blocked_entry_is_terminal_without_model_or_perception(tmp_path, monkeypatch, blocked):
    rt, admissions, coordinator, seed, handle = setup(tmp_path)
    if blocked != 'missing_snapshot':
        rt._l1.apply_siming_output(rt._plan_siming_entry(seed.payload)['normalized_payload'])
    rt.set_background_cognition_enabled(blocked != 'disabled')
    rt.set_background_mode('char_a', 'off' if blocked == 'off' else 'active')
    rt._refresh_weak_supervision_state(actor_id='char_a', producer_ts=9999, reason_summary='configured gate')
    child = admissions.admit(**{**request(), 'delivery_id': 'blocked-wake', 'producer_ts': 10000})
    before = rt.get_session_timeline('char_a')
    monkeypatch.setattr(rt._l2, 'prepare_background_state', lambda *args, **kwargs: pytest.fail('blocked background cannot call model'))
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    result = coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    assert result.status == 'completed' and result.frame['background_result']['ran'] is False
    assert result.frame['background_result']['reason'] == {'disabled':'background_disabled', 'off':'actor_background_off', 'missing_snapshot':'missing_snapshot'}[blocked]
    assert rt.get_session_timeline('char_a') == before
    rt.close()

@pytest.mark.parametrize('second_source', ['background', 'siming'])
def test_second_background_pending_request_preserves_prior_tick_on_reopen(tmp_path, monkeypatch, second_source):
    rt, admissions, coordinator, seed, handle = setup(tmp_path)
    rt._l1.apply_siming_output(rt._plan_siming_entry(seed.payload)['normalized_payload'])
    rt.set_background_cognition_enabled(True)
    rt.set_background_mode('char_a', 'active')
    rt._refresh_weak_supervision_state(actor_id='char_a', producer_ts=9999, reason_summary='enabled')
    for tick in (10000, 20000):
        data = {**request(), 'delivery_id': f'wake:{tick}', 'producer_ts': tick}
        if tick == 20000 and second_source == 'siming':
            payload = dict(seed.payload, producer_ts=tick, delivery_id=f'wake:{tick}')
            data.update(source_kind='ingest_siming_output', payload=payload)
        child = admissions.admit(**data)
        coordinator.begin_entry(child.child_key, activation=handle, now=110.)
        coordinator.resume_entry(child.child_key, activation=handle, now=111.)
        pending = coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
        if tick == 20000:
            break
        coordinator.accept_l2(child.child_key, activation=handle, now=113., output=rt._l2._gateway.complete_prepared_request(pending.request_json.encode()))
        coordinator.freeze_l2(child.child_key, activation=handle, now=114.)
        coordinator.resume_l2(child.child_key, activation=handle, now=115.)
        pending = coordinator.prepare_l3(child.child_key, activation=handle, now=116.)
        coordinator.accept_l3(child.child_key, activation=handle, now=117., output=rt._l3._gateway.complete_prepared_request(pending.request_json.encode()))
        coordinator.freeze_l3(child.child_key, activation=handle, now=118.)
        coordinator.resume_l3(child.child_key, activation=handle, now=119.)
    assert rt._last_background_tick_ms['char_a'] == 10000
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    rt.set_background_cognition_enabled(True)
    rt.set_background_mode('char_a', 'active')
    monkeypatch.setattr(rt._l2, 'prepare_background_state', lambda *args, **kwargs: pytest.fail('no reprepare'))
    assert rt._last_background_tick_ms['char_a'] == 10000
    assert coordinator.prepare_l2(child.child_key, activation=handle, now=120.) == pending
    rt.close()

@pytest.mark.parametrize('stage', ['l2', 'l3'])
def test_provider_error_is_frozen_and_reopens_into_original_continuity_floor(tmp_path, monkeypatch, stage):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    if stage == 'l3':
        coordinator.accept_l2(child.child_key, activation=handle, now=113., output={})
        coordinator.freeze_l2(child.child_key, activation=handle, now=114.)
        coordinator.resume_l2(child.child_key, activation=handle, now=115.)
        coordinator.prepare_l3(child.child_key, activation=handle, now=116.)
    pending = admissions.read_progress(child.child_key)
    before = rt.get_session_timeline('char_a')
    accepted = coordinator.accept_provider_error(child.child_key, activation=handle, now=117.,
        stage=stage, error=TimeoutError('provider deadline'))
    assert accepted.completion['error'] == {'type': 'TimeoutError', 'message': 'provider deadline'}
    assert accepted.request_json == pending.request_json
    assert rt.get_session_timeline('char_a') == before
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    monkeypatch.setattr(rt, '_continuity_floor_interpretation', lambda **_: pytest.fail('must not remake fallback'))
    monkeypatch.setattr(rt, '_continuity_floor_decision', lambda **_: pytest.fail('must not remake fallback'))
    planned = getattr(coordinator, f'freeze_{stage}')(child.child_key, activation=handle, now=118.)
    assert len(planned.plan['events']) == 1
    ready = getattr(coordinator, f'resume_{stage}')(child.child_key, activation=handle, now=119.)
    result = ready.frame['interpretation' if stage == 'l2' else 'decision']
    assert result['fallback_mode'] == 'continuity_floor'
    assert 'TimeoutError' in result['reasoning_trace_summary' if stage == 'l2' else 'rationale']
    assert rt.get_session_timeline('char_a')[:-1] == before
    rt.close()

def test_provider_error_preserves_require_online_and_strict_current_pin(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    pending = coordinator.prepare_l2(child.child_key, activation=handle, now=112.)
    monkeypatch.setenv('CHARACTER_MODEL_REQUIRE_ONLINE', '1')
    with pytest.raises(TimeoutError, match='deadline'):
        coordinator.accept_provider_error(child.child_key, activation=handle, now=113., stage='l2', error=TimeoutError('deadline'))
    assert admissions.read_progress(child.child_key) == pending
    monkeypatch.delenv('CHARACTER_MODEL_REQUIRE_ONLINE')
    rt.set_background_mode('char_a', 'off')
    with pytest.raises(ValueError, match='stale_pin'):
        coordinator.accept_provider_error(child.child_key, activation=handle, now=114., stage='l2', error=TimeoutError('deadline'))
    assert admissions.read_progress(child.child_key) == pending
    rt.close()

def test_assisted_continuity_floor_commits_original_packet_without_third_provider(tmp_path, monkeypatch):
    rt, admissions, coordinator, child, handle = setup(tmp_path)
    rt.set_control_mode('char_a', 'player_priority_assisted')
    coordinator.begin_entry(child.child_key, activation=handle, now=110.)
    coordinator.resume_entry(child.child_key, activation=handle, now=111.)
    for stage in ('l2', 'l3'):
        getattr(coordinator, 'prepare_'+stage)(child.child_key, activation=handle, now=112.)
        coordinator.accept_provider_error(child.child_key, activation=handle, now=113., stage=stage, error=TimeoutError('deadline'))
        getattr(coordinator, 'freeze_'+stage)(child.child_key, activation=handle, now=114.)
        ready = getattr(coordinator, 'resume_'+stage)(child.child_key, activation=handle, now=115.)
    monkeypatch.setattr(rt._l3, 'prepare_intent_plan', lambda **_: pytest.fail('floor must not call third model'))
    planned = coordinator.prepare_suggestion(child.child_key, activation=handle, now=116.)
    assert planned.status == 'commit_started' and planned.request_json is None
    before = rt.get_session_timeline('char_a')
    rt.close()
    rt, admissions, coordinator, _, handle = setup(tmp_path)
    rt.set_control_mode('char_a', 'player_priority_assisted')
    monkeypatch.setattr(rt, '_build_continuity_floor_suggestion', lambda **_: pytest.fail('must not rebuild original packet'))
    completed = coordinator.resume_suggestion(child.child_key, activation=handle, now=117.)
    assert completed.status == 'completed' and completed.frame['commands'] == []
    assert completed.frame['suggestion']['planning_status'] == 'continuity_floor'
    assert rt.get_session_timeline('char_a')[:-1] == before
    assert rt._l3._consumed_behavior_policy_ids == set()
    rt.close()

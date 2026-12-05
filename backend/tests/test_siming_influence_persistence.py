import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.models.siming_event import SimingOutput
from app.models.siming_influence_contract import InfluenceKind, InfluenceReceipt, InfluenceVerdict
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.siming_data_layer import SimingDataLayer, TABLE_NAMES
from app.services.siming_event_producer import SimingEventProducer
from app.services.siming_influence_gate import InfluenceGate
from app.services.siming_runtime import SimingRuntime
from test_siming_influence_gate import make_request


@pytest.fixture
def layer(tmp_path):
    data_layer = SimingDataLayer(tmp_path / 'influence.sqlite3')
    try:
        yield data_layer
    finally:
        data_layer.close()


def test_receipt_and_complete_request_round_trip(layer):
    request = make_request(expires_at=30, audience='room', payload={'nested': [1, '中文']})
    receipt = InfluenceGate(data_layer=layer).check(request, current_ts=12)
    assert layer.get_influence_receipt(request.request_id) == receipt
    assert layer.get_influence_receipt('missing') is None
    assert layer.query_influence_receipts() == [(request, receipt)]


def test_duplicate_id_keeps_original_request_and_receipt(layer):
    request = make_request()
    gate = InfluenceGate(data_layer=layer)
    first = gate.check(request, current_ts=10)
    changed = make_request(target_refs=['actor:other'])
    assert gate.check(changed, current_ts=20) == first
    layer.record_influence_receipt(changed, first.model_copy(update={'reason': 'changed'}))
    assert layer.query_influence_receipts() == [(request, first)]


def test_query_combines_filters_and_limits_in_newest_first_order(layer):
    gate = InfluenceGate(data_layer=layer)
    for number in range(6):
        gate.check(make_request(request_id=f'request:{number}', room_id='room:other' if number == 0 else 'room:1',
            kind=InfluenceKind.visual if number == 1 else InfluenceKind.impulse,
            authority_claim='siming.visual' if number == 1 else 'siming.catalyst',
            source_system='other' if number == 2 else 'siming.dispatcher'), current_ts=10 + number)
    rows = layer.query_influence_receipts(room_id='room:1', kind=InfluenceKind.impulse,
        verdict=InfluenceVerdict.accepted, after_ts=12, before_ts=15, limit=2)
    assert [request.request_id for request, _ in rows] == ['request:5', 'request:4']
    assert len(layer.query_influence_receipts(room_id='room:other')) == 1
    assert len(layer.query_influence_receipts(kind=InfluenceKind.visual)) == 1
    assert len(layer.query_influence_receipts(verdict=InfluenceVerdict.rejected)) == 1
    assert [receipt.executed_at for _, receipt in layer.query_influence_receipts(after_ts=13, before_ts=13)] == [13]
    assert layer.query_influence_receipts(limit=0) == []


def test_negative_query_limit_is_rejected(layer):
    with pytest.raises(ValueError, match='influence_receipt_limit_invalid'):
        layer.query_influence_receipts(limit=-1)


def test_memory_only_gate_still_returns_isolated_cached_receipts():
    gate = InfluenceGate(data_layer=None)
    receipt = gate.check(make_request(), current_ts=10)
    receipt.accepted_target_refs.clear()
    assert gate.check(make_request(), current_ts=11).accepted_target_refs == ['actor:1']


@pytest.mark.parametrize('request_changes, verdict', [
    ({'source_system': 'other'}, InfluenceVerdict.rejected),
    ({'target_refs': ['actor:1', 'actor:missing']}, InfluenceVerdict.degraded),
])
def test_rejected_and_degraded_receipts_are_persisted(layer, request_changes, verdict):
    request = make_request(**request_changes)
    receipt = InfluenceGate(data_layer=layer).check(request, current_ts=12, known_target_refs=frozenset({'actor:1'}))
    assert receipt.verdict == verdict
    assert receipt.executed_at == 12
    assert layer.query_influence_receipts(verdict=verdict) == [(request, receipt)]


def test_reopen_restores_idempotency_after_memory_cache_eviction(tmp_path):
    path = tmp_path / 'influence.sqlite3'
    layer = SimingDataLayer(path)
    try:
        gate = InfluenceGate(data_layer=layer, idempotency_cache_size=1)
        first = gate.check(make_request(expires_at=15), current_ts=10)
        gate.check(make_request(request_id='other'), current_ts=10)
        assert gate.check(make_request(target_refs=['actor:changed']), current_ts=20) == first
    finally:
        layer.close()
    reopened = SimingDataLayer(path)
    try:
        assert InfluenceGate(data_layer=reopened).check(make_request(expires_at=15), current_ts=30) == first
        assert len(reopened.query_influence_receipts()) == 2
    finally:
        reopened.close()


def test_sqlite_failure_propagates_without_poisoning_memory_cache(layer):
    gate = InfluenceGate(data_layer=layer)
    layer._connection.execute("CREATE TRIGGER fail_receipt BEFORE INSERT ON siming_influence_receipts "
        "BEGIN SELECT RAISE(ABORT, 'receipt_write_failed'); END")
    for _ in range(2):
        with pytest.raises(sqlite3.IntegrityError, match='receipt_write_failed'):
            gate.check(make_request(), current_ts=10)
        assert not gate._seen
    layer._connection.execute('DROP TRIGGER fail_receipt')
    assert gate.check(make_request(), current_ts=10).verdict == InfluenceVerdict.accepted


def test_record_rejects_mismatched_request_identity(layer):
    receipt = InfluenceReceipt(request_id='other', verdict=InfluenceVerdict.accepted, executed_at=10)
    with pytest.raises(ValueError, match='influence_receipt_request_id_mismatch'):
        layer.record_influence_receipt(make_request(), receipt)
    assert layer.query_influence_receipts() == []


def test_concurrent_record_is_idempotent_on_shared_connection(layer):
    request = make_request()
    receipt = InfluenceReceipt(request_id=request.request_id, verdict=InfluenceVerdict.accepted, executed_at=10)
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(lambda _: layer.record_influence_receipt(request, receipt), range(20)))
    assert layer.query_influence_receipts() == [(request, receipt)]


def test_producer_uses_runtime_gate_to_persist_output_receipt(layer):
    runtime = SimingRuntime(data_layer=layer)
    bus = InMemoryAuthorityEventBus()
    producer = SimingEventProducer(bus, influence_gate=runtime._influence_gate)
    output = SimingOutput(output_type='dispatch_intent', room_id='room:1', scene_id='scene:1',
        zone_id='zone:1', causation_id='cause:1', correlation_id='correlation:1', producer_ts=10,
        selected_path='character_input_path', intervention_band='fact_reveal', payload={'target_actor_id': 'actor:1'})
    published = producer.publish_outputs([output])
    assert len(published) == 1
    rows = layer.query_influence_receipts(room_id='room:1')
    assert len(rows) == 1
    request, receipt = rows[0]
    assert request.request_id == published[0].event_id
    assert request.target_refs == receipt.accepted_target_refs == ['actor:1']
    assert receipt.verdict == InfluenceVerdict.accepted


def test_existing_database_gains_receipt_table_and_indexes(tmp_path):
    path = tmp_path / 'old.sqlite3'
    with sqlite3.connect(path) as connection:
        connection.execute('CREATE TABLE siming_fairness_snapshots (sequence INTEGER PRIMARY KEY, id TEXT NOT NULL, '
            'room_id TEXT NOT NULL, sim_tick_ts INTEGER NOT NULL, world_ts INTEGER NOT NULL, '
            'payload TEXT NOT NULL, UNIQUE(room_id, id))')
        connection.execute("INSERT INTO siming_fairness_snapshots VALUES (1, 'old', 'room:1', 1, 1, '{}')")
    layer = SimingDataLayer(path)
    try:
        assert layer._connection.execute('SELECT id FROM siming_fairness_snapshots').fetchone() == ('old',)
        names = {row[0] for row in layer._connection.execute('SELECT name FROM sqlite_master')}
        assert set(TABLE_NAMES) <= names
        assert {'siming_influence_receipts', 'siming_influence_receipts_room_time',
            'siming_influence_receipts_kind_verdict'} <= names
    finally:
        layer.close()

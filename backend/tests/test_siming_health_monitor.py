import pytest

from app.gameplay.event_store import GameplayEventStore
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.siming_event_producer import SimingEventProducer
from app.services.siming_health_monitor import SimingHealthMonitor
from app.services.siming_runtime import SimingRuntime
from test_intervention_candidate_esm import candidate
from test_mental_catalyst_integration import catalyst_output


@pytest.fixture
def monitor():
    return SimingHealthMonitor()


def test_record_tick_updates_metrics(monitor):
    monitor.record_tick(12)
    metrics = monitor.get_metrics()
    assert metrics.total_ticks == 1
    assert metrics.total_tick_time_ms == 12


def test_avg_tick_time_calculated_correctly(monitor):
    assert monitor.get_metrics().avg_tick_time_ms == 0
    monitor.record_tick(10)
    monitor.record_tick(30)
    assert monitor.get_metrics().avg_tick_time_ms == 20


def test_record_catalyst_receipt_all_types(monitor):
    for receipt in ("accepted", "resisted", "immune", "unknown"):
        monitor.record_catalyst_receipt(receipt)
    metrics = monitor.get_metrics()
    assert (metrics.catalyst_accepted, metrics.catalyst_resisted, metrics.catalyst_immune) == (1, 1, 1)


def test_record_conflict_lifecycle(monitor):
    monitor.record_conflict_generated()
    monitor.record_conflict_applied()
    metrics = monitor.get_metrics()
    assert (metrics.conflicts_generated, metrics.conflicts_applied) == (1, 1)


def test_is_healthy_returns_true_when_metrics_good(monitor):
    monitor.record_tick(99)
    monitor.record_catalyst_receipt("accepted")
    monitor.record_conflict_generated()
    monitor.record_conflict_applied()
    assert monitor.is_healthy()


@pytest.mark.parametrize("elapsed", [100, 101])
def test_is_healthy_returns_false_when_tick_time_high(monitor, elapsed):
    monitor.record_tick(elapsed)
    assert not monitor.is_healthy()


def test_is_healthy_returns_false_when_immune_rate_high(monitor):
    monitor.record_catalyst_receipt("accepted")
    monitor.record_catalyst_receipt("immune")
    assert not monitor.is_healthy()


def test_is_healthy_returns_false_when_apply_rate_low(monitor):
    for _ in range(5):
        monitor.record_conflict_generated()
    for _ in range(4):
        monitor.record_conflict_applied()
    assert not monitor.is_healthy()


def test_get_health_report_includes_issues(monitor):
    monitor.record_tick(101)
    monitor.record_catalyst_receipt("immune")
    monitor.record_conflict_generated()
    report = monitor.get_health_report()
    assert report["is_healthy"] is False
    assert [issue.split(":")[0] for issue in report["issues"]] == [
        "tick_too_slow", "high_immune_rate", "low_conflict_apply_rate",
    ]
    assert report["metrics"]["total_ticks"] == 1


def test_update_storage_metrics(monitor):
    monitor.update_storage_metrics(event_store_size=4, snapshot_count=3, grant_count=2)
    metrics = monitor.get_metrics()
    assert (metrics.event_store_size, metrics.snapshot_count, metrics.grant_count) == (4, 3, 2)


def test_configurable_thresholds():
    monitor = SimingHealthMonitor(max_avg_tick_ms=200, max_immune_rate=0.75, min_conflict_apply_rate=0.4)
    monitor.record_tick(150)
    monitor.record_catalyst_receipt("immune")
    monitor.record_catalyst_receipt("resisted")
    monitor.record_conflict_generated()
    monitor.record_conflict_generated()
    monitor.record_conflict_applied()
    assert monitor.is_healthy()


def test_runtime_reports_tick_and_committed_conflicts(monitor):
    runtime = SimingRuntime(
        health_monitor=monitor, event_store=GameplayEventStore(),
        snapshot_count=lambda: 2, grant_count=lambda: 3,
    )
    runtime.tick([])
    runtime._handle_intervention_candidate(candidate())
    runtime._handle_intervention_candidate(candidate())
    metrics = runtime.get_health_report()["metrics"]
    assert metrics["total_ticks"] == 1
    assert metrics["conflicts_generated"] == 2
    assert metrics["conflicts_applied"] == metrics["total_events_produced"] == 1
    assert metrics["event_store_size"] == 1
    assert metrics["snapshot_count"] == 2
    assert metrics["grant_count"] == 3


def test_producer_records_receipts_once_and_counts_only_published_events(monitor):
    producer = SimingEventProducer(
        InMemoryAuthorityEventBus(), health_monitor=monitor, resistance_resolver=lambda _: 0.4,
    )
    producer.publish_outputs([
        catalyst_output(intensity=0.9, producer_ts=1),
        catalyst_output(intensity=0.7, producer_ts=2),
        catalyst_output(intensity=0.3, producer_ts=3),
    ])
    metrics = monitor.get_metrics()
    assert (metrics.catalyst_accepted, metrics.catalyst_resisted, metrics.catalyst_immune) == (1, 1, 1)
    assert metrics.total_events_produced == 2


def test_direct_publish_counts_immune_receipt_without_emitting_event(monitor):
    producer = SimingEventProducer(
        InMemoryAuthorityEventBus(), health_monitor=monitor, resistance_resolver=lambda _: 0.4,
    )
    event = producer._to_authority_event(catalyst_output(intensity=0.3, producer_ts=1))

    assert producer.publish_events([event]) == []
    metrics = monitor.get_metrics()
    assert metrics.catalyst_immune == 1
    assert metrics.total_events_produced == 0

from pydantic import BaseModel


class SimingMetrics(BaseModel):
    """司命系统运行指标。"""

    total_ticks: int = 0
    total_tick_time_ms: float = 0.0
    avg_tick_time_ms: float = 0.0
    total_events_produced: int = 0
    total_events_consumed: int = 0
    catalyst_accepted: int = 0
    catalyst_resisted: int = 0
    catalyst_immune: int = 0
    conflicts_generated: int = 0
    conflicts_applied: int = 0
    event_store_size: int = 0
    snapshot_count: int = 0
    grant_count: int = 0
    process_peak_rss_bytes: int | None = None

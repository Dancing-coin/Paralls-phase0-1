import math
import sys

from app.models.siming_metrics import SimingMetrics


def _process_peak_rss_bytes() -> int | None:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("size", wintypes.DWORD),
                ("page_faults", wintypes.DWORD),
                ("peak_working_set", ctypes.c_size_t),
                ("remaining_counters", ctypes.c_size_t * 7),
            ]

        get_process = ctypes.windll.kernel32.GetCurrentProcess
        get_process.restype = wintypes.HANDLE
        read_memory = ctypes.windll.psapi.GetProcessMemoryInfo
        read_memory.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD]
        counters = ProcessMemoryCounters()
        counters.size = ctypes.sizeof(counters)
        if read_memory(get_process(), ctypes.byref(counters), counters.size):
            return counters.peak_working_set
        return None
    if sys.platform in {"linux", "darwin"}:
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(peak if sys.platform == "darwin" else peak * 1024)
    return None


class SimingHealthMonitor:
    """收集进程内指标，由调用方在司命所有者线程记录。"""

    def __init__(
        self,
        *,
        max_avg_tick_ms: float = 100.0,
        max_immune_rate: float = 0.5,
        min_conflict_apply_rate: float = 0.8,
    ) -> None:
        if not math.isfinite(max_avg_tick_ms) or max_avg_tick_ms <= 0:
            raise ValueError("max_avg_tick_ms must be finite and positive")
        if not (0 < max_immune_rate <= 1 and 0 <= min_conflict_apply_rate < 1):
            raise ValueError("invalid Siming health rate threshold")
        self._max_avg_tick_ms = max_avg_tick_ms
        self._max_immune_rate = max_immune_rate
        self._min_conflict_apply_rate = min_conflict_apply_rate
        self._metrics = SimingMetrics()

    def record_tick(self, tick_time_ms: float) -> None:
        self._metrics.total_ticks += 1
        self._metrics.total_tick_time_ms += tick_time_ms

    def record_event_produced(self, count: int = 1) -> None:
        self._metrics.total_events_produced += count

    def record_event_consumed(self, count: int = 1) -> None:
        self._metrics.total_events_consumed += count

    def record_catalyst_receipt(self, receipt: str) -> None:
        if receipt in ("accepted", "resisted", "immune"):
            key = f"catalyst_{receipt}"
            setattr(self._metrics, key, getattr(self._metrics, key) + 1)

    def record_conflict_generated(self) -> None:
        self._metrics.conflicts_generated += 1

    def record_conflict_applied(self) -> None:
        self._metrics.conflicts_applied += 1

    def update_storage_metrics(self, *, event_store_size: int, snapshot_count: int, grant_count: int) -> None:
        self._metrics.event_store_size = event_store_size
        self._metrics.snapshot_count = snapshot_count
        self._metrics.grant_count = grant_count

    def get_metrics(self) -> SimingMetrics:
        metrics = self._metrics.model_copy()
        if metrics.total_ticks:
            metrics.avg_tick_time_ms = metrics.total_tick_time_ms / metrics.total_ticks
        return metrics

    def is_healthy(self) -> bool:
        return not self._issues(self.get_metrics())

    def get_health_report(self) -> dict:
        metrics = self.get_metrics()
        metrics.process_peak_rss_bytes = _process_peak_rss_bytes()
        issues = self._issues(metrics)
        return {"is_healthy": not issues, "issues": issues, "metrics": metrics.model_dump()}

    def _issues(self, metrics: SimingMetrics) -> list[str]:
        issues = []
        if metrics.avg_tick_time_ms >= self._max_avg_tick_ms:
            issues.append(f"tick_too_slow: {metrics.avg_tick_time_ms:.2f}ms >= {self._max_avg_tick_ms:g}ms")
        total = metrics.catalyst_accepted + metrics.catalyst_resisted + metrics.catalyst_immune
        if total:
            rate = metrics.catalyst_immune / total
            if rate >= self._max_immune_rate:
                issues.append(f"high_immune_rate: {rate:.1%} >= {self._max_immune_rate:.1%}")
        if metrics.conflicts_generated:
            rate = metrics.conflicts_applied / metrics.conflicts_generated
            if rate <= self._min_conflict_apply_rate:
                issues.append(f"low_conflict_apply_rate: {rate:.1%} <= {self._min_conflict_apply_rate:.1%}")
        return issues

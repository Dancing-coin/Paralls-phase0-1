"""Isolated Pool write and Owner projection read models. Standard library only."""

import gc
import platform
import statistics
import time
import tracemalloc
from dataclasses import dataclass, field


ACTORS = 1000
ROUNDS = 10
SAMPLES = 9


@dataclass
class MockPool:
    value: float = 100.0
    bound: float = 100.0
    reservations: dict = field(default_factory=dict)
    windows: set = field(default_factory=set)
    events: list = field(default_factory=list)

    def adjust(self, delta, window):
        value = self.value + delta
        if not 0 <= value <= self.bound or value < sum(self.reservations.values()):
            raise ValueError("pool_bounds")
        if window in self.windows:
            raise ValueError("duplicate_window")
        self.windows.add(window)
        self.value = value
        self.events.append((window, value))


def direct_write(states):
    for window in range(ROUNDS):
        for state in states:
            state["health"] -= 1.0
    return states[-1]["health"]


def pool_write(pools):
    for window in range(ROUNDS):
        for pool in pools:
            pool.adjust(-1.0, window)
    return pools[-1].value


def direct_read(states):
    total = 0.0
    for _ in range(ROUNDS):
        for state in states:
            total += state["health"]
    return total


def project(history):
    latest_window, value = max(history, key=lambda event: event[0])
    return {"revision": latest_window + 1, "health": value}


def projected_read(pools, cache):
    total = 0.0
    for _ in range(ROUNDS):
        for actor, pool in enumerate(pools):
            fact = cache[actor] if cache is not None else project(pool.events)
            total += fact["health"]
    return total


def new_states():
    return [{"health": 100.0} for _ in range(ACTORS)]


def new_pools():
    return [MockPool() for _ in range(ACTORS)]


def measure(operation, prepare, expected):
    durations = []
    for _ in range(SAMPLES + 1):
        args = prepare()
        gc.collect()
        start = time.perf_counter_ns()
        result = operation(*args)
        elapsed = time.perf_counter_ns() - start
        assert result == expected, (operation.__name__, result, expected)
        durations.append(elapsed)
    return statistics.median(durations[1:]) / 1e6


def bytes_per_actor(factory, populate=None):
    gc.collect()
    tracemalloc.start()
    states = factory()
    if populate:
        populate(states)
    retained, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return retained / len(states)


def main():
    print(platform.python_version(), platform.platform())
    print(f"{ACTORS=} {ROUNDS=} {SAMPLES=}")
    pools = new_pools()
    pool_write(pools)
    assert all(p.value == 90 and len(p.events) == len(p.windows) == ROUNDS for p in pools)
    states = new_states()
    direct_write(states)
    cache = [project(p.events) for p in pools]
    total = ACTORS * ROUNDS * 90
    for name, operation, prepare, expected in (
        ("direct write", direct_write, lambda: (new_states(),), 90),
        ("pool write", pool_write, lambda: (new_pools(),), 90),
        ("direct read", direct_read, lambda: (states,), total),
        ("projection rebuild", projected_read, lambda: (pools, None), total),
        ("projection cached", projected_read, lambda: (pools, cache), total),
    ):
        ms = measure(operation, prepare, expected)
        print(f"{name:20} {ms:.4f} ms  {ACTORS * ROUNDS * 1000 / ms:,.0f} ops/s")
    for name, factory, populate in (
        ("direct initial", new_states, None),
        ("pool initial", new_pools, None),
        ("direct 10 writes", new_states, direct_write),
        ("pool 10 writes", new_pools, pool_write),
    ):
        print(f"{name:20} {bytes_per_actor(factory, populate):.1f} B/actor")


if __name__ == "__main__":
    main()

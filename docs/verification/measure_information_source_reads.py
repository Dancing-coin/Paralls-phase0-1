from __future__ import annotations
import argparse
import json
import math
import os
import platform
import sqlite3
import statistics
import subprocess
import sys
import time
from pathlib import Path
parser = argparse.ArgumentParser(description="Measure committed Information source-read helpers.")
parser.add_argument("--output", required=True, type=Path, help="Fresh output directory")
args = parser.parse_args()
repo = Path(__file__).resolve().parents[2]
run = args.output.resolve()
run.mkdir(parents=True, exist_ok=False)
(run / "temp").mkdir()
sys.path.insert(0, str(repo / "backend" / "tests"))
import app
assert sys.version_info[:3] == (3, 12, 2), sys.version
assert Path(app.__file__).resolve() == (repo / "backend/app/__init__.py").resolve()
assert Path(os.environ["TEMP"]).is_dir()
from app.gameplay.event_store import GameplayEventStore, DurableGameplayEventStore
from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from test_information_source_report_read import _source, _publish, RECIPIENT
from test_siege_information_runtime import _report_authority

def summary(values):
    ordered = sorted(values)
    return dict(samples_ms=values, median_ms=statistics.median(values),
                p95_ms=ordered[math.ceil(.95 * len(ordered)) - 1],
                min_ms=ordered[0], max_ms=ordered[-1])

results = []
sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
environment = dict(sha=sha, python=sys.version, sqlite=sqlite3.sqlite_version,
                   app=app.__file__, temp=os.environ["TEMP"], platform=platform.platform(),
                   processor=platform.processor(), samples=25, warmups=3)
(run / "environment.json").write_text(json.dumps(environment, indent=2), encoding="utf-8")
for mode in ("memory", "sqlite"):
    schemas = create_stormnight_event_schema_registry()
    database = run / "temp" / "reports.sqlite"
    store = (GameplayEventStore(event_schema_registry=schemas) if mode == "memory"
             else DurableGameplayEventStore(database, event_schema_registry=schemas))
    try:
        source = _source(store)
        authority = _report_authority(store)
        previous = 0
        for count in (1, 16, 64, 256):
            started = time.perf_counter()
            for index in range(previous, count):
                _publish(authority, source, name=f"bench-{index:04d}")
            previous = count
            setup_seconds = time.perf_counter() - started
            if mode == "sqlite":
                store.close()
                store = DurableGameplayEventStore(database, event_schema_registry=schemas)
                authority = _report_authority(store)
            before = store.export_snapshot()
            calls = {
                "report_ref": lambda: authority.read_report_for_recipient(
                    recipient_ref=RECIPIENT, report_ref="report:bench-0000", as_of_tick=15),
                "source_discovery": lambda: authority.read_report_for_source(
                    recipient_ref=RECIPIENT, source_event_id=source.event_id, as_of_tick=15),
                "other_recipient": lambda: authority.read_report_for_source(
                    recipient_ref="character:other", source_event_id=source.event_id, as_of_tick=15),
            }
            samples = {name: [] for name in calls}
            for index in range(28):
                names = tuple(calls) if index % 2 == 0 else tuple(reversed(calls))
                for name in names:
                    start = time.perf_counter_ns()
                    view = calls[name]()
                    elapsed = (time.perf_counter_ns() - start) / 1_000_000
                    if name == "other_recipient":
                        assert view is None
                    else:
                        assert (view.report_ref, view.recipient_ref, view.known_time, view.freshness) == (
                            "report:bench-0000", RECIPIENT, 12, 3)
                    if index >= 3:
                        samples[name].append(elapsed)
            assert store.export_snapshot() == before
            result = dict(mode=mode, reports=count, events=len(before["events"]),
                          setup_seconds=setup_seconds, measurements={
                              name: summary(values) for name, values in samples.items()})
            results.append(result)
            (run / "measurements.json").write_text(
                json.dumps(dict(environment=environment, rows=results), indent=2), encoding="utf-8")
            print(json.dumps({**{k: result[k] for k in ("mode", "reports", "events")},
                              "p95_ms": {n: round(v["p95_ms"], 3) for n, v in result["measurements"].items()}}),
                  flush=True)
    finally:
        if mode == "sqlite":
            store.close()
assert subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip() == sha
(run / "exit.txt").write_text("0\n", encoding="utf-8")

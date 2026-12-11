from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def test_closed_global_gameplay_store_is_not_reused_by_new_runtime(tmp_path):
    backend_root = Path(__file__).resolve().parents[1]
    script = """
import sys
from pathlib import Path
from app import main
from app.config import Settings
from app.gameplay.event_store import DurableGameplayEventStore
root = Path(sys.argv[1])
store = DurableGameplayEventStore(root / "closed.gameplay.json")
main.gameplay_event_store = store
main.close_runtime_resources()
state = main.build_runtime_state(Settings(heavenly_graph_path=str(root / "world.sqlite3")))
try:
    state.siming_runtime.consume_committed_owner_events()
finally:
    state.close()
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=backend_root,
        env=dict(os.environ, PYTHONPATH=str(backend_root)),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_close_runtime_resources_releases_siming_sqlite_handle(tmp_path):
    backend_root = Path(__file__).resolve().parents[1]
    script = """
import sys
from pathlib import Path
from app import main
root = Path(sys.argv[1])
main.settings.heavenly_graph_path = str(root / "actor-memory.sqlite3")
main.reset_runtime_state()
siming_path = root / "actor-memory.siming-data.sqlite3"
assert siming_path.exists()
main.reset_runtime_state()
main.close_runtime_resources()
assert main.runtime_state is None
assert main.siming_event_pipeline is None
import sqlite3
try:
    main.heavenly_graph._connection.execute("SELECT 1")
except sqlite3.ProgrammingError:
    pass
else:
    raise AssertionError("close_runtime_resources left the graph connection open")
siming_path.unlink()
"""
    result = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        cwd=backend_root,
        env=dict(os.environ, PYTHONPATH=str(backend_root)),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr

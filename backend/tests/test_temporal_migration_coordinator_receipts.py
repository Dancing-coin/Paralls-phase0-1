"""Verify the coordinator receipt through the Population application."""
import asyncio
from contextlib import closing
import json
import sqlite3

import pytest

from app.gameplay.event_store import decode_durable_json, encode_durable_json
from test_status_application_lifecycle import application, _apply
from test_temporal_profile_migration import request


@pytest.mark.asyncio
@pytest.mark.parametrize("entry_point", ["retry", "startup"])
@pytest.mark.parametrize("field", ["command_id", "global_sequence_range"])
async def test_temporal_migration_rejects_invalid_committed_receipt(
    application, monkeypatch, entry_point, field,
):
    main, start, advance = application
    await start()
    await _apply(main, "timed", duration=86401)
    await advance(86400)
    args = request(main)
    driver = main._population_runtime_driver

    # Interrupt after the coordinator commits and before it activates the clock.
    def fail_activation(*args, **kwargs):
        raise RuntimeError("clock_activation_interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(driver, "activate_migration", fail_activation)
        with pytest.raises(RuntimeError, match="clock_activation_interrupted"):
            await asyncio.wrap_future(main.submit_temporal_profile_migration(**args))
    store = main.gameplay_event_store
    event, = store.read_events(event_type="world_runtime.time_migration.committed")
    if entry_point == "startup":
        await main._stop_population_runtime_on_shutdown()
        assert store._closed

    def replace_receipt(raw):
        with closing(sqlite3.connect(store._snapshot_path)) as connection, connection:
            assert connection.execute(
                "UPDATE transactions SET result=? WHERE transaction_id=?",
                (raw, event.transaction_id),
            ).rowcount == 1

    with closing(sqlite3.connect(store._snapshot_path)) as connection:
        raw, = connection.execute(
            "SELECT result FROM transactions WHERE transaction_id=?", (event.transaction_id,),
        ).fetchone()
    result = json.loads(decode_durable_json(raw))
    if field == "command_id":
        result[field] = "other-command"
    else:
        first, last = result[field]
        result[field] = [first + 1, last + 1]
    replace_receipt(encode_durable_json(json.dumps(result)))

    if entry_point == "startup":
        with pytest.raises(ValueError, match="^temporal_migration_receipt_invalid$"):
            await start()
    else:
        before = await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot))
        with pytest.raises(ValueError, match="^temporal_migration_receipt_invalid$"):
            await asyncio.wrap_future(main.submit_temporal_profile_migration(**args))
        assert driver.clock.tick == 86400
        assert driver.migration_pending
        assert await asyncio.wrap_future(main.runtime_execution.submit(store.export_snapshot)) == before
        await main._stop_population_runtime_on_shutdown()

    replace_receipt(raw)
    await start()
    assert main._population_runtime_driver.clock.tick == 129600
    restored = await asyncio.wrap_future(main.submit_temporal_profile_migration(**args))
    assert restored.model_dump(mode="json") == json.loads(decode_durable_json(raw))

"""Signed production inputs must cross the real parent/spawn-child boundary."""
import hashlib
import hmac
import json
import os
from contextlib import closing, suppress
from pathlib import Path
import sqlite3
from threading import get_ident

import pytest
from fastapi.testclient import TestClient

from app.gameplay.reference_data_runtime import ReferenceDatasetCommandReceipt, ReferenceDatasetRecord
from app.gameplay.siege_physical_input_runtime import GateImpactReceipt, PresenceAssessmentReceipt
from test_facility_gate_layered_runtime import AUTHORITY, SECRET, _receipt
from test_information_production_wiring import (
    REFERENCE_DATA_SECRET,
    REFERENCE_DATA_SIGNER,
    SIGNER,
    SIGNING_FIXTURE,
    _signed_facility_report,
)


SIGNED_PATHS = (
    "/api/v2/siege/gate-impact-input",
    "/api/v2/siege/gate-impact-input-v2",
    "/api/v2/siege/presence-assessment-input",
    "/api/v2/siege/information/report-publication-input",
    "/api/v2/information/reference-data-command",
)


@pytest.fixture
def production_settings(monkeypatch, tmp_path):
    from app import main

    for name, value in dict(
        heavenly_graph_path=str(tmp_path / "graph.sqlite3"),
        dialogue_mode="stub",
        character_model_provider_kind="local",
        siming_llm_mode="disabled",
        physics_contact_authority_secrets={AUTHORITY: SECRET},
        siege_information_report_authority_secrets={SIGNER: SIGNING_FIXTURE},
        reference_data_authority_secrets={REFERENCE_DATA_SIGNER: REFERENCE_DATA_SECRET},
    ).items():
        monkeypatch.setattr(main.settings, name, value)
    return main


@pytest.mark.parametrize("path", SIGNED_PATHS)
def test_signed_production_route_reaches_child_validation(production_settings, path):
    with TestClient(production_settings.app) as client:
        host = production_settings.app.state.runtime_process
        assert host.process.pid != os.getpid()
        response = client.post(path, json={})
        assert response.status_code == 422, response.text
    assert host.process.exitcode == 0


def _signed(receipt, secret):
    signature = hmac.new(secret.encode(), receipt.canonical_bytes(), hashlib.sha256).hexdigest()
    return receipt.model_copy(update={"signature": signature})


def _siege_inputs(main):
    store = main.gameplay_event_store
    report = _signed_facility_report(store)
    report = _signed(report.model_copy(update={"effective_from": 0, "effective_to": 2147483647}), SIGNING_FIXTURE)
    breach = store.get_event(report.source_event_id)
    impact = _signed(GateImpactReceipt(
        authority_ref=AUTHORITY,
        receipt_id="impact:production-presence-source",
        gate_ref="gate-03",
        impact_kind_ref="impact_kind:battering-ram@1",
        target_incarnation_ref="gate-03:incarnation-2",
        contact_source_digest="sha256:" + "b" * 64,
        expected_integrity_revision=store.get_stream_head(breach.stream_id),
        physics_tick=500,
        signature="0" * 64,
    ), SECRET)
    result = main.m6_5_siege_runtime.physical_inputs.record_gate_impact(impact)
    assert result.committed
    impact_event = store.get_event(result.committed_event_ids[0])
    presence = _signed(PresenceAssessmentReceipt(
        authority_ref=AUTHORITY,
        receipt_id="presence:production-route",
        gate_ref="gate-03",
        breach_event_id=breach.event_id,
        assessment_ref="assessment:trusted-gate-clearance@1",
        state="passable",
        source_event_ids=(breach.event_id, impact_event.event_id),
        source_stream_revisions={
            event.stream_id: event.stream_revision for event in (breach, impact_event)
        },
        physics_tick=502,
        signature="0" * 64,
    ), SECRET)
    gate = _signed(impact.model_copy(update={"receipt_id": "impact:production-route"}), SECRET)
    layered = _receipt("impact:production-route-v2", revisions={
        f"fact:facility:gate-03:{layer}": store.get_stream_head(f"fact:facility:gate-03:{layer}")
        for layer in ("durability", "latch-durability", "integrity")
    })
    return {path: receipt.model_dump(mode="json") for path, receipt in zip(
        SIGNED_PATHS[:4], (gate, layered, presence, report), strict=True,
    )}


def _run_observing_child(args, *, seed_siege):
    import asyncio
    from app import main
    from app.services.runtime_process import runtime_child_main

    startup = main._start_population_runtime_on_startup
    owner_call = main._dialogue_owner_call

    async def checked_owner_call(execution, command):
        def checked():
            assert get_ident() == main.runtime_execution._owner
            result = command()
            Path(main.settings.heavenly_graph_path).with_suffix(".owner.json").write_text(
                json.dumps(dict(pid=os.getpid(), thread=get_ident(), owner=main.runtime_execution._owner)),
                encoding="utf-8",
            )
            return result
        return await owner_call(execution, checked)

    async def checked_startup():
        await startup()
        # Keep autonomous cadence writes outside the request's zero-write observation.
        task = main._population_runtime_task
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await main._shutdown_character_cognition()
        await main._shutdown_siming_cognition()
        if seed_siege:
            inputs = await asyncio.wrap_future(main.runtime_execution.submit(lambda: _siege_inputs(main)))
            Path(main.settings.heavenly_graph_path).with_suffix(".inputs.json").write_text(
                json.dumps(inputs), encoding="utf-8",
            )
        main._dialogue_owner_call = checked_owner_call

    main._start_population_runtime_on_startup = checked_startup
    runtime_child_main(*args)


def signed_siege_fixture_child(*args):
    _run_observing_child(args, seed_siege=True)


def signed_owner_observation_child(*args):
    _run_observing_child(args, seed_siege=False)


def _ledger_state(main):
    path = Path(main.settings.heavenly_graph_path)
    ledger = path.with_name(path.name + ".gameplay.json")
    with sqlite3.connect(f"{ledger.as_uri()}?mode=ro", uri=True) as connection:
        connection.execute("BEGIN")
        tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        snapshot = {}
        for (table,) in tables:
            table_sql = '"' + table.replace('"', '""') + '"'
            cursor = connection.execute(f"SELECT * FROM {table_sql} LIMIT 0")
            columns = tuple(column[0] for column in cursor.description)
            ordering = ", ".join('"' + column.replace('"', '""') + '"' for column in columns)
            snapshot[table] = dict(
                columns=columns,
                rows=connection.execute(f"SELECT * FROM {table_sql} ORDER BY {ordering}").fetchall(),
            )
        return snapshot


def _post_with_fresh_owner_observation(client, main, path, payload):
    Path(main.settings.heavenly_graph_path).with_suffix(".owner.json").unlink(missing_ok=True)
    return client.post(path, json=payload)


def _assert_child_owner(main):
    observed = json.loads(Path(main.settings.heavenly_graph_path).with_suffix(".owner.json").read_text())
    assert observed["pid"] == main.app.state.runtime_process.process.pid != os.getpid()
    assert observed["thread"] == observed["owner"]


@pytest.mark.parametrize("path", SIGNED_PATHS[:4])
def test_siege_production_routes_authenticate_on_child_owner(monkeypatch, production_settings, path):
    import app.services.runtime_process as module

    main = production_settings
    monkeypatch.setattr(module, "CHILD_TARGET", signed_siege_fixture_child)
    with TestClient(main.app) as client:
        host = main.app.state.runtime_process
        inputs = json.loads(Path(main.settings.heavenly_graph_path).with_suffix(".inputs.json").read_text())
        payload = inputs[path]
        before = _ledger_state(main)
        forged = {**payload, "signature": "0" * 64}
        rejected = _post_with_fresh_owner_observation(client, main, path, forged)
        assert rejected.status_code == 200, rejected.text
        body = rejected.json()
        if path == SIGNED_PATHS[3]:
            assert body["committed"] is False
            assert body["error_code"] == "information_report_signature_invalid"
        else:
            assert body["evidence"]["committed"] is False
            assert body["evidence"]["failure"]["error_code"] == "siege_input_signature_invalid"
        assert _ledger_state(main) == before
        _assert_child_owner(main)

        malformed = _post_with_fresh_owner_observation(client, main, path, {"signature": "malformed"})
        assert malformed.status_code == 422, malformed.text
        assert _ledger_state(main) == before
        assert not Path(main.settings.heavenly_graph_path).with_suffix(".owner.json").exists()

        response = _post_with_fresh_owner_observation(client, main, path, payload)
        assert response.status_code == 200, response.text
        body = response.json()
        if path == SIGNED_PATHS[3]:
            assert body["committed"] is True, body
        else:
            assert body["evidence"]["committed"] is True, body
            if path == SIGNED_PATHS[2]:
                assert body["place"]["committed"] is True, body
            else:
                assert body["facility"]["committed"] is True, body
        assert len(_ledger_state(main)["events"]["rows"]) > len(before["events"]["rows"])
        _assert_child_owner(main)
    assert host.process.exitcode == 0


def test_gate_v2_exact_signed_retry_survives_production_child_restart(monkeypatch, production_settings):
    import app.services.runtime_process as module

    main = production_settings
    path = SIGNED_PATHS[1]
    monkeypatch.setattr(module, "CHILD_TARGET", signed_siege_fixture_child)
    with TestClient(main.app) as client:
        first_host = main.app.state.runtime_process
        fixture_path = Path(main.settings.heavenly_graph_path).with_suffix(".inputs.json")
        payload = json.loads(fixture_path.read_text(encoding="utf-8"))[path]
        response = _post_with_fresh_owner_observation(client, main, path, payload)
        assert response.status_code == 200, response.text
        first = response.json()
        assert first["facility_status"] == "committed", first
        for lane in ("evidence", "facility"):
            assert first[lane]["committed"] and first[lane]["committed_event_ids"], first
        _assert_child_owner(main)
    assert first_host.process.exitcode == 0

    monkeypatch.setattr(module, "CHILD_TARGET", signed_owner_observation_child)
    with TestClient(main.app) as client:
        second_host = main.app.state.runtime_process
        assert second_host.process.pid != first_host.process.pid
        before_retry = _ledger_state(main)
        response = _post_with_fresh_owner_observation(client, main, path, payload)
        assert response.status_code == 200, response.text
        retried = response.json()
        assert retried["facility_status"] == "committed", retried
        for lane in ("evidence", "facility"):
            assert retried[lane] == {**first[lane], "idempotency_status": "duplicate_replayed"}
        _assert_child_owner(main)
        assert _ledger_state(main) == before_retry
    assert second_host.process.exitcode == 0


def test_reference_data_production_signature_and_exact_retry_survive_child_restart(monkeypatch, production_settings):
    import app.services.runtime_process as module

    main = production_settings
    monkeypatch.setattr(module, "CHILD_TARGET", signed_owner_observation_child)
    receipt = _signed(ReferenceDatasetCommandReceipt(
        authority_ref=REFERENCE_DATA_SIGNER,
        receipt_id="receipt:production-register",
        command_type="information.register_dataset",
        idempotency_key="idempotency:production-register",
        expected_revision=0,
        causation_id="cause:production-register",
        correlation_id="correlation:production-register",
        submitted_at="2026-12-14T00:00:00Z",
        record=ReferenceDatasetRecord(
            dataset_ref="dataset:prices:production",
            provenance="authority fixture",
            license_ref="license:approved",
            schema_revision="1",
            digest="sha256:production-dataset",
            classification="reference",
            allowed_scopes=("world:fixture",),
            license_status="permitted",
        ),
        signature="0" * 64,
    ), REFERENCE_DATA_SECRET)
    payload = receipt.model_dump(mode="json")
    with TestClient(main.app) as client:
        first_host = main.app.state.runtime_process
        before = _ledger_state(main)
        invalid = _post_with_fresh_owner_observation(
            client, main, SIGNED_PATHS[4], {**payload, "signature": "0" * 64},
        )
        assert invalid.status_code == 200, invalid.text
        assert invalid.json()["failure"]["error_code"] == "reference_data_signature_invalid"
        assert _ledger_state(main) == before
        _assert_child_owner(main)
        malformed = _post_with_fresh_owner_observation(
            client, main, SIGNED_PATHS[4], {"signature": "malformed"},
        )
        assert malformed.status_code == 422, malformed.text
        assert _ledger_state(main) == before
        assert not Path(main.settings.heavenly_graph_path).with_suffix(".owner.json").exists()
        response = _post_with_fresh_owner_observation(client, main, SIGNED_PATHS[4], payload)
        assert response.status_code == 200, response.text
        first = response.json()
        assert first["committed"] is True, first
        assert len(first["committed_event_ids"]) == 1
        _assert_child_owner(main)
    assert first_host.process.exitcode == 0

    with TestClient(main.app) as client:
        second_host = main.app.state.runtime_process
        assert second_host.process.pid != first_host.process.pid
        before_retry = _ledger_state(main)
        response = _post_with_fresh_owner_observation(client, main, SIGNED_PATHS[4], payload)
        assert response.status_code == 200, response.text
        assert response.json() == {**first, "idempotency_status": "duplicate_replayed"}
        assert _ledger_state(main) == before_retry
        events = before_retry["events"]
        event_id_column = events["columns"].index("event_id")
        assert sum(row[event_id_column] in first["committed_event_ids"] for row in events["rows"]) == 1
        _assert_child_owner(main)
    assert second_host.process.exitcode == 0

    ledger = Path(main.settings.heavenly_graph_path)
    ledger = ledger.with_name(ledger.name + ".gameplay.json")
    with closing(sqlite3.connect(ledger)) as connection, connection:
        removed = connection.execute("DELETE FROM events WHERE event_id = ?", (first["committed_event_ids"][0],))
        assert removed.rowcount == 1

    with TestClient(main.app) as client:
        third_host = main.app.state.runtime_process
        assert third_host.process.pid != second_host.process.pid
        before_retry = _ledger_state(main)
        invalidated = _post_with_fresh_owner_observation(client, main, SIGNED_PATHS[4], payload)
        assert invalidated.status_code == 200, invalidated.text
        assert invalidated.json()["committed"] is False
        assert invalidated.json()["failure"]["error_code"] == "reference_data_replay_event_missing"
        assert _ledger_state(main) == before_retry
        _assert_child_owner(main)
    assert third_host.process.exitcode == 0

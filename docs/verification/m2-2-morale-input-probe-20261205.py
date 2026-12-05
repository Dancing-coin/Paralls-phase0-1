"""Executable Morale reader inputs, using the registered pack and real writers.

Run from the repository root with PYTHONPATH=backend and an F-drive TEMP.
This verifies inputs. It does not implement or exercise a GameplayReadAs reader.
"""

from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from app.gameplay.event_schema_registry import (
    create_stormnight_event_schema_registry,
    resolve_event_schema_ref,
)
from app.gameplay.event_store import DurableGameplayEventStore
from app.gameplay.morale_refold_runtime import MoraleRefoldAuthority
from app.gameplay.organization_qualification_runtime import (
    OrganizationQualificationAuthority,
    QualificationCommand,
    qualification_at,
)
from app.gameplay.pool_runtime import PoolDefinition


def main():
    root = Path(__file__).resolve().parents[2]
    pack = root / "packs/county_siege_morale_presence_1_0_2"
    fact_ref = "fact:unit:garrison-east:morale"
    fact = yaml.safe_load((pack / "fact_types/morale.yaml").read_text())[fact_ref]
    model = yaml.safe_load((pack / "models/morale_resolvers.yaml").read_text())["morale_refold@1"]
    assert fact["owner_ref"] == "Morale"
    assert fact["visibility"]["class"] == "faction"
    assert fact["visibility"]["learnable_by"] == ["faction:zhaoling-garrison"]
    organization = model["params"]["organization_ref"]
    role = model["params"]["role_ref"]
    assert organization == "organization:garrison:east@1"
    assert role == "role:garrison-defender@1"
    selector = fact["visibility"]["learnable_by"][0]
    schema = create_stormnight_event_schema_registry()
    event_keys = resolve_event_schema_ref(fact["event_schema_ref"])
    assert len(event_keys) == 7
    for event_type, version in event_keys:
        schema.require(event_type, version)

    definition = PoolDefinition(
        fact_type=fact_ref, lower=Decimal(0), upper=Decimal(100),
        initial=Decimal(100), aggregation_mode="distribution",
        refold_model_ref="morale_refold@1",
    )
    with TemporaryDirectory(prefix="morale-inputs-") as directory:
        path = Path(directory) / "inputs.db"
        store = DurableGameplayEventStore(path, event_schema_registry=schema)
        try:
            writer = MoraleRefoldAuthority(
                store=store, definitions={(organization, role): definition},
            )
            initialized = writer.initialize(
                organization_ref=organization, role_ref=role,
                command_id="morale-init", idempotency_key="morale-init", event_time=10,
            )
            assert initialized.committed
            event = store.get_event(initialized.committed_event_ids[0])
            assert (event.event_type, event.schema_version) in event_keys
            assert event.stream_id == fact_ref and event.event_time == 10
            assert event.stream_revision == 1
            grant = QualificationCommand(
                organization_ref=organization, subject_ref="character:guard-1",
                selector=selector, qualification_state="granted",
                effective_from_tick=10, effective_to_tick=30,
                command_id="faction-grant", idempotency_key="faction-grant",
                expected_revision=0,
            )
            result = OrganizationQualificationAuthority(store, current_tick=lambda: 5).record(grant)
            assert result.committed
        finally:
            store.close()

        reopened = DurableGameplayEventStore(path, event_schema_registry=schema)
        try:
            before = reopened.export_snapshot()
            vectors = (
                ("character:guard-1", selector, 9, "unknown"),
                ("character:guard-1", selector, 10, "allowed"),
                ("character:guard-1", selector, 29, "allowed"),
                ("character:guard-1", selector, 30, "denied"),
                ("character:guard-2", selector, 10, "unknown"),
                ("character:guard-1", "faction:other", 10, "unknown"),
                ("character:guard-1", role, 10, "unknown"),
            )
            for subject, selected, tick, expected in vectors:
                view = qualification_at(
                    reopened, organization_ref=organization, subject_ref=subject,
                    selector=selected, as_of_tick=tick, authoritative_tick=30,
                )
                assert view.status == expected, (subject, selected, tick, view)
            assert reopened.export_snapshot() == before
            projection = MoraleRefoldAuthority(
                store=reopened, definitions={(organization, role): definition},
            ).projection(fact_ref)
            assert projection.value == Decimal(100) and projection.source_revision == 1
        finally:
            reopened.close()
    print("schema_keys=7 qualification_vectors=7 durable_reopen=verified read_only=verified")
    print("morale_reader=not_run session_clock=not_run combined_checkpoint_tail=not_run")


if __name__ == "__main__":
    main()

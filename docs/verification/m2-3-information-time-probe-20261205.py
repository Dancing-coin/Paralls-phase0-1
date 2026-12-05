"""Diagnose the Information projection time contract using real writer fixtures.

Run from the repository root with PYTHONPATH=backend. Exit 1 means a formal
event_time <= known_time invariant violation was observed. No files are written.
"""

import json
from decimal import Decimal
from pathlib import Path
import runpy

from app.gameplay.event_schema_registry import create_stormnight_event_schema_registry
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.pool_runtime import PoolAuthorityService, PoolDefinition
from app.gameplay.read_as import GameplayReadAs
from app.gameplay.rule_pack_validator import load_pack


def main():
    root = Path(__file__).resolve().parents[2]
    fixtures = runpy.run_path(str(root / "backend/tests/test_siege_information_runtime.py"))
    store = GameplayEventStore(event_schema_registry=create_stormnight_event_schema_registry())
    initialized = PoolAuthorityService(store=store, owner_ref="Production").initialize(
        definition=PoolDefinition(
            fact_type="fact:facility:east-gate:integrity",
            lower=Decimal(0), upper=Decimal(100), initial=Decimal(72),
        ),
        command_id="time-audit-gate-init", idempotency_key="time-audit-gate-init",
        causation_id="time-audit-gate-init", correlation_id="time-audit", event_time=10,
    )
    assert initialized.committed
    source = store.get_event(initialized.committed_event_ids[0])
    receipt = fixtures["_signed_report_receipt"](source)
    authority = fixtures["_report_authority"](store)
    publication = authority.publish_siege_report(receipt=receipt, world_now=15)
    assert publication.committed
    report_event_id, = publication.report_append_result.committed_event_ids
    delivery_event_id, = publication.delivery_append_result.committed_event_ids
    update = authority.update_from_delivery(
        delivery=store.get_event(delivery_event_id),
        world_now=16,
        command_id="time-audit",
        idempotency_key="time-audit",
        correlation_id="time-audit",
    )
    assert update.committed
    pack = load_pack(
        root / "packs/county_siege_information",
        handlers={},
        owner_domains={"Information": "information"},
        command_fact_outputs={
            "information.update_knowledge": {"fact:information:siege:report_knowledge"},
        },
    )
    reader = GameplayReadAs(authority=authority, registry=pack.registry)
    before = store.export_snapshot()
    rows = []
    for tick in (15, 16, 20):
        for principal in (receipt.recipient_ref, "character:other"):
            projection = reader.read_as(
                principal=principal,
                scope={"report_ref": receipt.report_ref, "report_event_id": report_event_id},
                as_of_tick=tick,
                fact_types=("fact:information:siege:report", "fact:information:siege:report_knowledge"),
            )
            rows.append({
                "principal": principal,
                "as_of_tick": tick,
                "facts": [{
                    "fact_type": fact.fact_type_ref,
                    "event_time": fact.event_time,
                    "known_time": fact.known_time,
                    "freshness": fact.freshness,
                    "time_order_valid": fact.event_time <= fact.known_time <= tick,
                } for fact in projection.facts],
            })
    zero_writes = store.export_snapshot() == before
    violations = sum(not fact["time_order_valid"] for row in rows for fact in row["facts"])
    print(json.dumps({
        "source_event_type": source.event_type,
        "source_event_time": source.event_time,
        "rows": rows, "zero_writes": zero_writes, "violations": violations,
    }, indent=2))
    return int(violations > 0 or not zero_writes)


if __name__ == "__main__":
    raise SystemExit(main())

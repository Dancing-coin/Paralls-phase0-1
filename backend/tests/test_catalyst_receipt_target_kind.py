from app.models.mental_catalyst_contract import CatalystKind, MentalCatalystRequest
from app.services.mental_catalyst_processor import MentalCatalystProcessor


def request(request_id, target_ref, kind):
    return MentalCatalystRequest(
        request_id=request_id,
        kind=kind,
        target_ref=target_ref,
        intensity=0.8,
        issued_at=1,
        source_ref="siming.catalyst",
        reason="test",
    )


def populated_processor():
    processor = MentalCatalystProcessor()
    processor.process(
        request("one", "actor:1", CatalystKind.impulse),
        resistance=0.0,
        current_ts=10,
    )
    processor.process(
        request("two", "actor:1", CatalystKind.fact_reveal),
        resistance=0.0,
        current_ts=11,
    )
    processor.process(
        request("three", "actor:2", CatalystKind.impulse),
        resistance=0.0,
        current_ts=12,
    )
    return processor


def test_query_receipts_filters_by_target_ref():
    processor = populated_processor()

    assert [item.request_id for item in processor.query_receipts(target_ref="actor:1")] == [
        "one",
        "two",
    ]


def test_query_receipts_filters_by_kind():
    processor = populated_processor()

    assert [item.request_id for item in processor.query_receipts(kind=CatalystKind.impulse)] == [
        "one",
        "three",
    ]


def test_query_receipts_combines_target_and_kind_filters():
    processor = populated_processor()

    assert [
        item.request_id
        for item in processor.query_receipts(
            target_ref="actor:1", kind=CatalystKind.fact_reveal
        )
    ] == ["two"]


def test_query_receipts_returns_empty_for_unmatched_target_or_kind():
    processor = populated_processor()

    assert processor.query_receipts(
        target_ref="actor:missing", kind=CatalystKind.impulse
    ) == []

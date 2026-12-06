from app.models.mental_catalyst_contract import CatalystKind, CatalystReceipt, MentalCatalystRequest
from app.services.mental_catalyst_processor import MentalCatalystProcessor


def request(request_id):
    return MentalCatalystRequest(request_id=request_id, kind=CatalystKind.impulse,
        target_ref="actor:1", intensity=0.8, issued_at=1, source_ref="siming.catalyst", reason="test")


def populated_processor():
    processor = MentalCatalystProcessor()
    processor.process(request("accepted:1"), resistance=0.0, current_ts=10)
    processor.process(request("resisted:1"), resistance=0.5, current_ts=15)
    processor.process(request("immune:1"), resistance=1.0, current_ts=20)
    return processor


def test_query_receipts_filters_by_verdict():
    processor = populated_processor()
    assert [item.request_id for item in processor.query_receipts(receipt=CatalystReceipt.accepted)] == ["accepted:1"]
    assert processor.query_receipts(receipt=CatalystReceipt.immune)[0].accepted_at is None


def test_query_receipts_filters_accepted_time_inclusively():
    processor = populated_processor()
    assert [item.request_id for item in processor.query_receipts(after_ts=10, before_ts=10)] == ["accepted:1"]
    assert [item.request_id for item in processor.query_receipts(after_ts=11)] == []
    assert [item.request_id for item in processor.query_receipts(before_ts=10)] == ["accepted:1"]


def test_get_receipt_returns_matching_request_or_none():
    processor = populated_processor()
    assert processor.get_receipt("resisted:1") == processor.list_receipts()[1]
    assert processor.get_receipt("missing") is None


def test_get_receipt_stats_counts_each_verdict():
    processor = MentalCatalystProcessor()
    for index in range(3):
        processor.process(request(f"accepted:{index}"), resistance=0.0, current_ts=index)
    for index in range(2):
        processor.process(request(f"resisted:{index}"), resistance=0.5, current_ts=index)
    processor.process(request("immune:1"), resistance=1.0, current_ts=1)
    assert processor.get_receipt_stats() == {"accepted": 3, "resisted": 2, "immune": 1}


def test_query_receipts_without_filters_preserves_generation_order():
    processor = populated_processor()
    assert processor.query_receipts() == processor.list_receipts()

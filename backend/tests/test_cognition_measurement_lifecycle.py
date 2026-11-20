import json

from test_cognition_completion_revision import perceived, runtime


def test_ordinary_input_receive_time_is_frozen_into_the_l3_request():
    rt = runtime()
    try:
        advance = rt.prepare_cognition_job(
            source_kind="ingest_character_perceived_event",
            payload=perceived(ts=300),
        )
        l2_job = advance.next_job
        l2_output = rt._l2._gateway.complete_prepared_request(l2_job.request_json)
        l3_advance = rt.commit_cognition_result(l2_job, output=l2_output)
        request = json.loads(l3_advance.next_job.request_json)

        assert request["context"]["input_received_monotonic_ns"] > 0
    finally:
        rt.close()

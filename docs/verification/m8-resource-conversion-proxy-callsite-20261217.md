# Resource Conversion EventStore proxy callsite review

Date: 2026-12-17

## Scope and source identity

This review follows the H-A-1492 question about dynamic forwarding through `ResourceConversionService._RevalidatingStore`.

- Production envelope entry: `backend/app/main.py`, `_handle_envelope`, `resource_conversion` branch.
- Service: `backend/app/services/resource_conversion_service.py`, `ResourceConversionService.submit` and `_RevalidatingStore`.
- Existing behavior coverage: `backend/tests/test_resource_conversion_service.py`.

## Findings

The production envelope handler derives the actor resource stream, reads it from `gameplay_event_store`, builds the current resource projection, constructs `ResourceConversionService` with that same store, and calls `submit`.

`submit` validates the supplied projection against a fresh `read_stream` and stream head before constructing `_RevalidatingStore`. It then calls the wrapper's explicit `append_batch(batch)` method. That method performs the final authorization and policy revalidation before forwarding the batch to the source store.

The current production callsite therefore reaches the explicit append guard. The source does not show a dynamic attribute request on `_RevalidatingStore` after construction. Its unrestricted `__getattr__` remains available to any other caller that obtains or constructs the wrapper, while the repository callsite search found no other production construction or reference to the private wrapper.

The existing Resource Conversion service tests exercise successful durable append, duplicate reopen, zero-write rejection, and pre-append revalidation. They do not instrument `_RevalidatingStore.__getattr__`, and this review adds no runtime reachability claim for arbitrary injected or external callers.

## Limits

This is a repository callsite audit. It does not establish the complete external caller set or decide authorization policy, ReadAs semantics, or known-time semantics. No production or test source changed, and no pytest run was performed for this static review.

## Verification references

Harness `all` run `21545093931b4629bb0a8da6ba3e404e` completed its documentation, boundaries, drift, backend-contract, and godot-project profiles. It stopped at `character-agent-execution` because no Godot executable was configured. All remaining profiles were not executed. Harness cleanup passed. The full report is retained at `G:/paralls-verification/thread-a/architecture-v2-harness-all-20261217-01/harness-run-report.json`.

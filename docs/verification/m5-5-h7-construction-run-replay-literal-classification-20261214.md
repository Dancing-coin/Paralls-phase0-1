# M5-5 H7 Construction run replay literal classification

Date: 2026-12-14  
Scope: recheck Construction run event literals classified as same-class append-path candidates by the 2026-12-11 AST call-chain inventory.  
Classification: static source and call-chain audit.

## Findings

The attribution inventory contains five `event_type` literals for `gameplay.construction_production.run_started`, `run_finished`, and `run_failed@1` in `ConstructionProductionAuthority`. Each occurs on an existing-idempotency branch and is passed to `_validated_run_replay` from `settle_start_run`, `settle_recipe_production_start`, `settle_recipe_production_finish`, `settle_recipe_production_failure`, or `settle_finish_run`.

`_validated_run_replay` reads the idempotency record, prior transaction and events, then calls `replay_duplicate` and, for lifecycle batches, `validate_production_process_transaction`. It contains no append call. Failure paths return `_rejected_append`, which constructs an `AppendBatchResult` with `committed=False` and does not persist an event. These five literal occurrences are replay-validation inputs and must not be counted as producer calls.

The new-command path is separate. `settle_start_run` and `settle_finish_run` construct result batches, while package start/finish/failure methods route accepted commands through those settlement methods. `_append_run_batch` optionally extends the result with Production Process lifecycle events using `with_production_process`, then calls `GameplayEventStore.append_batch`. `with_production_process` builds the lifecycle event vector and returns the combined batch. These are the persistence paths for the result and any derived lifecycle facts, subject to the runtime branch and validation conditions.

## Evidence and limits

The raw candidate inventory is `F:/paralls-verification/thread-a/a-owner-writer-attribution-20261211-01/event-call-persistence-attribution.tsv`. Source checks covered `backend/app/gameplay/construction_production_runtime.py` (`_validated_run_replay`, `_append_run_batch`, `_rejected_append`, and the run settlement callers) and `backend/app/gameplay/production_process_runtime.py` (`with_production_process`, event-vector construction, and replay validation).

This corrects the classification of five existing-receipt literals only. It does not establish production reachability for all run outcomes, canonical Owner or FactType mapping, schema/Pack activation, production configuration, or complete H7 closure. No runtime, schema, Pack, mapping, snapshot, or test file changed.

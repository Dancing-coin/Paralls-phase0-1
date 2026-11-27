from __future__ import annotations

from app.world_runtime.temporal_contracts import verify_temporal_authorization


class AttentionTemporalConsumer:
    """Applies only Population-confirmed world-time recovery to the ledger owner."""

    def __init__(self, *, store, world_ref: str):
        self.store = store
        self.world_ref = world_ref
        self.last_errors: tuple[tuple[str, str], ...] = ()

    def validate_recovery_tick(self, actor_id, tick_id, source_kind, game_time_start, game_time_end):
        if source_kind != "world_tick" or not actor_id:
            return False
        source = self._source_record(tick_id)
        if source is None:
            return False
        source_event_id, record = source
        cadence = record.get("cadence") if isinstance(record, dict) else None
        pins = record.get("time_pins") if isinstance(record, dict) else None
        if (not isinstance(cadence, dict) or not isinstance(pins, dict)
                or cadence.get("cadence_id") != tick_id
                or cadence.get("world_ref") != self.world_ref
                or type(cadence.get("window_start")) is not int
                or type(cadence.get("window_end")) is not int
                or cadence.get("window_start") != game_time_start
                or cadence.get("window_end") != game_time_end
                or pins.get("window_start") != game_time_start
                or pins.get("confirmation_boundary") != game_time_end
                or pins.get("temporal_authorization_issuer_ref")
                != f"world_runtime.population_cadence:{self.world_ref}"
                or not verify_temporal_authorization(
                    pins=pins,
                    expected_participant="actor_gameplay.character_attention",
                    expected_cutoff=game_time_end,
                    expected_timeline=f"population:{self.world_ref}",
                    grant_key="attention",
                )):
            return False
        revocations = self.store.read_stream(f"population-cadence-revocation:{self.world_ref}")
        if any(event.payload.get("source_cadence_event_id") == source_event_id
               for event in revocations):
            return False
        # Cadence proves elapsed world time, not the actor's recovery condition.
        # No durable activity-state source currently covers the full interval.
        return False

    def advance(self, driver, *, owner, actor_ids) -> None:
        if driver.world_runtime.is_paused():
            self.last_errors = ()
            return
        window_size = driver.window_size
        errors = []
        for actor_id in actor_ids:
            receipts = owner.store.list_receipts(actor_id, "attention_recovery_tick")
            if any(item.get("test_only") is not False for item in receipts.values()):
                errors.append((actor_id, "attention_recovery_source_unverified"))
                continue
            applied_by_end = {
                item["game_time_end"]: item
                for item in receipts.values()
            }
            expected_revision = max((item["revision"] for item in receipts.values()), default=0)
            recovery_cursor = max(applied_by_end, default=0)
            for game_time_start in range(recovery_cursor, driver.current_tick, window_size):
                game_time_end = game_time_start + window_size
                if game_time_end > driver.current_tick:
                    break
                tick_id = f"cadence:{self.world_ref}:{game_time_start}"
                source = self._source_record(tick_id)
                if source is None:
                    errors.append((actor_id, "attention_recovery_source_unverified"))
                    break
                source_event_id, _record = source
                if self._source_is_revoked(source_event_id):
                    continue
                if not self.validate_recovery_tick(
                    actor_id, tick_id, "world_tick", game_time_start, game_time_end,
                ):
                    errors.append((actor_id, "attention_recovery_activity_state_unverified"))
                    break
                previous = applied_by_end.get(game_time_end)
                if previous is not None:
                    if previous.get("tick_id") != tick_id:
                        errors.append((actor_id, "attention_recovery_tick_conflict"))
                        break
                    continue
                try:
                    owner.apply_recovery_tick(
                        actor_id=actor_id,
                        tick_id=tick_id,
                        source_kind="world_tick",
                        game_time_start=game_time_start,
                        game_time_end=game_time_end,
                        expected_revision=expected_revision,
                    )
                except ValueError as error:
                    errors.append((actor_id, str(error)))
                    break
                expected_revision += 1
        self.last_errors = tuple(errors)

    def _source_record(self, tick_id):
        result = self.store.get_by_idempotency(
            "world_runtime.cadence", f"population-runtime:{tick_id}",
        )
        if result is None or not result.committed_event_ids:
            return None
        source_event_id = result.committed_event_ids[0]
        return source_event_id, self.store.get_event(source_event_id).payload

    def _source_is_revoked(self, source_event_id) -> bool:
        if source_event_id is None:
            return False
        return any(
            event.payload.get("source_cadence_event_id") == source_event_id
            for event in self.store.read_stream(f"population-cadence-revocation:{self.world_ref}")
        )


__all__ = ["AttentionTemporalConsumer"]

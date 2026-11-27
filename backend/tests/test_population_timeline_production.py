"""Backend-owned timeline follows confirmed cadence, including durable reopen."""
import asyncio
from dataclasses import replace

import pytest

from test_combat_faction_admin_application import runtime
from app.population_continuity.runtime_publication import RuntimeCadencePublisher
from app.world_runtime.temporal_contracts import verify_temporal_authorization


@pytest.mark.asyncio
async def test_runtime_timeline_is_owned_and_resumes_confirmed_cadence(runtime):
    main, payload, start = runtime

    async def command(fn):
        return await asyncio.wrap_future(main.runtime_execution.submit(fn))

    def snapshot():
        driver = main._population_runtime_driver
        return driver.clock.timeline, driver.clock.temporal_profile, driver.current_tick

    timeline, profile, before = await command(snapshot)
    assert timeline.timeline_id == "population:" + payload["world_ref"]
    assert timeline.world_scope_ref == payload["world_ref"]
    assert timeline.advancement_owner_ref == "population-driver:" + payload["world_ref"]
    assert timeline.current_step == before
    assert timeline.profile_revision == profile.revision == "population-seconds:v1"
    assert profile.canonical_unit_ref == "second"

    def invalid_sources():
        driver = main._population_runtime_driver
        original = driver.mapping
        rows = main.gameplay_event_store.read_events()
        for change in ({"source_unit_ref": "frame"}, {"revision": "stale"},
                       {"target_timeline_ref": "population:other"}):
            driver.mapping = replace(original, **change)
            try:
                assert driver.tick(driver.current_tick + driver.window_size).rejected_windows
            finally:
                driver.mapping = original
        assert main.gameplay_event_store.read_events() == rows
        with pytest.raises(ValueError, match="mapped_advance_required"):
            driver.clock.advance(before + driver.window_size)

    await command(invalid_sources)

    def rejected():
        driver = main._population_runtime_driver
        original = driver.publish_window
        original_pinned = driver._pinned_publisher
        driver.publish_window = lambda cadence: None
        driver._pinned_publisher = None
        try:
            return driver.tick(driver.current_tick + driver.window_size)
        finally:
            driver.publish_window = original
            driver._pinned_publisher = original_pinned

    assert (await command(rejected)).rejected_windows
    assert await command(snapshot) == (timeline, profile, before)

    def advance():
        driver = main._population_runtime_driver
        return driver.tick(driver.current_tick + driver.window_size)

    result = await command(advance)
    assert result.published_cadence_ids and not result.rejected_windows
    advanced, _, confirmed = await command(snapshot)
    assert confirmed > before
    assert advanced.current_step == confirmed
    assert advanced.authoritative_revision == timeline.authoritative_revision + 1
    await main._stop_population_runtime_on_shutdown()
    await start()
    reopened, _, cursor = await command(snapshot)
    assert reopened.timeline_id == timeline.timeline_id
    assert reopened.advancement_owner_ref == timeline.advancement_owner_ref
    assert reopened.profile_revision == profile.revision
    # Startup can confirm another legitimate cadence; it cannot rewind.
    assert cursor >= confirmed
    assert reopened.current_step == cursor


@pytest.mark.asyncio
async def test_confirmed_cadence_has_a_dedicated_attention_recovery_grant(runtime):
    main, _payload, _start = runtime

    async def command(fn):
        return await asyncio.wrap_future(main.runtime_execution.submit(fn))

    def advance_and_read_pins():
        driver = main._population_runtime_driver
        result = driver.tick(driver.current_tick + driver.window_size)
        assert result.published_cadence_ids and not result.rejected_windows
        return driver, driver.publish_window.confirmed_time_pins()

    driver, pins = await command(advance_and_read_pins)
    cutoff = pins["confirmation_boundary"]
    timeline = driver.clock.timeline.timeline_id

    assert verify_temporal_authorization(
        pins=pins,
        expected_participant="actor_gameplay.character_attention",
        expected_cutoff=cutoff,
        expected_timeline=timeline,
        grant_key="attention",
    )
    assert not verify_temporal_authorization(
        pins=pins,
        expected_participant="actor_gameplay.character_cognition",
        expected_cutoff=cutoff,
        expected_timeline=timeline,
        grant_key="attention",
    )
    assert not verify_temporal_authorization(
        pins=pins,
        expected_participant="actor_gameplay.resource_domain",
        expected_cutoff=cutoff,
        expected_timeline=timeline,
        grant_key="attention",
    )


@pytest.mark.asyncio
async def test_durable_attention_requires_activity_evidence_before_recovery(runtime):
    main, _payload, start = runtime
    await main._stop_population_runtime_on_shutdown()
    main.settings = main.settings.model_copy(update={"character_attention_durable_l2_enabled": True})
    await start()

    runtime_loop = main.character_agent_runtime
    owner, _profile_revision = runtime_loop._perceived_l2_attention

    async def command(fn):
        return await asyncio.wrap_future(main.runtime_execution.submit(fn))

    def skip_two_recovery_callbacks():
        driver = main._population_runtime_driver
        callback = driver.on_confirmed_time
        driver.on_confirmed_time = None
        revoked_cadence_id = None
        try:
            for index in range(2):
                result = driver.tick(driver.current_tick + driver.window_size)
                assert result.published_cadence_ids and not result.rejected_windows
                if index == 0:
                    revoked_cadence_id = driver.world_runtime.latest_confirmation.cadence_id
                    result = driver.publish_window.revoke_cadence(
                        cadence_id=revoked_cadence_id,
                        reason_code="attention_recovery_test_revocation",
                        caller_principal_ref=RuntimeCadencePublisher.CADENCE_REVOCATION_PRINCIPAL,
                    )
                    assert result.committed
        finally:
            driver.on_confirmed_time = callback
        main.attention_temporal_consumer.advance(
            driver,
            owner=owner,
            actor_ids=driver.world_runtime.roster.actor_ids,
        )
        cadence_id = driver.world_runtime.latest_confirmation.cadence_id
        record = owner.store.read_receipt(
            driver.world_runtime.roster.actor_ids[0],
            kind="attention_recovery_tick",
            key=cadence_id,
        )
        actor_id = driver.world_runtime.roster.actor_ids[0]
        receipts = owner.store.list_receipts(actor_id, "attention_recovery_tick")
        revoked_receipt = owner.store.read_receipt(
            actor_id, kind="attention_recovery_tick", key=revoked_cadence_id,
        )
        return driver, cadence_id, record, receipts, revoked_cadence_id, revoked_receipt

    _driver, cadence_id, receipt, receipts, revoked_cadence_id, revoked_receipt = await command(
        skip_two_recovery_callbacks,
    )
    assert receipt is None
    assert receipts == {}
    assert revoked_receipt is None
    consumer = main.attention_temporal_consumer
    actor_id = main._population_runtime_driver.world_runtime.roster.actor_ids[0]
    cadence_source = main.gameplay_event_store.get_by_idempotency(
        "world_runtime.cadence", f"population-runtime:{cadence_id}",
    )
    cadence_record = main.gameplay_event_store.get_event(
        cadence_source.committed_event_ids[0],
    ).payload
    window_start = cadence_record["cadence"]["window_start"]
    window_end = cadence_record["cadence"]["window_end"]
    assert not consumer.validate_recovery_tick(
        actor_id, cadence_id, "world_tick", window_start, window_end,
    )
    assert not consumer.validate_recovery_tick(
        actor_id, cadence_id, "provider_wait", window_start, window_end,
    )
    assert not consumer.validate_recovery_tick(
        actor_id, "cadence:unconfirmed:86400", "world_tick", 86400, 172800,
    )
    revoked_receipt_source = main.gameplay_event_store.get_by_idempotency(
        "world_runtime.cadence", f"population-runtime:{revoked_cadence_id}",
    )
    revoked_record = main.gameplay_event_store.get_event(
        revoked_receipt_source.committed_event_ids[0],
    ).payload
    assert not consumer.validate_recovery_tick(
        actor_id, revoked_cadence_id, "world_tick",
        revoked_record["cadence"]["window_start"], revoked_record["cadence"]["window_end"],
    )
    assert (actor_id, "attention_recovery_activity_state_unverified") in consumer.last_errors
    with pytest.raises(ValueError, match="attention_recovery_source_unverified"):
        owner.apply_recovery_tick(
            actor_id=actor_id,
            tick_id=cadence_id,
            source_kind="world_tick",
            game_time_start=window_start,
            game_time_end=window_end,
            expected_revision=owner.snapshot(actor_id)["recovery_revision"],
        )
    before_unconfirmed = owner.store.list_receipts(actor_id, "attention_recovery_tick")
    with pytest.raises(ValueError, match="attention_recovery_source_unverified"):
        owner.apply_recovery_tick(
            actor_id=actor_id,
            tick_id="cadence:unconfirmed:86400",
            source_kind="world_tick",
            game_time_start=86400,
            game_time_end=172800,
            expected_revision=owner.snapshot(actor_id)["recovery_revision"],
        )
    assert owner.store.list_receipts(actor_id, "attention_recovery_tick") == before_unconfirmed

    await main._stop_population_runtime_on_shutdown()
    await start()
    reopened_owner, _profile_revision = main.character_agent_runtime._perceived_l2_attention

    def read_reopened_receipt():
        actor_id = main._population_runtime_driver.world_runtime.roster.actor_ids[0]
        return reopened_owner.store.read_receipt(
            actor_id, kind="attention_recovery_tick", key=cadence_id,
        )

    assert await command(read_reopened_receipt) is None

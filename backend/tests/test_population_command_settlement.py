from __future__ import annotations

from app.character_agent.profile.registry import CharacterProfileRegistry
from app.gameplay.event_store import GameplayEventStore
from app.gameplay.models import GameplayOutboxEntry
from app.gameplay.settlement_plan import build_atomic_event_batch
from app.gameplay.shared_contracts import GameplayCommandEnvelope
from app.gameplay.daily_rhythm_runtime import DailyRhythmRuntime
from app.population_continuity.daily_rhythm_projection import DailyRhythmProjection
from app.gameplay.survival_runtime import SurvivalAuthority
from app.models.gameplay_grant import GrantKind
from app.models.mental_catalyst_contract import CatalystKind, CatalystReceipt, MentalCatalystRequest
from app.population_continuity.activation import ProfileActivationAuthority
from app.population_continuity.models import ActivationGrant, BatchIntentCandidate, WorldModeProfile
from app.population_continuity.batch import ContinuityMergeAuthority, PopulationPlanner
from app.population_continuity.social_input import FrozenSocialPlanningInput
from app.population_continuity.source_inputs import HouseholdScheduleInput, OrganizationScheduleInput
from app.gameplay.organization_government_runtime import OrganizationAuthority
from app.gameplay.p5.social_knowledge import SocialFactAuthority
from app.services.catalyst_command_adapter import CatalystCommandAdapter
from app.services.population_command_settlement import PopulationCommandSettlement
from app.services.mental_catalyst_processor import MentalCatalystProcessor

from test_identity_continuity import PROFILE_DIR
from test_p5_social_knowledge import _registry as social_registry


WORLD = "world:bakery-district"
ACTOR = "character:char_a"


def _command(command_type: str, *, revisions=None, payload=None, request_id="request:k1", submitted_at="120"):
    return GameplayCommandEnvelope(
        command_id=f"command:{request_id}",
        command_type=command_type,
        command_version=1,
        principal_ref="system:siming" if command_type.startswith(("survival.", "morale.", "information.")) else "world_runtime.cadence",
        actor_ref=ACTOR,
        project_ref=WORLD,
        idempotency_key=request_id,
        expected_revisions=revisions or {},
        causation_id=f"cause:{request_id}",
        correlation_id=f"corr:{request_id}",
        source_ref="siming" if command_type.startswith(("survival.", "morale.", "information.")) else "world_runtime.cadence",
        submitted_at=submitted_at,
        payload=payload or {},
    )


def _queue(store, command, suffix="first"):
    outbox_id = f"outbox:{command.command_id}:{suffix}"
    batch = build_atomic_event_batch(
        command_id=f"admission:{command.command_id}:{suffix}",
        principal_ref="test:command-admission",
        stream_id=f"command-admission:{command.command_id}:{suffix}",
        expected_revision=0,
        event_specs=[("test.command.admitted", {"command_id": command.command_id})],
        idempotency_key=f"admission:{command.idempotency_key}:{suffix}",
        causation_id=command.causation_id,
        correlation_id=command.correlation_id,
    )
    batch.outbox_entries.append(GameplayOutboxEntry(
        outbox_id=outbox_id, transaction_id=batch.transaction_id,
        event_id=batch.events[0].event_id, global_sequence=0,
        topic="command", audience="owner",
        payload_projection={"command": command.model_dump(mode="json")},
    ))
    assert store.append_batch(batch).committed
    return outbox_id


def _activation_setup(store):
    grant = ActivationGrant(
        profile_ref=ACTOR, world_ref=WORLD, package_revision="package:k1",
        policy_revision="policy:k1", scope_grant=("actor:self",),
    )
    authority = ProfileActivationAuthority(
        registry=CharacterProfileRegistry.from_directory(PROFILE_DIR),
        store=store, grants=(grant,),
    )
    return authority


def _settlement(store, *, activation_authority=None, daily_rhythm=None):
    return PopulationCommandSettlement(
        store=store,
        activation_authority=activation_authority,
        survival_authority=SurvivalAuthority(store=store),
        daily_rhythm=daily_rhythm or DailyRhythmRuntime(None, store=store),
    )


def test_activation_command_commits_owner_event_and_delivers_outbox():
    store = GameplayEventStore()
    authority = _activation_setup(store)
    stream = f"population:{WORLD}"
    command = _command(
        "population.activate_character",
        revisions={stream: store.get_stream_head(stream)},
        payload={"batch_ref": "batch:k1", "reason": "relationship_negotiation", "scope": "actor:self"},
    )
    outbox_id = _queue(store, command)

    result = _settlement(store, activation_authority=authority).process_pending()

    assert result == [(outbox_id, "delivered")]
    event, = store.read_stream(stream, event_type="population.activation.committed")
    assert event.causation_id == command.causation_id
    assert event.payload["profile_ref"] == ACTOR
    assert store.get_outbox(outbox_id).delivery_state == "delivered"


def test_activation_command_replay_does_not_duplicate_owner_event():
    store = GameplayEventStore()
    authority = _activation_setup(store)
    stream = f"population:{WORLD}"
    command = _command(
        "population.activate_character",
        revisions={stream: 0},
        payload={"batch_ref": "batch:k1", "reason": "relationship_negotiation", "scope": "actor:self"},
    )
    first = _queue(store, command, "first")
    settlement = _settlement(store, activation_authority=authority)

    settlement.process_pending()
    assert store.get_outbox(first).delivery_state == "delivered"
    second = _queue(store, command, "duplicate")
    assert settlement.process_pending() == [(second, "delivered")]
    assert len(store.read_stream(stream, event_type="population.activation.committed")) == 1


def _accepted_impulse(store, *, request_id="impulse:k1", expires_at=300):
    request = MentalCatalystRequest(
        request_id=request_id, kind=CatalystKind.impulse, target_ref=ACTOR,
        intensity=0.8, issued_at=120, expires_at=expires_at,
        source_ref="siming", reason="witnessed_danger",
        payload={"evidence_refs": ["fact:danger"]},
    )
    response = MentalCatalystProcessor().process(request, 0.0, 120)
    return CatalystCommandAdapter().convert_catalyst_to_command(
        request, response, {f"gameplay:survival:{ACTOR}": store.get_stream_head(f"gameplay:survival:{ACTOR}")}
    )


def test_impulse_command_commits_survival_fact_and_delivers_outbox():
    store = GameplayEventStore()
    command = _accepted_impulse(store)
    outbox_id = _queue(store, command)

    result = _settlement(store).process_pending()

    assert result == [(outbox_id, "delivered")]
    event, = store.read_stream(f"gameplay:survival:{ACTOR}", event_type="gameplay.survival.state_applied")
    assert event.causation_id == command.causation_id
    assert event.payload["state"]["state_ref"] == "state:fatigued"
    assert event.payload["command_expected_revisions"] == command.expected_revisions


def test_impulse_command_replay_does_not_add_duplicate_fatigue():
    store = GameplayEventStore()
    command = _accepted_impulse(store, request_id="impulse:replay")
    first = _queue(store, command, "first")
    settlement = _settlement(store)

    settlement.process_pending()
    assert store.get_outbox(first).delivery_state == "delivered"
    second = _queue(store, command, "duplicate")
    assert settlement.process_pending() == [(second, "delivered")]
    assert len(store.read_stream(f"gameplay:survival:{ACTOR}", event_type="gameplay.survival.state_applied")) == 1


def test_expired_impulse_command_is_terminal_without_survival_fact():
    store = GameplayEventStore()
    command = _accepted_impulse(store, request_id="impulse:expired-terminal", expires_at=300)
    outbox_id = _queue(store, command)

    result = _settlement(store).process_pending(current_tick=300)

    assert result == [(outbox_id, "expired")]
    assert store.get_outbox(outbox_id).delivery_state == "delivered"
    assert store.get_outbox(outbox_id).attempt_count == 0
    assert store.read_stream(f"gameplay:survival:{ACTOR}", event_type="gameplay.survival.state_applied") == []


def test_unexpired_impulse_command_uses_survival_owner():
    store = GameplayEventStore()
    command = _accepted_impulse(store, request_id="impulse:valid-terminal", expires_at=300)
    outbox_id = _queue(store, command)

    assert _settlement(store).process_pending(current_tick=299) == [(outbox_id, "delivered")]
    assert len(store.read_stream(f"gameplay:survival:{ACTOR}", event_type="gameplay.survival.state_applied")) == 1


def test_revision_conflict_keeps_command_retryable_without_world_fact():
    store = GameplayEventStore()
    command = _accepted_impulse(store, request_id="impulse:stale")
    stream = f"gameplay:survival:{ACTOR}"
    store.append_batch(build_atomic_event_batch(
        command_id="seed:revision", principal_ref="test", stream_id=stream, expected_revision=0,
        event_specs=[("test.revision.seeded", {})], idempotency_key="seed:revision",
        causation_id="seed:revision", correlation_id="seed:revision",
    ))
    outbox_id = _queue(store, command)

    result = _settlement(store).process_pending()

    assert result == [(outbox_id, "retryable:revision_conflict")]
    assert store.get_outbox(outbox_id).delivery_state == "retryable"
    assert store.read_stream(stream, event_type="gameplay.survival.state_applied") == []


def _accepted_opportunity(store, *, request_id="opportunity:k1"):
    daily = DailyRhythmRuntime(None, store=store)
    actor_id = ACTOR.removeprefix("character:")
    daily.initialize(actor_id)
    stream = f"daily-rhythm:{actor_id}"
    request = MentalCatalystRequest(
        request_id=request_id, kind=CatalystKind.opportunity, target_ref=ACTOR,
        intensity=0.8, issued_at=120, source_ref="siming", reason="new_opportunity",
    )
    response = MentalCatalystProcessor().process(request, 0.0, 120)
    command = CatalystCommandAdapter().convert_catalyst_to_command(
        request, response, {stream: store.get_stream_head(stream)}
    )
    return daily, command


def test_opportunity_command_updates_daily_rhythm_owner_fact():
    store = GameplayEventStore()
    daily, command = _accepted_opportunity(store)
    outbox_id = _queue(store, command)

    result = _settlement(store, daily_rhythm=daily).process_pending()

    assert result == [(outbox_id, "delivered")]
    actor_id = ACTOR.removeprefix("character:")
    event, = store.read_stream(f"daily-rhythm:{actor_id}", event_type="daily_rhythm.state_updated")
    assert event.causation_id == command.causation_id
    assert DailyRhythmProjection(store).read(actor_id)["need_pressure"] < 0.1
    assert store.get_outbox(outbox_id).delivery_state == "delivered"


def test_opportunity_command_replay_does_not_lower_pressure_twice():
    store = GameplayEventStore()
    daily, command = _accepted_opportunity(store, request_id="opportunity:replay")
    first = _queue(store, command, "first")
    settlement = _settlement(store, daily_rhythm=daily)

    settlement.process_pending()
    actor_id = ACTOR.removeprefix("character:")
    events_before = store.read_stream("daily-rhythm:" + actor_id, event_type="daily_rhythm.state_updated")
    second = _queue(store, command, "duplicate")
    assert settlement.process_pending() == [(second, "delivered")]
    events_after = store.read_stream("daily-rhythm:" + actor_id, event_type="daily_rhythm.state_updated")
    assert len(events_after) == len(events_before) == 1
    assert events_after[-1].payload["state"]["need_pressure"] == events_before[-1].payload["state"]["need_pressure"]


def test_fact_reveal_without_fact_ref_stays_in_outbox():
    store = GameplayEventStore()
    command = _command("information.reveal_fact", payload={"effective_intensity": 0.8})
    outbox_id = _queue(store, command)

    result = _settlement(store).process_pending()

    assert result == [(outbox_id, "retryable:information_fact_ref_missing")]
    assert len(result) == 1
    assert store.get_outbox(outbox_id).delivery_state == "retryable"
    assert store.read_events(event_type="information.fact_revealed") == []


def _accepted_fact_reveal(store, *, request_id="fact-reveal:k1"):
    actor_id = ACTOR.removeprefix("character:")
    stream_id = f"information:{actor_id}"
    request = MentalCatalystRequest(
        request_id=request_id, kind=CatalystKind.fact_reveal, target_ref=ACTOR,
        intensity=0.8, issued_at=120, source_ref="siming", reason="witnessed_evidence",
        payload={"fact_ref": "fact:bell:heard", "evidence_refs": ["evidence:bell"]},
    )
    response = MentalCatalystProcessor().process(request, 0.0, 120)
    command = CatalystCommandAdapter().convert_catalyst_to_command(
        request, response, {stream_id: store.get_stream_head(stream_id)}
    )
    return command


def test_fact_reveal_command_commits_information_owner_event_and_delivers():
    store = GameplayEventStore()
    command = _accepted_fact_reveal(store)
    outbox_id = _queue(store, command)

    result = _settlement(store).process_pending()

    assert result == [(outbox_id, "delivered")]
    event, = store.read_events(event_type="information.fact_revealed")
    assert event.payload["actor_ref"] == ACTOR
    assert event.payload["fact_ref"] == "fact:bell:heard"
    assert event.causation_id == command.causation_id


def test_fact_reveal_command_replay_does_not_duplicate_fact():
    store = GameplayEventStore()
    command = _accepted_fact_reveal(store, request_id="fact-reveal:replay")
    first = _queue(store, command, "first")
    settlement = _settlement(store)
    settlement.process_pending()
    second = _queue(store, command, "duplicate")

    assert settlement.process_pending() == [(second, "delivered")]
    assert store.get_outbox(first).delivery_state == "delivered"
    assert len(store.read_events(event_type="information.fact_revealed")) == 1


def test_fact_reveal_catalyst_command_is_queryable_after_owner_settlement():
    store = GameplayEventStore()
    request = MentalCatalystRequest(
        request_id="fact-reveal:query", kind=CatalystKind.fact_reveal, target_ref=ACTOR,
        intensity=0.8, issued_at=120, source_ref="siming", reason="witnessed_evidence",
        payload={"fact_ref": "fact:bell:heard"},
    )
    response = MentalCatalystProcessor().process(request, 0.0, 120)
    command = CatalystCommandAdapter().convert_catalyst_to_command(
        request, response, {f"information:{ACTOR.removeprefix('character:')}": 0}
    )
    outbox_id = _queue(store, command)

    assert _settlement(store).process_pending() == [(outbox_id, "delivered")]
    assert [event.payload["fact_ref"] for event in store.read_stream(
        f"information:{ACTOR.removeprefix('character:')}", event_type="information.fact_revealed"
    )] == ["fact:bell:heard"]


def test_fact_reveal_catalyst_admission_settles_through_information_owner():
    store = GameplayEventStore()
    processor = MentalCatalystProcessor(command_store=store)
    request = MentalCatalystRequest(
        request_id="fact-reveal:admitted", kind=CatalystKind.fact_reveal, target_ref=ACTOR,
        intensity=0.8, issued_at=120, source_ref="siming", reason="witnessed_evidence",
        payload={"fact_ref": "fact:bell:heard"},
    )

    receipt = processor.process(request, 0.0, 120)
    outbox, = store.list_outbox(topic="command")
    settlement = _settlement(store)
    result = settlement.process_pending()

    assert receipt.receipt == CatalystReceipt.accepted
    assert result == [(outbox.outbox_id, "delivered")]
    assert settlement.information_authority.list_revealed_facts(ACTOR)[0].payload["fact_ref"] == "fact:bell:heard"


def test_fact_reveal_without_fact_ref_remains_retryable():
    store = GameplayEventStore()
    request = MentalCatalystRequest(
        request_id="fact-reveal:missing", kind=CatalystKind.fact_reveal, target_ref=ACTOR,
        intensity=0.8, issued_at=120, source_ref="siming", reason="witnessed_evidence",
    )
    response = MentalCatalystProcessor().process(request, 0.0, 120)
    command = CatalystCommandAdapter().convert_catalyst_to_command(
        request, response, {f"information:{ACTOR.removeprefix('character:')}": 0}
    )
    outbox_id = _queue(store, command)

    assert _settlement(store).process_pending() == [(outbox_id, "retryable:information_fact_ref_missing")]
    assert store.get_outbox(outbox_id).delivery_state == "retryable"


def test_opportunity_without_daily_rhythm_revision_pin_stays_in_outbox():
    store = GameplayEventStore()
    request = MentalCatalystRequest(
        request_id="opportunity:missing-pin", kind=CatalystKind.opportunity, target_ref=ACTOR,
        intensity=0.8, issued_at=120, source_ref="siming", reason="new_opportunity",
    )
    response = MentalCatalystProcessor().process(request, 0.0, 120)
    command = CatalystCommandAdapter().convert_catalyst_to_command(request, response, {})
    outbox_id = _queue(store, command)

    result = _settlement(store).process_pending()

    assert result == [(outbox_id, "retryable:revision_pin_missing")]
    assert len(result) == 1
    assert store.get_outbox(outbox_id).delivery_state == "retryable"


def _scheduled_supply(store):
    social = SocialFactAuthority(registry=social_registry(), store=store)
    social.record_household_membership(
        command_id="seed:k1:household", household_ref="household:bakery",
        member_ref=ACTOR, relation_kind="member", membership_status="active",
        effective_from="2026-08-13T00:00:00Z", effective_to=None,
        residence_ref="residence:bakery", visibility=f"actor:{ACTOR}",
        recipient_ref=ACTOR, observed_at="2026-08-13T00:00:00Z",
    )
    organization = OrganizationAuthority(store=store)
    organization.record_schedule(
        command_id="seed:k1:schedule", organization_ref="org:bakery",
        recipient_ref=ACTOR, membership_ref="membership:k1",
        assignment_ref="assignment:k1", role="baker", shift_ref="shift:k1",
        operating_window_ref="window:k1", work_order_ref="work:bread",
        effective_from="2026-08-13T00:00:00Z", effective_to=None,
        visibility_scope=f"actor:{ACTOR}",
    )
    observed = "2026-08-13T00:00:00Z"
    social_input = FrozenSocialPlanningInput.freeze(
        recipient_ref=ACTOR, observed_at=observed,
        view=social.view_for(recipient_ref=ACTOR, now=observed),
    )
    household = HouseholdScheduleInput.freeze(
        recipient_ref=ACTOR, observed_at=observed,
        view=social.household_view_for(recipient_ref=ACTOR, now=observed),
    )
    organization_input = OrganizationScheduleInput.freeze(
        recipient_ref=ACTOR, observed_at=observed,
        view=organization.schedule_view_for(
            organization_ref="org:bakery", recipient_ref=ACTOR, observed_at=observed,
        ),
    )
    mode = WorldModeProfile(
        world_ref=WORLD, mode="simulation", revision="policy:k1",
        cadence_class="daily", batch_limit=1, wake_budget=1, catch_up_limit=1,
        allowed_intent_kinds=("supply",), degraded_threshold=1,
    )
    candidate = BatchIntentCandidate(
        intent_ref="candidate:k1:supply", profile_ref=ACTOR, intent_kind="supply",
        payload={
            "organization_ref": "org:bakery", "counterparty_organization_ref": "org:supplier",
            "commitment_ref": "commitment:k1", "organization_grant_refs": [],
            "budget_reservation_refs": [], "schedule_work_order_ref": "work:bread",
        },
        expected_revisions=dict(organization_input.source_revision_vector),
        policy_revision=mode.revision, package_revision="package:k1",
        idempotency_key="candidate:k1:supply", correlation_id="candidate:k1:supply",
        source_ref="population:planner", privacy_scope="actor:self",
    )
    planned = PopulationPlanner().plan_schedule_gated_supply(
        store=store, batch_ref="batch:k1:supply", world_ref=WORLD, mode=mode,
        social_input=social_input, household_input=household,
        organization_input=organization_input, candidate=candidate,
        base_event_digest="sha256:k1", tail_boundary=len(store.read_events()),
        active_revision_refs=(mode.revision,), deterministic_seed="seed:k1",
        report_scope="actor:self",
    )
    assert planned.accepted and planned.plan is not None
    context = {
        "plan": planned.plan.model_dump(mode="json"),
        "social_input": social_input.model_dump(mode="json"),
        "household_input": household.model_dump(mode="json"),
        "organization_input": organization_input.model_dump(mode="json"),
    }
    command = _command(
        "population.schedule_intent", revisions=planned.plan.source_revision_vector,
        request_id="schedule:k1:supply",
        payload={
            "batch_ref": planned.plan.batch_ref, "intent_kind": "schedule_gated_supply",
            "intent_payload": {"schedule_gated_supply_owner_context": context},
        },
    )
    return command, mode


def test_schedule_intent_reaches_existing_organization_owner_and_replays_once():
    store = GameplayEventStore()
    command, mode = _scheduled_supply(store)
    first = _queue(store, command, "first")
    settlement = PopulationCommandSettlement(
        store=store, activation_authority=None, survival_authority=SurvivalAuthority(store=store),
        daily_rhythm=DailyRhythmRuntime(None, store=store),
        continuity_merger=ContinuityMergeAuthority(
            store=store, registry=CharacterProfileRegistry.from_directory(PROFILE_DIR), mode=mode,
        ),
    )
    assert settlement.process_pending() == [(first, "delivered")]
    event, = store.read_events(event_type="gameplay.organization.commerce_commitment_accepted")
    assert event.causation_id == command.causation_id
    assert event.payload["source_command_id"] == command.command_id
    assert event.payload["command_expected_revisions"] == command.expected_revisions
    second = _queue(store, command, "duplicate")
    assert settlement.process_pending() == [(second, "delivered")]
    assert len(store.read_events(event_type="gameplay.organization.commerce_commitment_accepted")) == 1


def _inventory_output_schedule_setup():
    from app.population_continuity.inventory_owner_adapter import InventoryOutputCustodyOwnerExecutor
    from app.population_continuity.batch import PopulationOwnerBoundIntent
    from app.services.population_command_adapter import PopulationCommandAdapter
    from test_inventory_cadence_revocation_commit import _context

    store, inventory, _, read_set = _context()
    projection = read_set.projections[0]
    projection = projection.model_copy(update={
        "payload": {**projection.payload, "actor_ref": ACTOR},
    }, deep=True)
    bound_intent = PopulationOwnerBoundIntent(
        projection.ref, ACTOR, "inventory_output_custody", projection.scope,
        dict(projection.payload), dict(projection.revision_vector), dict(read_set.temporal_pins),
    )
    command = PopulationCommandAdapter().convert_owner_intent_to_command(
        bound_intent, read_set.cadence,
    )
    return store, inventory, command


def test_inventory_output_schedule_command_reaches_inventory_owner():
    from app.population_continuity.inventory_owner_adapter import InventoryOutputCustodyOwnerExecutor

    store, inventory, command = _inventory_output_schedule_setup()
    outbox_id = _queue(store, command)
    settlement = PopulationCommandSettlement(
        store=store, activation_authority=None, survival_authority=SurvivalAuthority(store=store),
        daily_rhythm=DailyRhythmRuntime(None, store=store), inventory_authority=inventory,
    )

    assert settlement.process_pending() == [(outbox_id, "delivered")]
    assert store.read_events(event_type=InventoryOutputCustodyOwnerExecutor.EVENT_FAMILY)


def test_inventory_output_schedule_command_replay_does_not_repeat_owner_event():
    from app.population_continuity.inventory_owner_adapter import InventoryOutputCustodyOwnerExecutor

    store, inventory, command = _inventory_output_schedule_setup()
    first_outbox = _queue(store, command)
    settlement = PopulationCommandSettlement(
        store=store, activation_authority=None, survival_authority=SurvivalAuthority(store=store),
        daily_rhythm=DailyRhythmRuntime(None, store=store), inventory_authority=inventory,
    )
    assert settlement.process_pending() == [(first_outbox, "delivered")]
    received = store.read_events(event_type=InventoryOutputCustodyOwnerExecutor.EVENT_FAMILY)
    second_outbox = _queue(store, command, "duplicate")
    assert settlement.process_pending() == [(second_outbox, "delivered")]
    assert len(store.read_events(event_type=InventoryOutputCustodyOwnerExecutor.EVENT_FAMILY)) == len(received)


def test_schedule_command_with_unregistered_owner_kind_is_explicitly_retryable():
    store = GameplayEventStore()
    command = _command(
        "population.schedule_intent", request_id="schedule:patrol",
        payload={"intent_kind": "schedule_patrol", "intent_payload": {}},
    )
    outbox_id = _queue(store, command)

    assert _settlement(store).process_pending() == [(outbox_id, "retryable:population_intent_unsupported")]
    assert store.get_outbox(outbox_id).last_error == "population_intent_unsupported"

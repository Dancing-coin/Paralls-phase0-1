from app import main
from app.models.gameplay_grant import GrantKind, GrantStatus
from app.population_continuity.models import ActivationGrant, ActivationProposal


WORLD = "world:bakery-district"
ACTOR = "character:char_a"
PACKAGE = "package:k3-test"
POLICY = "policy:k3-test"


def _runtime(monkeypatch):
    monkeypatch.setattr(main.settings, "population_activation_grants", [
        ActivationGrant(
            profile_ref=ACTOR, world_ref=WORLD, package_revision=PACKAGE,
            policy_revision=POLICY, scope_grant=("actor:self",),
        )
    ])
    main.reset_runtime_state()
    state = main.runtime_state
    assert state.gameplay_grant_pipeline is not None
    assert state.activation_grant_bridge is not None
    assert state.quest_reward_handler is not None
    assert state.activation_grant_bridge._pipeline is state.gameplay_grant_pipeline
    return state


def _activate():
    authority = main.population_activation_authority
    stream = f"population:{WORLD}"
    return authority.commit(ActivationProposal(
        proposal_id="activation:k3:char_a", profile_ref=ACTOR, world_ref=WORLD,
        package_revision=PACKAGE, policy_revision=POLICY, activation_reason="k3-test",
        scope_grant=("actor:self",), cadence_class="simulation",
        expected_revisions={stream: main.gameplay_event_store.get_stream_head(stream)},
        idempotency_key="activation:k3:char_a", correlation_id="correlation:k3:char_a",
        source_ref="population:siming",
    ))


def test_application_runtime_activation_rechecks_and_quest_rewards_use_same_pipeline(monkeypatch):
    state = _runtime(monkeypatch)
    try:
        pipeline = state.gameplay_grant_pipeline
        pending = pipeline.grant(
            ACTOR, GrantKind.command, "command:captain", "1.0.0", "test", 1,
            prerequisites=[f"activation:{ACTOR}"], suspend_if_unmet=True,
        )
        assert pending.status == GrantStatus.suspended
        assert _activate().committed
        assert pending.status == GrantStatus.active
        grant_ids = state.quest_reward_handler.handle_quest_completed(
            "quest:k3", ACTOR, 2,
        )
        assert len(grant_ids) == 1
        assert pipeline.query_active(ACTOR, GrantKind.ability)[0].grant_id == grant_ids[0]
    finally:
        main.close_runtime_resources()


def test_application_activation_keeps_other_unmet_prerequisites_suspended(monkeypatch):
    state = _runtime(monkeypatch)
    try:
        pipeline = state.gameplay_grant_pipeline
        pending = pipeline.grant(
            ACTOR, GrantKind.command, "command:captain", "1.0.0", "test", 1,
            prerequisites=[f"activation:{ACTOR}", "ability:missing-training"],
            suspend_if_unmet=True,
        )
        assert _activate().committed
        (grant, unmet), = pipeline.query_suspended(ACTOR)
        assert grant is pending
        assert unmet == ["ability:missing-training"]
    finally:
        main.close_runtime_resources()

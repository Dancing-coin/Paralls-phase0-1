import pytest
from pydantic import ValidationError

from app.models.siming_event import SimingOutput
from app.models.siming_influence_contract import InfluenceKind, InfluenceRequest, InfluenceVerdict
from app.services.authority_event_bus import InMemoryAuthorityEventBus
from app.services.siming_data_layer import SimingDataLayer
from app.services.siming_event_producer import SimingEventProducer
from app.services.siming_influence_gate import InfluenceGate
from app.services.target_registry import TargetRegistry, TargetType
from test_siming_influence_gate import make_request


def test_target_count_exceeded_rejects_entire_request():
    request = make_request(target_refs=['actor:1', 'actor:2'], max_target_count=1)
    receipt = InfluenceGate().check(request, current_ts=10)
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.accepted_target_refs == []
    assert receipt.reason == 'target_count_exceeded:2>1'


@pytest.mark.parametrize('limit', [None, 2])
def test_unlimited_and_exact_target_count_accept(limit):
    request = make_request(target_refs=['actor:1', 'actor:2'], max_target_count=limit)
    assert InfluenceGate().check(request, current_ts=10).verdict == InfluenceVerdict.accepted


def test_zero_target_limit_rejects_nonempty_request():
    receipt = InfluenceGate().check(make_request(max_target_count=0), current_ts=10)
    assert receipt.reason == 'target_count_exceeded:1>0'


@pytest.mark.parametrize('limit', [-1, True, 1.5])
def test_invalid_target_limit_fails_model_validation(limit):
    with pytest.raises(ValidationError):
        make_request(max_target_count=limit)


def test_old_request_without_scope_fields_keeps_original_behavior():
    request = make_request()
    assert request.allowed_zones is None
    assert request.max_target_count is None
    assert InfluenceGate().check(request, current_ts=10).verdict == InfluenceVerdict.accepted


def test_unknown_zone_lookup_preserves_target_existence_validation():
    registry = TargetRegistry()
    registry.register('actor:1', TargetType.actor)
    assert registry.get_zone_id('actor:1') is None
    receipt = InfluenceGate(target_registry=registry).check(
        make_request(allowed_zones=['zone:allowed']), current_ts=10)
    assert receipt.verdict == InfluenceVerdict.accepted
    missing = InfluenceGate(target_registry=registry).check(
        make_request(request_id='missing', target_refs=['actor:missing'], allowed_zones=['zone:allowed']), current_ts=10)
    assert missing.reason == 'all_targets_unknown'


@pytest.mark.parametrize('allowed_zones, verdict', [
    (['zone:allowed'], InfluenceVerdict.rejected),
    (['zone:other'], InfluenceVerdict.accepted),
    (None, InfluenceVerdict.accepted),
    ([], InfluenceVerdict.rejected),
])
def test_resolved_target_zones_obey_scope(monkeypatch, allowed_zones, verdict):
    registry = TargetRegistry()
    registry.register('actor:1', TargetType.actor)
    monkeypatch.setattr(registry, 'get_zone_id', lambda target: 'zone:other')
    receipt = InfluenceGate(target_registry=registry).check(
        make_request(allowed_zones=allowed_zones), current_ts=10)
    assert receipt.verdict == verdict
    if verdict == InfluenceVerdict.rejected:
        assert receipt.reason == 'target_zone_not_allowed:actor:1:zone:other'


def test_producer_forwards_scope_and_persists_rejection(tmp_path):
    layer = SimingDataLayer(tmp_path / 'influence.sqlite3')
    try:
        producer = SimingEventProducer(InMemoryAuthorityEventBus(), influence_gate=InfluenceGate(data_layer=layer))
        output = SimingOutput(output_type='dispatch_intent', room_id='room:1', scene_id='scene:1',
            zone_id='zone:1', causation_id='cause:1', correlation_id='correlation:1', producer_ts=10,
            selected_path='character_input_path', intervention_band='fact_reveal',
            payload={'target_actor_id': 'actor:1', 'max_target_count': 0, 'allowed_zones': ['zone:1']})
        assert producer.publish_outputs([output]) == []
        request, receipt = layer.query_influence_receipts()[0]
        assert request.max_target_count == 0
        assert request.allowed_zones == ['zone:1']
        assert receipt.reason == 'target_count_exceeded:1>0'
        assert InfluenceRequest.model_validate_json(request.model_dump_json()) == request
    finally:
        layer.close()


def test_custom_acl_rejects_default_claim_and_accepts_configured_claim():
    gate = InfluenceGate(acl_rules={InfluenceKind.impulse: ['siming.custom']})
    rejected = gate.check(make_request(), current_ts=10)
    assert rejected.verdict == InfluenceVerdict.rejected
    assert rejected.reason == 'unauthorized_authority_claim'
    accepted = gate.check(make_request(request_id='custom', authority_claim='siming.custom'), current_ts=10)
    assert accepted.verdict == InfluenceVerdict.accepted


@pytest.mark.parametrize('kind, claim', [
    (InfluenceKind.environment, 'siming.environment'),
    (InfluenceKind.visual, 'siming.visual'),
    (InfluenceKind.presentation, 'siming.presentation'),
    (InfluenceKind.impulse, 'siming.catalyst'),
    (InfluenceKind.opportunity, 'siming.narrative'),
    (InfluenceKind.fact_reveal, 'siming.storyline'),
])
def test_default_acl_preserves_each_influence_kind(kind, claim):
    gate = InfluenceGate()
    assert gate.check(make_request(kind=kind, authority_claim=claim), current_ts=10).verdict == InfluenceVerdict.accepted


def test_acl_configuration_is_copied_from_caller():
    claims = ['siming.custom']
    rules = {InfluenceKind.impulse: claims}
    gate = InfluenceGate(acl_rules=rules)
    claims.append('siming.catalyst')
    rules.clear()
    assert gate.check(make_request(), current_ts=10).reason == 'unauthorized_authority_claim'


def test_empty_acl_and_empty_kind_rule_keep_distinct_existing_semantics():
    assert InfluenceGate(acl_rules={}).check(make_request(), current_ts=10).verdict == InfluenceVerdict.accepted
    denied = InfluenceGate(acl_rules={InfluenceKind.impulse: []}).check(make_request(), current_ts=10)
    assert denied.reason == 'unauthorized_authority_claim'


def test_custom_acl_cannot_bypass_source_or_authority_namespace_checks():
    gate = InfluenceGate(acl_rules={InfluenceKind.impulse: ['siming.custom', 'external']})
    source = gate.check(make_request(source_system='external', authority_claim='siming.custom'), current_ts=10)
    assert source.reason == 'source_not_allowed:external'
    claim = gate.check(make_request(request_id='external-claim', authority_claim='external'), current_ts=10)
    assert claim.reason == 'authority_claim_not_allowed:external'

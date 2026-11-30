from app.models.siming_influence_contract import InfluenceKind, InfluenceRequest, InfluenceVerdict
from app.services.siming_influence_gate import InfluenceGate


def request(kind, claim, request_id):
    return InfluenceRequest(
        request_id=request_id, kind=kind, room_id="room:1",
        source_system="siming.dispatcher", initiator_id="siming",
        causation_id="cause:1", correlation_id="corr:1",
        target_refs=["actor:1"], issued_at=10, authority_claim=claim,
    )


def test_impulse_allowed_from_catalyst():
    receipt = InfluenceGate().check(
        request(InfluenceKind.impulse, "siming.catalyst", "impulse:allowed"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.accepted


def test_impulse_rejected_from_storyline():
    receipt = InfluenceGate().check(
        request(InfluenceKind.impulse, "siming.storyline", "impulse:denied"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "unauthorized_authority_claim"


def test_impulse_rejects_unscoped_siming_claim():
    receipt = InfluenceGate().check(
        request(InfluenceKind.impulse, "siming", "impulse:unscoped"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "unauthorized_authority_claim"


def test_opportunity_allowed_from_narrative():
    receipt = InfluenceGate().check(
        request(InfluenceKind.opportunity, "siming.narrative", "opportunity:allowed"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.accepted


def test_environment_allowed_from_narrative_balance():
    receipt = InfluenceGate().check(
        request(InfluenceKind.environment, "siming.narrative_balance", "environment:allowed"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.accepted


def test_visual_rejected_from_catalyst():
    receipt = InfluenceGate().check(
        request(InfluenceKind.visual, "siming.catalyst", "visual:denied"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.rejected
    assert receipt.reason == "unauthorized_authority_claim"


def test_no_acl_rule_allows_all():
    gate = InfluenceGate(acl_rules={})
    receipt = gate.check(
        request(InfluenceKind.visual, "siming.catalyst", "visual:unconfigured"), current_ts=10
    )
    assert receipt.verdict == InfluenceVerdict.accepted

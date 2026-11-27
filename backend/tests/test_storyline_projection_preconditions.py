from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.contracts.owner_fact_query import OwnerProjection
from app.models.fact_type import FactType
from app.models.siming_runtime_state import NarrativeObligation
from app.services.owner_fact_query_impl import OwnerFactQueryImpl
from app.services.rule_based_storyline_projection import RuleBasedStorylineProjection
from app.services.siming_storyline import InMemoryNarrativeObligationLedger, InMemoryStorylineState
from test_rule_based_storyline_projection import _inputs, _obligation


FACT_ID = "visual:committed"


def _reveal():
    return _obligation("reveal", "unresolved_reveal").model_copy(
        update={"established_fact_id": FACT_ID}
    )


def _hints(obligations, *, owner_query=None, max_hints=5):
    state_tree, fairness, storyline, ledger = _inputs(obligations)
    return RuleBasedStorylineProjection(owner_query=owner_query, max_hints=max_hints).project(
        state_tree=state_tree, fairness=fairness, storyline=storyline, ledger=ledger,
    ).candidate_hints


def _obligation_with_actor(kind, actor_ref):
    return NarrativeObligation(
        obligation_id="opportunity", source_ref="event:1", obligation_type=kind,
        status="open", reason="opportunity", actor_ref=actor_ref,
    )


def test_no_owner_query_all_true():
    hints = _hints([_reveal(), _obligation("opportunity", "open_opportunity")])
    assert len(hints) == 2 and all(hint["preconditions_met"] for hint in hints)


def test_unresolved_reveal_has_fact_returns_true():
    query = Mock(spec=OwnerFactQueryImpl)
    query.query_facts.return_value = [
        OwnerProjection(FactType.VISUAL_FACT, "character:char_a", 1, "visual", FACT_ID,
                        FactType.VISUAL_FACT.value, 1, "live", {}),
    ]
    state_tree, fairness, _, _ = _inputs([])
    state_tree.environment.summary["established_fact_id"] = FACT_ID
    storyline = InMemoryStorylineState().plan_from_state_tree(state_tree)
    ledger = InMemoryNarrativeObligationLedger().plan_from_storyline(storyline)

    assert storyline.markers[0].established_fact_id == FACT_ID
    assert ledger.obligations[0].established_fact_id == FACT_ID
    result = RuleBasedStorylineProjection(owner_query=query).project(
        state_tree=state_tree, fairness=fairness, storyline=storyline, ledger=ledger,
    )
    assert result.candidate_hints[0]["preconditions_met"] is True
    query.query_facts.assert_called_once_with([], source_event_ref=FACT_ID, audience="siming_internal")


def test_unresolved_reveal_no_fact_returns_false():
    query = Mock(spec=OwnerFactQueryImpl)
    query.query_facts.return_value = []

    assert _hints([_reveal()], owner_query=query)[0]["preconditions_met"] is False


def test_unresolved_reveal_no_fact_id_returns_true():
    query = Mock(spec=OwnerFactQueryImpl)

    assert _hints([_obligation("reveal", "unresolved_reveal")],
                  owner_query=query)[0]["preconditions_met"] is True
    query.query_facts.assert_not_called()


def test_opportunity_without_actor_ref_returns_true():
    query = Mock(spec=OwnerFactQueryImpl)

    assert _hints([_obligation("opportunity", "open_opportunity")], owner_query=query)[0]["preconditions_met"] is True
    query.query_facts.assert_not_called()


def test_opportunity_with_living_actor_returns_true():
    query = Mock(spec=OwnerFactQueryImpl)
    obligation = _obligation_with_actor("open_opportunity", "actor:a")
    query.query_facts.return_value = [
        OwnerProjection(FactType.LIFESTATE_STATUS, "actor:a", 1, "lifestate", "life:alive",
                        FactType.LIFESTATE_STATUS.value, 1, "live", {"to_state": "alive"}),
    ]

    assert _hints([obligation], owner_query=query)[0]["preconditions_met"] is True
    query.query_facts.assert_called_once_with(
        [FactType.LIFESTATE_STATUS], actor_refs=["actor:a"], audience="siming_internal",
    )


def test_opportunity_with_dead_actor_returns_false():
    query = Mock(spec=OwnerFactQueryImpl)
    obligation = _obligation_with_actor("rising_conflict", "actor:a")
    query.query_facts.return_value = [
        OwnerProjection(FactType.LIFESTATE_STATUS, "actor:a", 1, "lifestate", "life:dead",
                        FactType.LIFESTATE_STATUS.value, 1, "live", {"to_state": "dead"}),
    ]

    assert _hints([obligation], owner_query=query)[0]["preconditions_met"] is False


@pytest.mark.parametrize("kind", ["open_opportunity", "rising_conflict", "other"])
def test_other_obligation_type_returns_true(kind):
    query = Mock(spec=OwnerFactQueryImpl)

    assert _hints([_obligation("other", kind)], owner_query=query)[0]["preconditions_met"] is True
    query.query_facts.assert_not_called()


def test_false_obligation_weight_zero_still_in_hints():
    query = Mock(spec=OwnerFactQueryImpl)
    query.query_facts.return_value = []
    hints = _hints([_reveal(), _obligation("opportunity", "open_opportunity")],
                   owner_query=query, max_hints=1)

    assert [hint["obligation_id"] for hint in hints] == ["opportunity", "reveal"]
    assert hints[-1]["weight"] == 0.0


def test_owner_query_error_propagates():
    query = Mock(spec=OwnerFactQueryImpl)
    query.query_facts.side_effect = RuntimeError("query_failed")

    with pytest.raises(RuntimeError, match="query_failed"):
        _hints([_reveal()], owner_query=query)


def test_empty_fact_types_resolve_registered_facts_for_one_committed_event():
    store = Mock()
    store.get_event.return_value = SimpleNamespace(
        event_id=FACT_ID, event_type=FactType.VISUAL_FACT.value,
        stream_id="visual:1", stream_revision=1, global_sequence=1,
        payload={}, visibility_policy="project", transaction_id="txn:1",
        causation_id="cause", correlation_id="correlation",
    )
    store.transaction_principal.return_value = "visual"
    store.get_stream_head.return_value = 1
    query = OwnerFactQueryImpl(store)

    projections = query.query_facts([], source_event_ref=FACT_ID)

    assert [(item.fact_type, item.source_event_ref) for item in projections] == [
        (FactType.VISUAL_FACT, FACT_ID),
    ]
    store.get_event.assert_called_once_with(FACT_ID)
    store.read_events.assert_not_called()

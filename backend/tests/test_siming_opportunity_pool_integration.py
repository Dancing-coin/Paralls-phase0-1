import pytest

from app.services.siming_runtime import SimingRuntime
from app.services.story_opportunity_graph import StoryOpportunityGraph


def test_runtime_registers_opportunity_into_injected_global_pool():
    graph = StoryOpportunityGraph()
    runtime = SimingRuntime(opportunity_graph=graph)
    runtime.register_opportunity("opportunity:one", "open_opportunity", ["actor:one"], 0.8,
        ["fact:known"])
    item = graph.query_top_k()[0]
    assert item.opportunity_id == "opportunity:one"
    assert item.actor_refs == ["actor:one"]
    assert item.preconditions == ["fact:known"]


def test_runtime_selects_and_marks_top_opportunities():
    runtime = SimingRuntime()
    runtime.register_opportunity("opportunity:low", "open_opportunity", ["actor:one"], 0.2)
    runtime.register_opportunity("opportunity:high", "open_opportunity", ["actor:one"], 0.9)
    assert runtime.select_top_opportunities(k=1) == ["opportunity:high"]
    selected = runtime._opportunity_graph.query_top_k()[0]
    assert selected.opportunity_id == "opportunity:high"
    assert selected.selected_count == 1


def test_runtime_selection_filters_by_obligation_type():
    runtime = SimingRuntime()
    runtime.register_opportunity("opportunity:one", "open_opportunity", ["actor:one"], 0.9)
    runtime.register_opportunity("conflict:one", "rising_conflict", ["actor:one"], 0.8)
    assert runtime.select_top_opportunities(k=5, obligation_type="rising_conflict") == ["conflict:one"]
    assert runtime._opportunity_graph.query_top_k(obligation_type="open_opportunity")[0].selected_count == 0


def test_runtime_opportunity_registration_preserves_pool_eviction():
    graph = StoryOpportunityGraph(max_pool_size=2)
    runtime = SimingRuntime(opportunity_graph=graph)
    for opportunity_id, weight in (("low", 0.1), ("mid", 0.5), ("high", 0.9)):
        runtime.register_opportunity(opportunity_id, "open_opportunity", ["actor:one"], weight)
    assert {item.opportunity_id for item in graph.query_top_k(5)} == {"mid", "high"}


def test_runtime_rejects_invalid_opportunity_weight():
    runtime = SimingRuntime()
    with pytest.raises(ValueError):
        runtime.register_opportunity("opportunity:bad", "open_opportunity", [], -0.1)

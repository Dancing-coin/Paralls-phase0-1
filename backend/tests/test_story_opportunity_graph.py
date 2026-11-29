from app.services.story_opportunity_graph import StoryOpportunity, StoryOpportunityGraph


def opportunity(opportunity_id, weight=0.5, obligation_type="open_opportunity"):
    return StoryOpportunity(
        opportunity_id=opportunity_id,
        obligation_type=obligation_type,
        actor_refs=["actor:one"],
        preconditions=["alive"],
        weight=weight,
        generated_at=1,
    )


def test_add_opportunity_stores_in_pool():
    graph = StoryOpportunityGraph()
    graph.add_opportunity(opportunity("o1"))
    assert graph.query_top_k() == [opportunity("o1")]


def test_add_duplicate_opportunity_is_noop():
    graph = StoryOpportunityGraph()
    graph.add_opportunity(opportunity("o1", weight=0.5))
    graph.add_opportunity(opportunity("o1", weight=0.9))
    assert graph.query_top_k()[0].weight == 0.5


def test_query_top_k_returns_highest_weights():
    graph = StoryOpportunityGraph()
    for item in (opportunity("low", 0.2), opportunity("high", 0.9), opportunity("mid", 0.5)):
        graph.add_opportunity(item)
    assert [item.opportunity_id for item in graph.query_top_k(2)] == ["high", "mid"]


def test_query_top_k_filters_by_type():
    graph = StoryOpportunityGraph()
    graph.add_opportunity(opportunity("a", 0.9, "open_opportunity"))
    graph.add_opportunity(opportunity("b", 0.8, "rising_conflict"))
    assert [item.opportunity_id for item in graph.query_top_k(obligation_type="rising_conflict")] == ["b"]


def test_mark_selected_increments_count():
    graph = StoryOpportunityGraph()
    graph.add_opportunity(opportunity("o1"))
    graph.mark_selected("o1")
    assert graph.query_top_k()[0].selected_count == 1


def test_pool_lru_eviction_when_full():
    graph = StoryOpportunityGraph(max_pool_size=2)
    graph.add_opportunity(opportunity("first", 0.2))
    graph.add_opportunity(opportunity("second", 0.2))
    graph.mark_selected("first")
    graph.add_opportunity(opportunity("third", 0.3))
    assert [item.opportunity_id for item in graph.query_top_k(5)] == ["third", "first"]

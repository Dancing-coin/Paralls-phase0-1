from app import main
from app.models.siming_event import SimingInput
from app.population_continuity.roster import load_population_roster
from app.services.siming_runtime import SimingRuntime
from test_siming_llm_runtime import make_visual_fact_event


def _tick_group_simulation(runtime: SimingRuntime):
    runtime.tick([
        SimingInput(input_type="visual_fact_event", source_event=make_visual_fact_event()),
    ])
    state_tree = runtime._state_tree.latest_snapshot
    assert state_tree is not None
    return state_tree.group_simulation


def test_production_population_driver_wires_live_group_simulation(tmp_path, monkeypatch):
    graph_path = tmp_path / "graph.sqlite3"
    with monkeypatch.context() as patch:
        patch.setattr(main.settings, "heavenly_graph_path", str(graph_path))
        try:
            for _ in range(2):
                main.reset_runtime_state(restore_gameplay=True)
                driver = main._build_population_driver()
                assert driver is not None

                group = _tick_group_simulation(main.siming_event_pipeline._runtime)

                assert group.status == "fresh"
                assert group.summary["mode"] == "live"
                assert group.summary["actor_count"] == len(load_population_roster().actor_ids)
        finally:
            patch.setattr(main.settings, "heavenly_graph_path", ":memory:")
            main.reset_runtime_state()


def test_without_world_runtime_group_simulation_is_unavailable():
    group = _tick_group_simulation(SimingRuntime())

    assert group.status == "unavailable" or group.summary["mode"] == "stub"

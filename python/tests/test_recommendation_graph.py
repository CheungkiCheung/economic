from orchestrator.graph import build_recommendation_graph


def test_build_recommendation_graph_supports_python39_type_hint_introspection():
    """LangGraph introspects TypedDict annotations at runtime under Python 3.9."""
    graph = build_recommendation_graph()

    assert graph is not None

from analysis.metrics import analyze_weekly_graph


def test_chain_graph_betweenness_and_isolated_member():
    members = {"a": "An", "b": "Bình", "c": "Chi", "d": "Dũng"}
    edges = [
        {"member_a": "a", "member_b": "b", "weight": 1},
        {"member_a": "b", "member_b": "c", "weight": 1},
    ]

    graph, metrics = analyze_weekly_graph(members, edges)

    assert graph.number_of_nodes() == 4
    assert graph.number_of_edges() == 2
    assert metrics["a"]["degree_centrality"] == 0.3333
    assert metrics["b"]["degree_centrality"] == 0.6667
    assert metrics["b"]["betweenness_centrality"] == 0.3333
    assert metrics["d"]["degree_centrality"] == 0.0
    assert metrics["d"]["betweenness_centrality"] == 0.0


def test_three_member_chain_middle_node_is_bridge():
    members = {"a": "An", "b": "Bình", "c": "Chi"}
    edges = [
        {"member_a": "a", "member_b": "b", "weight": 1},
        {"member_a": "b", "member_b": "c", "weight": 1},
    ]

    _, metrics = analyze_weekly_graph(members, edges)

    assert metrics["b"]["betweenness_centrality"] == 1.0


def test_complete_graph_has_zero_betweenness():
    members = {"a": "An", "b": "Bình", "c": "Chi"}
    edges = [
        {"member_a": "a", "member_b": "b", "weight": 1},
        {"member_a": "a", "member_b": "c", "weight": 1},
        {"member_a": "b", "member_b": "c", "weight": 1},
    ]

    graph, metrics = analyze_weekly_graph(members, edges)

    assert graph.number_of_edges() == 3
    assert all(item["degree_centrality"] == 1.0 for item in metrics.values())
    assert all(item["betweenness_centrality"] == 0.0 for item in metrics.values())

import networkx as nx
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


def build_networkx_graph(members: Dict[str, str], edges: List[dict]) -> nx.Graph:
    """
    Xây dựng đồ thị vô hướng từ dữ liệu đồng sửa.
    
    - Node: mỗi thành viên (kể cả thành viên không có cạnh).
    - Cạnh: giữa hai thành viên nếu đồng sửa ≥1 tệp.
    - Trọng số cạnh: số tệp khác nhau.
    
    Trả về đồ thị NetworkX.
    """
    G = nx.Graph()
    
    # Thêm tất cả node (kể cả thành viên cô lập)
    for member_id, full_name in members.items():
        G.add_node(member_id, label=full_name)
    
    # Thêm cạnh
    for edge in edges:
        G.add_edge(
            edge["member_a"],
            edge["member_b"],
            weight=edge["weight"],
            file_paths=edge.get("file_paths", []),
        )
    
    return G


def compute_centrality_metrics(G: nx.Graph) -> Dict[str, dict]:
    """
    Tính Degree Centrality và Betweenness Centrality trên đồ thị vô hướng không trọng số.
    
    Trả về dict: {member_id: {"degree_centrality": float, "betweenness_centrality": float}}
    """
    if G.number_of_nodes() == 0:
        return {}
    
    # Degree Centrality (chuẩn hóa theo NetworkX mặc định)
    degree_centrality = nx.degree_centrality(G)
    
    # Betweenness Centrality (đồ thị vô hướng không trọng số)
    betweenness_centrality = nx.betweenness_centrality(G)
    
    metrics = {}
    for node in G.nodes():
        metrics[node] = {
            "degree_centrality": round(degree_centrality.get(node, 0.0), 4),
            "betweenness_centrality": round(betweenness_centrality.get(node, 0.0), 4),
        }
    
    return metrics


def analyze_weekly_graph(
    members: Dict[str, str],
    edges: List[dict],
) -> Tuple[nx.Graph, Dict[str, dict]]:
    """
    Hàm chính: xây dựng đồ thị và tính chỉ số cho một tuần.
    
    Trả về:
    - G: NetworkX Graph
    - metrics: chỉ số mỗi node
    """
    G = build_networkx_graph(members, edges)
    metrics = compute_centrality_metrics(G)
    return G, metrics


def get_isolated_members(G: nx.Graph, all_members: List[str]) -> List[str]:
    """
    Trả về danh sách thành viên không có cạnh (cô lập) để đảm bảo vẫn hiển thị trên đồ thị.
    """
    isolated = []
    for member in all_members:
        if member not in G or G.degree(member) == 0:
            isolated.append(member)
    return isolated


def summarize_graph(G: nx.Graph) -> dict:
    """
    Tóm tắt thống kê đồ thị cho dashboard.
    """
    if G.number_of_nodes() == 0:
        return {
            "node_count": 0,
            "edge_count": 0,
            "density": 0.0,
            "isolated_count": 0,
        }
    
    return {
        "node_count": G.number_of_nodes(),
        "edge_count": G.number_of_edges(),
        "density": round(nx.density(G), 4),
        "isolated_count": sum(1 for n in G.nodes() if G.degree(n) == 0),
    }

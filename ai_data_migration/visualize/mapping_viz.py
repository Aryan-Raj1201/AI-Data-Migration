import os
import networkx as nx
import matplotlib.pyplot as plt

def save_table_mapping(mappings, out_path: str):
    """
    High-level table-to-table mapping diagram.
    """
    G = nx.DiGraph()

    for m in mappings:
        s = f"S:{m.get('source_table')}"
        t = f"T:{m.get('target_table')}"
        if s and t:
            G.add_edge(s, t)

    if G.number_of_nodes() == 0:
        return

    plt.figure(figsize=(10, 6))
    pos = nx.spring_layout(G, seed=42)

    nx.draw_networkx_nodes(G, pos, node_size=1600)
    nx.draw_networkx_labels(G, pos, font_size=9)
    nx.draw_networkx_edges(G, pos, arrows=True, arrowsize=16)

    plt.title("Table Mapping (Source → Target)")
    plt.axis("off")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    plt.savefig(out_path, dpi=220, bbox_inches="tight")
    plt.close()


def save_column_mapping(mappings, unmapped, out_path: str, max_edges=80, max_unmapped=40):
    """
    Column-level mapping graph with confidence labels.
    Also shows unmapped fields as isolated nodes.

    max_edges keeps the graph readable.
    """
    G = nx.DiGraph()

    # Add mapped edges
    for m in mappings[:max_edges]:
        s = f"S:{m.get('source_table')}.{m.get('source_column')}"
        t = f"T:{m.get('target_table')}.{m.get('target_column')}"
        conf = m.get("confidence", None)
        label = f"{conf:.2f}" if isinstance(conf, (int, float)) else ""
        G.add_edge(s, t, label=label)

    # Add unmapped nodes
    for u in unmapped[:max_unmapped]:
        s = f"UNMAPPED:{u.get('source_table')}.{u.get('source_column')}"
        G.add_node(s)

    if G.number_of_nodes() == 0:
        return

    plt.figure(figsize=(16, 10))
    pos = nx.spring_layout(G, seed=42, k=0.9)

    nx.draw_networkx_nodes(G, pos, node_size=900)
    nx.draw_networkx_labels(G, pos, font_size=7)
    nx.draw_networkx_edges(G, pos, arrows=True, width=1.2, arrowsize=14)

    # confidence labels
    edge_labels = {(u, v): d.get("label", "") for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=7)

    plt.title("Column Mapping Graph (Source → Target) with Confidence")
    plt.axis("off")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    plt.savefig(out_path, dpi=240, bbox_inches="tight")
    plt.close()

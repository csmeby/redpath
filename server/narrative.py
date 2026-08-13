"""
Attack Path Narrative Generator — Phase 4

Converts a raw attack path (list of node IDs + edge metadata) into:
  1. A list of human-readable step strings
  2. A flat list of MITRE ATT&CK technique IDs used across the path
  3. A one-line executive summary

Usage:
    from narrative import generate_narrative
    result = generate_narrative(path_nodes, path_edges)
    print(result["summary"])
    for step in result["steps"]:
        print(step["text"])
"""

from __future__ import annotations
from typing import List, Dict, Any
from primitives import get_primitive, format_action, get_technique_ids


# ─────────────────────────────────────────────────────────────────────────────
# Data model
# ─────────────────────────────────────────────────────────────────────────────

def _short(node_id: str) -> str:
    """Return the human-readable label portion of a node ID (after the ':')."""
    return node_id.split(":", 1)[-1] if ":" in node_id else node_id


def _node_type(node_id: str) -> str:
    return node_id.split(":", 1)[0] if ":" in node_id else "unknown"


# ─────────────────────────────────────────────────────────────────────────────
# Narrative builders
# ─────────────────────────────────────────────────────────────────────────────

def _build_step(step_num: int, src: str, tgt: str, edge_data: Dict[str, Any]) -> Dict[str, Any]:
    """Build a single narrative step dict from an edge."""
    rel = edge_data.get("relationship", "edge")
    detail = edge_data.get("label", edge_data.get("name", ""))
    action_text = format_action(rel, src, tgt, detail)
    technique_ids = get_technique_ids(rel)
    primitive = get_primitive(rel)
    exploitability = edge_data.get("exploitability", "conditional")

    # Build technique badge string
    if technique_ids:
        tech_str = ", ".join(technique_ids)
        tactic = primitive.techniques[0].tactic if primitive.techniques else "Unknown"
    else:
        tech_str = "N/A"
        tactic = "Unknown"

    return {
        "step": step_num,
        "src": _short(src),
        "tgt": _short(tgt),
        "relationship": rel,
        "primitive_name": primitive.name,
        "techniques": technique_ids,
        "tactic": tactic,
        "exploitability": exploitability,
        "text": f"Step {step_num}: {action_text} [{tech_str}]",
        "detail": action_text,
    }


def _build_summary(path_nodes: List[str], all_technique_ids: List[str]) -> str:
    """One-line executive summary."""
    src = _short(path_nodes[0])
    tgt = _short(path_nodes[-1])
    hops = len(path_nodes) - 1
    unique_techs = len(set(all_technique_ids))
    return (
        f"Attacker compromises {src} and reaches {tgt} in {hops} hop{'s' if hops != 1 else ''} "
        f"using {unique_techs} distinct MITRE ATT&CK technique{'s' if unique_techs != 1 else ''}."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def generate_narrative(
    path_nodes: List[str],
    path_edges: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    """
    Generate a full narrative for an attack path.

    Args:
        path_nodes:  Ordered list of node IDs (e.g. ['machine:A', 'user:admin', 'machine:B'])
        path_edges:  Optional list of edge attribute dicts, one per hop.
                     If None, minimal placeholders are used.

    Returns:
        {
          "summary": str,
          "steps": [{"step": int, "text": str, "techniques": [...], ...}, ...],
          "all_techniques": [str, ...],   # deduplicated, ordered by first occurrence
          "all_tactics": [str, ...]
        }
    """
    if not path_nodes or len(path_nodes) < 2:
        return {"summary": "No path.", "steps": [], "all_techniques": [], "all_tactics": []}

    edges = path_edges or [{} for _ in range(len(path_nodes) - 1)]
    if len(edges) < len(path_nodes) - 1:
        # Pad with empty dicts if short
        edges = edges + [{} for _ in range(len(path_nodes) - 1 - len(edges))]

    steps: List[Dict[str, Any]] = []
    all_technique_ids: List[str] = []
    all_tactics: List[str] = []

    for i, (src, tgt) in enumerate(zip(path_nodes[:-1], path_nodes[1:])):
        edge_data = edges[i] if i < len(edges) else {}
        step = _build_step(i + 1, src, tgt, edge_data)
        steps.append(step)
        for tid in step["techniques"]:
            if tid not in all_technique_ids:
                all_technique_ids.append(tid)
        if step["tactic"] and step["tactic"] not in all_tactics:
            all_tactics.append(step["tactic"])

    return {
        "summary": _build_summary(path_nodes, all_technique_ids),
        "steps": steps,
        "all_techniques": all_technique_ids,
        "all_tactics": all_tactics,
    }


def generate_narrative_from_graph_path(path_nodes: List[str], G) -> Dict[str, Any]:
    """
    Convenience wrapper: extracts edge data from a NetworkX graph
    for each consecutive pair in path_nodes, then calls generate_narrative.
    """
    edges: List[Dict[str, Any]] = []
    for src, tgt in zip(path_nodes[:-1], path_nodes[1:]):
        if G.has_edge(src, tgt):
            edges.append(dict(G[src][tgt]))
        else:
            edges.append({})
    return generate_narrative(path_nodes, edges)

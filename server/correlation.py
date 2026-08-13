"""
Multi-Source Correlation Engine — Phase 4

Analyzes the existing NetworkX graph and auto-derives lateral-movement edges
that require correlating multiple data sources simultaneously:

  1. lateral_move_via_credential:
     cred found on Host A + same account logged into Host B + SMB/RDP/WMI open on Host B
     → add directed edge A → B

  2. rdp_credential_pivot:
     cred found on Host A + RDP open on Host B (any account)
     → add conditional edge A → B

Derived edges get the attribute "derived": True so they can be distinguished
from edges that were directly reported by the agent.
"""

from __future__ import annotations
import networkx as nx
from typing import Set, Dict, List, Tuple, Any


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _label_to_type(node_id: str) -> str:
    """Extract the type prefix from a node id like 'machine:HYDRA' → 'machine'."""
    return node_id.split(":", 1)[0] if ":" in node_id else ""


def _nodes_by_type(G: nx.DiGraph, type_prefix: str) -> List[str]:
    return [n for n in G.nodes if _label_to_type(n) == type_prefix]


# ─────────────────────────────────────────────────────────────────────────────
# Core correlation logic
# ─────────────────────────────────────────────────────────────────────────────

def _derive_lateral_via_credential(G: nx.DiGraph) -> List[Tuple[str, str, Dict[str, Any]]]:
    """
    Rule: Machine A has a credential_exposure edge to a Cred node,
    that Cred node has a credential_for edge to User U,
    and U appears in any has_session or rdp_session edge on Machine B,
    and Machine A has a network_access edge to Machine B.
    → Returns (A, B, attrs) tuples for new edges.
    """
    new_edges: List[Tuple[str, str, Dict[str, Any]]] = []

    # Build lookup: user → machines where they have a session
    user_sessions: Dict[str, Set[str]] = {}
    for src, tgt, data in G.edges(data=True):
        rel = data.get("relationship", "")
        if rel in ("has_session", "rdp_session") and _label_to_type(src) == "machine":
            user_id = tgt  # user node
            user_sessions.setdefault(user_id, set()).add(src)

    # Build lookup: machine → set of reachable machines via network_access
    reachable: Dict[str, Set[str]] = {}
    for src, tgt, data in G.edges(data=True):
        if data.get("relationship") == "network_access":
            reachable.setdefault(src, set()).add(tgt)

    # Find machines with credential exposures → which users those creds belong to
    for machine_a, cred_node, data in G.edges(data=True):
        if data.get("relationship") != "credential_exposure":
            continue
        # Follow cred → user
        for _, user_node, cred_data in G.edges(cred_node, data=True):
            if cred_data.get("relationship") != "credential_for":
                continue
            # Is this user session'd on any machine B that A can reach?
            machines_with_session = user_sessions.get(user_node, set())
            reachable_from_a = reachable.get(machine_a, set())
            for machine_b in machines_with_session & reachable_from_a:
                if machine_b == machine_a:
                    continue
                # Don't add if edge already exists
                if G.has_edge(machine_a, machine_b):
                    continue
                new_edges.append((
                    machine_a,
                    machine_b,
                    {
                        "relationship": "lateral_move_via_credential",
                        "derived": True,
                        "via_user": user_node,
                        "via_cred": cred_node,
                        "label": "cred lateral"
                    }
                ))

    return new_edges


def _derive_rdp_credential_pivot(G: nx.DiGraph) -> List[Tuple[str, str, Dict[str, Any]]]:
    """
    Rule: Machine A has any credential_exposure edge,
    and there is any RDP-accessible Machine B reachable from A
    (network_access with port 3389 or an existing rdp_session edge on B).
    → Returns (A, B, attrs) for conditional pivot edges.
    
    This is weaker than lateral_move_via_credential (no user match needed)
    because RDP brute-force or harvested creds can still work.
    """
    new_edges: List[Tuple[str, str, Dict[str, Any]]] = []

    # Machines with at least one cred exposure
    machines_with_creds: Set[str] = set()
    for src, tgt, data in G.edges(data=True):
        if data.get("relationship") == "credential_exposure" and _label_to_type(src) == "machine":
            machines_with_creds.add(src)

    # Machines that have RDP open (an rdp_session edge incoming, or network_access port 3389)
    rdp_targets: Set[str] = set()
    for src, tgt, data in G.edges(data=True):
        rel = data.get("relationship", "")
        if rel == "rdp_session" and _label_to_type(src) == "machine":
            rdp_targets.add(src)
        if rel == "network_access":
            ports = data.get("ports", [])
            if 3389 in ports and _label_to_type(tgt) == "machine":
                rdp_targets.add(tgt)

    # Correlate
    for machine_a in machines_with_creds:
        for _, machine_b, na_data in G.out_edges(machine_a, data=True):
            if na_data.get("relationship") != "network_access":
                continue
            if machine_b not in rdp_targets:
                continue
            if machine_b == machine_a:
                continue
            # Skip if a lateral_move edge already covers this pair
            existing = [
                r for _, _, r in G.out_edges(machine_a, data=True)
                if r.get("relationship") == "lateral_move_via_credential"
                and _ == machine_a
            ]
            if G.has_edge(machine_a, machine_b) and any(
                d.get("relationship") in ("lateral_move_via_credential",)
                for _, _, d in G.out_edges(machine_a, data=True)
                if _ == machine_a
            ):
                continue
            new_edges.append((
                machine_a,
                machine_b,
                {
                    "relationship": "rdp_credential_pivot",
                    "derived": True,
                    "label": "rdp pivot"
                }
            ))

    return new_edges


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def apply_correlation(G: nx.DiGraph) -> int:
    """
    Mutate G in-place by adding derived edges.
    Returns the number of new edges added.
    """
    derived: List[Tuple[str, str, Dict[str, Any]]] = []
    derived.extend(_derive_lateral_via_credential(G))
    derived.extend(_derive_rdp_credential_pivot(G))

    for src, tgt, attrs in derived:
        G.add_edge(src, tgt, **attrs)

    return len(derived)

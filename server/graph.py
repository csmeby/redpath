import networkx as nx
from sqlalchemy.orm import Session
from typing import Any, Dict, List, Optional
import database
import exploitability
import correlation
import narrative as narrative_mod

# ─────────────────────────────────────────────────────────────────────────────
# Graph construction
# ─────────────────────────────────────────────────────────────────────────────

def build_graph(db: Session, tenant_id: Optional[int] = None) -> nx.DiGraph:
    G = nx.DiGraph()

    # 1. Machines
    q = db.query(database.Machine)
    if tenant_id is not None:
        q = q.filter(database.Machine.tenant_id == tenant_id)
    machines = q.all()
    for m in machines:
        G.add_node(f"machine:{m.hostname}",
                   type="machine", parent=True, initially_hidden=False,
                   data={"hostname": m.hostname, "ip": m.ip, "os": m.os})

    # 2. Users
    uq = db.query(database.User)
    if tenant_id is not None:
        uq = uq.filter(database.User.tenant_id == tenant_id)
    users = uq.all()
    for u in users:
        G.add_node(f"user:{u.username}",
                   type="user", parent=False, initially_hidden=False,
                   data={"username": u.username, "domain": u.domain})

    # 3. Admin memberships
    for m in machines:
        for admin in m.local_admins:
            G.add_edge(f"machine:{m.hostname}", f"user:{admin.username}",
                       relationship="admin_access", edge_type="membership")

    # 4. Logged-in sessions
    for m in machines:
        for user in m.logged_in_users:
            G.add_edge(f"machine:{m.hostname}", f"user:{user.username}",
                       relationship="has_session", edge_type="membership")

    # 5. Network connections (Machine → Machine)
    machine_ids = {m.id for m in machines}
    stmt = database.connections.select()
    res = db.execute(stmt)
    machine_by_id = {m.id: m for m in machines}
    for row in res:
        if row[0] not in machine_ids or row[1] not in machine_ids:
            continue
        src = machine_by_id.get(row[0])
        tgt = machine_by_id.get(row[1])
        if src and tgt:
            G.add_edge(f"machine:{src.hostname}", f"machine:{tgt.hostname}",
                       relationship="network_access", port=row[2])

    # 6. Unquoted service paths → priv-esc vuln nodes
    for m in machines:
        for svc in m.services:
            acct_lower = (svc.account or "").lower()
            if ("system" in acct_lower or "admin" in acct_lower) and svc.unquoted_path:
                svc_node = f"vuln:unquoted_svc:{m.hostname}:{svc.name}"
                G.add_node(svc_node, type="vulnerability", initially_hidden=True,
                           data={"kind": "unquoted_service_path", "service": svc.name,
                                 "path": svc.path, "account": svc.account})
                G.add_edge(f"machine:{m.hostname}", svc_node, relationship="has_vulnerability")

    # 7. RDP sessions
    for m in machines:
        for rdp in m.rdp_sessions:
            if rdp.user and rdp.user.strip():
                user_key = f"user:{rdp.user}"
                if not G.has_node(user_key):
                    G.add_node(user_key, type="user", data={"username": rdp.user})
                G.add_edge(f"machine:{m.hostname}", user_key, relationship="rdp_session")

    # 8. Domain group memberships
    gq = db.query(database.DomainGroupMember)
    if tenant_id is not None:
        gq = gq.filter(database.DomainGroupMember.machine_id.in_(machine_ids))
    group_members = gq.all()
    priv_groups = {"domain admins", "enterprise admins", "schema admins",
                   "administrators", "backup operators", "dnsadmins",
                   "group policy creator owners"}
    for gm in group_members:
        group_lower = gm.group_name.lower()
        if group_lower in priv_groups:
            user_key = f"user:{gm.member}"
            group_key = f"group:{gm.group_name}"
            if not G.has_node(user_key):
                G.add_node(user_key, type="user", data={"username": gm.member})
            if not G.has_node(group_key):
                G.add_node(group_key, type="group", data={"name": gm.group_name})
            G.add_edge(user_key, group_key, relationship="member_of")
            if group_lower in ("domain admins", "enterprise admins"):
                for m in machines:
                    G.add_edge(user_key, f"machine:{m.hostname}", relationship="domain_admin_access")

    # 9. Disabled firewall profiles
    for m in machines:
        for fp in m.firewall_profiles:
            if not fp.enabled:
                vuln_node = f"vuln:firewall_disabled:{m.hostname}:{fp.profile}"
                G.add_node(vuln_node, type="vulnerability", initially_hidden=True,
                           data={"kind": "firewall_disabled", "profile": fp.profile})
                G.add_edge(f"machine:{m.hostname}", vuln_node, relationship="has_vulnerability")

    # 10. Credential exposure
    cq = db.query(database.Credential)
    if tenant_id is not None:
        cq = cq.filter(database.Credential.tenant_id == tenant_id)
    creds = cq.all()
    for cred in creds:
        cred_node = f"cred:{cred.account}@{cred.machine_id}"
        if not G.has_node(cred_node):
            G.add_node(cred_node, type="credential", initially_hidden=True,
                       data={"account": cred.account, "location": cred.location})
        machine = machine_by_id.get(cred.machine_id)
        if machine:
            G.add_edge(f"machine:{machine.hostname}", cred_node, relationship="credential_exposure")
            user_key = f"user:{cred.account}"
            if G.has_node(user_key):
                G.add_edge(cred_node, user_key, relationship="credential_for")

    # 11. Critical registry findings
    for m in machines:
        for reg in m.registry_findings:
            if reg.severity == "critical":
                vuln_node = f"vuln:registry:{m.hostname}:{reg.key[:50]}"
                G.add_node(vuln_node, type="vulnerability", initially_hidden=True,
                           data={"kind": "critical_registry", "key": reg.key})
                G.add_edge(f"machine:{m.hostname}", vuln_node, relationship="has_vulnerability")

    # 12. Scheduled tasks running as SYSTEM
    for m in machines:
        for task in m.scheduled_tasks:
            if "system" in (task.run_as or "").lower():
                vuln_node = f"vuln:schtask:{m.hostname}:{task.name}"
                G.add_node(vuln_node, type="vulnerability", initially_hidden=True,
                           data={"kind": "system_scheduled_task", "task": task.name,
                                 "command": task.command})
                G.add_edge(f"machine:{m.hostname}", vuln_node, relationship="has_vulnerability")

    # 13. Startup items → persistence
    for m in machines:
        for si in m.startup_items:
            persist_node = f"persist:startup:{m.hostname}:{si.name}"
            G.add_node(persist_node, type="persistence", initially_hidden=True,
                       data={"kind": "startup_item", "name": si.name,
                             "command": si.command, "location": si.location})
            G.add_edge(f"machine:{m.hostname}", persist_node, relationship="has_persistence")

    # ── Phase 4: apply exploitability cost weights + multi-source correlation ──
    exploitability.annotate_graph(G)
    correlation.apply_correlation(G)

    return G


# ─────────────────────────────────────────────────────────────────────────────
# Path helpers
# ─────────────────────────────────────────────────────────────────────────────

def _build_path_entry(G: nx.DiGraph, path: List[str]) -> Dict[str, Any]:
    """Assemble the full path dict including edges, cost, and narrative."""
    edges_info: List[str] = []
    edge_details: List[Dict[str, Any]] = []
    total_cost: float = 0.0

    for i in range(len(path) - 1):
        src, tgt = path[i], path[i + 1]
        edge_data = G.edges[src, tgt]
        rel = edge_data.get("relationship", "")
        edges_info.append(rel)
        edge_detail = {
            "src": src,
            "tgt": tgt,
            "relationship": rel,
            "exploitability": edge_data.get("exploitability", "conditional"),
            "preconditions": edge_data.get("preconditions", []),
            "derived": edge_data.get("derived", False),
        }
        edge_details.append(edge_detail)
        total_cost += edge_data.get("cost", 0.5)

    # Overall path exploitability: worst (most restrictive) status found
    status_rank = {"exploitable": 0, "conditional": 1, "not_viable": 2}
    statuses = [e.get("exploitability", "conditional") for e in edge_details]
    worst = max(statuses, key=lambda s: status_rank.get(s, 1), default="conditional")

    narr = narrative_mod.generate_narrative_from_graph_path(path, G)

    return {
        "target": path[-1],
        "path": path,
        "length": len(path),
        "relationships": edges_info,
        "edges": edge_details,
        "cost": round(total_cost, 3),
        "exploitability": worst,
        "narrative": narr,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Public query functions
# ─────────────────────────────────────────────────────────────────────────────

_HIGH_VALUE_KEYWORDS = ("DC", "DB", "PROD", "AD", "EXCHANGE", "BACKUP", "WORKSTATION", "SERVER")


def find_attack_paths(
    G: nx.DiGraph,
    start_node: str,
    target_node_type: str = "machine",
    top_n: int = 20,
) -> List[Dict[str, Any]]:
    """Find lowest-cost attack paths from start_node to high-value targets.

    Uses Dijkstra weighted by 'cost' attribute (set by exploitability engine).
    Results are deduplicated and capped at top_n by cost.
    """
    seen_targets: set = set()
    candidates: List[Dict[str, Any]] = []

    for node in G.nodes():
        if target_node_type not in node:
            continue
        node_upper = node.upper()
        if not any(kw in node_upper for kw in _HIGH_VALUE_KEYWORDS):
            continue
        if node == start_node or node in seen_targets:
            continue
        try:
            path = nx.dijkstra_path(G, source=start_node, target=node, weight="cost")
            entry = _build_path_entry(G, path)
            candidates.append(entry)
            seen_targets.add(node)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            continue

    # Sort by cost (ascending = easiest first), cap at top_n
    candidates.sort(key=lambda p: p["cost"])
    return _suppress_noise(candidates, top_n)


def find_paths_to_target(
    G: nx.DiGraph,
    start_node: str,
    target: str,
) -> List[Dict[str, Any]]:
    """Find all simple paths from start_node to a specific named target node.

    target can be a partial match (e.g. 'DC01' will match 'machine:DC01').
    """
    # Resolve target to full node ID
    target_ids = [n for n in G.nodes() if target.lower() in n.lower()]
    results: List[Dict[str, Any]] = []

    for target_id in target_ids:
        try:
            for path in nx.all_simple_paths(G, source=start_node, target=target_id, cutoff=8):
                results.append(_build_path_entry(G, path))
        except (nx.NodeNotFound, nx.NetworkXNoPath):
            continue

    results.sort(key=lambda p: p["cost"])
    return _suppress_noise(results, top_n=20)


def find_choke_points(G: nx.DiGraph, top_n: int = 15) -> List[Dict[str, Any]]:
    """Identify nodes that are bottlenecks across all attack paths.

    Uses betweenness centrality on the full directed graph, then filters
    to only return machine/user/group nodes (not vulns or cred nodes).
    """
    if len(G.nodes) < 2:
        return []

    centrality: Dict[str, float] = nx.betweenness_centrality(G, normalized=True, weight="cost")

    results: List[Dict[str, Any]] = []
    for node, score in centrality.items():
        node_type = node.split(":", 1)[0] if ":" in node else ""
        if node_type not in ("machine", "user", "group"):
            continue
        # Count how many edges touch this node in attack-relevant context
        in_deg = G.in_degree(node)
        out_deg = G.out_degree(node)
        results.append({
            "node": node,
            "label": node.split(":", 1)[-1] if ":" in node else node,
            "node_type": node_type,
            "centrality": round(score, 4),
            "in_degree": in_deg,
            "out_degree": out_deg,
            "remediation_impact": "high" if score > 0.3 else "medium" if score > 0.1 else "low",
        })

    results.sort(key=lambda x: x["centrality"], reverse=True)
    return results[:top_n]


def simulate_removal(
    G: nx.DiGraph,
    start_node: str,
    remove_nodes: List[str] | None = None,
    fix_vulns: List[str] | None = None,
) -> Dict[str, Any]:
    """Run a what-if simulation by removing nodes/edges and recomputing paths.

    Returns a diff showing risk reduction.
    """
    before_paths = find_attack_paths(G, start_node)
    before_count = len(before_paths)

    # Clone the graph so we don't mutate the live one
    H = G.copy()

    for node in (remove_nodes or []):
        # Accept partial name match
        matching = [n for n in H.nodes() if node.lower() in n.lower()]
        for m in matching:
            if H.has_node(m):
                H.remove_node(m)

    for vuln in (fix_vulns or []):
        matching = [n for n in H.nodes() if vuln.lower() in n.lower()
                    and H.nodes[n].get("type") == "vulnerability"]
        for m in matching:
            if H.has_node(m):
                H.remove_node(m)

    try:
        after_paths = find_attack_paths(H, start_node)
    except Exception:
        after_paths = []

    after_count = len(after_paths)
    removed = before_count - after_count
    reduction_pct = round((removed / before_count * 100) if before_count > 0 else 0.0, 1)

    return {
        "paths_before": before_count,
        "paths_after": after_count,
        "paths_removed": removed,
        "risk_reduction_pct": reduction_pct,
        "remaining_paths": after_paths,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Internal utilities
# ─────────────────────────────────────────────────────────────────────────────

def _suppress_noise(paths: List[Dict[str, Any]], top_n: int = 20) -> List[Dict[str, Any]]:
    """Deduplicate and cap paths.

    Two paths are considered duplicates if they share the same set of
    machine nodes (intermediate hops), even if the order differs slightly.
    """
    seen_signatures: set = set()
    unique: List[Dict[str, Any]] = []

    for p in paths:
        machines_in_path = tuple(sorted(
            n for n in p["path"] if n.startswith("machine:")
        ))
        if machines_in_path in seen_signatures:
            continue
        seen_signatures.add(machines_in_path)
        unique.append(p)
        if len(unique) >= top_n:
            break

    return unique

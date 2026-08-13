from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import database
import schemas
import graph
import auth
import os
from typing import Dict, List, Optional

app = FastAPI(title="RedPath API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    database.init_db()


# ============================================================
#  Auth & Tenant endpoints (no auth required for these)
# ============================================================

@app.post("/api/tenants", response_model=schemas.TenantResponse)
def create_tenant(data: schemas.TenantCreate, db: Session = Depends(auth.get_db)):
    """Create a new tenant with an initial admin user. Returns the API key (shown once)."""
    existing = db.query(database.Tenant).filter(database.Tenant.slug == data.slug).first()
    if existing:
        raise HTTPException(status_code=409, detail="Tenant slug already exists")

    raw_key = auth.generate_api_key()
    tenant = database.Tenant(
        name=data.name,
        slug=data.slug,
        api_key_hash=auth.hash_api_key(raw_key),
    )
    db.add(tenant)
    db.flush()

    admin_user = database.TenantUser(
        tenant_id=tenant.id,
        email=data.admin_email,
        password_hash=auth.hash_password(data.admin_password),
        display_name="Admin",
        role="admin",
    )
    db.add(admin_user)
    db.commit()
    db.refresh(tenant)

    return schemas.TenantResponse(
        id=tenant.id,
        name=tenant.name,
        slug=tenant.slug,
        api_key=raw_key,
    )


@app.post("/api/auth/login", response_model=schemas.TokenResponse)
def login(data: schemas.LoginRequest, db: Session = Depends(auth.get_db)):
    """Authenticate a dashboard user and return a JWT."""
    user = db.query(database.TenantUser).filter(
        database.TenantUser.email == data.email,
        database.TenantUser.is_active == True,
    ).first()
    if not user or not auth.verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = auth.create_jwt({
        "user_id": user.id,
        "tenant_id": user.tenant_id,
        "role": user.role,
    })
    return schemas.TokenResponse(
        access_token=token,
        tenant_id=user.tenant_id,
        user_id=user.id,
        role=user.role,
    )


@app.get("/api/auth/me", response_model=schemas.MeResponse)
def get_me(
    user: database.TenantUser = Depends(auth.get_current_user),
):
    """Return info about the currently authenticated dashboard user."""
    return schemas.MeResponse(
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        tenant_id=user.tenant_id,
        tenant_name=user.tenant.name,
    )


# ============================================================
#  Agent endpoints (API key auth)
# ============================================================

@app.post("/agent/register", response_model=schemas.Machine)
def register_agent(
    machine: schemas.MachineCreate,
    tenant: database.Tenant = Depends(auth.get_tenant_from_api_key),
    db: Session = Depends(auth.get_db),
):
    db_machine = None
    # prefer agent_id lookup, fall back to hostname — scoped to tenant
    if machine.agent_id:
        db_machine = db.query(database.Machine).filter(
            database.Machine.tenant_id == tenant.id,
            database.Machine.agent_id == machine.agent_id,
        ).first()
    if not db_machine:
        db_machine = db.query(database.Machine).filter(
            database.Machine.tenant_id == tenant.id,
            database.Machine.hostname == machine.hostname,
        ).first()
    if db_machine:
        db_machine.ip = machine.ip
        db_machine.os = machine.os
        db_machine.domain = machine.domain
        if machine.agent_id:
            db_machine.agent_id = machine.agent_id
    else:
        db_machine = database.Machine(tenant_id=tenant.id, **machine.dict())
        db.add(db_machine)
    db.commit()
    db.refresh(db_machine)
    return db_machine

@app.post("/agent/environment")
def ingest_environment(
    data: schemas.EnvironmentData,
    tenant: database.Tenant = Depends(auth.get_tenant_from_api_key),
    db: Session = Depends(auth.get_db),
):
    db_machine = None
    if data.agent_id:
        db_machine = db.query(database.Machine).filter(
            database.Machine.tenant_id == tenant.id,
            database.Machine.agent_id == data.agent_id,
        ).first()
    if not db_machine:
        db_machine = db.query(database.Machine).filter(
            database.Machine.tenant_id == tenant.id,
            database.Machine.hostname == data.hostname,
        ).first()
    if not db_machine:
        raise HTTPException(status_code=404, detail="Machine not registered")

    # 1. Update Admins
    for admin_name in data.local_admins:
        parts = admin_name.split('\\')
        domain = parts[0] if len(parts) > 1 else db_machine.domain
        username = parts[-1]
        
        db_user = db.query(database.User).filter(
            database.User.tenant_id == tenant.id,
            database.User.username == username,
        ).first()
        if not db_user:
            db_user = database.User(tenant_id=tenant.id, username=username, domain=domain)
            db.add(db_user)
            db.commit()
            db.refresh(db_user)
        
        if db_user not in db_machine.local_admins:
            db_machine.local_admins.append(db_user)

    # 2. Update Logged-in Users
    for user_name in data.logged_in_users:
        parts = user_name.split('\\')
        domain = parts[0] if len(parts) > 1 else db_machine.domain
        username = parts[-1]
        
        db_user = db.query(database.User).filter(
            database.User.tenant_id == tenant.id,
            database.User.username == username,
        ).first()
        if not db_user:
            db_user = database.User(tenant_id=tenant.id, username=username, domain=domain)
            db.add(db_user)
            db.commit()
            db.refresh(db_user)
        
        if db_user not in db_machine.logged_in_users:
            db_machine.logged_in_users.append(db_user)

    # 3. Update Shares
    for share_data in data.shares:
        db_share = db.query(database.Share).filter(
            database.Share.machine_id == db_machine.id,
            database.Share.name == share_data.name
        ).first()
        if not db_share:
            db_share = database.Share(
                machine_id=db_machine.id,
                name=share_data.name,
                is_writable=share_data.writeable
            )
            db.add(db_share)
        else:
            db_share.is_writable = share_data.writeable

    # 4. Update Reachability
    for reach in data.reachable_hosts:
        target_machine = db.query(database.Machine).filter(
            database.Machine.tenant_id == tenant.id,
            database.Machine.hostname == reach.host,
        ).first()
        if target_machine:
            for port in reach.ports:
                db.execute(database.connections.insert().values(
                    source_machine_id=db_machine.id,
                    target_machine_id=target_machine.id,
                    port=port
                ))

    # 5. Update Credentials
    for cred in data.credential_exposure:
        db_cred = database.Credential(
            tenant_id=tenant.id,
            account=cred.account,
            location=cred.file,
            keyword=cred.keyword,
            machine_id=db_machine.id
        )
        db.add(db_cred)

    # --- Phase 3 ingestion ---
    # Clear + replace strategy for data that refreshes each cycle

    # 6. Services
    db.query(database.Service).filter(database.Service.machine_id == db_machine.id).delete()
    for svc in data.services:
        db.add(database.Service(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            name=svc.name,
            account=svc.account,
            state=svc.state,
            path=svc.path,
            unquoted_path=svc.unquoted_path,
        ))

    # 7. Registry findings
    db.query(database.RegistryFinding).filter(database.RegistryFinding.machine_id == db_machine.id).delete()
    for reg in data.registry_findings:
        db.add(database.RegistryFinding(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            key=reg.key,
            value=reg.value,
            data=reg.data,
            severity=reg.severity,
        ))

    # 8. Scheduled tasks
    db.query(database.ScheduledTask).filter(database.ScheduledTask.machine_id == db_machine.id).delete()
    for task in data.scheduled_tasks:
        db.add(database.ScheduledTask(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            name=task.name,
            run_as=task.run_as,
            status=task.status,
            command=task.command,
        ))

    # 9. Domain groups
    db.query(database.DomainGroupMember).filter(database.DomainGroupMember.machine_id == db_machine.id).delete()
    for group_name, members in data.domain_groups.items():
        for member in members:
            db.add(database.DomainGroupMember(
                machine_id=db_machine.id,
                tenant_id=tenant.id,
                group_name=group_name,
                member=member,
            ))

    # 10. Installed software
    db.query(database.InstalledSoftware).filter(database.InstalledSoftware.machine_id == db_machine.id).delete()
    for sw in data.installed_software:
        db.add(database.InstalledSoftware(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            name=sw.name,
            version=sw.version,
        ))

    # 11. Firewall profiles
    db.query(database.FirewallProfile).filter(database.FirewallProfile.machine_id == db_machine.id).delete()
    for fp in data.firewall_profiles:
        db.add(database.FirewallProfile(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            profile=fp.profile,
            enabled=fp.enabled,
        ))

    # 12. Firewall rules
    db.query(database.FirewallRule).filter(database.FirewallRule.machine_id == db_machine.id).delete()
    for fr in data.firewall_rules:
        db.add(database.FirewallRule(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            name=fr.name,
            direction=fr.direction,
            action=fr.action,
            port=fr.port,
            enabled=fr.enabled,
        ))

    # 13. RDP sessions
    db.query(database.RDPSession).filter(database.RDPSession.machine_id == db_machine.id).delete()
    for rdp in data.rdp_sessions:
        db.add(database.RDPSession(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            user=rdp.user,
            session_id=rdp.id,
            state=rdp.state,
        ))

    # 14. AV products
    db.query(database.AVProduct).filter(database.AVProduct.machine_id == db_machine.id).delete()
    for av in data.antivirus:
        db.add(database.AVProduct(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            name=av.name,
            state=av.state,
        ))

    # 15. Startup items
    db.query(database.StartupItem).filter(database.StartupItem.machine_id == db_machine.id).delete()
    for si in data.startup_items:
        db.add(database.StartupItem(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            name=si.name,
            command=si.command,
            location=si.location,
        ))

    # 16. DNS cache
    db.query(database.DNSEntry).filter(database.DNSEntry.machine_id == db_machine.id).delete()
    for dns in data.dns_cache:
        db.add(database.DNSEntry(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            name=dns.name,
            type=dns.type,
            data=dns.data,
        ))

    # 17. Sensitive env vars
    db.query(database.EnvVarFinding).filter(database.EnvVarFinding.machine_id == db_machine.id).delete()
    for ev in data.sensitive_env_vars:
        db.add(database.EnvVarFinding(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            name=ev.name,
            keyword=ev.keyword,
        ))

    # 18. Patches
    db.query(database.PatchInfo).filter(database.PatchInfo.machine_id == db_machine.id).delete()
    for p in data.installed_patches:
        db.add(database.PatchInfo(
            machine_id=db_machine.id,
            tenant_id=tenant.id,
            hotfix_id=p.hotfix_id,
            installed_on=p.installed_on,
        ))

    db.commit()
    return {"status": "success"}

# ============================================================
#  Dashboard endpoints (JWT auth, tenant-scoped)
# ============================================================

def _tenant_machines(db: Session, tenant_id: int):
    """Helper: return all machines for a tenant."""
    return db.query(database.Machine).filter(database.Machine.tenant_id == tenant_id).all()


@app.get("/attack-paths")
def get_attack_paths(
    start_hostname: Optional[str] = None,
    top_n: int = 20,
    tenant: database.Tenant = Depends(auth.get_tenant_from_jwt),
    db: Session = Depends(auth.get_db),
):
    """Return cost-ranked attack paths from all (or one) machine(s) to high-value targets."""
    G = graph.build_graph(db, tenant_id=tenant.id)
    all_paths = []
    machines = _tenant_machines(db, tenant.id)
    starts = [f"machine:{m.hostname}" for m in machines]
    if start_hostname:
        starts = [f"machine:{start_hostname}"]
    for start in starts:
        if not G.has_node(start):
            continue
        paths = graph.find_attack_paths(G, start, top_n=top_n)
        if paths:
            all_paths.append({"source": start, "paths": paths})
    return all_paths


@app.get("/choke-points")
def get_choke_points(
    top_n: int = 15,
    tenant: database.Tenant = Depends(auth.get_tenant_from_jwt),
    db: Session = Depends(auth.get_db),
):
    """Return nodes whose removal would have the highest impact on attack paths."""
    G = graph.build_graph(db, tenant_id=tenant.id)
    return graph.find_choke_points(G, top_n=top_n)


@app.get("/paths-to-target")
def get_paths_to_target(
    start_hostname: str,
    target: str,
    tenant: database.Tenant = Depends(auth.get_tenant_from_jwt),
    db: Session = Depends(auth.get_db),
):
    """Return all Dijkstra paths from start_hostname to a named target node."""
    G = graph.build_graph(db, tenant_id=tenant.id)
    start_node = f"machine:{start_hostname}"
    if not G.has_node(start_node):
        raise HTTPException(status_code=404, detail=f"Machine '{start_hostname}' not found in graph")
    return graph.find_paths_to_target(G, start_node, target)


@app.post("/simulate-removal")
def simulate_removal(
    start_hostname: str,
    remove_nodes: Optional[List[str]] = None,
    fix_vulns: Optional[List[str]] = None,
    tenant: database.Tenant = Depends(auth.get_tenant_from_jwt),
    db: Session = Depends(auth.get_db),
):
    """What-if simulation: remove nodes or fix vulns and measure risk reduction."""
    G = graph.build_graph(db, tenant_id=tenant.id)
    start_node = f"machine:{start_hostname}"
    if not G.has_node(start_node):
        raise HTTPException(status_code=404, detail=f"Machine '{start_hostname}' not found in graph")
    return graph.simulate_removal(G, start_node, remove_nodes=remove_nodes, fix_vulns=fix_vulns)


@app.get("/machines")
def list_machines(
    tenant: database.Tenant = Depends(auth.get_tenant_from_jwt),
    db: Session = Depends(auth.get_db),
):
    machines = db.query(database.Machine).filter(
        database.Machine.tenant_id == tenant.id
    ).all()
    results = []
    for m in machines:
        av_products = [a.name for a in m.av_products]
        disabled_fw = [f.profile for f in m.firewall_profiles if not f.enabled]
        unquoted_svcs = [s.name for s in m.services if s.unquoted_path]
        crit_reg = [r.key for r in m.registry_findings if r.severity == "critical"]
        disconnected_rdp = [r.user for r in m.rdp_sessions if r.state and r.state.lower() == "disc"]
        
        results.append({
            "id": m.id,
            "hostname": m.hostname,
            "domain": m.domain,
            "ip": m.ip,
            "os": m.os,
            "admin_count": len(m.local_admins),
            "user_count": len(m.logged_in_users),
            "share_count": len(m.shares),
            "admins": [a.username for a in m.local_admins],
            "users": [u.username for u in m.logged_in_users],
            "shares": [{"name": s.name, "writable": s.is_writable} for s in m.shares],
            "service_count": len(m.services),
            "unquoted_service_paths": unquoted_svcs,
            "registry_findings_count": len(m.registry_findings),
            "critical_registry": crit_reg,
            "scheduled_task_count": len(m.scheduled_tasks),
            "software_count": len(m.installed_software),
            "firewall_disabled_profiles": disabled_fw,
            "rdp_disconnected": disconnected_rdp,
            "av_products": av_products,
            "startup_count": len(m.startup_items),
            "env_var_findings": len(m.env_var_findings),
            "patch_count": len(m.installed_patches),
        })
    return results


@app.get("/machines/{machine_id}/detail")
def machine_detail(
    machine_id: int,
    tenant: database.Tenant = Depends(auth.get_tenant_from_jwt),
    db: Session = Depends(auth.get_db),
):
    """Full detail endpoint for a single machine."""
    m = db.query(database.Machine).filter(
        database.Machine.id == machine_id,
        database.Machine.tenant_id == tenant.id,
    ).first()
    if not m:
        raise HTTPException(status_code=404, detail="Machine not found")

    group_members = db.query(database.DomainGroupMember).filter(
        database.DomainGroupMember.machine_id == m.id
    ).all()
    groups = {}
    for gm in group_members:
        groups.setdefault(gm.group_name, []).append(gm.member)

    return {
        "id": m.id,
        "hostname": m.hostname,
        "domain": m.domain,
        "ip": m.ip,
        "os": m.os,
        "admins": [a.username for a in m.local_admins],
        "users": [u.username for u in m.logged_in_users],
        "shares": [{"name": s.name, "writable": s.is_writable} for s in m.shares],
        "services": [
            {"name": s.name, "account": s.account, "state": s.state, 
             "path": s.path, "unquoted_path": s.unquoted_path}
            for s in m.services
        ],
        "registry_findings": [
            {"key": r.key, "value": r.value, "data": r.data, "severity": r.severity}
            for r in m.registry_findings
        ],
        "scheduled_tasks": [
            {"name": t.name, "run_as": t.run_as, "status": t.status, "command": t.command}
            for t in m.scheduled_tasks
        ],
        "domain_groups": groups,
        "installed_software": [
            {"name": sw.name, "version": sw.version}
            for sw in m.installed_software
        ],
        "firewall_profiles": [
            {"profile": f.profile, "enabled": f.enabled}
            for f in m.firewall_profiles
        ],
        "firewall_rules": [
            {"name": r.name, "direction": r.direction, "action": r.action, 
             "port": r.port, "enabled": r.enabled}
            for r in m.firewall_rules
        ],
        "rdp_sessions": [
            {"user": r.user, "id": r.session_id, "state": r.state}
            for r in m.rdp_sessions
        ],
        "av_products": [
            {"name": a.name, "state": a.state}
            for a in m.av_products
        ],
        "startup_items": [
            {"name": si.name, "command": si.command, "location": si.location}
            for si in m.startup_items
        ],
        "dns_cache": [
            {"name": d.name, "type": d.type, "data": d.data}
            for d in m.dns_entries
        ],
        "env_var_findings": [
            {"name": ev.name, "keyword": ev.keyword}
            for ev in m.env_var_findings
        ],
        "installed_patches": [
            {"hotfix_id": p.hotfix_id, "installed_on": p.installed_on}
            for p in m.installed_patches
        ],
    }


@app.get("/graph")
def get_graph_data(
    tenant: database.Tenant = Depends(auth.get_tenant_from_jwt),
    db: Session = Depends(auth.get_db),
):
    G = graph.build_graph(db, tenant_id=tenant.id)
    nodes = []
    for node_id, attrs in G.nodes(data=True):
        node_type = attrs.get("type", "unknown")
        parent = attrs.get("parent", False)
        initially_hidden = attrs.get("initially_hidden", False)
        
        if node_type == "machine":
            label = node_id.split(":")[1] if ":" in node_id else node_id
        elif node_type == "user":
            label = node_id.split(":")[1] if ":" in node_id else node_id
        elif node_type == "vulnerability":
            if "unquoted_svc" in node_id:
                parts = node_id.split(":")
                if len(parts) >= 4:
                    host = parts[2]
                    service = parts[3]
                    label = f"Unquoted Path: {service} on {host}"
                else:
                    label = "Unquoted Service Path"
            elif "firewall_disabled" in node_id:
                parts = node_id.split(":")
                if len(parts) >= 4:
                    host = parts[2]
                    profile = parts[3]
                    label = f"Firewall Disabled ({profile}) on {host}"
                else:
                    label = "Disabled Firewall"
            elif "registry" in node_id:
                parts = node_id.split(":")
                if len(parts) >= 4:
                    host = parts[2]
                    key_preview = parts[3][:30] + "..." if len(parts[3]) > 30 else parts[3]
                    label = f"Critical Registry: {key_preview} on {host}"
                else:
                    label = "Critical Registry Finding"
            elif "schtask" in node_id:
                parts = node_id.split(":")
                if len(parts) >= 4:
                    host = parts[2]
                    task = parts[3]
                    label = f"System Task: {task} on {host}"
                else:
                    label = "System Scheduled Task"
            else:
                label = node_id
        elif node_type == "persistence":
            parts = node_id.split(":")
            if len(parts) >= 4:
                host = parts[2]
                item = parts[3]
                label = f"Persistence: {item} on {host}"
            else:
                label = "Persistence Item"
        elif node_type == "credential":
            parts = node_id.split(":")
            if len(parts) >= 2:
                label = f"Cred: {parts[1]}"
            else:
                label = "Credential"
        elif node_type == "group":
            parts = node_id.split(":")
            if len(parts) >= 2:
                label = f"Group: {parts[1]}"
            else:
                label = "Group"
        else:
            label = node_id.split(":")[1] if ":" in node_id else node_id

        nodes.append({
            "data": {
                "id": node_id,
                "label": label,
                "type": node_type,
                "parent": parent,
                "initially_hidden": initially_hidden,
                "classes": f"{node_type} {'parent-node' if parent else 'child-node'}"
            }
        })
    edges = []
    for src, tgt, attrs in G.edges(data=True):
        edges.append({
            "data": {
                "source": src,
                "target": tgt,
                "relationship": attrs.get("relationship", ""),
            }
        })
    return {"nodes": nodes, "edges": edges}


@app.get("/stats")
def get_stats(
    tenant: database.Tenant = Depends(auth.get_tenant_from_jwt),
    db: Session = Depends(auth.get_db),
):
    machines = _tenant_machines(db, tenant.id)
    machine_count = len(machines)
    user_count = db.query(database.User).filter(database.User.tenant_id == tenant.id).count()
    credential_count = db.query(database.Credential).filter(database.Credential.tenant_id == tenant.id).count()
    share_count = sum(len(m.shares) for m in machines)

    # Phase 3 stats
    service_count = sum(len(m.services) for m in machines)
    unquoted_paths = sum(1 for m in machines for s in m.services if s.unquoted_path)
    registry_findings = sum(len(m.registry_findings) for m in machines)
    critical_registry = sum(1 for m in machines for r in m.registry_findings if r.severity == "critical")
    disabled_fw = sum(1 for m in machines for f in m.firewall_profiles if not f.enabled)
    no_av_machines = sum(1 for m in machines if len(m.av_products) == 0)
    env_findings = sum(len(m.env_var_findings) for m in machines)

    G = graph.build_graph(db, tenant_id=tenant.id)
    path_count = 0
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    all_paths = []
    for m in machines:
        start = f"machine:{m.hostname}"
        if not G.has_node(start):
            continue
        paths = graph.find_attack_paths(G, start)
        for p in paths:
            path_count += 1
            cost = p.get("cost", 999.0)
            if cost <= 1.0:
                severity_counts["critical"] += 1
                sev = "critical"
            elif cost <= 2.5:
                severity_counts["high"] += 1
                sev = "high"
            elif cost <= 4.0:
                severity_counts["medium"] += 1
                sev = "medium"
            else:
                severity_counts["low"] += 1
                sev = "low"
            all_paths.append({**p, "source": m.hostname, "severity": sev})

    return {
        "machines": machine_count,
        "users": user_count,
        "credentials": credential_count,
        "shares": share_count,
        "attack_paths": path_count,
        "severity": severity_counts,
        "paths": all_paths,
        "services": service_count,
        "unquoted_service_paths": unquoted_paths,
        "registry_findings": registry_findings,
        "critical_registry_findings": critical_registry,
        "disabled_firewall_profiles": disabled_fw,
        "machines_without_av": no_av_machines,
        "sensitive_env_vars": env_findings,
    }

"""
Attack Primitive Library — Phase 4
Maps graph edge relationship types to MITRE ATT&CK techniques.
Each primitive includes:
  - technique_id:   MITRE ATT&CK identifier (e.g. "T1003.001")
  - name:           technique name
  - tactic:         tactic category
  - description:    one-line description for narrative generation
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Optional

# ─────────────────────────────────────────────────────────────────────────────
# Data models
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class MitreTechnique:
    technique_id: str
    name: str
    tactic: str
    description: str

@dataclass
class AttackPrimitive:
    name: str                          # Human-readable primitive name
    techniques: List[MitreTechnique]   # One or more ATT&CK techniques
    action_template: str               # Template for narrative step (uses {src}, {tgt}, {detail})

# ─────────────────────────────────────────────────────────────────────────────
# MITRE ATT&CK technique definitions
# ─────────────────────────────────────────────────────────────────────────────

T_UNQUOTED_SVC      = MitreTechnique("T1574.009", "Hijack Execution Flow: Unquoted Service Path", "Privilege Escalation", "Plant executable in service path to escalate privileges")
T_LPE_TOKEN         = MitreTechnique("T1134",     "Access Token Manipulation", "Privilege Escalation", "Impersonate or duplicate an access token to gain elevated privileges")
T_CRED_DUMP_LSASS   = MitreTechnique("T1003.001", "OS Credential Dumping: LSASS Memory", "Credential Access", "Dump credentials from LSASS memory using Mimikatz or similar")
T_CRED_FILES        = MitreTechnique("T1552.001", "Unsecured Credentials: Credentials In Files", "Credential Access", "Read credentials stored in plaintext configuration or script files")
T_PTH               = MitreTechnique("T1550.002", "Use Alternate Authentication Material: Pass the Hash", "Lateral Movement", "Authenticate using a stolen NTLM hash without knowing the plaintext password")
T_PTK               = MitreTechnique("T1550.003", "Use Alternate Authentication Material: Pass the Ticket", "Lateral Movement", "Authenticate using a stolen Kerberos ticket")
T_RDP               = MitreTechnique("T1021.001", "Remote Services: Remote Desktop Protocol", "Lateral Movement", "Move laterally via RDP using valid credentials")
T_SMB               = MitreTechnique("T1021.002", "Remote Services: SMB/Windows Admin Shares", "Lateral Movement", "Move laterally via SMB admin shares (ADMIN$, C$)")
T_WMI               = MitreTechnique("T1047",     "Windows Management Instrumentation", "Lateral Movement", "Execute commands remotely via WMI")
T_RDP_HIJACK        = MitreTechnique("T1563.002", "Remote Service Session Hijacking: RDP Hijacking", "Lateral Movement", "Hijack a disconnected RDP session using tscon without credentials")
T_SCHEDULED_TASK    = MitreTechnique("T1053.005", "Scheduled Task/Job: Scheduled Task", "Persistence", "Create or abuse scheduled tasks for persistent code execution")
T_STARTUP           = MitreTechnique("T1547.001", "Boot or Logon Autostart Execution: Registry Run Keys", "Persistence", "Persist via registry run key or startup folder entry")
T_GROUP_MEMBERSHIP  = MitreTechnique("T1069.002", "Permission Groups Discovery: Domain Groups", "Discovery", "Enumerate domain group memberships to identify privilege paths")
T_DA_ABUSE          = MitreTechnique("T1078.002", "Valid Accounts: Domain Accounts", "Defense Evasion", "Use a compromised domain admin account for persistent access")
T_ENV_VARS          = MitreTechnique("T1552.007", "Unsecured Credentials: Container API", "Credential Access", "Read credentials from environment variables")

# ─────────────────────────────────────────────────────────────────────────────
# Edge → Primitive mapping
# ─────────────────────────────────────────────────────────────────────────────

_PRIMITIVE_MAP: Dict[str, AttackPrimitive] = {
    "has_vulnerability": AttackPrimitive(
        name="Local Privilege Escalation (Unquoted Service Path)",
        techniques=[T_UNQUOTED_SVC],
        action_template="Exploit unquoted service path on {src} to escalate to SYSTEM ({detail})"
    ),
    "has_session": AttackPrimitive(
        name="Token Impersonation",
        techniques=[T_LPE_TOKEN],
        action_template="Impersonate access token of {tgt} session on {src}"
    ),
    "rdp_session": AttackPrimitive(
        name="RDP Session Hijack",
        techniques=[T_RDP_HIJACK],
        action_template="Hijack disconnected RDP session of {tgt} on {src} via tscon"
    ),
    "credential_exposure": AttackPrimitive(
        name="Credential Harvesting (Files)",
        techniques=[T_CRED_FILES],
        action_template="Read plaintext credentials from file on {src} ({detail})"
    ),
    "credential_for": AttackPrimitive(
        name="Credential Abuse",
        techniques=[T_CRED_DUMP_LSASS, T_PTH],
        action_template="Use harvested credential to authenticate as {tgt}"
    ),
    "lateral_move_via_credential": AttackPrimitive(
        name="Lateral Movement (Pass-the-Hash / Credential Reuse)",
        techniques=[T_PTH, T_SMB],
        action_template="Move laterally from {src} to {tgt} using stolen credential via SMB/WMI"
    ),
    "rdp_credential_pivot": AttackPrimitive(
        name="Lateral Movement (RDP with Stolen Credential)",
        techniques=[T_RDP],
        action_template="Connect from {src} to {tgt} via RDP using harvested credential"
    ),
    "network_access": AttackPrimitive(
        name="Lateral Movement (Network Reachability)",
        techniques=[T_SMB, T_WMI],
        action_template="Pivot from {src} to reachable host {tgt} via open network service"
    ),
    "admin_access": AttackPrimitive(
        name="Local Admin Abuse",
        techniques=[T_DA_ABUSE],
        action_template="Leverage local admin on {src} to compromise {tgt}"
    ),
    "domain_admin_access": AttackPrimitive(
        name="Domain Admin Lateral Movement",
        techniques=[T_DA_ABUSE, T_PTH],
        action_template="Use domain admin account {tgt} to move to any domain-joined host"
    ),
    "member_of": AttackPrimitive(
        name="Group Membership Discovery",
        techniques=[T_GROUP_MEMBERSHIP],
        action_template="Identify that {src} is member of privileged group {tgt}"
    ),
    "has_persistence": AttackPrimitive(
        name="Persistence Mechanism Abuse",
        techniques=[T_SCHEDULED_TASK, T_STARTUP],
        action_template="Abuse existing persistence mechanism on {src} to maintain access ({detail})"
    ),
}

_DEFAULT_PRIMITIVE = AttackPrimitive(
    name="Generic Edge Traversal",
    techniques=[],
    action_template="Traverse from {src} to {tgt} via {detail}"
)

# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

def get_primitive(relationship: str) -> AttackPrimitive:
    """Return the AttackPrimitive for a given edge relationship type."""
    return _PRIMITIVE_MAP.get(relationship, _DEFAULT_PRIMITIVE)


def get_technique_ids(relationship: str) -> List[str]:
    """Return just the MITRE technique IDs for a relationship type."""
    return [t.technique_id for t in get_primitive(relationship).techniques]


def format_action(relationship: str, src: str, tgt: str, detail: str = "") -> str:
    """Format a human-readable action string for a single edge."""
    prim = get_primitive(relationship)
    src_label = src.split(":", 1)[-1] if ":" in src else src
    tgt_label = tgt.split(":", 1)[-1] if ":" in tgt else tgt
    return prim.action_template.format(src=src_label, tgt=tgt_label, detail=detail)

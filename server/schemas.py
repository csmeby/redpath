from pydantic import BaseModel
from typing import List, Optional, Dict

class MachineBase(BaseModel):
    agent_id: Optional[str] = None
    hostname: str
    domain: str
    ip: str
    os: str

class MachineCreate(MachineBase):
    pass

class Machine(MachineBase):
    id: int
    model_config = {
        "from_attributes": True
    }
class UserBase(BaseModel):
    username: str
    domain: str

class UserCreate(UserBase):
    pass

class User(UserBase):
    id: int
    model_config = {
        "from_attributes": True
    }

class ShareBase(BaseModel):
    name: str
    is_writable: bool

class Share(ShareBase):
    id: int
    machine_id: int
    model_config = {
        "from_attributes": True
    }

class ReachableHost(BaseModel):
    host: str
    ports: List[int]

class ShareData(BaseModel):
    host: str
    name: str
    readable: bool = False
    writeable: bool = False

class CredentialData(BaseModel):
    file: str
    account: str
    keyword: str = ""

# --- Phase 3 schemas ---

class ServiceData(BaseModel):
    name: str
    account: str = ""
    state: str = ""
    path: str = ""
    unquoted_path: bool = False

class RegistryData(BaseModel):
    key: str
    value: str = ""
    data: str = ""
    severity: str = "medium"

class ScheduledTaskData(BaseModel):
    name: str
    run_as: str = ""
    status: str = ""
    command: str = ""

class SoftwareData(BaseModel):
    name: str
    version: str = ""

class FirewallProfileData(BaseModel):
    profile: str
    enabled: bool = True

class FirewallRuleData(BaseModel):
    name: str
    direction: str = ""
    action: str = ""
    port: str = ""
    enabled: bool = True

class RDPSessionData(BaseModel):
    user: str
    id: str = ""
    state: str = ""

class AVProductData(BaseModel):
    name: str
    state: str = ""

class StartupItemData(BaseModel):
    name: str
    command: str = ""
    location: str = ""

class DNSEntryData(BaseModel):
    name: str
    type: str = ""
    data: str = ""

class EnvVarData(BaseModel):
    name: str
    keyword: str = ""

class PatchData(BaseModel):
    hotfix_id: str
    installed_on: str = ""

class EnvironmentData(BaseModel):
    agent_id: Optional[str] = None
    hostname: str
    local_admins: List[str]
    logged_in_users: List[str]
    reachable_hosts: List[ReachableHost]
    shares: List[ShareData]
    credential_exposure: List[CredentialData]

    # Phase 3
    services: List[ServiceData] = []
    registry_findings: List[RegistryData] = []
    scheduled_tasks: List[ScheduledTaskData] = []
    domain_groups: Dict[str, List[str]] = {}
    installed_software: List[SoftwareData] = []
    firewall_profiles: List[FirewallProfileData] = []
    firewall_rules: List[FirewallRuleData] = []
    rdp_sessions: List[RDPSessionData] = []
    antivirus: List[AVProductData] = []
    startup_items: List[StartupItemData] = []
    dns_cache: List[DNSEntryData] = []
    sensitive_env_vars: List[EnvVarData] = []
    installed_patches: List[PatchData] = []


# --- Tenant & Auth schemas ---

class TenantCreate(BaseModel):
    name: str
    slug: str
    admin_email: str
    admin_password: str

class TenantResponse(BaseModel):
    id: int
    name: str
    slug: str
    api_key: Optional[str] = None  # only returned on creation
    model_config = {"from_attributes": True}

class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    tenant_id: int
    user_id: int
    role: str

class TenantUserCreate(BaseModel):
    email: str
    password: str
    display_name: Optional[str] = None
    role: str = "viewer"

class TenantUserResponse(BaseModel):
    id: int
    email: str
    display_name: Optional[str] = None
    role: str
    is_active: bool
    model_config = {"from_attributes": True}

class MeResponse(BaseModel):
    user_id: int
    email: str
    display_name: Optional[str] = None
    role: str
    tenant_id: int
    tenant_name: str

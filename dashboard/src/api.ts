// dashboard/src/api.ts
const API_BASE = 'http://localhost:8000';

export interface StatsData {
    machines: number;
    users: number;
    credentials: number;
    shares: number;
    attack_paths: number;
    severity: { critical: number; high: number; medium: number; low: number };
    paths: AttackPathEntry[];
    // Phase 3 stats
    services: number;
    unquoted_service_paths: number;
    registry_findings: number;
    critical_registry_findings: number;
    disabled_firewall_profiles: number;
    machines_without_av: number;
    sensitive_env_vars: number;
}

export interface AttackPathEntry {
    target: string;
    path: string[];
    length: number;
    source: string;
    severity: 'critical' | 'high' | 'medium' | 'low';
}

export interface ServiceInfo {
    name: string;
    account: string;
    state: string;
    path: string;
    unquoted_path: boolean;
}

export interface RegistryFinding {
    key: string;
    value: string;
    data: string;
    severity: string;
}

export interface FirewallProfile {
    profile: string;
    enabled: boolean;
}

export interface FirewallRule {
    name: string;
    direction: string;
    action: string;
    port: string;
    enabled: boolean;
}

export interface RDPSession {
    user: string;
    id: string;
    state: string;
}

export interface AVProduct {
    name: string;
    state: string;
}

export interface StartupItem {
    name: string;
    command: string;
    location: string;
}

export interface DNSEntry {
    name: string;
    type: string;
    data: string;
}

export interface EnvVarFinding {
    name: string;
    keyword: string;
}

export interface PatchInfo {
    hotfix_id: string;
    installed_on: string;
}

export interface DomainGroup {
    [groupName: string]: string[];
}

export interface MachineData {
    id: number;
    hostname: string;
    domain: string;
    ip: string;
    os: string;
    admin_count: number;
    user_count: number;
    share_count: number;
    admins: string[];
    users: string[];
    shares: { name: string; writable: boolean }[];
    service_count: number;
    unquoted_service_paths: string[];
    registry_findings_count: number;
    critical_registry: string[];
    scheduled_task_count: number;
    software_count: number;
    firewall_disabled_profiles: string[];
    rdp_disconnected: string[];
    av_products: string[];
    startup_count: number;
    env_var_findings: number; 
    patch_count: number;
}

export interface MachineDetailData {
    id: number;
    hostname: string;
    domain: string;
    ip: string;
    os: string;
    admins: string[];
    users: string[];
    shares: { name: string; writable: boolean }[];
    services: ServiceInfo[];
    registry_findings: RegistryFinding[];
    scheduled_tasks: any[];
    domain_groups: DomainGroup;
    installed_software: { name: string; version: string }[];
    firewall_profiles: FirewallProfile[];
    firewall_rules: FirewallRule[];
    rdp_sessions: RDPSession[];
    av_products: AVProduct[];
    startup_items: StartupItem[];
    dns_cache: DNSEntry[];
    env_var_findings: EnvVarFinding[];
    installed_patches: PatchInfo[];
}

export interface GraphData {
    nodes: { data: { id: string; label: string; type: string } }[];
    edges: { data: { source: string; target: string; relationship: string } }[];
}

export interface LoginResponse {
    access_token: string;
    token_type: string;
    tenant_id: number;
    user_id: number;
    role: string;
}

export interface UserInfo {
    user_id: number;
    email: string;
    display_name: string | null;
    role: string;
    tenant_id: number;
    tenant_name: string;
}

let authToken: string | null = localStorage.getItem('redpath_token');

function setAuthToken(token: string | null) {
    authToken = token;
    if (token) {
        localStorage.setItem('redpath_token', token);
    } else {
        localStorage.removeItem('redpath_token');
    }
}

async function fetchJSON<T>(url: string, options?: RequestInit): Promise<T> {
    const headers: HeadersInit = {
        'Content-Type': 'application/json',
    };
    
    if (authToken) {
        headers['Authorization'] = `Bearer ${authToken}`;
    }
    
    const res = await fetch(`${API_BASE}${url}`, { ...options, headers });
    
    if (res.status === 401) {
        // Token expired or invalid
        setAuthToken(null);
        // Use a custom event instead of direct redirect for better Electron support
        window.dispatchEvent(new CustomEvent('auth:logout'));
        throw new Error('Authentication required');
    }
    
    if (!res.ok) throw new Error(`API error: ${res.status}`);
    return res.json();
}

export const api = {
    login: async (email: string, password: string): Promise<LoginResponse> => {
        const response = await fetch(`${API_BASE}/api/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password }),
        });
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Login failed');
        }
        const data = await response.json();
        setAuthToken(data.access_token);
        return data;
    },
    
    logout: () => {
        setAuthToken(null);
        window.dispatchEvent(new CustomEvent('auth:logout'));
    },
    
    getMe: (): Promise<UserInfo> => fetchJSON<UserInfo>('/api/auth/me'),
    
    getStats: () => fetchJSON<StatsData>('/stats'),
    getMachines: () => fetchJSON<MachineData[]>('/machines'),
    getMachineDetail: (id: number) => fetchJSON<MachineDetailData>(`/machines/${id}/detail`),
    getGraph: () => fetchJSON<GraphData>('/graph'),
};

import React, { useEffect, useState } from 'react';
import { api, MachineDetailData } from '../api';
import { X, Server, Users, Shield, AlertTriangle, Globe, HardDrive, Package, Activity, Zap, Eye, EyeOff, ChevronDown, ChevronUp } from 'lucide-react';

interface Props {
    machineId: number;
    hostname: string;
    onClose: () => void;
}

const MachineDetailModal: React.FC<Props> = ({ machineId, hostname, onClose }) => {
    const [data, setData] = useState<MachineDetailData | null>(null);
    const [loading, setLoading] = useState(true);
    const [activeTab, setActiveTab] = useState<'overview' | 'security' | 'network' | 'system'>('overview');
    const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({
        services: false,
        installedSoftware: false
    });

    useEffect(() => {
        loadDetails();
    }, [machineId]);

    const loadDetails = async () => {
        try {
            console.log('Loading details for machine:', machineId);
            const detail = await api.getMachineDetail(machineId);
            console.log('Received details:', detail);
            setData(detail);
        } catch (error) {
            console.error('Failed to load machine details:', error);
        } finally {
            setLoading(false);
        }
    };

    const toggleSection = (section: string) => {
        setExpandedSections(prev => ({
            ...prev,
            [section]: !prev[section]
        }));
    };

    // Helper functions to compute summary stats from detailed data
    const getUnquotedServicePaths = () => {
        return data?.services?.filter(s => s.unquoted_path) || [];
    };

    const getCriticalRegistryFindings = () => {
        return data?.registry_findings?.filter(r => r.severity === 'critical') || [];
    };

    const getDisabledFirewallProfiles = () => {
        return data?.firewall_profiles?.filter(fp => !fp.enabled) || [];
    };

    const getDisconnectedRDPSessions = () => {
        return data?.rdp_sessions?.filter(r => r.state?.toLowerCase() === 'disc') || [];
    };

    if (loading) {
        return (
            <div className="modal-overlay" onClick={onClose}>
                <div className="modal-content" onClick={e => e.stopPropagation()}>
                    <div className="modal-header">
                        <div className="modal-title">
                            <Server size={20} />
                            <h2>{hostname}</h2>
                        </div>
                        <button className="modal-close" onClick={onClose}>
                            <X size={18} />
                        </button>
                    </div>
                    <div className="loading-container" style={{ height: '400px' }}>
                        <div className="loading-spinner"></div>
                        <span>Loading machine details...</span>
                    </div>
                </div>
            </div>
        );
    }

    if (!data) {
        return (
            <div className="modal-overlay" onClick={onClose}>
                <div className="modal-content" onClick={e => e.stopPropagation()}>
                    <div className="modal-header">
                        <div className="modal-title">
                            <Server size={20} />
                            <h2>{hostname}</h2>
                        </div>
                        <button className="modal-close" onClick={onClose}>
                            <X size={18} />
                        </button>
                    </div>
                    <div className="empty-state" style={{ height: '400px' }}>
                        <p>Failed to load machine details</p>
                    </div>
                </div>
            </div>
        );
    }

    const unquotedPaths = getUnquotedServicePaths();
    const criticalRegFindings = getCriticalRegistryFindings();
    const disabledFirewall = getDisabledFirewallProfiles();
    const disconnectedRDP = getDisconnectedRDPSessions();

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content" onClick={e => e.stopPropagation()}>
                <div className="modal-header">
                    <div className="modal-title">
                        <Server size={20} />
                        <h2>{hostname}</h2>
                        <span className="badge badge-medium">{data.os}</span>
                        <span className="modal-ip">{data.ip}</span>
                    </div>
                    <button className="modal-close" onClick={onClose}>
                        <X size={18} />
                    </button>
                </div>

                <div className="modal-tabs">
                    <button 
                        className={activeTab === 'overview' ? 'active' : ''} 
                        onClick={() => setActiveTab('overview')}
                    >
                        Overview
                    </button>
                    <button 
                        className={activeTab === 'security' ? 'active' : ''} 
                        onClick={() => setActiveTab('security')}
                    >
                        Security Findings
                    </button>
                    <button 
                        className={activeTab === 'network' ? 'active' : ''} 
                        onClick={() => setActiveTab('network')}
                    >
                        Network & Access
                    </button>
                    <button 
                        className={activeTab === 'system' ? 'active' : ''} 
                        onClick={() => setActiveTab('system')}
                    >
                        System Details
                    </button>
                </div>

                <div className="modal-body">
                    {activeTab === 'overview' && (
                        <div className="overview-tab">
                            <div className="stats-grid-small">
                                <div className="stat-item">
                                    <Users size={16} />
                                    <span className="stat-label">Users</span>
                                    <span className="stat-value">{data.users?.length || 0}</span>
                                </div>
                                <div className="stat-item">
                                    <Shield size={16} />
                                    <span className="stat-label">Admins</span>
                                    <span className="stat-value">{data.admins?.length || 0}</span>
                                </div>
                                <div className="stat-item">
                                    <HardDrive size={16} />
                                    <span className="stat-label">Shares</span>
                                    <span className="stat-value">{data.shares?.length || 0}</span>
                                </div>
                                <div className="stat-item">
                                    <Package size={16} />
                                    <span className="stat-label">Services</span>
                                    <span className="stat-value">{data.services?.length || 0}</span>
                                </div>
                            </div>

                            <div className="detail-section">
                                <h3>Users & Admins</h3>
                                <div className="detail-grid">
                                    <div>
                                        <label>Logged In Users</label>
                                        <div className="tag-list">
                                            {data.users?.map(u => (
                                                <span key={u} className="tag">{u}</span>
                                            ))}
                                            {(!data.users || data.users.length === 0) && <span className="text-muted">None</span>}
                                        </div>
                                    </div>
                                    <div>
                                        <label>Administrators</label>
                                        <div className="tag-list">
                                            {data.admins?.map(a => (
                                                <span key={a} className="tag admin-tag">{a}</span>
                                            ))}
                                            {(!data.admins || data.admins.length === 0) && <span className="text-muted">None</span>}
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <div className="detail-section">
                                <h3>Security Summary</h3>
                                <div className="security-summary">
                                    {unquotedPaths.length > 0 && (
                                        <div className="alert-item critical">
                                            <AlertTriangle size={14} />
                                            <span>{unquotedPaths.length} unquoted service paths</span>
                                        </div>
                                    )}
                                    {criticalRegFindings.length > 0 && (
                                        <div className="alert-item critical">
                                            <AlertTriangle size={14} />
                                            <span>{criticalRegFindings.length} critical registry findings</span>
                                        </div>
                                    )}
                                    {disabledFirewall.length > 0 && (
                                        <div className="alert-item high">
                                            <Shield size={14} />
                                            <span>Firewall disabled: {disabledFirewall.map(f => f.profile).join(', ')}</span>
                                        </div>
                                    )}
                                    {disconnectedRDP.length > 0 && (
                                        <div className="alert-item medium">
                                            <Activity size={14} />
                                            <span>{disconnectedRDP.length} disconnected RDP sessions</span>
                                        </div>
                                    )}
                                    {(!data.av_products || data.av_products.length === 0) && (
                                        <div className="alert-item critical">
                                            <Shield size={14} />
                                            <span>No AV/EDR detected</span>
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>
                    )}

                    {activeTab === 'security' && (
                        <div className="security-tab">
                            {/* AV Products */}
                            <div className="detail-section">
                                <h3>AV/EDR Products</h3>
                                <table className="detail-table">
                                    <thead>
                                        <tr>
                                            <th>Name</th>
                                            <th>State</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {data.av_products?.map((av, i) => (
                                            <tr key={i}>
                                                <td>{av.name}</td>
                                                <td>{av.state || 'Running'}</td>
                                            </tr>
                                        ))}
                                        {(!data.av_products || data.av_products.length === 0) && (
                                            <tr>
                                                <td colSpan={2} className="text-muted">No AV products detected</td>
                                            </tr>
                                        )}
                                    </tbody>
                                </table>
                            </div>

                            {/* Registry Findings */}
                            <div className="detail-section">
                                <h3>Registry Security Findings</h3>
                                <table className="detail-table">
                                    <thead>
                                        <tr>
                                            <th>Key</th>
                                            <th>Value</th>
                                            <th>Data</th>
                                            <th>Severity</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {data.registry_findings?.map((r, i) => (
                                            <tr key={i}>
                                                <td className="mono">{r.key}</td>
                                                <td>{r.value}</td>
                                                <td className="mono">{r.data}</td>
                                                <td>
                                                    <span className={`badge badge-${r.severity}`}>
                                                        {r.severity}
                                                    </span>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>

                            {/* Unquoted Service Paths */}
                            {unquotedPaths.length > 0 && (
                                <div className="detail-section">
                                    <h3>Unquoted Service Paths (Privilege Escalation)</h3>
                                    <table className="detail-table">
                                        <thead>
                                            <tr>
                                                <th>Service</th>
                                                <th>Path</th>
                                                <th>Account</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {unquotedPaths.map((s, i) => (
                                                <tr key={i}>
                                                    <td>{s.name}</td>
                                                    <td className="mono">{s.path}</td>
                                                    <td>{s.account}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}

                            {/* Environment Variables */}
                            {data.env_var_findings && data.env_var_findings.length > 0 && (
                                <div className="detail-section">
                                    <h3>Sensitive Environment Variables</h3>
                                    <table className="detail-table">
                                        <thead>
                                            <tr>
                                                <th>Variable</th>
                                                <th>Keyword</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {data.env_var_findings.map((e, i) => (
                                                <tr key={i}>
                                                    <td className="mono">{e.name}</td>
                                                    <td>{e.keyword}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}
                        </div>
                    )}

                    {activeTab === 'network' && (
                        <div className="network-tab">
                            {/* Firewall Profiles */}
                            <div className="detail-section">
                                <h3>Firewall Status</h3>
                                <div className="firewall-profiles">
                                    {data.firewall_profiles?.map((fp, i) => (
                                        <div key={i} className={`firewall-profile ${fp.enabled ? 'enabled' : 'disabled'}`}>
                                            <span>{fp.profile}</span>
                                            <span className={fp.enabled ? 'text-success' : 'text-danger'}>
                                                {fp.enabled ? 'Enabled' : 'Disabled'}
                                            </span>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            {/* Firewall Rules */}
                            <div className="detail-section">
                                <h3>Inbound Allow Rules</h3>
                                <table className="detail-table">
                                    <thead>
                                        <tr>
                                            <th>Name</th>
                                            <th>Port</th>
                                            <th>Action</th>
                                            <th>Enabled</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {data.firewall_rules?.map((rule, i) => (
                                            <tr key={i}>
                                                <td>{rule.name}</td>
                                                <td>{rule.port}</td>
                                                <td>{rule.action}</td>
                                                <td>{rule.enabled ? 'Yes' : 'No'}</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>

                            {/* RDP Sessions */}
                            {data.rdp_sessions && data.rdp_sessions.length > 0 && (
                                <div className="detail-section">
                                    <h3>RDP Sessions</h3>
                                    <table className="detail-table">
                                        <thead>
                                            <tr>
                                                <th>User</th>
                                                <th>Session ID</th>
                                                <th>State</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {data.rdp_sessions.map((rdp, i) => (
                                                <tr key={i}>
                                                    <td>{rdp.user}</td>
                                                    <td>{rdp.id}</td>
                                                    <td>
                                                        <span className={`session-state ${rdp.state?.toLowerCase()}`}>
                                                            {rdp.state}
                                                        </span>
                                                    </td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}

                            {/* DNS Cache */}
                            {data.dns_cache && data.dns_cache.length > 0 && (
                                <div className="detail-section">
                                    <h3>Interesting DNS Cache Entries</h3>
                                    <table className="detail-table">
                                        <thead>
                                            <tr>
                                                <th>Name</th>
                                                <th>Type</th>
                                                <th>Data</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {data.dns_cache.map((dns, i) => (
                                                <tr key={i}>
                                                    <td>{dns.name}</td>
                                                    <td>{dns.type}</td>
                                                    <td className="mono">{dns.data}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            )}
                        </div>
                    )}

                    {activeTab === 'system' && (
                        <div className="system-tab">
                            {/* Services */}
                            <div className="detail-section">
                                <div className="section-header">
                                    <h3>Windows Services ({data.services?.length || 0})</h3>
                                    {data.services && data.services.length > 20 && (
                                        <button 
                                            className="expand-button"
                                            onClick={() => toggleSection('services')}
                                        >
                                            {expandedSections.services ? (
                                                <>
                                                    <ChevronUp size={16} />
                                                    <span>Show less</span>
                                                </>
                                            ) : (
                                                <>
                                                    <ChevronDown size={16} />
                                                    <span>Show all ({data.services.length})</span>
                                                </>
                                            )}
                                        </button>
                                    )}
                                </div>
                                <div className={`table-container ${expandedSections.services ? 'expanded' : ''}`}>
                                    <table className="detail-table">
                                        <thead>
                                            <tr>
                                                <th>Name</th>
                                                <th>Account</th>
                                                <th>State</th>
                                                <th>Path</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {data.services?.slice(0, expandedSections.services ? undefined : 20).map((svc, i) => (
                                                <tr key={i} title={svc.unquoted_path ? 'Unquoted path vulnerability' : ''}>
                                                    <td>{svc.name}</td>
                                                    <td>{svc.account}</td>
                                                    <td>{svc.state}</td>
                                                    <td className="mono">{svc.path}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>

                            {/* Startup Items */}
                            <div className="detail-section">
                                <h3>Startup Persistence</h3>
                                <table className="detail-table">
                                    <thead>
                                        <tr>
                                            <th>Name</th>
                                            <th>Command</th>
                                            <th>Location</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {data.startup_items?.map((item, i) => (
                                            <tr key={i}>
                                                <td>{item.name}</td>
                                                <td className="mono">{item.command}</td>
                                                <td>{item.location}</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>

                            {/* Installed Software */}
                            <div className="detail-section">
                                <div className="section-header">
                                    <h3>Installed Software ({data.installed_software?.length || 0})</h3>
                                    {data.installed_software && data.installed_software.length > 20 && (
                                        <button 
                                            className="expand-button"
                                            onClick={() => toggleSection('installedSoftware')}
                                        >
                                            {expandedSections.installedSoftware ? (
                                                <>
                                                    <ChevronUp size={16} />
                                                    <span>Show less</span>
                                                </>
                                            ) : (
                                                <>
                                                    <ChevronDown size={16} />
                                                    <span>Show all ({data.installed_software.length})</span>
                                                </>
                                            )}
                                        </button>
                                    )}
                                </div>
                                <div className={`table-container ${expandedSections.installedSoftware ? 'expanded' : ''}`}>
                                    <table className="detail-table">
                                        <thead>
                                            <tr>
                                                <th>Name</th>
                                                <th>Version</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {data.installed_software?.slice(0, expandedSections.installedSoftware ? undefined : 20).map((sw, i) => (
                                                <tr key={i}>
                                                    <td>{sw.name}</td>
                                                    <td>{sw.version}</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>

                            {/* Patches */}
                            <div className="detail-section">
                                <h3>Installed Patches</h3>
                                <table className="detail-table">
                                    <thead>
                                        <tr>
                                            <th>HotFix ID</th>
                                            <th>Installed On</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {data.installed_patches?.map((patch, i) => (
                                            <tr key={i}>
                                                <td>{patch.hotfix_id}</td>
                                                <td>{patch.installed_on}</td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default MachineDetailModal;
import React, { useEffect, useState } from 'react';
import { api, MachineData } from '../api';
import { Server, Shield, Users, HardDrive, Activity, AlertTriangle, Eye } from 'lucide-react';
import MachineDetailModal from '../components/MachineDetailModal.tsx';

const AssetsPage: React.FC = () => {
    const [machines, setMachines] = useState<MachineData[]>([]);
    const [loading, setLoading] = useState(true);
    const [selectedMachine, setSelectedMachine] = useState<{ id: number; hostname: string } | null>(null);

    useEffect(() => {
        loadMachines();
    }, []);

    const loadMachines = async () => {
        try {
            const data = await api.getMachines();
            setMachines(data);
        } catch (error) {
            console.error('Failed to load machines:', error);
        } finally {
            setLoading(false);
        }
    };

    const getSecurityScore = (machine: MachineData): { score: number; issues: number } => {
        let issues = 0;
        if (machine.unquoted_service_paths.length > 0) issues += machine.unquoted_service_paths.length;
        if (machine.critical_registry.length > 0) issues += machine.critical_registry.length * 2;
        if (machine.firewall_disabled_profiles.length > 0) issues += machine.firewall_disabled_profiles.length * 3;
        if (machine.rdp_disconnected.length > 0) issues += machine.rdp_disconnected.length;
        if (machine.av_products.length === 0) issues += 5;
        if (machine.env_var_findings > 0) issues += machine.env_var_findings * 2;
        
        const score = Math.max(0, 100 - (issues * 5));
        return { score, issues };
    };

    if (loading) {
        return (
            <div className="loading-container">
                <div className="loading-spinner"></div>
                <span>Loading assets...</span>
            </div>
        );
    }

    return (
        <div className="assets-page">
            <div className="page-header">
                <div>
                    <h1>Assets</h1>
                    <p>Discovered machines and their security posture</p>
                </div>
                <div className="header-badges">
                    <div className="header-chip">
                        <Server size={14} />
                        <span>{machines.length} Machines</span>
                    </div>
                </div>
            </div>

            <div className="assets-grid">
                {machines.map(machine => {
                    const { score, issues } = getSecurityScore(machine);
                    const scoreColor = score >= 80 ? 'success' : score >= 50 ? 'warning' : 'danger';
                    
                    return (
                        <div key={machine.id} className="asset-card" onClick={() => setSelectedMachine({ id: machine.id, hostname: machine.hostname })}>
                            <div className="asset-card-header">
                                <div className="asset-title">
                                    <Server size={18} />
                                    <h3>{machine.hostname}</h3>
                                </div>
                                <div className={`security-score score-${scoreColor}`}>
                                    {score}%
                                </div>
                            </div>
                            
                            <div className="asset-details">
                                <div className="asset-detail-item">
                                    <span className="detail-label">IP:</span>
                                    <span className="detail-value mono">{machine.ip}</span>
                                </div>
                                <div className="asset-detail-item">
                                    <span className="detail-label">OS:</span>
                                    <span className="detail-value">{machine.os}</span>
                                </div>
                                <div className="asset-detail-item">
                                    <span className="detail-label">Domain:</span>
                                    <span className="detail-value">{machine.domain}</span>
                                </div>
                            </div>

                            <div className="asset-stats">
                                <div className="asset-stat" title="Users">
                                    <Users size={14} />
                                    <span>{machine.user_count}</span>
                                </div>
                                <div className="asset-stat" title="Admins">
                                    <Shield size={14} />
                                    <span>{machine.admin_count}</span>
                                </div>
                                <div className="asset-stat" title="Shares">
                                    <HardDrive size={14} />
                                    <span>{machine.share_count}</span>
                                </div>
                                <div className="asset-stat" title="Services">
                                    <Activity size={14} />
                                    <span>{machine.service_count}</span>
                                </div>
                            </div>

                            {issues > 0 && (
                                <div className="asset-issues">
                                    <AlertTriangle size={14} />
                                    <span>{issues} security issues detected</span>
                                </div>
                            )}

                            <div className="asset-badges">
                                {machine.unquoted_service_paths.length > 0 && (
                                    <span className="badge badge-critical" title="Unquoted service paths">
                                        Unquoted
                                    </span>
                                )}
                                {machine.critical_registry.length > 0 && (
                                    <span className="badge badge-critical" title="Critical registry findings">
                                        Registry
                                    </span>
                                )}
                                {machine.firewall_disabled_profiles.length > 0 && (
                                    <span className="badge badge-high" title="Disabled firewall profiles">
                                        Firewall
                                    </span>
                                )}
                                {machine.av_products.length === 0 && (
                                    <span className="badge badge-critical" title="No AV detected">
                                        No AV
                                    </span>
                                )}
                                {machine.env_var_findings > 0 && (
                                    <span className="badge badge-high" title="Sensitive environment variables">
                                        Secrets
                                    </span>
                                )}
                                <span className="badge badge-medium" title="View details">
                                    <Eye size={12} /> Details
                                </span>
                            </div>
                        </div>
                    );
                })}
            </div>

            {selectedMachine && (
                <MachineDetailModal
                    machineId={selectedMachine.id}
                    hostname={selectedMachine.hostname}
                    onClose={() => setSelectedMachine(null)}
                />
            )}
        </div>
    );
};

export default AssetsPage;
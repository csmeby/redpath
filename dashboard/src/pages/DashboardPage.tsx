import React, { useEffect, useState } from 'react';
import {
    Shield, Server, Key, AlertTriangle, Activity,
    ChevronRight, Users, Flame, Eye, WifiOff,
} from 'lucide-react';
import { api, StatsData, AttackPathEntry } from '../api';
import {
    SeverityThresholds,
    reclassifyPaths,
    recountSeverity,
} from '../hooks/useSeverityConfig';

const severityOrder = { critical: 0, high: 1, medium: 2, low: 3 };

interface Props {
    thresholds: SeverityThresholds;
}

const DashboardPage: React.FC<Props> = ({ thresholds }) => {
    const [stats, setStats] = useState<StatsData | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(false);

    useEffect(() => {
        api.getStats()
            .then(setStats)
            .catch(() => setError(true))
            .finally(() => setLoading(false));
    }, []);

    if (loading) {
        return (
            <div className="loading-container">
                <div className="loading-spinner" />
                Loading dashboard...
            </div>
        );
    }

    const empty: StatsData = {
        machines: 0, users: 0, credentials: 0, shares: 0, attack_paths: 0,
        severity: { critical: 0, high: 0, medium: 0, low: 0 }, paths: [],
        services: 0, unquoted_service_paths: 0, registry_findings: 0,
        critical_registry_findings: 0, disabled_firewall_profiles: 0,
        machines_without_av: 0, sensitive_env_vars: 0,
    };
    const s = stats ?? empty;

    // Reclassify paths using user thresholds
    const reclassified = reclassifyPaths(s.paths, thresholds);
    const severity = recountSeverity(reclassified);
    const sortedPaths = [...reclassified].sort(
        (a, b) => severityOrder[a.severity] - severityOrder[b.severity]
    );

    const totalFindings =
        (s.unquoted_service_paths ?? 0) +
        (s.critical_registry_findings ?? 0) +
        (s.disabled_firewall_profiles ?? 0) +
        (s.machines_without_av ?? 0) +
        (s.sensitive_env_vars ?? 0);

    return (
        <div className="fade-in">
            {error && (
                <div style={{
                    background: 'rgba(244,63,94,0.08)',
                    border: '1px solid rgba(244,63,94,0.2)',
                    borderRadius: 'var(--radius-md)',
                    padding: '12px 20px',
                    marginBottom: 20,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 10,
                    fontSize: 13,
                    color: 'var(--accent-rose)',
                }}>
                    <WifiOff size={16} />
                    <span>Agent server offline — ensure the RedPath server is running on <code style={{ fontFamily: 'var(--font-mono)', fontSize: 12 }}>localhost:8000</code></span>
                </div>
            )}

            <div className="page-header">
                <div>
                    <h1>Dashboard</h1>
                    <p>Continuous red team attack path analysis</p>
                </div>
                {!error && s.machines > 0 && (
                    <div className="header-badges">
                        <div className="header-chip">
                            <span className="chip-dot" style={{ background: 'var(--accent-emerald)' }} />
                            {s.machines} {s.machines === 1 ? 'machine' : 'machines'} monitored
                        </div>
                        <div className="header-chip">
                            <Flame size={13} style={{ color: 'var(--accent-rose)' }} />
                            {totalFindings} {totalFindings === 1 ? 'finding' : 'findings'} detected
                        </div>
                    </div>
                )}
            </div>

            {/* Stat Cards */}
            <div className="stats-grid">
                <StatCard icon={<AlertTriangle size={20} />} value={s.attack_paths} label="Attack Paths"        color="var(--accent-rose)"   />
                <StatCard icon={<Server size={20} />}        value={s.machines}      label="Machines"           color="var(--accent-blue)"   />
                <StatCard icon={<Key size={20} />}           value={s.credentials}   label="Credentials Exposed" color="var(--accent-amber)"  />
                <StatCard icon={<Users size={20} />}         value={s.users}         label="Users Tracked"      color="var(--accent-indigo)" />
            </div>

            {/* Middle row */}
            <div className="content-grid">
                <div className="card">
                    <div className="section-header">
                        <Shield size={18} className="section-icon" />
                        <h2>Risk Breakdown</h2>
                    </div>
                    <div style={{ display: 'flex', gap: 12 }}>
                        <SeverityPill severity="critical" count={severity.critical} />
                        <SeverityPill severity="high"     count={severity.high}     />
                        <SeverityPill severity="medium"   count={severity.medium}   />
                        <SeverityPill severity="low"      count={severity.low}      />
                    </div>
                </div>

                <div className="card">
                    <div className="section-header">
                        <Eye size={18} className="section-icon" />
                        <h2>Exposure Summary</h2>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                        <ExposureRow label="Unquoted service paths"      value={s.unquoted_service_paths     ?? 0} />
                        <ExposureRow label="Critical registry findings"   value={s.critical_registry_findings ?? 0} />
                        <ExposureRow label="Disabled firewall profiles"   value={s.disabled_firewall_profiles ?? 0} />
                        <ExposureRow label="Machines without AV"          value={s.machines_without_av        ?? 0} />
                        <ExposureRow label="Sensitive env variables"      value={s.sensitive_env_vars         ?? 0} />
                    </div>
                </div>
            </div>

            {/* Attack paths */}
            <div style={{ marginTop: 24 }}>
                <div className="card">
                    <div className="section-header">
                        <AlertTriangle size={18} style={{ color: 'var(--accent-rose)' }} />
                        <h2>Discovered Attack Paths</h2>
                        {sortedPaths.length > 0 && (
                            <span style={{ marginLeft: 'auto', fontSize: 12, color: 'var(--text-dim)' }}>
                                Showing {Math.min(sortedPaths.length, 8)} of {sortedPaths.length}
                            </span>
                        )}
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                        {sortedPaths.length === 0 && (
                            <div className="empty-state" style={{ height: 120 }}>
                                <Shield size={28} />
                                <p>{error ? 'Connect to the server to see attack paths' : 'No attack paths discovered yet'}</p>
                            </div>
                        )}
                        {sortedPaths.slice(0, 8).map((p, i) => (
                            <PathRow key={i} path={p} />
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
};

/* ─── Sub-components ─── */

const StatCard: React.FC<{ icon: React.ReactNode; value: number; label: string; color: string }> = ({
    icon, value, label, color,
}) => (
    <div className="card stat-card">
        <div className="stat-glow" style={{ background: color }} />
        <div className="stat-icon" style={{ background: `${color}15`, color }}>{icon}</div>
        <div className="stat-value">{value}</div>
        <div className="stat-label">{label}</div>
    </div>
);

const SeverityPill: React.FC<{ severity: string; count: number }> = ({ severity, count }) => (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, flex: 1 }}>
        <span style={{
            fontSize: 24, fontWeight: 700,
            color: severity === 'critical' ? 'var(--accent-rose)'
                 : severity === 'high'     ? 'var(--accent-amber)'
                 : severity === 'medium'   ? 'var(--accent-indigo)'
                 :                           'var(--accent-emerald)',
        }}>
            {count}
        </span>
        <span className={`badge badge-${severity}`}>{severity}</span>
    </div>
);

const ExposureRow: React.FC<{ label: string; value: number }> = ({ label, value }) => (
    <div style={{
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        padding: '8px 12px', borderRadius: 'var(--radius-md)',
        background: 'var(--bg-surface)', border: '1px solid var(--border-subtle)',
    }}>
        <span style={{ fontSize: 13, color: 'var(--text-secondary)' }}>{label}</span>
        <span style={{
            fontSize: 13, fontWeight: 600, fontFamily: 'var(--font-mono)',
            color: value > 0 ? 'var(--accent-rose)' : 'var(--accent-emerald)',
        }}>
            {value}
        </span>
    </div>
);

const PathRow: React.FC<{ path: AttackPathEntry }> = ({ path: p }) => (
    <div className="path-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span className={`badge badge-${p.severity}`}>{p.severity}</span>
            <span style={{ fontSize: 11, color: 'var(--text-dim)' }}>{p.length} steps</span>
        </div>
        <div className="path-steps">
            {p.path.map((step, k) => (
                <React.Fragment key={k}>
                    <span className={`path-step-node ${k === 0 ? 'source' : ''} ${k === p.path.length - 1 ? 'target' : ''}`}>
                        {step.split(':')[1] || step}
                    </span>
                    {k < p.path.length - 1 && <ChevronRight size={14} className="path-step-arrow" />}
                </React.Fragment>
            ))}
        </div>
    </div>
);

export default DashboardPage;

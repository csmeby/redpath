import React, { useEffect, useState } from 'react';
import { ChevronRight, AlertTriangle, Filter, Shield } from 'lucide-react';
import { api, StatsData } from '../api';
import {
    SeverityThresholds,
    reclassifyPaths,
    recountSeverity,
} from '../hooks/useSeverityConfig';

interface Props {
    thresholds: SeverityThresholds;
}

const AttackPathsPage: React.FC<Props> = ({ thresholds }) => {
    const [stats, setStats] = useState<StatsData | null>(null);
    const [filter, setFilter] = useState<string>('all');
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        api.getStats().then(setStats).catch(console.error).finally(() => setLoading(false));
    }, []);

    if (loading) {
        return (
            <div className="loading-container">
                <div className="loading-spinner" />
                Loading attack paths...
            </div>
        );
    }

    const raw = stats?.paths || [];
    const paths = reclassifyPaths(raw, thresholds);
    const counts = recountSeverity(paths);
    const filtered = filter === 'all' ? paths : paths.filter((p) => p.severity === filter);

    return (
        <div className="fade-in">
            <div className="page-header">
                <div>
                    <h1>Attack Paths</h1>
                    <p>All discovered attack chains across your environment</p>
                </div>
                {paths.length > 0 && (
                    <div className="header-badges">
                        <div className="header-chip">
                            <AlertTriangle size={13} style={{ color: 'var(--accent-rose)' }} />
                            {paths.length} total {paths.length === 1 ? 'path' : 'paths'}
                        </div>
                    </div>
                )}
            </div>

            {/* Filter bar */}
            <div style={{ display: 'flex', gap: 8, marginBottom: 24, alignItems: 'center' }}>
                <Filter size={14} style={{ color: 'var(--text-dim)' }} />
                {(['all', 'critical', 'high', 'medium', 'low'] as const).map((sev) => (
                    <button
                        key={sev}
                        onClick={() => setFilter(sev)}
                        className={`badge ${sev !== 'all' ? `badge-${sev}` : ''}`}
                        style={{
                            cursor: 'pointer',
                            background: filter === sev
                                ? (sev === 'all' ? 'var(--bg-elevated)' : undefined)
                                : 'var(--bg-surface)',
                            color: filter === sev ? undefined : 'var(--text-dim)',
                            borderColor: filter === sev ? undefined : 'var(--border-subtle)',
                            opacity: filter === sev ? 1 : 0.6,
                            padding: '6px 14px',
                            fontSize: 12,
                            transition: 'all 200ms',
                        }}
                    >
                        {sev === 'all' ? 'All' : sev}
                        {sev !== 'all' && (
                            <span style={{ marginLeft: 4, opacity: 0.7 }}>
                                ({counts[sev]})
                            </span>
                        )}
                    </button>
                ))}
            </div>

            {/* Path list */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {filtered.length === 0 && (
                    <div className="empty-state">
                        <Shield size={40} />
                        <p>{paths.length === 0 ? 'No attack paths discovered yet' : 'No paths match this filter'}</p>
                    </div>
                )}
                {filtered.map((p, i) => (
                    <div key={i} className="path-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                                <span className={`badge badge-${p.severity}`}>{p.severity}</span>
                                <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)' }}>
                                    {p.source} → {p.target.split(':')[1] || p.target}
                                </span>
                            </div>
                            <span style={{ fontSize: 11, color: 'var(--text-dim)', fontFamily: 'var(--font-mono)' }}>
                                {p.length} hops
                            </span>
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
                ))}
            </div>
        </div>
    );
};

export default AttackPathsPage;

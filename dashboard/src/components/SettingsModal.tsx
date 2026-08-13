import React, { useState } from 'react';
import { X, RotateCcw, Save, Info } from 'lucide-react';
import {
    SeverityThresholds,
    DEFAULT_THRESHOLDS,
    classifySeverity,
} from '../hooks/useSeverityConfig';

interface Props {
    thresholds: SeverityThresholds;
    onSave: (t: SeverityThresholds) => void;
    onClose: () => void;
}

function validate(t: SeverityThresholds): string | null {
    if (t.criticalMax < 1)             return 'Critical maximum must be at least 1.';
    if (t.highMax <= t.criticalMax)    return 'High maximum must be greater than Critical maximum.';
    if (t.mediumMax <= t.highMax)      return 'Medium maximum must be greater than High maximum.';
    return null;
}

const SEVERITY_META = [
    { key: 'criticalMax' as const, label: 'Critical', badge: 'badge-critical', desc: 'hops or fewer' },
    { key: 'highMax'     as const, label: 'High',     badge: 'badge-high',     desc: 'hops or fewer' },
    { key: 'mediumMax'   as const, label: 'Medium',   badge: 'badge-medium',   desc: 'hops or fewer' },
];

const PREVIEW_HOPS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];

const SettingsModal: React.FC<Props> = ({ thresholds, onSave, onClose }) => {
    const [draft, setDraft] = useState<SeverityThresholds>({ ...thresholds });
    const [error, setError] = useState<string | null>(null);
    const [saved, setSaved] = useState(false);

    const set = (key: keyof SeverityThresholds, raw: string) => {
        const val = parseInt(raw, 10);
        if (isNaN(val)) return;
        setDraft((prev) => ({ ...prev, [key]: val }));
        setError(null);
        setSaved(false);
    };

    const handleSave = () => {
        const err = validate(draft);
        if (err) { setError(err); return; }
        onSave(draft);
        setSaved(true);
        setTimeout(() => setSaved(false), 2000);
    };

    const handleReset = () => {
        setDraft({ ...DEFAULT_THRESHOLDS });
        setError(null);
        setSaved(false);
    };

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div
                className="modal-content"
                style={{ maxWidth: 560 }}
                onClick={(e) => e.stopPropagation()}
            >
                {/* Header */}
                <div className="modal-header">
                    <div className="modal-title">
                        <h2>Settings</h2>
                    </div>
                    <button className="modal-close" onClick={onClose}>
                        <X size={18} />
                    </button>
                </div>

                <div className="modal-body" style={{ maxHeight: 'calc(90vh - 70px)' }}>
                    {/* Section title */}
                    <div style={{ marginBottom: 20 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 6 }}>
                            Severity Thresholds
                        </h3>
                        <div style={{
                            display: 'flex',
                            alignItems: 'flex-start',
                            gap: 8,
                            padding: '10px 14px',
                            background: 'rgba(99,102,241,0.07)',
                            border: '1px solid rgba(99,102,241,0.18)',
                            borderRadius: 'var(--radius-md)',
                            fontSize: 12,
                            color: 'var(--text-secondary)',
                            lineHeight: 1.6,
                        }}>
                            <Info size={14} style={{ color: 'var(--accent-indigo)', flexShrink: 0, marginTop: 1 }} />
                            <span>
                                Fewer hops means a more direct path to the target — and a more dangerous attack.
                                Set the <strong>maximum</strong> hop count for each severity level below.
                                Paths with more hops than the Medium threshold are classified as <strong>Low</strong>.
                            </span>
                        </div>
                    </div>

                    {/* Threshold inputs */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 12, marginBottom: 28 }}>
                        {SEVERITY_META.map(({ key, label, badge, desc }) => (
                            <div key={key} style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: 16,
                                padding: '14px 16px',
                                background: 'var(--bg-surface)',
                                border: '1px solid var(--border-subtle)',
                                borderRadius: 'var(--radius-md)',
                            }}>
                                <span className={`badge ${badge}`} style={{ minWidth: 70, justifyContent: 'center' }}>
                                    {label}
                                </span>
                                <span style={{ flex: 1, fontSize: 13, color: 'var(--text-secondary)' }}>
                                    Maximum hops to classify as {label.toLowerCase()}
                                </span>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                    <input
                                        type="number"
                                        min={1}
                                        max={99}
                                        value={draft[key]}
                                        onChange={(e) => set(key, e.target.value)}
                                        className="input"
                                        style={{ width: 72, textAlign: 'center', padding: '6px 10px' }}
                                    />
                                    <span style={{ fontSize: 12, color: 'var(--text-dim)', whiteSpace: 'nowrap' }}>
                                        {desc}
                                    </span>
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Live preview */}
                    <div style={{ marginBottom: 24 }}>
                        <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12 }}>Preview</h3>
                        <div style={{
                            display: 'flex',
                            gap: 8,
                            flexWrap: 'wrap',
                            padding: '14px 16px',
                            background: 'var(--bg-surface)',
                            border: '1px solid var(--border-subtle)',
                            borderRadius: 'var(--radius-md)',
                        }}>
                            {PREVIEW_HOPS.map((hops) => {
                                const sev = validate(draft) ? 'low' : classifySeverity(hops, draft);
                                return (
                                    <div key={hops} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 5 }}>
                                        <span style={{ fontSize: 11, fontFamily: 'var(--font-mono)', color: 'var(--text-dim)' }}>
                                            {hops}h
                                        </span>
                                        <span className={`badge badge-${sev}`} style={{ fontSize: 9, padding: '2px 6px' }}>
                                            {sev.slice(0, 4)}
                                        </span>
                                    </div>
                                );
                            })}
                        </div>
                        <p style={{ fontSize: 11, color: 'var(--text-dim)', marginTop: 6 }}>
                            Each column shows how a path of that many hops would be classified. Shorter paths are more severe.
                        </p>
                    </div>

                    {/* Error */}
                    {error && (
                        <div style={{
                            background: 'rgba(244,63,94,0.08)',
                            border: '1px solid rgba(244,63,94,0.2)',
                            borderRadius: 'var(--radius-md)',
                            padding: '10px 14px',
                            marginBottom: 16,
                            fontSize: 12,
                            color: 'var(--accent-rose)',
                        }}>
                            {error}
                        </div>
                    )}

                    {/* Actions */}
                    <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end' }}>
                        <button
                            onClick={handleReset}
                            style={{
                                display: 'flex', alignItems: 'center', gap: 6,
                                padding: '8px 16px',
                                background: 'var(--bg-elevated)',
                                border: '1px solid var(--border-default)',
                                borderRadius: 'var(--radius-md)',
                                color: 'var(--text-secondary)',
                                fontSize: 13, fontWeight: 500, cursor: 'pointer', transition: 'all 150ms',
                            }}
                            onMouseEnter={(e) => e.currentTarget.style.borderColor = 'var(--border-accent)'}
                            onMouseLeave={(e) => e.currentTarget.style.borderColor = 'var(--border-default)'}
                        >
                            <RotateCcw size={14} />
                            Reset to defaults
                        </button>
                        <button
                            onClick={handleSave}
                            className="button-primary"
                            style={{
                                display: 'flex', alignItems: 'center', gap: 6,
                                background: saved ? 'var(--accent-emerald)' : undefined,
                                transition: 'background 300ms',
                            }}
                        >
                            <Save size={14} />
                            {saved ? 'Saved!' : 'Save changes'}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default SettingsModal;

import { useState, useCallback } from 'react';
import { AttackPathEntry } from '../api';

export interface SeverityThresholds {
    // Fewer hops = more severe (shorter path = easier for attacker)
    // length <= criticalMax → critical
    // length <= highMax     → high
    // length <= mediumMax   → medium
    // length >  mediumMax   → low
    criticalMax: number;
    highMax: number;
    mediumMax: number;
}

export const DEFAULT_THRESHOLDS: SeverityThresholds = {
    criticalMax: 2,
    highMax: 4,
    mediumMax: 6,
};

const STORAGE_KEY = 'redpath_severity_thresholds';

function load(): SeverityThresholds {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) return { ...DEFAULT_THRESHOLDS, ...JSON.parse(raw) };
    } catch { /* ignore */ }
    return DEFAULT_THRESHOLDS;
}

function save(t: SeverityThresholds) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(t));
}

export type SeverityLevel = 'critical' | 'high' | 'medium' | 'low';

export function classifySeverity(hops: number, t: SeverityThresholds): SeverityLevel {
    if (hops <= t.criticalMax) return 'critical';
    if (hops <= t.highMax)     return 'high';
    if (hops <= t.mediumMax)   return 'medium';
    return 'low';
}

export function reclassifyPaths(
    paths: AttackPathEntry[],
    t: SeverityThresholds,
): AttackPathEntry[] {
    return paths.map((p) => ({ ...p, severity: classifySeverity(p.length, t) }));
}

export function recountSeverity(paths: AttackPathEntry[]): Record<SeverityLevel, number> {
    const counts = { critical: 0, high: 0, medium: 0, low: 0 };
    paths.forEach((p) => {
        counts[p.severity as SeverityLevel] = (counts[p.severity as SeverityLevel] ?? 0) + 1;
    });
    return counts;
}

export function useSeverityConfig() {
    const [thresholds, setThresholds] = useState<SeverityThresholds>(load);

    const updateThresholds = useCallback((next: SeverityThresholds) => {
        save(next);
        setThresholds(next);
    }, []);

    return { thresholds, updateThresholds };
}

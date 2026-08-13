import React, { useState } from 'react';
import { LayoutDashboard, Network, Binary, AlertTriangle, LogOut, Settings } from 'lucide-react';
import { api } from '../api';
import SettingsModal from './SettingsModal';
import { SeverityThresholds } from '../hooks/useSeverityConfig';

interface SidebarProps {
    activePage: string;
    onPageChange: (page: string) => void;
    thresholds: SeverityThresholds;
    onThresholdsChange: (t: SeverityThresholds) => void;
}

const Sidebar: React.FC<SidebarProps> = ({ activePage, onPageChange, thresholds, onThresholdsChange }) => {
    const [settingsOpen, setSettingsOpen] = useState(false);

    const navItems = [
        { id: 'dashboard', icon: LayoutDashboard, label: 'Dashboard' },
        { id: 'paths',     icon: AlertTriangle,    label: 'Attack Paths' },
        { id: 'graph',     icon: Network,          label: 'Graph' },
        { id: 'assets',    icon: Binary,           label: 'Assets' },
    ];

    return (
        <>
            <div className="sidebar">
                <div className="sidebar-drag-area">
                    {/* Brand mark — a clean geometric shield lockup */}
                    <div
                        className="sidebar-brand"
                        onClick={() => onPageChange('dashboard')}
                        title="RedPath"
                    >
                        <svg width="26" height="28" viewBox="0 0 26 28" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path
                                d="M13 1L2 5.5V14C2 19.5 6.5 24.6 13 27C19.5 24.6 24 19.5 24 14V5.5L13 1Z"
                                fill="rgba(99,102,241,0.15)"
                                stroke="rgba(99,102,241,0.5)"
                                strokeWidth="1.5"
                                strokeLinejoin="round"
                            />
                            <path
                                d="M9 13.5L11.5 16L17 11"
                                stroke="#f43f5e"
                                strokeWidth="1.8"
                                strokeLinecap="round"
                                strokeLinejoin="round"
                            />
                        </svg>
                    </div>
                </div>

                <div className="sidebar-nav">
                    {navItems.map((item) => {
                        const Icon = item.icon;
                        return (
                            <div
                                key={item.id}
                                className={`sidebar-link ${activePage === item.id ? 'active' : ''}`}
                                onClick={() => onPageChange(item.id)}
                            >
                                <Icon size={20} />
                                <span className="sidebar-tooltip">{item.label}</span>
                            </div>
                        );
                    })}
                </div>

                <div className="sidebar-footer">
                    <div
                        className="sidebar-link"
                        onClick={() => setSettingsOpen(true)}
                    >
                        <Settings size={20} />
                        <span className="sidebar-tooltip">Settings</span>
                    </div>
                    <div
                        className="sidebar-link"
                        onClick={() => api.logout()}
                    >
                        <LogOut size={20} />
                        <span className="sidebar-tooltip">Logout</span>
                    </div>
                </div>
            </div>

            {settingsOpen && (
                <SettingsModal
                    thresholds={thresholds}
                    onSave={(t) => { onThresholdsChange(t); }}
                    onClose={() => setSettingsOpen(false)}
                />
            )}
        </>
    );
};

export default Sidebar;

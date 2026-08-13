import React, { useEffect, useState } from 'react';
import { Minus, Square, X, LogOut, User } from 'lucide-react';

declare global {
    interface Window {
        electronAPI: {
            platform: string;
            minimizeWindow: () => void;
            maximizeWindow: () => void;
            closeWindow: () => void;
            isMaximized: () => Promise<boolean>;
            onMaximizeChange: (callback: (isMaximized: boolean) => void) => void;
        };
    }
}

interface TitleBarProps {
    user?: { email: string; role: string } | null;
    onLogout?: () => void;
}

const TitleBar: React.FC<TitleBarProps> = ({ user, onLogout }) => {
    const [isMaximized, setIsMaximized] = useState(false);

    useEffect(() => {
        if (window.electronAPI) {
            window.electronAPI.isMaximized().then(setIsMaximized);
            window.electronAPI.onMaximizeChange(setIsMaximized);
        }
    }, []);

    if (!window.electronAPI) return null;

    return (
        <div
            className="title-bar"
            style={{
                height: '32px',
                background: '#0f0f12',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '0 12px',
                borderBottom: '1px solid rgba(255,255,255,0.06)',
                position: 'fixed',
                top: 0,
                left: 0,
                right: 0,
                zIndex: 1000,
            }}
        >
            <div
                style={{
                    display: 'flex',
                    alignItems: 'center',
                    flex: 1,
                    ...({ WebkitAppRegion: 'drag' } as React.CSSProperties),
                }}
            >
                <span style={{ marginLeft: '8px', color: '#a1a1aa', fontSize: 12 }}>
                    RedPath
                </span>
            </div>
            
            <div
                style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '16px',
                    ...({ WebkitAppRegion: 'no-drag' } as React.CSSProperties),
                }}
            >
                {/* User info and logout - only show if user exists */}
                {user && (
                    <div
                        style={{
                            display: 'flex',
                            alignItems: 'center',
                            gap: 10,
                            whiteSpace: 'nowrap',
                        }}
                    >
                        <User size={14} style={{ color: '#a1a1aa' }} />

                        <span
                            style={{
                                fontSize: 12,
                                color: '#a1a1aa',
                                maxWidth: 180,
                                overflow: 'hidden',
                                textOverflow: 'ellipsis',
                            }}
                        >
                            {user.email}
                        </span>

                        <button
                            onClick={onLogout}
                            title="Logout"
                            style={{
                                background: 'transparent',
                                border: 'none',
                                color: '#a1a1aa',
                                cursor: 'pointer',
                                padding: '4px',
                                borderRadius: '4px',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                flexShrink: 0,
                            }}
                            onMouseEnter={(e) => {
                                e.currentTarget.style.background = '#22222a';
                            }}
                            onMouseLeave={(e) => {
                                e.currentTarget.style.background = 'transparent';
                            }}
                        >
                            <LogOut size={16} />
                        </button>
                    </div>
                )}
                
                {/* Window controls */}
                <div
                    style={{
                        display: 'flex',
                        gap: '2px',
                    }}
                >
                    <button
                        onClick={() => window.electronAPI.minimizeWindow()}
                        style={{
                            background: 'transparent',
                            border: 'none',
                            color: '#a1a1aa',
                            width: '30px',
                            height: '30px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            transition: 'all 0.15s ease',
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.background = '#22222a';
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.background = 'transparent';
                        }}
                    >
                        <Minus size={16} />
                    </button>
                    <button
                        onClick={() => window.electronAPI.maximizeWindow()}
                        style={{
                            background: 'transparent',
                            border: 'none',
                            color: '#a1a1aa',
                            width: '30px',
                            height: '30px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            transition: 'all 0.15s ease',
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.background = '#22222a';
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.background = 'transparent';
                        }}
                    >
                        <Square size={14} />
                    </button>
                    <button
                        onClick={() => window.electronAPI.closeWindow()}
                        style={{
                            background: 'transparent',
                            border: 'none',
                            color: '#a1a1aa',
                            width: '30px',
                            height: '30px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            transition: 'all 0.15s ease',
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.background = '#f43f5e';
                            e.currentTarget.style.color = '#ffffff';
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.background = 'transparent';
                            e.currentTarget.style.color = '#a1a1aa';
                        }}
                    >
                        <X size={16} />
                    </button>
                </div>
            </div>
        </div>
    );
};

export default TitleBar;
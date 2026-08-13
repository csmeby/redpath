import { useState } from 'react';
import { api } from '../api';
import { Loader2, AlertTriangle } from 'lucide-react';

export default function LoginPage({ onLogin }: { onLogin: () => void }) {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError('');
        try {
            await api.login(email, password);
            onLogin();
        } catch {
            setError('Invalid email or password');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="fade-in" style={{
            minHeight: '100vh',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            background: 'var(--bg-base)',
        }}>
            {/* Subtle background glow */}
            <div style={{
                position: 'fixed',
                top: '30%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                width: 500,
                height: 300,
                background: 'radial-gradient(ellipse, rgba(99,102,241,0.07) 0%, transparent 70%)',
                pointerEvents: 'none',
            }} />

            <div style={{ width: 360, position: 'relative' }}>
                {/* Logo mark */}
                <div style={{ textAlign: 'center', marginBottom: 32 }}>
                    <div style={{ display: 'inline-flex', marginBottom: 16 }}>
                        <svg width="40" height="44" viewBox="0 0 26 28" fill="none" xmlns="http://www.w3.org/2000/svg">
                            <path
                                d="M13 1L2 5.5V14C2 19.5 6.5 24.6 13 27C19.5 24.6 24 19.5 24 14V5.5L13 1Z"
                                fill="rgba(99,102,241,0.15)"
                                stroke="rgba(99,102,241,0.4)"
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
                    <h1 style={{ fontSize: 22, fontWeight: 700, letterSpacing: '-0.02em', marginBottom: 6 }}>
                        RedPath
                    </h1>
                    <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>
                        Attack path discovery platform
                    </p>
                </div>

                {/* Card */}
                <div className="card" style={{ padding: 28 }}>
                    <p style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 20 }}>
                        Sign in to your account
                    </p>

                    {error && (
                        <div style={{
                            background: 'rgba(244,63,94,0.08)',
                            border: '1px solid rgba(244,63,94,0.2)',
                            borderRadius: 'var(--radius-md)',
                            padding: '10px 14px',
                            marginBottom: 16,
                            display: 'flex',
                            alignItems: 'center',
                            gap: 8,
                            fontSize: 12,
                            color: 'var(--accent-rose)',
                        }}>
                            <AlertTriangle size={14} />
                            {error}
                        </div>
                    )}

                    <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                        <div>
                            <label className="input-label">Email</label>
                            <input
                                type="email"
                                value={email}
                                onChange={(e) => setEmail(e.target.value)}
                                required
                                className="input"
                                placeholder="you@company.com"
                            />
                        </div>
                        <div>
                            <label className="input-label">Password</label>
                            <input
                                type="password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                required
                                className="input"
                                placeholder="••••••••"
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={loading}
                            className="button-primary"
                            style={{
                                marginTop: 6,
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                gap: 8,
                                height: 40,
                            }}
                        >
                            {loading ? <Loader2 className="animate-spin" size={16} /> : 'Sign In'}
                        </button>
                    </form>
                </div>

                <p style={{ textAlign: 'center', marginTop: 16, fontSize: 11, color: 'var(--text-dim)' }}>
                    RedPath - Continuous Attack Surface Analysis
                </p>
            </div>
        </div>
    );
}

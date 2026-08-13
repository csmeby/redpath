import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import TitleBar from './components/TitleBar';
import DashboardPage from './pages/DashboardPage';
import AttackPathsPage from './pages/AttackPathsPage';
import GraphPage from './pages/GraphPage';
import AssetsPage from './pages/AssetsPage';
import LoginPage from './pages/LoginPage';
import { api, UserInfo } from './api';
import { useSeverityConfig, SeverityThresholds } from './hooks/useSeverityConfig';

function App() {
    const [isAuthenticated, setIsAuthenticated] = useState(false);
    const [loading, setLoading] = useState(true);
    const [user, setUser] = useState<UserInfo | null>(null);

    useEffect(() => {
        const checkAuth = () => {
            const token = localStorage.getItem('redpath_token');
            if (token) {
                api.getMe()
                    .then((userData) => {
                        setUser(userData);
                        setIsAuthenticated(true);
                    })
                    .catch(() => {
                        localStorage.removeItem('redpath_token');
                        setIsAuthenticated(false);
                        setUser(null);
                    })
                    .finally(() => setLoading(false));
            } else {
                setLoading(false);
            }
        };

        checkAuth();

        const handleLogout = () => {
            setIsAuthenticated(false);
            setUser(null);
        };

        window.addEventListener('auth:logout', handleLogout);
        return () => window.removeEventListener('auth:logout', handleLogout);
    }, []);

    const handleLogin = () => {
        api.getMe()
            .then((userData) => {
                setUser(userData);
                setIsAuthenticated(true);
            })
            .catch(() => setIsAuthenticated(false));
    };

    if (loading) {
        return (
            <div className="loading-container" style={{ height: '100vh' }}>
                <div className="loading-spinner" />
                Loading...
            </div>
        );
    }

    if (!isAuthenticated) {
        return <LoginPage onLogin={handleLogin} />;
    }

    return <DashboardApp user={user} />;
}

interface DashboardAppProps {
    user: UserInfo | null;
}

const DashboardApp: React.FC<DashboardAppProps> = ({ user }) => {
    const [activePage, setActivePage] = useState('dashboard');
    const { thresholds, updateThresholds } = useSeverityConfig();

    const renderPage = () => {
        switch (activePage) {
            case 'dashboard': return <DashboardPage thresholds={thresholds} />;
            case 'paths':     return <AttackPathsPage thresholds={thresholds} />;
            case 'graph':     return <GraphPage />;
            case 'assets':    return <AssetsPage />;
            default:          return <DashboardPage thresholds={thresholds} />;
        }
    };

    return (
        <div className="app-shell">
            <TitleBar user={user} onLogout={api.logout} />
            <Sidebar
                activePage={activePage}
                onPageChange={setActivePage}
                thresholds={thresholds}
                onThresholdsChange={updateThresholds}
            />
            <main className="app-content" key={activePage}>
                {renderPage()}
            </main>
        </div>
    );
};

export default App;

import React, { useState } from 'react'
import Overview from './Overview'
import Simulator from './Simulator'

export default function App() {
    const [tab, setTab] = useState('overview')

    return (
        <>
            <header className="header">
                <div className="header-logo">
                    <svg width="28" height="28" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <circle cx="14" cy="14" r="14" fill="url(#g)" />
                        <path d="M9 14.5C9 11.46 11.46 9 14.5 9S20 11.46 20 14.5 17.54 20 14.5 20 9 17.54 9 14.5z" stroke="white" strokeWidth="1.5" />
                        <circle cx="14.5" cy="14.5" r="2.5" fill="white" />
                        <defs>
                            <linearGradient id="g" x1="0" y1="0" x2="28" y2="28" gradientUnits="userSpaceOnUse">
                                <stop stopColor="#3b82f6" /> <stop offset="1" stopColor="#8b5cf6" />
                            </linearGradient>
                        </defs>
                    </svg>
                    Smart City Analytics
                </div>
                <nav className="header-nav">
                    <button
                        id="tab-overview"
                        className={`nav-tab ${tab === 'overview' ? 'active' : ''}`}
                        onClick={() => setTab('overview')}
                    >
                        Overview
                    </button>
                    <button
                        id="tab-simulator"
                        className={`nav-tab ${tab === 'simulator' ? 'active' : ''}`}
                        onClick={() => setTab('simulator')}
                    >
                        🧪 Simulator
                    </button>
                </nav>
            </header>

            <main className="main">
                {tab === 'overview' ? <Overview /> : <Simulator />}
            </main>

            <footer style={{
                textAlign: 'center', padding: '1rem',
                color: 'var(--text-muted)', fontSize: '0.78rem',
                borderTop: '1px solid var(--border)'
            }}>
                Smart City Citizen Analytics • FastAPI + React • Ensemble Clustering + Fuzzy GBC + SHAP
            </footer>
        </>
    )
}

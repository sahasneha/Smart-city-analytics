import React, { useEffect, useState } from 'react'

const CLUSTER_INFO = [
    { icon: '🚶', name: 'Eco-Active Low-Energy Urban Young', desc: 'High walkers, low energy users in urban areas, ages under 30.' },
    { icon: '💼', name: 'Moderate-Active Low-Energy Professionals', desc: 'Office workers with moderate activity and responsible energy use.' },
    { icon: '🛋️', name: 'Sedentary High-Energy Urban Middle-Aged', desc: 'Low physical activity combined with high home energy consumption.' },
    { icon: '🌳', name: 'Eco-Active Low-Energy Urban Senior', desc: 'Environmentally conscious elderly citizens with healthy activity levels.' },
]

const DATA_POINTS = [
    { label: 'Total Citizens', value: '2,000+', icon: '👥', color: '#3b82f6' },
    { label: 'Features Analysed', value: '13', icon: '📊', color: '#8b5cf6' },
    { label: 'Unique Profiles', value: '4', icon: '🏙️', color: '#14b8a6' },
    { label: 'Model Accuracy', value: '~93%', icon: '🎯', color: '#f97316' },
]

export default function Overview() {
    const [apiOk, setApiOk] = useState(null)

    useEffect(() => {
        fetch('http://localhost:8000/api/health')
            .then(r => r.ok ? setApiOk(true) : setApiOk(false))
            .catch(() => setApiOk(false))
    }, [])

    return (
        <div>
            <div className="page-title">
                <h1>Smart City Analytics</h1>
                <p>AI-powered citizen profiling and carbon footprint prediction using ensemble clustering and fuzzy logic classification.</p>
            </div>

            {/* API Status */}
            <div style={{ marginBottom: '1.5rem' }}>
                <span className="api-status">
                    <span className="pulse-dot" style={{ background: apiOk === null ? '#f59e0b' : apiOk ? '#22c55e' : '#ef4444' }} />
                    {apiOk === null ? 'Checking API…' : apiOk ? 'API is online (localhost:8000)' : 'API offline — run python app.py'}
                </span>
            </div>

            {/* Hero */}
            <div className="overview-hero">
                <h2>Unified ML Pipeline</h2>
                <p>
                    This system combines two complementary machine learning models on the same citizen dataset.
                    The <strong style={{ color: '#60a5fa' }}>Clustering Module</strong> finds behavioral archetypes using a hybrid ensemble,
                    while the <strong style={{ color: '#a78bfa' }}>Classification Module</strong> predicts carbon impact using fuzzy logic and Gradient Boosting,
                    with SHAP values explaining every decision.
                </p>
                <div className="pipeline-flow">
                    <div className="pipeline-step input">📄 Citizen Data</div>
                    <span className="pipeline-arrow">→</span>
                    <div className="pipeline-step process">⚙️ Preprocessing + PCA</div>
                    <span className="pipeline-arrow">→</span>
                    <div className="pipeline-step process">🔀 HDBSCAN + KMeans Ensemble</div>
                    <span className="pipeline-arrow">→</span>
                    <div className="pipeline-step output">🏷️ Profile Name</div>
                </div>
                <div className="pipeline-flow" style={{ marginTop: '0.6rem' }}>
                    <div className="pipeline-step input">📄 Citizen Data</div>
                    <span className="pipeline-arrow">→</span>
                    <div className="pipeline-step process">🌀 Fuzzy Logic Transform</div>
                    <span className="pipeline-arrow">→</span>
                    <div className="pipeline-step process">🌲 Gradient Boosting (GBC)</div>
                    <span className="pipeline-arrow">→</span>
                    <div className="pipeline-step output">♻️ Carbon Score + SHAP</div>
                </div>
            </div>

            {/* Stat Cards */}
            <div className="grid-4">
                {DATA_POINTS.map(d => (
                    <div key={d.label} className="card stat-card">
                        <div className="stat-icon" style={{ background: `${d.color}22` }}>
                            <span>{d.icon}</span>
                        </div>
                        <div className="card-title">{d.label}</div>
                        <div className="card-value" style={{ color: d.color }}>{d.value}</div>
                    </div>
                ))}
            </div>

            {/* Cluster Profiles */}
            <div className="card">
                <div className="card-title" style={{ marginBottom: '1rem' }}>Known Citizen Profiles</div>
                <div className="grid-2" style={{ marginBottom: 0 }}>
                    {CLUSTER_INFO.map(c => (
                        <div key={c.name} style={{
                            background: 'rgba(255,255,255,0.04)', borderRadius: '12px',
                            padding: '1rem', border: '1px solid var(--border)'
                        }}>
                            <div style={{ fontSize: '1.5rem', marginBottom: '8px' }}>{c.icon}</div>
                            <div style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '4px' }}>{c.name}</div>
                            <div style={{ color: 'var(--text-secondary)', fontSize: '0.82rem' }}>{c.desc}</div>
                        </div>
                    ))}
                </div>
            </div>

            {/* Carbon Scale */}
            <div className="card" style={{ marginTop: '1.5rem' }}>
                <div className="card-title" style={{ marginBottom: '1rem' }}>Carbon Footprint Scale</div>
                <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                    {[
                        { level: 'Low', emoji: '🌿', desc: 'Walking/Cycling, >12k steps, low home energy (<3 kWh)', cls: 'low' },
                        { level: 'Medium', emoji: '🔶', desc: 'Public transport or moderate energy usage (3–6 kWh)', cls: 'medium' },
                        { level: 'High', emoji: '🔥', desc: 'Car/Bus with energy >6.5 kWh or very sedentary lifestyle', cls: 'high' },
                    ].map(c => (
                        <div key={c.level} style={{
                            flex: '1', minWidth: '200px', background: 'rgba(255,255,255,0.03)',
                            border: '1px solid var(--border)', borderRadius: '12px', padding: '1rem'
                        }}>
                            <div className={`carbon-badge ${c.cls}`} style={{ marginBottom: '0.6rem' }}>
                                {c.emoji} {c.level}
                            </div>
                            <p style={{ color: 'var(--text-secondary)', fontSize: '0.82rem' }}>{c.desc}</p>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    )
}

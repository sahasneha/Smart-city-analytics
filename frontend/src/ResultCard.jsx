import React from 'react'

const carbonColors = { Low: 'low', Medium: 'medium', High: 'high' }
const carbonEmoji = { Low: '🌿', Medium: '🔶', High: '🔥' }

const priorityStyle = {
    high: { bg: 'rgba(239,68,68,0.1)', border: 'rgba(239,68,68,0.3)', dot: '#ef4444' },
    medium: { bg: 'rgba(245,158,11,0.1)', border: 'rgba(245,158,11,0.3)', dot: '#f59e0b' },
    low: { bg: 'rgba(34,197,94,0.1)', border: 'rgba(34,197,94,0.3)', dot: '#22c55e' },
}

function ShapBar({ label, value, maxAbs }) {
    const pct = maxAbs > 0 ? (Math.abs(value) / maxAbs) * 100 : 0
    const isPositive = value >= 0
    return (
        <div className="shap-bar-item">
            <div className="shap-bar-label">
                <span>{label}</span>
                <span style={{ color: isPositive ? '#ef4444' : '#22c55e' }}>
                    {isPositive ? '▲' : '▼'} {Math.abs(value).toFixed(4)}
                </span>
            </div>
            <div className="shap-bar-track">
                <div className={`shap-bar-fill ${isPositive ? 'positive' : 'negative'}`} style={{ width: `${pct}%` }} />
            </div>
        </div>
    )
}

function RecommendationItem({ rec }) {
    const s = priorityStyle[rec.priority] || priorityStyle.low
    return (
        <div style={{
            display: 'flex', gap: '10px', alignItems: 'flex-start',
            padding: '10px 12px', borderRadius: '10px', marginBottom: '8px',
            background: s.bg, border: `1px solid ${s.border}`,
        }}>
            <span style={{ fontSize: '1.1rem', flexShrink: 0 }}>{rec.icon}</span>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-primary)', lineHeight: 1.5 }}>
                {rec.suggestion}
            </span>
            <span style={{
                marginLeft: 'auto', flexShrink: 0,
                width: 8, height: 8, borderRadius: '50%',
                background: s.dot, marginTop: 5, display: 'block'
            }} />
        </div>
    )
}

export default function ResultCard({ result, loading, error }) {
    if (loading) {
        return (
            <div className="result-placeholder">
                <div className="spinner" />
                <p style={{ color: 'var(--text-muted)', marginTop: 8 }}>Running models…</p>
            </div>
        )
    }

    if (error) return <div className="error-banner">⚠️ {error}</div>

    if (!result) {
        return (
            <div className="result-placeholder">
                <div className="icon">🤖</div>
                <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                    Adjust the sliders and click <strong>Predict</strong> to see the citizen profile and carbon score.
                </p>
            </div>
        )
    }

    const { cluster_profile, carbon_level, shap_explanation, recommendations } = result
    const shapEntries = Object.entries(shap_explanation || {})
    const maxAbs = Math.max(...shapEntries.map(([, v]) => Math.abs(v)), 0.001)
    const badge = carbonColors[carbon_level] || 'medium'

    const highRecs = (recommendations || []).filter(r => r.priority === 'high')
    const otherRecs = (recommendations || []).filter(r => r.priority !== 'high')

    return (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.2rem', overflowY: 'auto', maxHeight: '70vh' }}>
            {/* Profile */}
            <div>
                <div className="card-title">Citizen Archetype</div>
                <div className="profile-chip"><span>🏙️</span><span>{cluster_profile}</span></div>
            </div>
            <div className="divider" />

            {/* Carbon */}
            <div>
                <div className="card-title">Carbon Footprint</div>
                <div className={`carbon-badge ${badge}`}><span>{carbonEmoji[carbon_level]}</span>{carbon_level} Carbon</div>
            </div>
            <div className="divider" />

            {/* SHAP */}
            <div>
                <div className="card-title" style={{ marginBottom: '1rem' }}>Why this score? (SHAP)</div>
                {shapEntries.map(([label, value]) => (
                    <ShapBar key={label} label={label} value={value} maxAbs={maxAbs} />
                ))}
                <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>
                    ▲ Increases carbon risk &nbsp;|&nbsp; ▼ Decreases carbon risk
                </p>
            </div>
            <div className="divider" />

            {/* Recommendations */}
            <div>
                <div className="card-title" style={{ marginBottom: '1rem' }}>💡 Personalised Recommendations</div>
                {highRecs.length > 0 && (
                    <>
                        <div style={{ fontSize: '0.75rem', fontWeight: 700, color: '#ef4444', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: '6px' }}>
                            High Priority
                        </div>
                        {highRecs.map((r, i) => <RecommendationItem key={i} rec={r} />)}
                    </>
                )}
                {otherRecs.length > 0 && (
                    <>
                        <div style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', margin: '10px 0 6px' }}>
                            Additional Suggestions
                        </div>
                        {otherRecs.map((r, i) => <RecommendationItem key={i} rec={r} />)}
                    </>
                )}
            </div>
        </div>
    )
}

import React, { useState, useCallback } from 'react'
import ResultCard from './ResultCard'

const TRANSPORT_MODES = ['Walking', 'Bicycle', 'Metro', 'Public Transport', 'EV', 'Bike', 'Car', 'Bus']
const GENDERS = ['Male', 'Female']

const DEFAULTS = {
    Age: 32,
    Gender: 'Male',
    Work_Hours: 8,
    Shopping_Hours: 2,
    Entertainment_Hours: 2,
    Home_Energy_Consumption_kWh: 4.0,
    Charging_Station_Usage: 0,
    Steps_Walked: 8000,
    Calories_Burned: 2000,
    Sleep_Hours: 7.5,
    Social_Media_Hours: 2,
    Public_Events_Hours: 0.5,
    Mode_of_Transport: 'Metro',
}

function SliderField({ label, name, min, max, step, value, onChange, unit }) {
    return (
        <div className="form-group">
            <label className="form-label">
                {label}
                <span>{value}{unit}</span>
            </label>
            <input
                id={`slider-${name}`}
                type="range" className="form-slider"
                min={min} max={max} step={step} value={value}
                onChange={e => onChange(name, parseFloat(e.target.value))}
            />
        </div>
    )
}

export default function Simulator() {
    const [profile, setProfile] = useState(DEFAULTS)
    const [result, setResult] = useState(null)
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState(null)

    const handleChange = useCallback((name, value) => {
        setProfile(prev => ({ ...prev, [name]: value }))
    }, [])

    const handlePredict = async () => {
        setLoading(true)
        setError(null)
        setResult(null)
        try {
            const res = await fetch('http://localhost:8000/api/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(profile),
            })
            if (!res.ok) {
                const err = await res.json()
                throw new Error(err.detail || 'API error')
            }
            const data = await res.json()
            setResult(data)
        } catch (e) {
            setError(e.message || 'Could not connect to API. Is app.py running?')
        } finally {
            setLoading(false)
        }
    }

    return (
        <div>
            <div className="page-title">
                <h1>Citizen Simulator</h1>
                <p>Adjust citizen parameters to predict their lifestyle archetype and carbon footprint in real time.</p>
            </div>

            <div className="simulator-layout">
                {/* ─ Left: Input Form ─ */}
                <div className="card">
                    <div className="card-title" style={{ marginBottom: '1.2rem' }}>Citizen Parameters</div>

                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0 1rem' }}>
                        <div className="form-group">
                            <label className="form-label">Gender</label>
                            <select
                                id="select-gender"
                                className="form-select"
                                value={profile.Gender}
                                onChange={e => handleChange('Gender', e.target.value)}
                            >
                                {GENDERS.map(g => <option key={g}>{g}</option>)}
                            </select>
                        </div>
                        <div className="form-group">
                            <label className="form-label">Transport Mode</label>
                            <select
                                id="select-transport"
                                className="form-select"
                                value={profile.Mode_of_Transport}
                                onChange={e => handleChange('Mode_of_Transport', e.target.value)}
                            >
                                {TRANSPORT_MODES.map(t => <option key={t}>{t}</option>)}
                            </select>
                        </div>
                    </div>

                    <SliderField label="Age" name="Age" min={18} max={80} step={1} value={profile.Age} onChange={handleChange} unit=" yrs" />
                    <SliderField label="Work Hours / day" name="Work_Hours" min={0} max={16} step={0.5} value={profile.Work_Hours} onChange={handleChange} unit=" hrs" />
                    <SliderField label="Sleep Hours / day" name="Sleep_Hours" min={4} max={12} step={0.5} value={profile.Sleep_Hours} onChange={handleChange} unit=" hrs" />
                    <SliderField label="Steps Walked" name="Steps_Walked" min={0} max={30000} step={500} value={profile.Steps_Walked} onChange={handleChange} unit=" steps" />
                    <SliderField label="Home Energy (kWh)" name="Home_Energy_Consumption_kWh" min={0} max={10} step={0.1} value={profile.Home_Energy_Consumption_kWh} onChange={handleChange} unit=" kWh" />
                    <SliderField label="Social Media Hours" name="Social_Media_Hours" min={0} max={12} step={0.5} value={profile.Social_Media_Hours} onChange={handleChange} unit=" hrs" />
                    <SliderField label="Shopping Hours" name="Shopping_Hours" min={0} max={8} step={0.5} value={profile.Shopping_Hours} onChange={handleChange} unit=" hrs" />
                    <SliderField label="Entertainment Hours" name="Entertainment_Hours" min={0} max={8} step={0.5} value={profile.Entertainment_Hours} onChange={handleChange} unit=" hrs" />
                    <SliderField label="Calories Burned" name="Calories_Burned" min={800} max={5000} step={100} value={profile.Calories_Burned} onChange={handleChange} unit=" kcal" />
                    <SliderField label="Public Events Hours" name="Public_Events_Hours" min={0} max={6} step={0.5} value={profile.Public_Events_Hours} onChange={handleChange} unit=" hrs" />
                    <SliderField label="Charging Station Usage" name="Charging_Station_Usage" min={0} max={10} step={0.5} value={profile.Charging_Station_Usage} onChange={handleChange} unit="×" />

                    <button id="btn-predict" className="predict-btn" onClick={handlePredict} disabled={loading}>
                        {loading ? 'Predicting…' : '⚡ Predict Profile & Carbon Score'}
                    </button>
                </div>

                {/* ─ Right: Results ─ */}
                <div className="card">
                    <div className="card-title" style={{ marginBottom: '1.2rem' }}>Prediction Results</div>
                    <ResultCard result={result} loading={loading} error={error} />
                </div>
            </div>
        </div>
    )
}

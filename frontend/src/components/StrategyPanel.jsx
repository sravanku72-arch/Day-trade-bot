import { useState, useEffect } from 'react'
import axios from 'axios'
import toast from 'react-hot-toast'

const STRATEGY_INFO = {
  ma_crossover: { label: 'EMA Crossover', icon: '📈', color: '#3b82f6' },
  rsi:          { label: 'RSI Momentum',  icon: '📊', color: '#8b5cf6' },
  macd:         { label: 'MACD',          icon: '🔀', color: '#f59e0b' },
  vwap:         { label: 'VWAP Reversion',icon: '⚖️',  color: '#06b6d4' },
}

export default function StrategyPanel() {
  const [strategies, setStrategies] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    axios.get('/api/strategies')
      .then(r => setStrategies(r.data.strategies))
      .catch(() => toast.error('Failed to load strategies'))
      .finally(() => setLoading(false))
  }, [])

  const toggleStrategy = async (name, currentEnabled) => {
    try {
      const { data } = await axios.put('/api/strategies', {
        name,
        enabled: !currentEnabled,
        params: {},
      })
      setStrategies(data.strategies)
      toast.success(`${name} ${!currentEnabled ? 'enabled' : 'disabled'}`)
    } catch {
      toast.error('Failed to update strategy')
    }
  }

  if (loading) return <div className="card"><div className="spinner" /></div>

  return (
    <div className="card">
      <div className="section-header">
        <h2 className="section-title">Strategies</h2>
        <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
          {strategies.filter(s => s.enabled).length} / {strategies.length} active
        </span>
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
        {strategies.map(strategy => {
          const info = STRATEGY_INFO[strategy.name] || { label: strategy.name, icon: '⚡', color: 'var(--green)' }
          return (
            <div
              key={strategy.name}
              id={`strategy-${strategy.name}`}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 12,
                padding: '12px 14px',
                borderRadius: 8,
                border: '1px solid var(--border)',
                background: strategy.enabled ? `${info.color}0d` : 'transparent',
                transition: 'all 0.2s',
              }}
            >
              <span style={{ fontSize: 20 }}>{info.icon}</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 600, fontSize: 13, color: strategy.enabled ? info.color : 'var(--text-secondary)' }}>
                  {info.label}
                </div>
                <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>
                  {strategy.description}
                </div>
              </div>

              {/* Params preview */}
              <div style={{ textAlign: 'right', fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--text-muted)', marginRight: 8 }}>
                {Object.entries(strategy.params).slice(0, 2).map(([k, v]) => (
                  <div key={k}>{k}: <span style={{ color: 'var(--text-secondary)' }}>{v}</span></div>
                ))}
              </div>

              <label className="toggle">
                <input
                  type="checkbox"
                  checked={strategy.enabled}
                  onChange={() => toggleStrategy(strategy.name, strategy.enabled)}
                />
                <span className="toggle-slider" />
              </label>
            </div>
          )
        })}
      </div>
    </div>
  )
}

import { useState, useEffect } from 'react'
import axios from 'axios'
import toast from 'react-hot-toast'

export default function RiskPanel() {
  const [risk, setRisk] = useState(null)
  const [editing, setEditing] = useState({})
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    axios.get('/api/risk')
      .then(r => {
        setRisk(r.data)
        setEditing(r.data)
      })
      .catch(() => toast.error('Failed to load risk settings'))
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      const { data } = await axios.put('/api/risk', editing)
      setRisk(data)
      toast.success('Risk settings updated')
    } catch {
      toast.error('Failed to save risk settings')
    } finally {
      setSaving(false)
    }
  }

  if (!risk) return <div className="card"><div className="spinner" /></div>

  const fields = [
    {
      key: 'max_daily_loss_pct',
      label: 'Daily Loss Limit',
      sub: 'Stop trading after this % daily loss',
      format: v => `${(v * 100).toFixed(1)}%`,
      step: 0.001,
      display: v => (v * 100).toFixed(1),
      parse: v => parseFloat(v) / 100,
    },
    {
      key: 'max_position_size_pct',
      label: 'Max Position Size',
      sub: '% of portfolio per trade',
      format: v => `${(v * 100).toFixed(0)}%`,
      step: 0.01,
      display: v => (v * 100).toFixed(0),
      parse: v => parseFloat(v) / 100,
    },
    {
      key: 'stop_loss_pct',
      label: 'Stop-Loss',
      sub: 'Exit trade at this % loss',
      format: v => `${(v * 100).toFixed(1)}%`,
      step: 0.001,
      display: v => (v * 100).toFixed(1),
      parse: v => parseFloat(v) / 100,
    },
    {
      key: 'take_profit_pct',
      label: 'Take-Profit',
      sub: 'Exit trade at this % gain',
      format: v => `${(v * 100).toFixed(1)}%`,
      step: 0.001,
      display: v => (v * 100).toFixed(1),
      parse: v => parseFloat(v) / 100,
    },
    {
      key: 'max_open_positions',
      label: 'Max Open Positions',
      sub: 'Maximum simultaneous positions',
      format: v => v,
      step: 1,
      display: v => v,
      parse: v => parseInt(v),
    },
  ]

  return (
    <div className="card">
      <div className="section-header">
        <h2 className="section-title">Risk Management</h2>
        <button
          id="btn-save-risk"
          className="btn btn-primary btn-sm"
          onClick={handleSave}
          disabled={saving}
        >
          {saving ? <span className="spinner" style={{ width: 12, height: 12 }} /> : null}
          Save
        </button>
      </div>

      {fields.map(field => (
        <div className="form-row" key={field.key}>
          <div>
            <div className="form-label">{field.label}</div>
            <div className="form-sublabel">{field.sub}</div>
          </div>
          <div className="form-control">
            <input
              id={`risk-${field.key}`}
              type="number"
              step={field.step}
              value={field.display(editing[field.key] ?? risk[field.key])}
              onChange={e => setEditing(prev => ({
                ...prev,
                [field.key]: field.parse(e.target.value),
              }))}
              style={{ textAlign: 'right' }}
            />
          </div>
        </div>
      ))}

      <div style={{
        marginTop: 14,
        padding: 10,
        background: 'rgba(59,130,246,0.08)',
        border: '1px solid rgba(59,130,246,0.2)',
        borderRadius: 8,
        fontSize: 12,
        color: '#60a5fa',
        display: 'flex',
        gap: 8,
      }}>
        <span>ℹ️</span>
        <span>Changes take effect on the next trading cycle (≤60s).</span>
      </div>
    </div>
  )
}

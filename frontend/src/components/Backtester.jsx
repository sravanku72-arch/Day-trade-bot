import { useState } from 'react'
import axios from 'axios'
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

const STRATEGIES = ['ma_crossover', 'rsi', 'macd', 'vwap']
const SYMBOLS = ['AAPL', 'TSLA', 'NVDA', 'SPY', 'QQQ', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NFLX']

function MetricCard({ label, value, positive }) {
  const color = positive === true ? 'var(--green)' : positive === false ? 'var(--red)' : 'var(--text-primary)'
  return (
    <div className="backtest-metric">
      <div className="backtest-metric-label">{label}</div>
      <div className="backtest-metric-value" style={{ color }}>{value}</div>
    </div>
  )
}

export default function Backtester() {
  const [form, setForm] = useState({
    symbol: 'AAPL',
    strategy: 'ma_crossover',
    start: '2024-01-01',
    end: '2024-12-31',
    starting_capital: 100000,
  })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleRun = async () => {
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const { data } = await axios.post('/api/backtest', { ...form, params: {} })
      if (data.error) { setError(data.error) } else { setResult(data) }
    } catch (e) {
      setError(e?.response?.data?.detail || 'Backtest failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* Config Card */}
      <div className="card">
        <h2 className="section-title" style={{ marginBottom: 18 }}>Backtest Strategy</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 14 }}>
          <div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 5, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.7px' }}>Symbol</div>
            <select id="bt-symbol" value={form.symbol} onChange={e => setForm(p => ({ ...p, symbol: e.target.value }))}>
              {SYMBOLS.map(s => <option key={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 5, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.7px' }}>Strategy</div>
            <select id="bt-strategy" value={form.strategy} onChange={e => setForm(p => ({ ...p, strategy: e.target.value }))}>
              {STRATEGIES.map(s => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 5, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.7px' }}>Start Date</div>
            <input id="bt-start" type="text" value={form.start} onChange={e => setForm(p => ({ ...p, start: e.target.value }))} placeholder="YYYY-MM-DD" />
          </div>
          <div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 5, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.7px' }}>End Date</div>
            <input id="bt-end" type="text" value={form.end} onChange={e => setForm(p => ({ ...p, end: e.target.value }))} placeholder="YYYY-MM-DD" />
          </div>
          <div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 5, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.7px' }}>Capital ($)</div>
            <input id="bt-capital" type="number" value={form.starting_capital} onChange={e => setForm(p => ({ ...p, starting_capital: Number(e.target.value) }))} />
          </div>
        </div>
        <div style={{ marginTop: 18 }}>
          <button id="btn-run-backtest" className="btn btn-primary" onClick={handleRun} disabled={loading}>
            {loading ? <span className="spinner" style={{ width: 14, height: 14, borderTopColor: '#000' }} /> : '▶'}
            {loading ? 'Running...' : 'Run Backtest'}
          </button>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div style={{ padding: 14, background: 'rgba(255,68,102,0.1)', border: '1px solid rgba(255,68,102,0.3)', borderRadius: 10, color: 'var(--red)', fontSize: 13 }}>
          ⚠️ {error}
        </div>
      )}

      {/* Results */}
      {result && (
        <>
          {/* Metrics grid */}
          <div className="card">
            <div className="section-header">
              <h2 className="section-title">Results — {result.symbol} / {result.strategy}</h2>
              <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{result.start} → {result.end}</span>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: 10 }}>
              <MetricCard label="Total Return" value={`${result.total_return_pct >= 0 ? '+' : ''}${result.total_return_pct}%`} positive={result.total_return_pct >= 0} />
              <MetricCard label="Final Value" value={`$${Number(result.final_value).toLocaleString()}`} />
              <MetricCard label="Win Rate" value={`${result.win_rate_pct}%`} positive={result.win_rate_pct >= 50} />
              <MetricCard label="Trades" value={result.num_trades} />
              <MetricCard label="Profit Factor" value={result.profit_factor === Infinity ? '∞' : result.profit_factor} positive={result.profit_factor >= 1} />
              <MetricCard label="Max Drawdown" value={`${result.max_drawdown_pct}%`} positive={result.max_drawdown_pct < 10} />
              <MetricCard label="Avg Win" value={`$${result.avg_win}`} positive={true} />
              <MetricCard label="Avg Loss" value={`$${result.avg_loss}`} positive={false} />
            </div>
          </div>

          {/* Equity Curve */}
          <div className="card">
            <div className="card-title">Equity Curve</div>
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={result.equity_curve} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
                <defs>
                  <linearGradient id="btGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={result.total_return_pct >= 0 ? '#00ff88' : '#ff4466'} stopOpacity={0.3} />
                    <stop offset="100%" stopColor={result.total_return_pct >= 0 ? '#00ff88' : '#ff4466'} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#8892a4' }} tickLine={false} axisLine={false} />
                <YAxis tickFormatter={v => `$${(v/1000).toFixed(0)}k`} tick={{ fontSize: 10, fill: '#8892a4' }} tickLine={false} axisLine={false} width={52} />
                <Tooltip
                  contentStyle={{ background: '#111827', border: '1px solid rgba(255,255,255,0.07)', borderRadius: 8, fontSize: 12 }}
                  formatter={v => [`$${Number(v).toLocaleString()}`, 'Portfolio Value']}
                />
                <Area
                  type="monotone"
                  dataKey="value"
                  stroke={result.total_return_pct >= 0 ? '#00ff88' : '#ff4466'}
                  strokeWidth={2}
                  fill="url(#btGrad)"
                  dot={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Trade List */}
          {result.trades?.length > 0 && (
            <div className="card">
              <div className="card-title">Trade History (last {result.trades.length})</div>
              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr><th>Date</th><th>Action</th><th>Price</th><th>Qty</th><th>P&L</th></tr>
                  </thead>
                  <tbody>
                    {result.trades.map((t, i) => (
                      <tr key={i}>
                        <td style={{ color: 'var(--text-muted)' }}>{t.date}</td>
                        <td><span className={`badge badge-${t.action?.toLowerCase()}`}>{t.action}</span></td>
                        <td>${t.price?.toFixed(2)}</td>
                        <td>{t.qty?.toFixed(2)}</td>
                        <td style={{ color: t.pnl > 0 ? 'var(--green)' : t.pnl < 0 ? 'var(--red)' : 'var(--text-muted)' }}>
                          {t.pnl !== 0 ? `${t.pnl > 0 ? '+' : ''}$${t.pnl?.toFixed(2)}` : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}

import { useState, useEffect } from 'react'
import axios from 'axios'

const fmt = (n) => (n >= 0 ? '+' : '') + n?.toFixed(2)
const fmtPct = (n) => (n >= 0 ? '+' : '') + n?.toFixed(2) + '%'

export default function TradeLog() {
  const [trades, setTrades] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('')

  const fetchTrades = () => {
    axios.get('/api/trades?limit=100')
      .then(r => setTrades(r.data.trades))
      .catch(() => {})
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    fetchTrades()
    const interval = setInterval(fetchTrades, 15000)
    return () => clearInterval(interval)
  }, [])

  const filtered = filter
    ? trades.filter(t => t.symbol?.toLowerCase().includes(filter.toLowerCase()))
    : trades

  const totalPnL = trades.reduce((sum, t) => sum + (t.pnl || 0), 0)
  const wins = trades.filter(t => t.side === 'SELL' && t.pnl > 0).length
  const losses = trades.filter(t => t.side === 'SELL' && t.pnl <= 0).length
  const winRate = wins + losses > 0 ? ((wins / (wins + losses)) * 100).toFixed(0) : '-'

  return (
    <div className="card">
      <div className="section-header">
        <h2 className="section-title">Trade Log</h2>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <input
            id="trade-filter"
            type="text"
            placeholder="Filter by symbol..."
            value={filter}
            onChange={e => setFilter(e.target.value)}
            style={{ width: 160, padding: '5px 10px', fontSize: 12 }}
          />
          <button id="btn-refresh-trades" className="btn btn-secondary btn-sm" onClick={fetchTrades}>
            ↻ Refresh
          </button>
        </div>
      </div>

      {/* Summary Row */}
      <div style={{ display: 'flex', gap: 20, marginBottom: 14, padding: '10px 14px', background: 'var(--bg-hover)', borderRadius: 8, fontSize: 12 }}>
        <div>
          <span style={{ color: 'var(--text-muted)' }}>Total P&L: </span>
          <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: totalPnL >= 0 ? 'var(--green)' : 'var(--red)' }}>
            {totalPnL >= 0 ? '+' : ''}${totalPnL.toFixed(2)}
          </span>
        </div>
        <div>
          <span style={{ color: 'var(--text-muted)' }}>Trades: </span>
          <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{trades.length}</span>
        </div>
        <div>
          <span style={{ color: 'var(--text-muted)' }}>Win Rate: </span>
          <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: parseInt(winRate) >= 50 ? 'var(--green)' : 'var(--red)' }}>
            {winRate}%
          </span>
        </div>
      </div>

      <div className="table-wrapper">
        {loading ? (
          <div className="empty-state"><div className="spinner" /></div>
        ) : filtered.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📋</div>
            <div>No trades yet. Start the bot to begin trading.</div>
          </div>
        ) : (
          <table id="trades-table">
            <thead>
              <tr>
                <th>Time</th>
                <th>Symbol</th>
                <th>Side</th>
                <th>Qty</th>
                <th>Price</th>
                <th>P&L</th>
                <th>Strategy</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map(trade => (
                <tr key={trade.id}>
                  <td style={{ color: 'var(--text-muted)' }}>
                    {new Date(trade.timestamp).toLocaleTimeString()}
                  </td>
                  <td style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{trade.symbol}</td>
                  <td>
                    <span className={`badge badge-${trade.side?.toLowerCase()}`}>{trade.side}</span>
                  </td>
                  <td>{Number(trade.qty).toFixed(4)}</td>
                  <td>${Number(trade.price).toFixed(2)}</td>
                  <td style={{ color: trade.pnl > 0 ? 'var(--green)' : trade.pnl < 0 ? 'var(--red)' : 'var(--text-muted)' }}>
                    {trade.pnl !== 0 ? (trade.pnl > 0 ? '+' : '') + '$' + Number(trade.pnl).toFixed(2) : '—'}
                  </td>
                  <td style={{ color: 'var(--text-muted)', fontSize: 11 }}>{trade.strategy}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

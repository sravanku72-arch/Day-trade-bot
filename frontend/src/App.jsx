import { useState, useEffect } from 'react'
import { Toaster } from 'react-hot-toast'
import { useWebSocket } from './hooks/useWebSocket'
import BotControls from './components/BotControls'
import LiveChart from './components/LiveChart'
import TradeLog from './components/TradeLog'
import StrategyPanel from './components/StrategyPanel'
import RiskPanel from './components/RiskPanel'
import Portfolio from './components/Portfolio'
import Backtester from './components/Backtester'
import axios from 'axios'

const fmt$ = n =>
  '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

const fmtPct = n =>
  (n >= 0 ? '+' : '') + Number(n || 0).toFixed(2) + '%'

const NAV = [
  { id: 'dashboard',  label: 'Dashboard',   icon: '⚡' },
  { id: 'portfolio',  label: 'Portfolio',    icon: '📊' },
  { id: 'trades',     label: 'Trade Log',    icon: '📋' },
  { id: 'backtest',   label: 'Backtest',     icon: '🔬' },
  { id: 'strategies', label: 'Strategies',   icon: '🧠' },
  { id: 'risk',       label: 'Risk',         icon: '🛡️' },
]

function StatCard({ label, value, change, changePositive }) {
  return (
    <div className="stat-card">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {change !== undefined && (
        <div className={`stat-change ${changePositive ? 'positive' : 'negative'}`}>
          {changePositive ? '▲' : '▼'} {change}
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [page, setPage] = useState('dashboard')
  const [chartSymbol, setChartSymbol] = useState('AAPL')
  const [symbols, setSymbols] = useState(['AAPL', 'TSLA', 'NVDA', 'SPY', 'QQQ'])
  const [history, setHistory] = useState([])
  const { state, connected } = useWebSocket()

  const botRunning = state?.bot_running ?? false
  const account = state?.account || {}
  const positions = state?.positions || []
  const signals = state?.signals || []
  const prices = state?.prices || {}

  // Fetch portfolio history
  useEffect(() => {
    axios.get('/api/portfolio')
      .then(r => setHistory(r.data.history || []))
      .catch(() => {})
    // Also load symbol list
    axios.get('/api/symbols')
      .then(r => setSymbols(r.data.symbols || []))
      .catch(() => {})
  }, [])

  // Refresh history when a new portfolio update arrives
  useEffect(() => {
    if (state?.type === 'state') {
      axios.get('/api/portfolio')
        .then(r => setHistory(r.data.history || []))
        .catch(() => {})
    }
  }, [state?.timestamp])

  const dailyPnL = account.daily_pnl ?? 0
  const dailyPnLPct = account.daily_pnl_pct ?? 0

  return (
    <div className="app-layout">
      <Toaster position="top-right" toastOptions={{
        style: { background: '#111827', color: '#e8eaf0', border: '1px solid rgba(255,255,255,0.07)', fontSize: 13 },
      }} />

      {/* ── Sidebar ─────────────────────────────────────── */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="sidebar-logo-icon">📈</div>
          <div>
            <div className="sidebar-logo-text">DayTrader</div>
            <div className="sidebar-logo-sub">Bot v1.0</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-section-label">Navigation</div>
          {NAV.map(item => (
            <button
              key={item.id}
              id={`nav-${item.id}`}
              className={`nav-item ${page === item.id ? 'active' : ''}`}
              onClick={() => setPage(item.id)}
            >
              <span className="nav-item-icon">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-status">
          <div style={{ marginBottom: 4 }}>
            <span className={`status-dot ${botRunning ? 'running' : 'stopped'}`} />
            <span style={{ fontSize: 12, color: botRunning ? 'var(--green)' : 'var(--red)' }}>
              {botRunning ? 'Bot Running' : 'Bot Stopped'}
            </span>
          </div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>
            {connected ? '🟢 Connected' : '🔴 Reconnecting...'}
          </div>
        </div>
      </aside>

      {/* ── Main ────────────────────────────────────────── */}
      <main className="main-content">

        {/* ── DASHBOARD ── */}
        {page === 'dashboard' && (
          <>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div>
                <h1 style={{ fontSize: 22, fontWeight: 800, letterSpacing: '-0.5px' }}>
                  Trading Dashboard
                </h1>
                <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 2 }}>
                  Paper Trading Mode · Real-time market data
                </div>
              </div>
              <div style={{
                display: 'flex', alignItems: 'center', gap: 8, padding: '6px 14px',
                borderRadius: 20, background: 'var(--bg-card)', border: '1px solid var(--border)',
                fontSize: 12, color: connected ? 'var(--green)' : 'var(--red)',
              }}>
                <span style={{ width: 7, height: 7, borderRadius: '50%', background: 'currentColor', display: 'inline-block', boxShadow: connected ? '0 0 6px currentColor' : 'none' }} />
                {connected ? 'Live' : 'Reconnecting'}
              </div>
            </div>

            {/* Stats */}
            <div className="stats-grid">
              <StatCard
                label="Portfolio Value"
                value={fmt$(account.total_value)}
                change={fmtPct(dailyPnLPct)}
                changePositive={dailyPnLPct >= 0}
              />
              <StatCard
                label="Daily P&L"
                value={(dailyPnL >= 0 ? '+' : '') + fmt$(dailyPnL)}
                change={fmtPct(Math.abs(dailyPnLPct))}
                changePositive={dailyPnL >= 0}
              />
              <StatCard label="Cash" value={fmt$(account.cash)} />
              <StatCard label="Open Positions" value={positions.length} />
            </div>

            {/* Chart + Bot Controls */}
            <div className="grid-2" style={{ alignItems: 'start' }}>
              <div className="card" style={{ gridColumn: '1' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
                  <div className="card-title" style={{ margin: 0 }}>
                    {chartSymbol} — Intraday Chart
                  </div>
                  <div style={{ display: 'flex', gap: 6 }}>
                    {symbols.slice(0, 5).map(s => (
                      <button
                        key={s}
                        id={`chart-btn-${s}`}
                        className={`btn btn-sm ${chartSymbol === s ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setChartSymbol(s)}
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </div>
                <LiveChart symbol={chartSymbol} />

                {/* Price row */}
                <div style={{ display: 'flex', gap: 16, marginTop: 10, flexWrap: 'wrap' }}>
                  {symbols.slice(0, 5).map(s => {
                    const p = prices[s]
                    return p ? (
                      <div key={s} style={{ fontFamily: 'var(--font-mono)', fontSize: 12 }}>
                        <span style={{ color: 'var(--text-muted)', marginRight: 4 }}>{s}</span>
                        <span style={{ fontWeight: 700 }}>${p.toFixed(2)}</span>
                      </div>
                    ) : null
                  })}
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                <BotControls botRunning={botRunning} />

                {/* Signal Feed */}
                <div className="card">
                  <div className="card-title">Recent Signals</div>
                  {signals.length === 0 ? (
                    <div className="empty-state" style={{ padding: '20px 0' }}>
                      <div className="empty-icon">📡</div>
                      <div>No signals yet. Start the bot.</div>
                    </div>
                  ) : (
                    signals.slice(0, 6).map((sig, i) => (
                      <div className="signal-item" key={i}>
                        <div className="signal-time">
                          {new Date(sig.time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </div>
                        <div className="signal-symbol">{sig.symbol}</div>
                        <span className={`badge badge-${sig.action?.toLowerCase()}`}>{sig.action}</span>
                        <div className="signal-strategy">{sig.strategy}</div>
                        <div style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--text-muted)' }}>
                          ${sig.price?.toFixed(2)}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          </>
        )}

        {/* ── PORTFOLIO ── */}
        {page === 'portfolio' && (
          <>
            <h1 style={{ fontSize: 22, fontWeight: 800 }}>Portfolio</h1>
            <div className="stats-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)' }}>
              <StatCard label="Total Value" value={fmt$(account.total_value)} />
              <StatCard label="Cash Available" value={fmt$(account.cash)} />
              <StatCard label="Daily P&L" value={(dailyPnL >= 0 ? '+' : '') + fmt$(dailyPnL)} changePositive={dailyPnL >= 0} />
            </div>
            <Portfolio account={account} positions={positions} history={history} />
          </>
        )}

        {/* ── TRADES ── */}
        {page === 'trades' && (
          <>
            <h1 style={{ fontSize: 22, fontWeight: 800 }}>Trade Log</h1>
            <TradeLog />
          </>
        )}

        {/* ── BACKTEST ── */}
        {page === 'backtest' && (
          <>
            <h1 style={{ fontSize: 22, fontWeight: 800 }}>Backtester</h1>
            <Backtester />
          </>
        )}

        {/* ── STRATEGIES ── */}
        {page === 'strategies' && (
          <>
            <h1 style={{ fontSize: 22, fontWeight: 800 }}>Strategy Manager</h1>
            <StrategyPanel />
          </>
        )}

        {/* ── RISK ── */}
        {page === 'risk' && (
          <>
            <h1 style={{ fontSize: 22, fontWeight: 800 }}>Risk Management</h1>
            <RiskPanel />
          </>
        )}

      </main>
    </div>
  )
}

import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

const fmt$ = (n) => `$${Number(n).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`

export default function Portfolio({ account, positions, history }) {
  const chartData = (history || []).map(s => ({
    time: new Date(s.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    value: s.total_value,
  }))

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Equity Curve */}
      <div className="card">
        <div className="card-title">Portfolio Equity Curve</div>
        {chartData.length > 1 ? (
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
              <defs>
                <linearGradient id="equityGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#00ff88" stopOpacity={0.3} />
                  <stop offset="100%" stopColor="#00ff88" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="time" tick={{ fontSize: 10, fill: '#8892a4' }} tickLine={false} axisLine={false} />
              <YAxis
                domain={['auto', 'auto']}
                tickFormatter={v => `$${(v/1000).toFixed(0)}k`}
                tick={{ fontSize: 10, fill: '#8892a4' }}
                tickLine={false}
                axisLine={false}
                width={52}
              />
              <Tooltip
                contentStyle={{ background: '#111827', border: '1px solid rgba(255,255,255,0.07)', borderRadius: 8, fontSize: 12 }}
                labelStyle={{ color: '#8892a4' }}
                formatter={v => [fmt$(v), 'Portfolio Value']}
              />
              <Area
                type="monotone"
                dataKey="value"
                stroke="#00ff88"
                strokeWidth={2}
                fill="url(#equityGrad)"
                dot={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="empty-state" style={{ height: 180 }}>
            <div className="empty-icon">📈</div>
            <div>Start the bot to see your equity curve</div>
          </div>
        )}
      </div>

      {/* Open Positions */}
      <div className="card">
        <div className="card-title">Open Positions ({(positions || []).length})</div>
        {(positions || []).length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📂</div>
            <div>No open positions</div>
          </div>
        ) : (
          (positions || []).map(pos => (
            <div className="position-item" key={pos.symbol}>
              <div>
                <div className="position-symbol">{pos.symbol}</div>
                <div className="position-details">
                  {pos.qty} shares @ ${pos.avg_price?.toFixed(2)}
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{
                  fontFamily: 'var(--font-mono)',
                  fontWeight: 700,
                  fontSize: 14,
                  color: pos.unrealized_pnl >= 0 ? 'var(--green)' : 'var(--red)',
                }}>
                  {pos.unrealized_pnl >= 0 ? '+' : ''}${pos.unrealized_pnl?.toFixed(2)}
                </div>
                <div style={{
                  fontSize: 11,
                  fontFamily: 'var(--font-mono)',
                  color: pos.unrealized_pnl_pct >= 0 ? 'var(--green)' : 'var(--red)',
                }}>
                  {pos.unrealized_pnl_pct >= 0 ? '+' : ''}{pos.unrealized_pnl_pct?.toFixed(2)}%
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

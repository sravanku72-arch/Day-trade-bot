import axios from 'axios'
import toast from 'react-hot-toast'

export default function BotControls({ botRunning, onToggle }) {
  const handleStart = async () => {
    try {
      await axios.post('/api/bot/start')
      toast.success('Bot started! 🚀')
      onToggle?.(true)
    } catch {
      toast.error('Failed to start bot')
    }
  }

  const handleStop = async () => {
    try {
      await axios.post('/api/bot/stop')
      toast.success('Bot stopped')
      onToggle?.(false)
    } catch {
      toast.error('Failed to stop bot')
    }
  }

  return (
    <div className="card">
      <div className="section-header">
        <h2 className="section-title">Bot Controls</h2>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            padding: '4px 12px',
            borderRadius: 20,
            background: botRunning ? 'rgba(0,255,136,0.1)' : 'rgba(255,68,102,0.1)',
            border: `1px solid ${botRunning ? 'rgba(0,255,136,0.3)' : 'rgba(255,68,102,0.3)'}`,
            fontSize: 12,
            fontWeight: 600,
            color: botRunning ? 'var(--green)' : 'var(--red)',
          }}
        >
          <span className={`status-dot ${botRunning ? 'running' : 'stopped'}`} />
          {botRunning ? 'RUNNING' : 'STOPPED'}
        </div>
      </div>

      <p style={{ fontSize: 13, color: 'var(--text-muted)', marginBottom: 18 }}>
        {botRunning
          ? 'The bot is actively scanning markets and executing trades based on your strategies.'
          : 'The bot is paused. Click Start to begin automated trading.'}
      </p>

      <div style={{ display: 'flex', gap: 10 }}>
        {!botRunning ? (
          <button id="btn-start-bot" className="btn btn-primary" onClick={handleStart}>
            ▶ Start Bot
          </button>
        ) : (
          <button id="btn-stop-bot" className="btn btn-danger" onClick={handleStop}>
            ⬛ Stop Bot
          </button>
        )}
      </div>

      <div style={{
        marginTop: 18,
        padding: 12,
        background: 'rgba(255,204,0,0.06)',
        border: '1px solid rgba(255,204,0,0.2)',
        borderRadius: 8,
        fontSize: 12,
        color: 'var(--yellow)',
        display: 'flex',
        gap: 8,
      }}>
        <span>⚠️</span>
        <span>
          Running in <strong>Paper Trading Mode</strong> — all trades are simulated.
          No real money is at risk.
        </span>
      </div>
    </div>
  )
}

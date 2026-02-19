import React, { useState, useCallback } from 'react'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  CartesianGrid, Area, AreaChart, ComposedChart, Bar,
  Cell, Legend, ReferenceLine
} from 'recharts'

const REGIME_COLORS = {
  bull_run: '#00e676', accumulation: '#29b6f6', distribution: '#ffa726',
  high_vol_bull: '#76ff03', high_vol_bear: '#ff5252', noise_chop: '#78909c', crash: '#d50000',
}

const SIGNAL_STYLES = {
  LONG: { color: '#00e676', bg: 'rgba(0,230,118,0.12)', icon: '▲' },
  SHORT: { color: '#ff3d57', bg: 'rgba(255,61,87,0.12)', icon: '▼' },
  CASH: { color: '#78909c', bg: 'rgba(120,144,156,0.12)', icon: '●' },
}

export default function App() {
  const [config, setConfig] = useState({
    ticker: 'BTC-USD', days: 90, interval: '1h',
    leverage: 2.5, min_confirmations: 7, cooldown_hours: 48, aggressive: false,
  })
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const runAnalysis = useCallback(async () => {
    setLoading(true); setError(null)
    try {
      const res = await fetch('/api/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config),
      })
      const json = await res.json()
      if (json.success) setData(json.data)
      else setError(json.error || 'Analysis failed')
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }, [config])

  const updateConfig = (k, v) => setConfig(p => ({ ...p, [k]: v }))

  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: 'var(--bg-primary)' }}>
      {/* Sidebar */}
      <aside style={styles.sidebar}>
        <div style={styles.logo}>
          <span style={{ background: 'var(--gradient-1)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', fontSize: 22, fontWeight: 800 }}>HMM</span>
          <span style={{ color: 'var(--text-secondary)', fontSize: 12, marginLeft: 6 }}>AI TRADER</span>
        </div>

        <div style={styles.sideSection}>
          <label style={styles.label}>Ticker</label>
          <input style={styles.input} value={config.ticker} onChange={e => updateConfig('ticker', e.target.value)} />
        </div>
        <div style={styles.sideSection}>
          <label style={styles.label}>Days</label>
          <input style={styles.input} type="number" value={config.days} onChange={e => updateConfig('days', +e.target.value)} />
        </div>
        <div style={styles.sideSection}>
          <label style={styles.label}>Leverage</label>
          <input style={styles.input} type="number" step="0.5" value={config.leverage} onChange={e => updateConfig('leverage', +e.target.value)} />
        </div>
        <div style={styles.sideSection}>
          <label style={styles.label}>Min Confirmations</label>
          <input style={styles.input} type="number" min={1} max={8} value={config.min_confirmations} onChange={e => updateConfig('min_confirmations', +e.target.value)} />
        </div>
        <div style={styles.sideSection}>
          <label style={styles.label}>Cooldown (hrs)</label>
          <input style={styles.input} type="number" value={config.cooldown_hours} onChange={e => updateConfig('cooldown_hours', +e.target.value)} />
        </div>
        <div style={{ ...styles.sideSection, flexDirection: 'row', alignItems: 'center', gap: 8 }}>
          <input type="checkbox" checked={config.aggressive} onChange={e => updateConfig('aggressive', e.target.checked)}
            style={{ accentColor: 'var(--accent-purple)', width: 16, height: 16 }} />
          <label style={{ ...styles.label, margin: 0 }}>Aggressive Mode</label>
        </div>

        <button onClick={runAnalysis} disabled={loading} style={{
          ...styles.btn,
          opacity: loading ? 0.6 : 1,
          background: loading ? 'var(--border)' : 'var(--gradient-1)',
        }}>
          {loading ? '⏳ Analyzing...' : '🚀 Run Analysis'}
        </button>

        {error && <div style={{ color: 'var(--accent-red)', fontSize: 12, marginTop: 12, padding: '8px 12px', background: 'rgba(255,61,87,0.1)', borderRadius: 8 }}>{error}</div>}

        <div style={{ marginTop: 'auto', paddingTop: 20, borderTop: '1px solid var(--border)' }}>
          <div style={{ color: 'var(--text-muted)', fontSize: 11 }}>7-State Gaussian HMM</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginTop: 8 }}>
            {Object.entries(REGIME_COLORS).map(([r, c]) => (
              <span key={r} style={{ fontSize: 9, padding: '2px 6px', borderRadius: 4, background: c + '20', color: c, fontWeight: 600 }}>
                {r.replace('_', ' ')}
              </span>
            ))}
          </div>
        </div>
      </aside>

      {/* Main */}
      <main style={styles.main}>
        {!data && !loading && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '60vh', flexDirection: 'column', gap: 16 }}>
            <div style={{ fontSize: 48 }}>📊</div>
            <div style={{ color: 'var(--text-secondary)', fontSize: 16 }}>Configure & run analysis to begin</div>
          </div>
        )}

        {loading && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '60vh', flexDirection: 'column', gap: 16 }}>
            <div style={{ fontSize: 48 }} className="pulse">⚡</div>
            <div style={{ color: 'var(--accent-cyan)', fontSize: 16 }}>Training HMM model...</div>
          </div>
        )}

        {data && !loading && (
          <div className="animate-in" style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
            {/* Signal + Metrics row */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
              <SignalCard signal={data.current_signal} />
              <MetricsCard metrics={data.metrics} />
            </div>

            {/* Confirmations */}
            <ConfirmationsCard confirmations={data.current_signal.confirmations} passed={data.current_signal.confirmations_passed} />

            {/* Price chart */}
            <Card title="Price & Regime Overlay">
              <ResponsiveContainer width="100%" height={320}>
                <ComposedChart data={data.equity_curve.filter((_, i) => i % 3 === 0)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e1e2e" />
                  <XAxis dataKey="date" tick={{ fill: '#555570', fontSize: 10 }} tickFormatter={d => d.slice(5, 10)} interval={Math.floor(data.equity_curve.length / 18)} />
                  <YAxis tick={{ fill: '#555570', fontSize: 10 }} domain={['auto', 'auto']} />
                  <Tooltip contentStyle={{ background: '#16161f', border: '1px solid #2a2a3a', borderRadius: 8, fontSize: 12 }} />
                  <Line type="monotone" dataKey="price" stroke="var(--accent-cyan)" strokeWidth={2} dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </Card>

            {/* Equity */}
            <Card title="Equity Curve vs Buy & Hold">
              <ResponsiveContainer width="100%" height={280}>
                <AreaChart data={data.equity_curve.filter((_, i) => i % 3 === 0)}>
                  <defs>
                    <linearGradient id="eqGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="var(--accent-cyan)" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="var(--accent-cyan)" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e1e2e" />
                  <XAxis dataKey="date" tick={{ fill: '#555570', fontSize: 10 }} tickFormatter={d => d.slice(5, 10)} interval={Math.floor(data.equity_curve.length / 18)} />
                  <YAxis tick={{ fill: '#555570', fontSize: 10 }} />
                  <Tooltip contentStyle={{ background: '#16161f', border: '1px solid #2a2a3a', borderRadius: 8, fontSize: 12 }} />
                  <Area type="monotone" dataKey="equity" stroke="var(--accent-cyan)" fill="url(#eqGrad)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </Card>

            {/* Trade log */}
            <Card title={`Trade Log (${data.trades.length} trades)`}>
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border)' }}>
                      {['Entry', 'Exit', 'Regime', 'Entry $', 'Exit $', 'Lev', 'P&L %', 'P&L $'].map(h => (
                        <th key={h} style={{ padding: '8px 10px', textAlign: 'left', color: 'var(--text-muted)', fontWeight: 600, fontSize: 10, textTransform: 'uppercase' }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {data.trades.slice(-50).reverse().map((t, i) => (
                      <tr key={i} style={{ borderBottom: '1px solid #1a1a28' }}>
                        <td style={styles.td}>{t.entry_date.slice(0, 16)}</td>
                        <td style={styles.td}>{t.exit_date.slice(0, 16)}</td>
                        <td style={styles.td}>
                          <span style={{ color: REGIME_COLORS[t.regime] || '#fff', fontWeight: 600 }}>{t.regime}</span>
                        </td>
                        <td style={styles.td}>${Number(t.entry_price).toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
                        <td style={styles.td}>${Number(t.exit_price).toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
                        <td style={styles.td}>{t.leverage}x</td>
                        <td style={{ ...styles.td, color: t.pnl_pct >= 0 ? 'var(--accent-green)' : 'var(--accent-red)', fontFamily: 'JetBrains Mono' }}>
                          {t.pnl_pct >= 0 ? '+' : ''}{t.pnl_pct}%
                        </td>
                        <td style={{ ...styles.td, color: t.pnl >= 0 ? 'var(--accent-green)' : 'var(--accent-red)', fontFamily: 'JetBrains Mono' }}>
                          {t.pnl >= 0 ? '+' : ''}${t.pnl.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}
      </main>
    </div>
  )
}

function Card({ title, children }) {
  return (
    <div style={styles.card}>
      {title && <div style={styles.cardTitle}>{title}</div>}
      {children}
    </div>
  )
}

function SignalCard({ signal }) {
  const s = SIGNAL_STYLES[signal.signal] || SIGNAL_STYLES.CASH
  return (
    <div style={{ ...styles.card, borderLeft: `3px solid ${s.color}` }}>
      <div style={styles.cardTitle}>Current Signal</div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
        <span style={{ fontSize: 36, color: s.color, fontWeight: 800, fontFamily: 'JetBrains Mono' }}>{s.icon} {signal.signal}</span>
      </div>
      <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
        <MiniStat label="Regime" value={signal.regime.replace('_', ' ')} color={REGIME_COLORS[signal.regime]} />
        <MiniStat label="Confidence" value={`${signal.confidence}%`} color={signal.confidence > 70 ? 'var(--accent-green)' : 'var(--accent-orange)'} />
        <MiniStat label="Price" value={`$${Number(signal.price).toLocaleString(undefined, { maximumFractionDigits: 0 })}`} />
        <MiniStat label="Confirms" value={`${signal.confirmations_passed}/8`} color={signal.confirmations_passed >= 7 ? 'var(--accent-green)' : 'var(--accent-orange)'} />
      </div>
    </div>
  )
}

function MetricsCard({ metrics }) {
  const m = metrics
  return (
    <div style={styles.card}>
      <div style={styles.cardTitle}>Performance</div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 12 }}>
        <MiniStat label="Total Return" value={`${m.total_return}%`} color={m.total_return >= 0 ? 'var(--accent-green)' : 'var(--accent-red)'} big />
        <MiniStat label="Alpha" value={`${m.alpha >= 0 ? '+' : ''}${m.alpha}%`} color={m.alpha >= 0 ? 'var(--accent-cyan)' : 'var(--accent-red)'} big />
        <MiniStat label="Sharpe" value={m.sharpe_ratio} color="var(--accent-purple)" big />
        <MiniStat label="Win Rate" value={`${m.win_rate}%`} />
        <MiniStat label="Max Drawdown" value={`${m.max_drawdown}%`} color="var(--accent-red)" />
        <MiniStat label="Trades" value={m.total_trades} />
        <MiniStat label="Starting" value={`$${m.initial_capital.toLocaleString()}`} />
        <MiniStat label="Final" value={`$${m.final_equity.toLocaleString()}`} color={m.final_equity > m.initial_capital ? 'var(--accent-green)' : 'var(--accent-red)'} />
      </div>
    </div>
  )
}

function ConfirmationsCard({ confirmations, passed }) {
  return (
    <div style={styles.card}>
      <div style={styles.cardTitle}>Confirmations ({passed}/8)</div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 8 }}>
        {Object.entries(confirmations).map(([k, v]) => (
          <div key={k} style={{
            display: 'flex', alignItems: 'center', gap: 8, padding: '6px 10px',
            borderRadius: 6, background: v ? 'rgba(0,230,118,0.08)' : 'rgba(255,61,87,0.06)',
            border: `1px solid ${v ? 'rgba(0,230,118,0.2)' : 'rgba(255,61,87,0.15)'}`,
          }}>
            <span style={{ fontSize: 14 }}>{v ? '✅' : '❌'}</span>
            <span style={{ fontSize: 12, color: v ? 'var(--accent-green)' : 'var(--accent-red)' }}>{k}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

function MiniStat({ label, value, color, big }) {
  return (
    <div>
      <div style={{ fontSize: 10, color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600, marginBottom: 2 }}>{label}</div>
      <div style={{ fontSize: big ? 20 : 14, fontWeight: 700, color: color || 'var(--text-primary)', fontFamily: 'JetBrains Mono' }}>{value}</div>
    </div>
  )
}

const styles = {
  sidebar: {
    width: 260, minHeight: '100vh', background: 'var(--bg-secondary)', borderRight: '1px solid var(--border)',
    padding: 20, display: 'flex', flexDirection: 'column', gap: 12, position: 'sticky', top: 0,
    overflowY: 'auto', maxHeight: '100vh',
  },
  main: { flex: 1, padding: 24, maxWidth: 1200 },
  logo: { display: 'flex', alignItems: 'baseline', marginBottom: 12, paddingBottom: 16, borderBottom: '1px solid var(--border)' },
  sideSection: { display: 'flex', flexDirection: 'column', gap: 4 },
  label: { fontSize: 11, color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' },
  input: {
    background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, padding: '8px 12px',
    color: 'var(--text-primary)', fontSize: 13, fontFamily: 'JetBrains Mono', outline: 'none',
  },
  btn: {
    padding: '12px 16px', borderRadius: 10, border: 'none', color: '#fff', fontWeight: 700,
    fontSize: 14, cursor: 'pointer', marginTop: 8, transition: 'all 0.2s',
  },
  card: {
    background: 'var(--bg-card)', borderRadius: 12, padding: 20, border: '1px solid var(--border)',
  },
  cardTitle: { fontSize: 13, fontWeight: 700, color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 14 },
  td: { padding: '8px 10px', color: 'var(--text-primary)' },
}

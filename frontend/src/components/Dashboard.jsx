import { useState, useEffect } from 'react'
import {
  ComposedChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, BarChart, Bar, Cell, ReferenceLine,
} from 'recharts'
import { api } from '../api'
import { PRESET_CATEGORIES } from '../constants'

const REF_LINE = [{ x: 0, y: 0 }, { x: 1, y: 1 }]

function ocLabel(v) {
  if (v == null)  return { text: '—',               cls: ''         }
  if (v >  0.05)  return { text: 'Overconfident',   cls: 'oc-over'  }
  if (v < -0.05)  return { text: 'Underconfident',  cls: 'oc-under' }
  return                  { text: 'Well-calibrated', cls: 'oc-good'  }
}

function fmt(n, d = 3) {
  return n != null ? n.toFixed(d) : '—'
}

function BinDot({ cx, cy, payload }) {
  if (cx == null || !payload?.count) return null
  const r = 10 + Math.min(payload.count - 1, 8) * 1.5
  return (
    <g>
      <circle cx={cx} cy={cy} r={r} fill="#4f65d8" fillOpacity={0.82} />
      <text x={cx} y={cy} dy="0.35em" textAnchor="middle" fill="#fff" fontSize={10} fontWeight={700}>
        {payload.count}
      </text>
    </g>
  )
}

function BinTooltip({ active, payload }) {
  if (!active || !payload?.length) return null
  const bin = payload.find(p => p.payload?.count != null)
  if (!bin) return null
  const d = bin.payload
  return (
    <div className="dash-tooltip">
      <strong>{d.bin_label} confidence range</strong>
      <div>Avg. predicted: {Math.round(d.x * 100)}%</div>
      <div>Actual accuracy: {Math.round(d.y * 100)}%</div>
      <div>Predictions in bin: {d.count}</div>
    </div>
  )
}

function CatTooltip({ active, payload }) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  return (
    <div className="dash-tooltip">
      <strong>{d.name}</strong>
      <div>BSS: {d.bss != null ? `${d.bss >= 0 ? '+' : ''}${d.bss}%` : '—'}</div>
      <div>Resolved: {d.resolved}</div>
    </div>
  )
}

function StatCard({ label, value, sub, valueClass, cardClass }) {
  return (
    <div className={`stat-card card${cardClass ? ` ${cardClass}` : ''}`}>
      <span className="stat-label">{label}</span>
      <span className={`stat-value${valueClass ? ` ${valueClass}` : ''}`}>{value}</span>
      {sub && <span className="stat-sub">{sub}</span>}
    </div>
  )
}

export default function Dashboard() {
  const [analytics, setAnalytics]   = useState(null)
  const [byCategory, setByCategory] = useState(null)
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState(null)

  useEffect(() => {
    setLoading(true)
    Promise.all([api.getAnalytics(), api.getAnalyticsByCategory()])
      .then(([a, bc]) => { setAnalytics(a); setByCategory(bc) })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="state-msg dash-state">Loading analytics…</div>
  if (error)   return <div className="state-msg state-error dash-state">Could not load analytics: {error}</div>

  const resolved = analytics.counts.resolved

  if (resolved === 0) {
    return (
      <div className="dashboard">
        <div className="stat-grid">
          <StatCard label="Total"    value={analytics.counts.total}   />
          <StatCard label="Pending"  value={analytics.counts.pending} />
          <StatCard label="Resolved" value={0}                        />
        </div>
        <div className="state-msg">
          Resolve some predictions to see your calibration.
        </div>
      </div>
    )
  }

  const oc = ocLabel(analytics.overconfidence)
  const bssPositive = analytics.brier_skill_score != null && analytics.brier_skill_score >= 0

  const binData = analytics.reliability.map(b => ({
    x: b.avg_confidence,
    y: b.accuracy,
    count: b.count,
    bin_label: b.bin_label,
  }))

  const allCategories = [...new Set([...PRESET_CATEGORIES, ...Object.keys(byCategory)])].sort()
  const catData = allCategories
    .map(cat => {
      const m = byCategory[cat]
      return {
        name: cat,
        bss: m?.brier_skill_score != null
          ? parseFloat((m.brier_skill_score * 100).toFixed(1))
          : null,
        resolved: m?.counts.resolved ?? 0,
      }
    })
    .sort((a, b) => (b.bss ?? -Infinity) - (a.bss ?? -Infinity))

  const ocValueClass =
    oc.cls === 'oc-over'  ? 'val-red'   :
    oc.cls === 'oc-under' ? 'val-blue'  :
    oc.cls === 'oc-good'  ? 'val-green' : ''

  return (
    <div className="dashboard">

      {/* ── Stat cards ─────────────────────────────────────────── */}
      <div className="stat-grid">
        <StatCard label="Total"    value={analytics.counts.total}   />
        <StatCard label="Pending"  value={analytics.counts.pending} />
        <StatCard label="Resolved" value={resolved}                 />
        <StatCard
          label="Accuracy"
          value={analytics.overall_accuracy != null
            ? `${Math.round(analytics.overall_accuracy * 100)}%`
            : '—'}
        />
        <StatCard
          label="Brier Score"
          value={fmt(analytics.brier_score)}
          sub="lower = better"
        />
        <StatCard
          label="Skill Score"
          value={analytics.brier_skill_score != null
            ? `${bssPositive ? '+' : ''}${(analytics.brier_skill_score * 100).toFixed(1)}%`
            : '—'}
          sub="vs. 50% baseline"
          valueClass={bssPositive ? 'val-green' : 'val-red'}
        />
        <div className={`stat-card card${oc.cls ? ` oc-card ${oc.cls}` : ''}`}>
          <span className="stat-label">Calibration</span>
          <span className={`stat-value ${ocValueClass}`}>{oc.text}</span>
          {analytics.overconfidence != null && (
            <span className="stat-sub">
              {analytics.overconfidence > 0 ? '+' : ''}
              {(analytics.overconfidence * 100).toFixed(1)} pp
            </span>
          )}
        </div>
      </div>

      {/* ── Reliability Diagram ────────────────────────────────── */}
      <div className="card dash-chart-card">
        <h2 className="dash-section-title">Reliability Diagram</h2>
        <p className="dash-caption">
          Each dot is a confidence bin; the number inside shows how many predictions fell there.
          Points <em>below</em> the dashed line = overconfident — you said 70% but were only right 50% of the time.
        </p>
        <ResponsiveContainer width="100%" height={340}>
          <ComposedChart margin={{ top: 16, right: 24, bottom: 44, left: 16 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e6e3dc" />
            <XAxis
              dataKey="x"
              type="number"
              domain={[0, 1]}
              ticks={[0, 0.2, 0.4, 0.6, 0.8, 1.0]}
              tickFormatter={v => `${Math.round(v * 100)}%`}
              tick={{ fontSize: 11, fill: '#6b7280' }}
              label={{ value: 'Predicted Confidence', position: 'insideBottom', offset: -24, fontSize: 12, fill: '#6b7280' }}
            />
            <YAxis
              type="number"
              domain={[0, 1]}
              ticks={[0, 0.2, 0.4, 0.6, 0.8, 1.0]}
              tickFormatter={v => `${Math.round(v * 100)}%`}
              tick={{ fontSize: 11, fill: '#6b7280' }}
              label={{ value: 'Actual Accuracy', angle: -90, position: 'insideLeft', offset: 10, fontSize: 12, fill: '#6b7280' }}
            />
            <Tooltip content={<BinTooltip />} />
            {/* Perfect-calibration diagonal: y = x */}
            <Line
              data={REF_LINE}
              dataKey="y"
              dot={false}
              activeDot={false}
              stroke="#9ca3af"
              strokeWidth={1.5}
              strokeDasharray="6 4"
              legendType="none"
              isAnimationActive={false}
            />
            {/* Reliability bins — dots only, no connecting line */}
            <Line
              data={binData}
              dataKey="y"
              stroke="transparent"
              dot={(props) => <BinDot {...props} />}
              activeDot={false}
              legendType="none"
              isAnimationActive={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {/* ── Per-category Brier Skill Score ─────────────────────── */}
      {resolved > 0 && (
        <div className="card dash-chart-card">
          <h2 className="dash-section-title">Brier Skill Score by Category</h2>
          <p className="dash-caption">
            Positive = better than a naive 50% guess; negative = worse.
          </p>
          <ResponsiveContainer width="100%" height={Math.max(160, catData.length * 52 + 32)}>
            <BarChart
              data={catData}
              layout="vertical"
              margin={{ top: 8, right: 48, bottom: 8, left: 16 }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e6e3dc" />
              <XAxis
                type="number"
                tickFormatter={v => `${v > 0 ? '+' : ''}${v}%`}
                tick={{ fontSize: 11, fill: '#6b7280' }}
                domain={['auto', 'auto']}
              />
              <YAxis
                type="category"
                dataKey="name"
                width={88}
                tick={{ fontSize: 12, fill: '#374151' }}
              />
              <Tooltip content={<CatTooltip />} />
              <ReferenceLine x={0} stroke="#9ca3af" strokeWidth={1.5} />
              <Bar dataKey="bss" radius={[0, 4, 4, 0]} isAnimationActive={false}>
                {catData.map((entry, i) => (
                  <Cell
                    key={i}
                    fill={entry.bss == null
                      ? '#e6e3dc'
                      : entry.bss >= 0 ? '#16a34a' : '#dc2626'}
                    fillOpacity={0.75}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

    </div>
  )
}

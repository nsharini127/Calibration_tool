import { useState, useRef, useCallback } from 'react'
import {
  ComposedChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from 'recharts'
import { api } from '../api'

// The perfect-calibration diagonal y = x
const REF_LINE = [{ x: 0, y: 0 }, { x: 1, y: 1 }]

function fmt(n, d = 3) {
  return n != null ? n.toFixed(d) : '—'
}

function fmtPct(n) {
  return n != null ? `${Math.round(n * 100)}%` : '—'
}

function EvalTooltip({ active, payload }) {
  if (!active || !payload?.length) return null
  const entries = payload.filter(p => p.payload?.bin_label)
  if (!entries.length) return null
  return (
    <div className="dash-tooltip">
      {entries.map((entry, i) => (
        <div key={i} style={{ marginBottom: i < entries.length - 1 ? 8 : 0 }}>
          <strong style={{ color: entry.color ?? entry.stroke }}>{entry.name}</strong>
          <div>Confidence: {Math.round(entry.payload.x * 100)}%</div>
          <div>Accuracy: {Math.round(entry.payload.y * 100)}%</div>
          <div>Count: {entry.payload.count}</div>
        </div>
      ))}
    </div>
  )
}

function MetricRow({ label, value }) {
  return (
    <div className="eval-metric-row">
      <span className="eval-metric-label">{label}</span>
      <span className="eval-metric-val">{value}</span>
    </div>
  )
}

function DeltaRow({ label, before, after }) {
  const improved = before != null && after != null && after < before
  const worsened = before != null && after != null && after > before
  const pct = before != null && after != null && before > 0
    ? Math.round((after - before) / before * 100)
    : null

  return (
    <div className="eval-metric-row">
      <span className="eval-metric-label">{label}</span>
      <span className="eval-metric-val">
        <span className="eval-val-muted">{fmt(before)}</span>
        {' → '}
        <span className={improved ? 'val-green' : worsened ? 'val-red' : ''}>{fmt(after)}</span>
        {pct != null && (
          <span className={`eval-delta-badge ${improved ? 'eval-delta-good' : worsened ? 'eval-delta-bad' : ''}`}>
            {pct > 0 ? '+' : ''}{pct}%
          </span>
        )}
      </span>
    </div>
  )
}

function buildInterpText(result) {
  const { discrimination: disc, calibration_before: cb, calibration_after: ca, temperature: T } = result
  const parts = []

  if (disc.f1 != null) {
    const q = disc.f1 >= 0.8 ? 'Strong' : disc.f1 >= 0.6 ? 'Moderate' : 'Weak'
    let s = `${q} F1 (${fmt(disc.f1, 2)})`
    if (cb.ece != null) {
      const calQ = cb.ece > 0.15 ? 'heavily overconfident'
        : cb.ece > 0.05  ? 'overconfident'
        : 'well-calibrated'
      s += ` — ${calQ} (ECE ${fmt(cb.ece, 3)})`
    }
    parts.push(s)
  } else if (cb.ece != null) {
    parts.push(`ECE ${fmt(cb.ece, 3)}`)
  }

  if (cb.ece != null && ca.ece != null && cb.ece > 0) {
    const reduction = Math.round((cb.ece - ca.ece) / cb.ece * 100)
    if (reduction > 1) {
      parts.push(
        `temperature scaling cut ECE by ${reduction}% without changing any classification`
      )
    } else {
      parts.push('already well-calibrated — temperature scaling had little effect')
    }
  }

  return parts.join('; ') + (parts.length ? '.' : '')
}

export default function ModelCalibration() {
  const [result, setResult]     = useState(null)
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState(null)
  const [pasteText, setPasteText] = useState('')
  const [showPaste, setShowPaste] = useState(false)
  const fileInputRef = useRef(null)

  const evaluate = useCallback(async (formData) => {
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const data = await api.evaluateModel(formData)
      setResult(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
      // Reset file input so the same file can be re-submitted
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }, [])

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    const fd = new FormData()
    fd.append('file', file)
    evaluate(fd)
  }

  const handlePasteSubmit = () => {
    if (!pasteText.trim()) return
    const blob = new Blob([pasteText], { type: 'text/csv' })
    const file = new File([blob], 'paste.csv', { type: 'text/csv' })
    const fd = new FormData()
    fd.append('file', file)
    evaluate(fd)
  }

  const binsBefore = result?.calibration_before.reliability_bins.map(b => ({
    x: b.avg_confidence, y: b.accuracy, count: b.count, bin_label: b.bin_label,
  })) ?? []

  const binsAfter = result?.calibration_after.reliability_bins.map(b => ({
    x: b.avg_confidence, y: b.accuracy, count: b.count, bin_label: b.bin_label,
  })) ?? []

  return (
    <div className="dashboard">

      {/* ── Upload card ──────────────────────────────────────────────── */}
      <div className="card eval-upload-card">
        <h2 className="dash-section-title">Evaluate Model Calibration</h2>
        <p className="dash-caption">
          Two columns required: <em>predicted_probability</em> (float 0–1) and{' '}
          <em>true_label</em> (0 or 1).
        </p>

        <div className="eval-upload-row">
          <label className="btn btn-primary eval-file-label">
            Choose CSV file
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              className="eval-file-input"
              onChange={handleFileChange}
              disabled={loading}
            />
          </label>
          <button
            className="btn btn-ghost"
            onClick={() => setShowPaste(v => !v)}
            disabled={loading}
          >
            {showPaste ? 'Hide paste' : 'Paste CSV'}
          </button>
        </div>

        {showPaste && (
          <div className="eval-paste-area">
            <textarea
              className="eval-paste-textarea"
              placeholder={"predicted_probability,true_label\n0.85,1\n0.60,0\n..."}
              value={pasteText}
              onChange={e => setPasteText(e.target.value)}
              rows={6}
              spellCheck={false}
            />
            <button
              className="btn btn-primary eval-paste-btn"
              onClick={handlePasteSubmit}
              disabled={loading || !pasteText.trim()}
            >
              {loading ? 'Evaluating…' : 'Evaluate'}
            </button>
          </div>
        )}

        {loading && !showPaste && (
          <p className="eval-status">Evaluating…</p>
        )}
        {error && (
          <div className="form-feedback form-error" style={{ marginTop: 12 }}>{error}</div>
        )}
      </div>

      {result && (
        <>
          {/* ── Interpretive line ────────────────────────────────────── */}
          <div className="card eval-interp-card">
            <p className="eval-interp-text">{buildInterpText(result)}</p>
          </div>

          {/* ── Metric cards side by side ─────────────────────────────── */}
          <div className="eval-metrics-row">

            <div className="card eval-metric-card">
              <h2 className="dash-section-title">Discrimination</h2>
              <p className="dash-caption eval-card-caption">At 0.5 threshold</p>
              <div className="eval-metric-list">
                <MetricRow label="Accuracy"  value={fmtPct(result.discrimination.accuracy)}  />
                <MetricRow label="Precision" value={fmt(result.discrimination.precision, 3)}  />
                <MetricRow label="Recall"    value={fmt(result.discrimination.recall, 3)}     />
                <MetricRow label="F1"        value={fmt(result.discrimination.f1, 3)}         />
              </div>
            </div>

            <div className="card eval-metric-card">
              <h2 className="dash-section-title">Calibration</h2>
              <p className="dash-caption eval-card-caption">Before → after temperature scaling</p>
              <div className="eval-metric-list">
                <DeltaRow label="Brier" before={result.calibration_before.brier} after={result.calibration_after.brier} />
                <DeltaRow label="ECE"   before={result.calibration_before.ece}   after={result.calibration_after.ece}   />
                <div className="eval-metric-row eval-temp-row">
                  <span className="eval-metric-label">Temperature T</span>
                  <span className="eval-metric-val">{result.temperature.toFixed(3)}</span>
                </div>
              </div>
            </div>

          </div>

          {/* ── Reliability diagram ───────────────────────────────────── */}
          <div className="card dash-chart-card">
            <h2 className="dash-section-title">Reliability Diagram</h2>
            <p className="dash-caption">
              Below the diagonal = overconfident; recalibration pulls the curve onto it.
            </p>

            <div className="eval-legend">
              <span className="eval-legend-line eval-legend-dashed" />
              <span>Perfect calibration</span>
              <span className="eval-legend-line" style={{ background: '#4f65d8' }} />
              <span>Before</span>
              <span className="eval-legend-line" style={{ background: '#16a34a' }} />
              <span>After</span>
            </div>

            <ResponsiveContainer width="100%" height={360}>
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
                <Tooltip content={<EvalTooltip />} />

                {/* Perfect-calibration diagonal */}
                <Line
                  data={REF_LINE}
                  dataKey="y"
                  dot={false}
                  activeDot={false}
                  stroke="#9ca3af"
                  strokeWidth={1.5}
                  strokeDasharray="6 4"
                  isAnimationActive={false}
                />

                {/* Before curve */}
                <Line
                  name="Before"
                  data={binsBefore}
                  dataKey="y"
                  stroke="#4f65d8"
                  strokeWidth={2}
                  dot={{ r: 5, fill: '#4f65d8', strokeWidth: 0 }}
                  activeDot={{ r: 7, fill: '#4f65d8' }}
                  isAnimationActive={false}
                />

                {/* After curve */}
                <Line
                  name="After"
                  data={binsAfter}
                  dataKey="y"
                  stroke="#16a34a"
                  strokeWidth={2}
                  dot={{ r: 5, fill: '#16a34a', strokeWidth: 0 }}
                  activeDot={{ r: 7, fill: '#16a34a' }}
                  isAnimationActive={false}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </div>
  )
}

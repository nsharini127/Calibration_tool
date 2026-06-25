import { useState } from 'react'

function isOverdue(deadline) {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return new Date(deadline + 'T00:00:00') < today
}

function fmtDate(dateStr) {
  return new Date(dateStr + 'T00:00:00').toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric',
  })
}

function fmtDatetime(iso) {
  return new Date(iso).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric',
  })
}

export default function PredictionCard({ prediction: p, onResolve, onDelete }) {
  const [resolving, setResolving] = useState(false)
  const [deleting, setDeleting]   = useState(false)
  const [err, setErr]             = useState(null)

  const overdue     = isOverdue(p.deadline)
  const showResolve = p.status === 'pending'
  const pct         = Math.round(p.confidence * 100)

  const resolve = async (outcome) => {
    setResolving(true); setErr(null)
    try { await onResolve(p.id, outcome) }
    catch (e) { setErr(e.message); setResolving(false) }
  }

  const remove = async () => {
    setDeleting(true); setErr(null)
    try { await onDelete(p.id) }
    catch (e) { setErr(e.message); setDeleting(false) }
  }

  return (
    <div className={`card prediction-card${p.status === 'resolved' ? ' card-resolved' : ''}`}>
      {/* top row: category + status badges */}
      <div className="card-top">
        <span className="badge badge-category">{p.category}</span>

        {p.status === 'pending' ? (
          <span className={`badge ${overdue ? 'badge-overdue' : 'badge-pending'}`}>
            {overdue ? 'Overdue' : 'Pending'}
          </span>
        ) : (
          <span className={`badge ${p.outcome ? 'badge-true' : 'badge-false'}`}>
            {p.outcome ? 'Happened ✓' : "Didn't happen ✗"}
          </span>
        )}
      </div>

      {/* statement */}
      <p className="card-statement">{p.statement}</p>

      {/* meta */}
      <div className="card-meta">
        <div className="meta-row">
          <span className="meta-label">Confidence</span>
          <div className="mini-bar">
            <div className="mini-fill" style={{ width: `${pct}%` }} />
          </div>
          <span className="meta-value">{pct}%</span>
        </div>
        <div className="meta-row">
          <span className="meta-label">Deadline</span>
          <span className="meta-value">{fmtDate(p.deadline)}</span>
        </div>
      </div>

      {p.resolved_at && (
        <p className="card-resolved-at">Resolved {fmtDatetime(p.resolved_at)}</p>
      )}

      {err && <p className="card-error">{err}</p>}

      {/* actions */}
      <div className="card-actions">
        {showResolve && (
          <div className="resolve-group">
            <button className="btn btn-true"  onClick={() => resolve(true)}  disabled={resolving}>It happened</button>
            <button className="btn btn-false" onClick={() => resolve(false)} disabled={resolving}>It didn't</button>
          </div>
        )}
        <button className="btn btn-delete" onClick={remove} disabled={deleting} aria-label="Delete">
          {deleting ? '…' : '×'}
        </button>
      </div>
    </div>
  )
}

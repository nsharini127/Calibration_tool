import PredictionCard from './PredictionCard'

export default function PredictionList({ predictions, loading, error, onResolve, onDelete }) {
  if (loading) return <div className="state-msg">Loading…</div>
  if (error)   return <div className="state-msg state-error">Could not load predictions: {error}</div>
  if (predictions.length === 0)
    return <div className="state-msg">No predictions here yet.</div>

  return (
    <div className="prediction-grid">
      {predictions.map(p => (
        <PredictionCard
          key={p.id}
          prediction={p}
          onResolve={onResolve}
          onDelete={onDelete}
        />
      ))}
    </div>
  )
}

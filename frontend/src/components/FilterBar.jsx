export default function FilterBar({ filters, onChange, categories, total }) {
  const set = (key, val) => onChange(f => ({ ...f, [key]: val }))
  const active = filters.status || filters.category

  return (
    <div className="filter-bar">
      <div className="filter-group">
        <label>Status</label>
        <select value={filters.status} onChange={e => set('status', e.target.value)}>
          <option value="">All</option>
          <option value="pending">Pending</option>
          <option value="resolved">Resolved</option>
        </select>
      </div>

      <div className="filter-group">
        <label>Category</label>
        <select value={filters.category} onChange={e => set('category', e.target.value)}>
          <option value="">All</option>
          {categories.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
      </div>

      {active && (
        <button className="btn btn-ghost" onClick={() => onChange({ status: '', category: '' })}>
          Clear
        </button>
      )}

      <span className="filter-count">{total} prediction{total !== 1 ? 's' : ''}</span>
    </div>
  )
}

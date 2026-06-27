import { useState, useEffect, useCallback, useMemo } from 'react'
import { api } from './api'
import PredictionForm from './components/PredictionForm'
import FilterBar from './components/FilterBar'
import PredictionList from './components/PredictionList'
import Dashboard from './components/Dashboard'
import ModelCalibration from './components/ModelCalibration'
import { PRESET_CATEGORIES } from './constants'

export default function App() {
  const [view, setView] = useState('journal')
  const [predictions, setPredictions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [filters, setFilters] = useState({ status: '', category: '' })

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.listPredictions()
      setPredictions(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { refresh() }, [refresh])

  // client-side filtering so the category dropdown always shows all options
  const displayed = useMemo(() => {
    return predictions.filter(p => {
      if (filters.status && p.status !== filters.status) return false
      if (filters.category && p.category !== filters.category) return false
      return true
    })
  }, [predictions, filters])

  const categories = useMemo(
    () => [...new Set([...PRESET_CATEGORIES, ...predictions.map(p => p.category)])].sort(),
    [predictions],
  )

  const handleCreate = async (data) => {
    await api.createPrediction(data)
    await refresh()
  }

  const handleResolve = async (id, outcome) => {
    await api.resolvePrediction(id, outcome)
    await refresh()
  }

  const handleDelete = async (id) => {
    await api.deletePrediction(id)
    await refresh()
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <h1>Calibration Journal</h1>
          <p>Track your predictions. Measure your accuracy.</p>
          <nav className="nav-tabs">
            <button
              className={`nav-tab${view === 'journal' ? ' active' : ''}`}
              onClick={() => setView('journal')}
            >
              Journal
            </button>
            <button
              className={`nav-tab${view === 'dashboard' ? ' active' : ''}`}
              onClick={() => setView('dashboard')}
            >
              Dashboard
            </button>
            <button
              className={`nav-tab${view === 'calibration' ? ' active' : ''}`}
              onClick={() => setView('calibration')}
            >
              Model Calibration
            </button>
          </nav>
        </div>
      </header>

      {view === 'calibration' ? (
        <ModelCalibration />
      ) : view === 'dashboard' ? (
        <Dashboard />
      ) : (
        <main className="main">
          <section className="section-form">
            <PredictionForm onSubmit={handleCreate} />
          </section>

          <section className="section-list">
            <FilterBar
              filters={filters}
              onChange={setFilters}
              categories={categories}
              total={displayed.length}
            />
            <PredictionList
              predictions={displayed}
              loading={loading}
              error={error}
              onResolve={handleResolve}
              onDelete={handleDelete}
            />
          </section>
        </main>
      )}
    </div>
  )
}

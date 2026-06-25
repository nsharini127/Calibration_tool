import { useState } from 'react'

const PRESETS = ['Personal', 'Finance', 'Tech', 'Sports', 'Weather', 'Work', 'Science', 'Politics', 'Health']

const EMPTY = { statement: '', category: 'Personal', customCategory: '', confidence: 70, deadline: '' }

export default function PredictionForm({ onSubmit }) {
  const [form, setForm] = useState(EMPTY)
  const [isCustom, setIsCustom] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [feedback, setFeedback] = useState(null) // { type: 'error'|'success', msg }

  const set = (key, val) => setForm(f => ({ ...f, [key]: val }))

  const handleCategory = (e) => {
    if (e.target.value === '__custom__') {
      setIsCustom(true)
      set('category', '')
    } else {
      setIsCustom(false)
      set('category', e.target.value)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setFeedback(null)
    const category = isCustom ? form.customCategory.trim() : form.category
    if (!category) { setFeedback({ type: 'error', msg: 'Category is required.' }); return }

    setSubmitting(true)
    try {
      await onSubmit({
        statement:  form.statement.trim(),
        category,
        confidence: form.confidence / 100,
        deadline:   form.deadline,
      })
      setForm(EMPTY)
      setIsCustom(false)
      setFeedback({ type: 'success', msg: 'Prediction saved!' })
      setTimeout(() => setFeedback(null), 2500)
    } catch (e) {
      setFeedback({ type: 'error', msg: e.message })
    } finally {
      setSubmitting(false)
    }
  }

  // map slider value [1,99] to a CSS percentage for the gradient fill
  const sliderPct = `${((form.confidence - 1) / 98 * 100).toFixed(1)}%`

  return (
    <div className="card form-card">
      <h2>New Prediction</h2>
      <form onSubmit={handleSubmit} className="form">

        <div className="field">
          <label>Statement</label>
          <textarea
            required
            rows={3}
            placeholder="What do you predict will happen?"
            value={form.statement}
            onChange={e => set('statement', e.target.value)}
          />
        </div>

        <div className="field-row">
          <div className="field">
            <label>Category</label>
            <select value={isCustom ? '__custom__' : form.category} onChange={handleCategory}>
              {PRESETS.map(c => <option key={c} value={c}>{c}</option>)}
              <option value="__custom__">Custom…</option>
            </select>
            {isCustom && (
              <input
                className="custom-input"
                type="text"
                placeholder="Enter category"
                value={form.customCategory}
                onChange={e => set('customCategory', e.target.value)}
                autoFocus
                required
              />
            )}
          </div>

          <div className="field">
            <label>Deadline</label>
            <input
              type="date"
              required
              value={form.deadline}
              onChange={e => set('deadline', e.target.value)}
            />
          </div>
        </div>

        <div className="field">
          <div className="confidence-label-row">
            <label>Confidence</label>
            <span className="confidence-value">{form.confidence}%</span>
          </div>
          <input
            type="range"
            className="slider"
            min={1}
            max={99}
            value={form.confidence}
            onChange={e => set('confidence', Number(e.target.value))}
            style={{ '--pct': sliderPct }}
          />
          <div className="slider-ticks">
            <span>1%</span>
            <span>25%</span>
            <span>50%</span>
            <span>75%</span>
            <span>99%</span>
          </div>
        </div>

        {feedback && (
          <p className={`form-feedback form-${feedback.type}`}>{feedback.msg}</p>
        )}

        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? 'Saving…' : 'Add Prediction'}
        </button>
      </form>
    </div>
  )
}

import { useState } from 'react'
import { apiFetch, logout } from './api'

const TESTS = [
  ['hemoglobin', 'Hemoglobin', 'g/dL'],
  ['total_cholesterol', 'Total cholesterol', 'mg/dL'],
  ['hdl', 'HDL', 'mg/dL'],
  ['ldl', 'LDL', 'mg/dL'],
  ['fasting_glucose', 'Fasting glucose', 'mg/dL'],
  ['hba1c', 'HbA1c', '%'],
  ['creatinine', 'Creatinine', 'mg/dL'],
  ['alt', 'ALT', 'U/L'],
]

export default function App() {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [saved, setSaved] = useState(null)
  const [testDate, setTestDate] = useState('')
  const [saving, setSaving] = useState(false)

  async function handleUpload(event) {
    const file = event.target.files[0]
    event.target.value = ''
    if (!file) return
    setError('')
    setRows(null)
    setSaved(null)
    setTestDate('')
    setLoading(true)
    try {
      const body = new FormData()
      body.append('file', file)
      const response = await apiFetch('/reports', { method: 'POST', body })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'Upload failed. Is the API running?')
      setRows(
        TESTS.map(([key, label, unit]) => {
          const found = data.results[key]
          return {
            key,
            label,
            unit: found?.unit ?? unit,
            reference: found?.reference ?? '',
            original: found ? String(found.value) : '',
            value: found ? String(found.value) : '',
            fromOcr: found?.method === 'ocr',
            lowConfidence: found?.confidence != null && found.confidence < 80,
            checked: false,
          }
        }),
      )
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function updateValue(key, value) {
    setSaved(null)
    setRows(rows.map((row) => (row.key === key ? { ...row, value, checked: false } : row)))
  }

  function setChecked(key, checked) {
    setRows(rows.map((row) => (row.key === key ? { ...row, checked } : row)))
  }

  // Values read by OCR can be wrong, so each untouched one must be ticked.
  function needsCheck(row) {
    return row.fromOcr && row.value !== '' && row.value === row.original
  }

  const unchecked = rows ? rows.filter((row) => needsCheck(row) && !row.checked).length : 0

  function sourceOf(row) {
    if (row.value === '') return 'Not available'
    if (row.value === row.original) return 'From report'
    return row.original === '' ? 'Entered manually' : 'Edited'
  }

  async function handleConfirm(event) {
    event.preventDefault()
    setError('')
    setSaving(true)
    const codes = { 'From report': 'report', Edited: 'edited', 'Entered manually': 'manual' }
    const results = rows
      .filter((row) => row.value !== '')
      .map((row) => ({
        test: row.key,
        value: Number(row.value),
        unit: row.unit,
        source: codes[sourceOf(row)],
      }))
    try {
      const response = await apiFetch('/confirmations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ test_date: testDate, results }),
      })
      if (!response.ok) throw new Error('Could not save. Check the date, values and API.')
      setSaved(await response.json())
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <main>
      <h1>MediSure AI</h1>
      <button type="button" onClick={logout}>
        Log out
      </button>
      <p>Upload a lab report (PDF), check each value, then confirm.</p>
      <input type="file" accept="application/pdf" onChange={handleUpload} disabled={loading} />
      {loading && <p>Reading report…</p>}
      {error && <p className="error">{error}</p>}

      {rows && (
        <form onSubmit={handleConfirm}>
          <p>
            <label>
              Test date{' '}
              <input
                type="date"
                required
                value={testDate}
                onChange={(e) => {
                  setTestDate(e.target.value)
                  setSaved(null)
                }}
              />
            </label>
          </p>
          <table>
            <thead>
              <tr>
                <th>Test</th>
                <th>Value</th>
                <th>Unit</th>
                <th>Reference</th>
                <th>Source</th>
                <th>Checked</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key} className={needsCheck(row) && !row.checked ? 'warn' : ''}>
                  <td>{row.label}</td>
                  <td>
                    <input
                      type="number"
                      step="any"
                      min="0"
                      aria-label={row.label}
                      value={row.value}
                      onChange={(e) => updateValue(row.key, e.target.value)}
                    />
                  </td>
                  <td>{row.unit}</td>
                  <td>{row.reference}</td>
                  <td>
                    {sourceOf(row)}
                    {needsCheck(row) && row.lowConfidence && (
                      <strong className="error"> (hard to read)</strong>
                    )}
                  </td>
                  <td>
                    {needsCheck(row) && (
                      <input
                        type="checkbox"
                        aria-label={`I checked ${row.label} against the report`}
                        checked={row.checked}
                        onChange={(e) => setChecked(row.key, e.target.checked)}
                      />
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {unchecked > 0 && (
            <p className="error">
              This report was scanned. Compare each highlighted value with the original and tick it ({unchecked} left).
            </p>
          )}
          <button type="submit" disabled={saving || saved !== null || unchecked > 0 || rows.every((row) => row.value === '')}>
            Confirm values
          </button>
        </form>
      )}

      {saved && (
        <p>
          Saved {saved.saved} values as report #{saved.id}.
        </p>
      )}
    </main>
  )
}

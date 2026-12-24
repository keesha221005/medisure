import { useState } from 'react'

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
  const [confirmed, setConfirmed] = useState(null)

  async function handleUpload(event) {
    const file = event.target.files[0]
    event.target.value = ''
    if (!file) return
    setError('')
    setRows(null)
    setConfirmed(null)
    setLoading(true)
    try {
      const body = new FormData()
      body.append('file', file)
      const response = await fetch('/api/reports', { method: 'POST', body })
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
    setConfirmed(null)
    setRows(rows.map((row) => (row.key === key ? { ...row, value } : row)))
  }

  function sourceOf(row) {
    if (row.value === '') return 'Not available'
    if (row.value === row.original) return 'From report'
    return row.original === '' ? 'Entered manually' : 'Edited'
  }

  function handleConfirm(event) {
    event.preventDefault()
    setConfirmed(
      rows
        .filter((row) => row.value !== '')
        .map((row) => ({
          test: row.key,
          value: Number(row.value),
          unit: row.unit,
          source: sourceOf(row),
        })),
    )
  }

  return (
    <main>
      <h1>MediSure AI</h1>
      <p>Upload a lab report (PDF), check each value, then confirm.</p>
      <input type="file" accept="application/pdf" onChange={handleUpload} disabled={loading} />
      {loading && <p>Reading report…</p>}
      {error && <p className="error">{error}</p>}

      {rows && (
        <form onSubmit={handleConfirm}>
          <table>
            <thead>
              <tr>
                <th>Test</th>
                <th>Value</th>
                <th>Unit</th>
                <th>Reference</th>
                <th>Source</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key}>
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
                  <td>{sourceOf(row)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <button type="submit" disabled={rows.every((row) => row.value === '')}>
            Confirm values
          </button>
        </form>
      )}

      {confirmed && (
        <>
          <h2>Confirmed (not saved yet)</h2>
          <pre>{JSON.stringify(confirmed, null, 2)}</pre>
        </>
      )}
    </main>
  )
}
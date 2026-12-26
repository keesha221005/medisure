import { useEffect, useState } from 'react'
import { apiFetch, logout } from './api'

export default function ConsentGate({ children }) {
  const [consent, setConsent] = useState(null)
  const [agreed, setAgreed] = useState(false)
  const [error, setError] = useState('')

  async function request(options) {
    setError('')
    try {
      const response = await apiFetch('/consent', options)
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail)
      const latest = options ? await (await apiFetch('/consent')).json() : data
      setConsent(latest)
      setAgreed(false)
    } catch (err) {
      setError(err.message || 'Could not reach the API.')
    }
  }

  useEffect(() => {
    request()
  }, [])

  if (!consent) return <main>{error ? <p className="error">{error}</p> : <p>Loading…</p>}</main>

  if (consent.given) {
    return (
      <>
        {children}
        <main>
          {error && <p className="error">{error}</p>}
          <button type="button" onClick={() => request({ method: 'DELETE' })}>
            Withdraw consent
          </button>
        </main>
      </>
    )
  }

  return (
    <main>
      <h1>Your consent</h1>
      <ul>
        {consent.notice.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <label>
        <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} /> I am 18 or
        older, I have read this notice and I agree.
      </label>
      {error && <p className="error">{error}</p>}
      <p>
        <button
          type="button"
          disabled={!agreed}
          onClick={() =>
            request({
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ version: consent.version }),
            })
          }
        >
          Give consent
        </button>{' '}
        <button type="button" onClick={logout}>
          Log out
        </button>
      </p>
    </main>
  )
}

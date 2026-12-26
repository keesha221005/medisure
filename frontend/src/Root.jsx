import { useState } from 'react'
import { getToken, setToken } from './api'
import App from './App'
import ConsentGate from './ConsentGate'

export default function Root() {
  const [loggedIn, setLoggedIn] = useState(Boolean(getToken()))
  const [isNew, setIsNew] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')

  if (loggedIn) {
    return (
      <ConsentGate>
        <App />
      </ConsentGate>
    )
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setMessage('')
    try {
      const response = await fetch(
        isNew ? '/api/auth/register' : '/api/auth/login',
        isNew
          ? {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ email, password }),
            }
          : { method: 'POST', body: new URLSearchParams({ username: email, password }) },
      )
      const data = await response.json()
      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string' ? data.detail : 'Enter a valid email and a password of 10+ characters.',
        )
      }
      if (isNew) {
        setIsNew(false)
        setMessage('Account created. Log in now.')
      } else {
        setToken(data.access_token)
        setLoggedIn(true)
      }
    } catch (err) {
      setMessage(err.message)
    }
  }

  return (
    <main>
      <h1>MediSure AI</h1>
      <h2>{isNew ? 'Create account' : 'Log in'}</h2>
      <form onSubmit={handleSubmit}>
        <p>
          <label>
            Email <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
        </p>
        <p>
          <label>
            Password{' '}
            <input
              type="password"
              required
              minLength={isNew ? 10 : undefined}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
        </p>
        <button type="submit">{isNew ? 'Register' : 'Log in'}</button>{' '}
        <button type="button" onClick={() => { setIsNew(!isNew); setMessage('') }}>
          {isNew ? 'I have an account' : 'Create an account'}
        </button>
      </form>
      {message && <p>{message}</p>}
    </main>
  )
}

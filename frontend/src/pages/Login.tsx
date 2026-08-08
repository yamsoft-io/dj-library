import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { setAuthSession } from '../api/auth'
import { api } from '../api/client'

export default function Login() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [mode, setMode] = useState<'login' | 'register' | 'reset-request' | 'reset-confirm'>('login')
  const [message, setMessage] = useState<string | null>(null)

  const submit = useMutation({
    mutationFn: async () => {
      if (mode === 'reset-request') {
        const result = await api.requestPasswordReset(email)
        setMessage(result.sent ? 'If that email exists, a reset link was sent.' : 'Email not found.')
        return
      }
      if (mode === 'reset-confirm') {
        await api.confirmPasswordReset(resetToken, password)
        setMessage('Password updated. Sign in with your new password.')
        setMode('login')
        return
      }
      const result =
        mode === 'login'
          ? await api.login(email, password)
          : await api.register(email, password)
      setAuthSession({
        access_token: result.access_token,
        email: result.email,
        role: result.role,
        workspace_id: result.workspace_id,
      })
      navigate('/')
    },
    onError: (err: Error) => setMessage(err.message),
  })

  const googleOAuth = useMutation({
    mutationFn: async () => {
      const oauthId = `google-${email || 'demo-user'}`
      const result = await api.oauthLogin({
        provider: 'google',
        oauth_id: oauthId,
        email: email || 'demo@example.com',
      })
      setAuthSession({
        access_token: result.access_token,
        email: result.email,
        role: result.role,
        workspace_id: result.workspace_id,
      })
      navigate('/')
    },
    onError: (err: Error) => setMessage(err.message),
  })

  return (
    <div className="mx-auto max-w-md space-y-4 p-6">
      <h2 className="text-2xl font-semibold text-white">Account</h2>
      <p className="text-sm text-slate-400">
        Sign in to access your workspace and catalog.
      </p>
      <form
        className="space-y-3 rounded-lg border border-slate-700 bg-slate-900/50 p-4"
        onSubmit={(e) => {
          e.preventDefault()
          submit.mutate()
        }}
      >
        {mode !== 'reset-confirm' && (
          <input
            type="email"
            required
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white"
          />
        )}
        {mode === 'reset-confirm' && (
          <input
            type="text"
            required
            placeholder="Reset token from email"
            value={resetToken}
            onChange={(e) => setResetToken(e.target.value)}
            className="w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white"
          />
        )}
        {(mode === 'login' || mode === 'register' || mode === 'reset-confirm') && (
          <input
            type="password"
            required
            minLength={8}
            placeholder={mode === 'reset-confirm' ? 'New password' : 'Password'}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm text-white"
          />
        )}
        <div className="flex flex-wrap gap-2">
          <button
            type="submit"
            disabled={submit.isPending}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500"
          >
            {mode === 'login' && 'Sign in'}
            {mode === 'register' && 'Create account'}
            {mode === 'reset-request' && 'Send reset link'}
            {mode === 'reset-confirm' && 'Set new password'}
          </button>
          {mode === 'login' && (
            <>
              <button
                type="button"
                className="rounded-md border border-slate-600 px-4 py-2 text-sm"
                onClick={() => setMode('register')}
              >
                Register
              </button>
              <button
                type="button"
                className="text-sm text-slate-400 hover:text-white"
                onClick={() => setMode('reset-request')}
              >
                Forgot password?
              </button>
            </>
          )}
          {mode !== 'login' && (
            <button
              type="button"
              className="rounded-md border border-slate-600 px-4 py-2 text-sm"
              onClick={() => setMode('login')}
            >
              Back to login
            </button>
          )}
        </div>
      </form>

      {mode === 'login' && (
        <button
          type="button"
          disabled={googleOAuth.isPending}
          onClick={() => googleOAuth.mutate()}
          className="w-full rounded-md border border-slate-600 px-4 py-2 text-sm hover:bg-slate-800"
        >
          Continue with Google (demo OAuth)
        </button>
      )}

      {message && <p className="text-sm text-slate-300">{message}</p>}
      {mode === 'reset-request' && (
        <button
          type="button"
          className="text-xs text-blue-400"
          onClick={() => setMode('reset-confirm')}
        >
          Already have a reset token?
        </button>
      )}
    </div>
  )
}

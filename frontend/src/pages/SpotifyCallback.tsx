import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'

export const SPOTIFY_TOKENS_KEY = 'djlib_spotify_tokens'
export const SPOTIFY_OAUTH_STATE_KEY = 'spotify_oauth_state'

export function readStoredSpotifyTokens(): {
  access_token: string
  refresh_token?: string | null
} | null {
  const raw = sessionStorage.getItem(SPOTIFY_TOKENS_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as { access_token: string; refresh_token?: string | null }
  } catch {
    return null
  }
}

export default function SpotifyCallback() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const code = searchParams.get('code')
    const state = searchParams.get('state')
    const oauthError = searchParams.get('error')

    if (oauthError) {
      setError(`Spotify authorization failed: ${oauthError}`)
      return
    }
    if (!code) {
      setError('Missing authorization code from Spotify.')
      return
    }

    const storedState = sessionStorage.getItem(SPOTIFY_OAUTH_STATE_KEY)
    if (state && storedState && state !== storedState) {
      setError('OAuth state mismatch. Try connecting again.')
      return
    }

    api.spotifyCallback(code)
      .then((tokens) => {
        sessionStorage.setItem(SPOTIFY_TOKENS_KEY, JSON.stringify(tokens))
        sessionStorage.removeItem(SPOTIFY_OAUTH_STATE_KEY)
        navigate('/sources?spotify=connected', { replace: true })
      })
      .catch((err: Error) => setError(err.message))
  }, [navigate, searchParams])

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 p-6 text-slate-200">
      <div className="max-w-md rounded-lg border border-slate-700 bg-slate-900/80 p-6 text-center">
        {error ? (
          <>
            <p className="text-red-400">{error}</p>
            <Link
              to="/sources"
              className="mt-4 inline-block text-sm text-blue-400 hover:text-blue-300"
            >
              Back to Sources
            </Link>
          </>
        ) : (
          <p>Connecting Spotify…</p>
        )}
      </div>
    </div>
  )
}

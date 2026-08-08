import { getAccessToken } from '../api/auth'
import { readStoredSpotifyTokens } from '../pages/SpotifyCallback'

export type OnboardingStep = 'account' | 'spotify' | 'playlist' | 'importing' | 'done'

export function resolveOnboardingStep(): OnboardingStep {
  const token = getAccessToken()
  const spotify = readStoredSpotifyTokens()
  if (spotify?.refresh_token) return 'playlist'
  if (token) return 'spotify'
  return 'account'
}

export function isLoggedIn(): boolean {
  return Boolean(getAccessToken())
}

export function hasSpotifySession(): boolean {
  return Boolean(readStoredSpotifyTokens()?.refresh_token)
}

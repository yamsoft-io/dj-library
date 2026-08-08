import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import type { TransitionPairRequest, TransitionResult } from '../api/types'

export function useTransitionMap(pairs: TransitionPairRequest[]) {
  const key = pairs
    .map((p) => `${p.from_track_id}:${p.to_track_id}`)
    .sort()
    .join(',')

  return useQuery({
    queryKey: ['mix-transitions', key],
    queryFn: () => api.evaluateTransitions(pairs),
    enabled: pairs.length > 0,
    staleTime: 60 * 1000,
  })
}

export function transitionKey(fromId: number, toId: number) {
  return `${fromId}:${toId}`
}

export function transitionMapFromResults(
  results: TransitionResult[],
) {
  const map = new Map<
    string,
    { status: 'good' | 'warn' | 'unknown'; summary: string; pitch_adjust_percent: number | null }
  >()
  for (const row of results) {
    map.set(transitionKey(row.from_track_id, row.to_track_id), {
      status: row.status,
      summary: row.summary,
      pitch_adjust_percent: row.pitch_adjust_percent,
    })
  }
  return map
}

import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import type { MixGuideFeature, MixGuideStatus } from '../api/types'

export function useMixGuide() {
  return useQuery({
    queryKey: ['mix-guide'],
    queryFn: () => api.mixGuide(),
    staleTime: 5 * 60 * 1000,
  })
}

export function mixFeature(guide: { features: MixGuideFeature[] } | undefined, id: string) {
  return guide?.features.find((f) => f.id === id)
}

export function mixStatus(guide: { statuses: MixGuideStatus[] } | undefined, id: string) {
  return guide?.statuses.find((s) => s.id === id)
}

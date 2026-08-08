export function trackCamelot(track: {
  effective_key: string | null
  locations: { external_metadata?: Record<string, unknown> }[]
  user_metadata?: { key_override?: string | null } | null
}): string | null {
  if (track.user_metadata?.key_override) return track.user_metadata.key_override
  for (const loc of track.locations) {
    const camelot = loc.external_metadata?.camelot
    if (typeof camelot === 'string' && camelot) return camelot
  }
  return track.effective_key
}

export function trackEnergy(track: {
  locations: { external_metadata?: Record<string, unknown> }[]
  analyses: { energy: number | null }[]
}): number | null {
  for (const loc of track.locations) {
    const energy = loc.external_metadata?.spotify_energy ?? loc.external_metadata?.energy
    if (energy != null) {
      const value = Number(energy)
      return value > 1 ? value / 100 : value
    }
  }
  const latest = track.analyses[track.analyses.length - 1]
  return latest?.energy ?? null
}

const CAMELOT_PATTERN = /^(\d{1,2})([AB])$/i

function compatibleCamelotCodes(code: string): Set<string> {
  const match = code.trim().toUpperCase().match(CAMELOT_PATTERN)
  if (!match) return new Set()
  const number = parseInt(match[1], 10)
  const letter = match[2]
  const other = letter === 'A' ? 'B' : 'A'
  const prev = number === 1 ? 12 : number - 1
  const next = number === 12 ? 1 : number + 1
  return new Set([
    `${number}${letter}`,
    `${number}${other}`,
    `${prev}${letter}`,
    `${next}${letter}`,
  ])
}

export function keysCompatible(a: string | null, b: string | null): boolean {
  if (!a || !b) return true
  return compatibleCamelotCodes(a).has(b.toUpperCase())
}

export function bpmCompatible(a: number | null, b: number | null, tolerance = 6): boolean {
  if (a == null || b == null || a <= 0 || b <= 0) return true
  return (Math.abs(a - b) / a) * 100 <= tolerance
}

export function transitionQuality(
  from: { effective_bpm: number | null; effective_key: string | null; locations: { external_metadata?: Record<string, unknown> }[]; analyses: { energy: number | null }[]; user_metadata?: { key_override?: string | null } | null },
  to: typeof from,
): 'good' | 'warn' | 'unknown' {
  const keyOk = keysCompatible(trackCamelot(from), trackCamelot(to))
  const bpmOk = bpmCompatible(from.effective_bpm, to.effective_bpm)
  if (keyOk && bpmOk) return 'good'
  if (!from.effective_bpm && !trackCamelot(from)) return 'unknown'
  return 'warn'
}

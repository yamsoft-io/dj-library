import type { EnergyArcResponse } from '../api/types'
import { trackEnergy } from '../utils/mix'

const SECTION_COLORS: Record<string, string> = {
  'warm-up': 'bg-blue-600/70',
  'build': 'bg-violet-600/70',
  peak: 'bg-fuchsia-600/70',
  'cool-down': 'bg-slate-500/70',
}

export default function EnergyArc({
  arc,
  onBalance,
  balancing,
}: {
  arc: EnergyArcResponse
  onBalance?: () => void
  balancing?: boolean
}) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-slate-500">Energy arc · BPM timeline</p>
        {onBalance && (
          <button
            type="button"
            disabled={balancing}
            onClick={onBalance}
            className="rounded border border-violet-700 px-2 py-1 text-xs text-violet-300 hover:bg-violet-950/50 disabled:opacity-50"
          >
            {balancing ? 'Arranging…' : 'Arrange by energy'}
          </button>
        )}
      </div>
      <div className="flex h-16 items-end gap-0.5">
        {arc.points.map((point) => {
          const energy = point.energy ?? 0.3
          const height = `${Math.round(energy * 100)}%`
          const color = SECTION_COLORS[point.section] ?? 'bg-violet-600/70'
          return (
            <div
              key={point.track_id}
              className={`flex-1 rounded-t ${color}`}
              style={{ height }}
              title={`${point.title} · ${point.section} · ${point.bpm?.toFixed(0) ?? '—'} BPM`}
            />
          )
        })}
      </div>
      <div className="flex flex-wrap gap-2">
        {arc.sections.map((section) => (
          <span
            key={`${section.label}-${section.from_position}`}
            className="rounded-full border border-slate-700 px-2 py-0.5 text-xs text-slate-400"
          >
            {section.label} ({section.from_position + 1}–{section.to_position + 1})
          </span>
        ))}
      </div>
    </div>
  )
}

export function EnergyArcFromTracks({
  tracks,
}: {
  tracks: {
    id: number
    title: string
    effective_bpm: number | null
    locations: { external_metadata?: Record<string, unknown> }[]
    analyses: { energy: number | null }[]
  }[]
}) {
  const points = tracks.map((track, index) => ({
    track_id: track.id,
    position: index,
    title: track.title,
    bpm: track.effective_bpm,
    energy: trackEnergy(track),
    camelot: null,
    section: 'build',
  }))
  return (
    <EnergyArc
      arc={{
        playlist_id: 0,
        points,
        sections: [],
      }}
    />
  )
}

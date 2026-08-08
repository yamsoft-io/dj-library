import type { DragEvent } from 'react'
import { Link } from 'react-router-dom'
import type { TrackResponse, MixGuideResponse } from '../api/types'
import { trackPreviewUrl, trackSpotifyUrl } from '../api/client'
import { mixStatusDisplay } from './MixGuidePanel'
import { formatDuration } from '../utils/format'
import { trackCamelot } from '../utils/mix'

function InlinePreview({ track }: { track: TrackResponse }) {
  const previewUrl = trackPreviewUrl(track)
  const spotifyUrl = trackSpotifyUrl(track)

  if (previewUrl) {
    return (
      <audio controls preload="none" className="h-7 w-[7.5rem] shrink-0">
        <source src={previewUrl} type="audio/mpeg" />
      </audio>
    )
  }

  if (spotifyUrl) {
    return (
      <a
        href={spotifyUrl}
        target="_blank"
        rel="noreferrer"
        className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded border border-slate-600 text-[10px] text-emerald-300 hover:bg-slate-800"
        title="Open in Spotify"
      >
        ↗
      </a>
    )
  }

  return <span className="text-xs text-slate-600">—</span>
}

type MixQuality = 'good' | 'warn' | 'unknown' | null

const ROW_GRID =
  'grid grid-cols-[minmax(0,1fr)_2.75rem_2.75rem_2.5rem_3.25rem_5.5rem_3.5rem] items-center gap-x-2'

export function SetTrackListHeader({
  variant = 'library',
  guide,
}: {
  variant?: 'library' | 'set'
  guide?: MixGuideResponse
}) {
  const mixLabel = guide?.features.find((f) => f.id === 'transition')?.title ?? 'Mix'
  return (
    <div
      className={`${ROW_GRID} border-b border-slate-700/80 px-4 py-2 text-[10px] font-medium uppercase tracking-wide text-slate-500`}
    >
      <span>Track</span>
      <span className="text-right">BPM</span>
      <span className="text-right">Key</span>
      <span className="text-right">Time</span>
      <span className="text-center" title={guide?.features.find((f) => f.id === 'transition')?.description}>
        {mixLabel}
      </span>
      <span className="text-center">Preview</span>
      <span className="text-center">{variant === 'library' ? 'Add' : ' '}</span>
    </div>
  )
}

export function SetTrackListRow({
  track,
  index,
  quality,
  transitionSummary,
  pitchAdjustPercent,
  guide,
  notes,
  onNotesChange,
  inSet,
  adding,
  onAdd,
  onRemove,
  variant = 'library',
  linkTitle = true,
  draggable = false,
  onDragStart,
  onDragOver,
  onDrop,
  dimmed = false,
  isAnchor = false,
  onSetAnchor,
}: {
  track: TrackResponse
  index?: number
  quality?: MixQuality
  transitionSummary?: string
  pitchAdjustPercent?: number | null
  guide?: MixGuideResponse
  notes?: string | null
  onNotesChange?: (notes: string) => void
  inSet?: boolean
  adding?: boolean
  onAdd?: () => void
  onRemove?: () => void
  variant?: 'library' | 'set'
  linkTitle?: boolean
  draggable?: boolean
  onDragStart?: () => void
  onDragOver?: (e: DragEvent) => void
  onDrop?: () => void
  dimmed?: boolean
  isAnchor?: boolean
  onSetAnchor?: () => void
}) {
  const key = trackCamelot(track) ?? track.effective_key ?? '—'
  const bpm = track.effective_bpm != null ? track.effective_bpm.toFixed(0) : '—'
  const statusDisplay = mixStatusDisplay(guide, quality)
  const mixTitle = [statusDisplay.description, transitionSummary].filter(Boolean).join(' — ')
  const pitchHint =
    pitchAdjustPercent != null && quality === 'warn'
      ? `${pitchAdjustPercent > 0 ? '+' : ''}${pitchAdjustPercent.toFixed(1)}% pitch`
      : null

  return (
    <div>
    <div
      className={`${ROW_GRID} border-b border-slate-800/80 px-4 py-2.5 hover:bg-slate-800/40 ${
        dimmed ? 'opacity-50' : ''
      } ${inSet ? 'bg-slate-800/25' : ''} ${
        isAnchor ? 'border-l-2 border-l-violet-500 bg-violet-950/20' : ''
      }`}
      draggable={draggable}
      onDragStart={onDragStart}
      onDragOver={onDragOver}
      onDrop={onDrop}
    >
      <div className="flex min-w-0 items-start gap-1.5">
        {variant === 'set' && onSetAnchor && (
          <button
            type="button"
            onClick={onSetAnchor}
            title={
              isAnchor
                ? 'Anchor for suggestions (wheel, Dig next track, harmonic filter)'
                : 'Set as anchor for suggestions'
            }
            className={`mt-0.5 shrink-0 text-sm ${
              isAnchor ? 'text-violet-400' : 'text-slate-600 hover:text-violet-400'
            }`}
            aria-label={isAnchor ? 'Anchor track' : 'Set anchor track'}
            aria-pressed={isAnchor}
          >
            ⚓
          </button>
        )}
        {index != null && (
          <span className="mt-0.5 w-4 shrink-0 cursor-grab text-xs text-slate-500">{index}</span>
        )}
        <div className="min-w-0">
          {linkTitle ? (
            <Link
              to={`/tracks/${track.id}`}
              className="block truncate text-sm font-medium text-blue-400 hover:text-blue-300"
            >
              {track.title}
            </Link>
          ) : (
            <p className="truncate text-sm font-medium text-white">
              {track.title}
              {isAnchor && (
                <span className="ml-2 text-[10px] font-normal text-violet-400">anchor</span>
              )}
            </p>
          )}
          <p className="truncate text-xs text-slate-400">{track.artist ?? 'Unknown artist'}</p>
        </div>
      </div>

      <span className="text-right text-xs tabular-nums text-slate-300">{bpm}</span>
      <span className="truncate text-right text-xs tabular-nums text-slate-300" title={key}>
        {key}
      </span>
      <span className="text-right text-xs tabular-nums text-slate-400">
        {formatDuration(track.duration_seconds)}
      </span>

      <span className="text-center text-xs" title={mixTitle || undefined}>
        <span className="block">
          {quality != null ? (
            <span className={quality === 'good' ? 'text-emerald-400' : quality === 'warn' ? 'text-amber-400' : 'text-slate-600'}>
              {statusDisplay.symbol}
            </span>
          ) : (
            <span className="text-slate-600">{statusDisplay.symbol}</span>
          )}
        </span>
        {pitchHint && <span className="block text-[9px] text-amber-300/90">{pitchHint}</span>}
      </span>

      <div className="flex justify-center">
        <InlinePreview track={track} />
      </div>

      <div className="flex justify-center">
        {variant === 'library' && onAdd ? (
          <button
            type="button"
            disabled={inSet || adding}
            onClick={onAdd}
            className="rounded-md bg-blue-600 px-2 py-1 text-[11px] font-medium hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {inSet ? 'Added' : adding ? '…' : 'Add'}
          </button>
        ) : onRemove ? (
          <button
            type="button"
            onClick={onRemove}
            className="text-[11px] text-red-400 hover:text-red-300"
          >
            Remove
          </button>
        ) : null}
      </div>
    </div>
    {variant === 'set' && onNotesChange && (
      <div className="border-b border-slate-800/80 px-4 pb-2">
        <input
          type="text"
          placeholder="Transition notes (mix out point, FX, etc.)"
          defaultValue={notes ?? ''}
          onBlur={(e) => onNotesChange(e.target.value)}
          className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-300"
        />
      </div>
    )}
    </div>
  )
}

import { useState } from 'react'
import type { TrackResponse } from '../api/types'
import { trackPreviewUrl, trackSpotifyId, trackSpotifyUrl } from '../api/client'

export default function TrackPlayer({
  track,
  compact = false,
}: {
  track: TrackResponse
  compact?: boolean
}) {
  const previewUrl = trackPreviewUrl(track)
  const spotifyId = trackSpotifyId(track)
  const spotifyUrl = trackSpotifyUrl(track)
  const [showEmbed, setShowEmbed] = useState(false)

  if (previewUrl) {
    return (
      <audio controls preload="none" className={compact ? 'h-8 max-w-[200px]' : 'h-9 w-full max-w-md'}>
        <source src={previewUrl} type="audio/mpeg" />
      </audio>
    )
  }

  if (!spotifyId) {
    return <span className="text-xs text-slate-500">No preview</span>
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setShowEmbed((v) => !v)}
          className="rounded border border-slate-600 px-2 py-1 text-xs text-emerald-300 hover:bg-slate-800"
        >
          {showEmbed ? 'Hide player' : '▶ Play sample'}
        </button>
        {spotifyUrl && (
          <a
            href={spotifyUrl}
            target="_blank"
            rel="noreferrer"
            className="text-xs text-blue-400 hover:text-blue-300"
          >
            Open in Spotify
          </a>
        )}
      </div>
      {showEmbed && (
        <iframe
          title={`Spotify preview for ${track.title}`}
          src={`https://open.spotify.com/embed/track/${spotifyId}?utm_source=generator`}
          width={compact ? '250' : '100%'}
          height="152"
          allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture"
          loading="lazy"
          className="rounded-md border border-slate-700 bg-black"
        />
      )}
      {!showEmbed && (
        <p className="text-xs text-slate-500">
          Spotify dev apps often omit 30s preview URLs — use the embedded player for a sample.
        </p>
      )}
    </div>
  )
}

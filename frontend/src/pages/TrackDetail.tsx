import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { api, trackSpotifyMeta, trackAnalysisStatus } from '../api/client'
import TrackPlayer from '../components/TrackPlayer'
import { useWorkspaceRole } from '../hooks/useWorkspaceRole'

export default function TrackDetail() {
  const { canEdit } = useWorkspaceRole()
  const { id } = useParams<{ id: string }>()
  const trackId = Number(id)
  const queryClient = useQueryClient()

  const track = useQuery({
    queryKey: ['track', trackId],
    queryFn: () => api.getTrack(trackId),
    enabled: !Number.isNaN(trackId),
  })
  const playlists = useQuery({ queryKey: ['playlists'], queryFn: api.listPlaylists })
  const compatible = useQuery({
    queryKey: ['compatible', trackId],
    queryFn: () => api.getCompatibleTracks(trackId),
    enabled: !Number.isNaN(trackId) && trackId > 0,
    retry: false,
  })

  const addToSet = useMutation({
    mutationFn: (playlistId: number) => api.addTrackToPlaylist(playlistId, trackId),
  })

  const analyzeTrack = useMutation({
    mutationFn: () => api.analyzeTrack(trackId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['track', trackId] })
      queryClient.invalidateQueries({ queryKey: ['tracks'] })
    },
  })

  const [rating, setRating] = useState<string>('')
  const [bpmOverride, setBpmOverride] = useState<string>('')
  const [keyOverride, setKeyOverride] = useState<string>('')
  const [energyOverride, setEnergyOverride] = useState<string>('')
  const [tags, setTags] = useState<string>('')
  const [notes, setNotes] = useState<string>('')

  useEffect(() => {
    if (track.data?.user_metadata) {
      const m = track.data.user_metadata
      setRating(m.rating != null ? String(m.rating) : '')
      setBpmOverride(m.bpm_override != null ? String(m.bpm_override) : '')
      setKeyOverride(m.key_override ?? '')
      setEnergyOverride(m.energy_override != null ? String(m.energy_override) : '')
      setTags(m.tags?.join(', ') ?? '')
      setNotes(m.notes ?? '')
    }
  }, [track.data])

  const saveMetadata = useMutation({
    mutationFn: () =>
      api.patchTrackMetadata(trackId, {
        rating: rating ? Number(rating) : null,
        bpm_override: bpmOverride ? Number(bpmOverride) : null,
        key_override: keyOverride || null,
        energy_override: energyOverride ? Number(energyOverride) : null,
        tags: tags
          ? tags.split(',').map((t) => t.trim()).filter(Boolean)
          : [],
        notes: notes || null,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['track', trackId] })
      queryClient.invalidateQueries({ queryKey: ['tracks'] })
    },
  })

  if (track.isLoading) return <p className="text-slate-400">Loading track…</p>
  if (track.error) return <p className="text-red-400">{(track.error as Error).message}</p>
  if (!track.data) return null

  const t = track.data
  const spotifyMeta = trackSpotifyMeta(t)
  const analysisStatus = trackAnalysisStatus(t)

  return (
    <div className="space-y-6">
      <div>
        <Link to="/tracks" className="text-sm text-blue-400 hover:text-blue-300">← Back to tracks</Link>
        <h2 className="mt-2 text-2xl font-semibold text-white">{t.title}</h2>
        <p className="text-slate-400">
          {t.artist ?? 'Unknown artist'}
          {t.album && ` · ${t.album}`}
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <TrackPlayer track={t} />
          <button
            type="button"
            onClick={() => analyzeTrack.mutate()}
            disabled={analyzeTrack.isPending}
            className="rounded border border-slate-600 px-3 py-1.5 text-sm text-slate-200 hover:bg-slate-800 disabled:opacity-50"
          >
            {analyzeTrack.isPending ? 'Analyzing…' : 'Analyze (free / local)'}
          </button>
        </div>
        {playlists.data && playlists.data.length > 0 && (
          <div className="mt-3">
            <select
              className="rounded border border-slate-600 bg-slate-900 px-3 py-2 text-sm"
              defaultValue=""
              onChange={(e) => {
                const pid = Number(e.target.value)
                if (pid) addToSet.mutate(pid)
                e.target.value = ''
              }}
            >
              <option value="">Add to set…</option>
              {playlists.data.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>
        )}
      </div>

      {Object.keys(spotifyMeta).length > 0 && (
        <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
          <h3 className="mb-3 font-medium text-white">Spotify metadata</h3>
          <dl className="grid gap-2 text-sm sm:grid-cols-2 lg:grid-cols-3">
            {spotifyMeta.popularity != null && (
              <MetaItem label="Popularity" value={String(spotifyMeta.popularity)} />
            )}
            {spotifyMeta.camelot != null && (
              <MetaItem label="Camelot" value={String(spotifyMeta.camelot)} />
            )}
            {spotifyMeta.key_name != null && (
              <MetaItem label="Key (Spotify)" value={String(spotifyMeta.key_name)} />
            )}
            {spotifyMeta.danceability != null && (
              <MetaItem label="Danceability" value={Number(spotifyMeta.danceability).toFixed(2)} />
            )}
            {spotifyMeta.valence != null && (
              <MetaItem label="Valence" value={Number(spotifyMeta.valence).toFixed(2)} />
            )}
            {spotifyMeta.spotify_energy != null && (
              <MetaItem label="Energy (Spotify)" value={Number(spotifyMeta.spotify_energy).toFixed(2)} />
            )}
            {spotifyMeta.spotify_tempo != null && (
              <MetaItem label="Tempo (Spotify)" value={Number(spotifyMeta.spotify_tempo).toFixed(1)} />
            )}
            {spotifyMeta.release_date != null && (
              <MetaItem label="Release" value={String(spotifyMeta.release_date)} />
            )}
            {spotifyMeta.isrc != null && (
              <MetaItem label="ISRC" value={String(spotifyMeta.isrc)} />
            )}
          </dl>
          {!spotifyMeta.spotify_tempo && !spotifyMeta.camelot && !spotifyMeta.track_analysis && (
            <p className="mt-2 text-xs text-slate-500">
              BPM/key/energy need a RapidAPI track-analysis subscription (Music Metrics or SoundNet)
              or local file analysis. Re-import with analyze enabled after adding{' '}
              <code className="text-slate-400">DJLIB_SOUNDNET_RAPIDAPI_KEY</code> to .env.
            </p>
          )}
          {spotifyMeta.track_analysis === true && (
            <p className="mt-2 text-xs text-emerald-500">
              Analysis from RapidAPI ({String(spotifyMeta.analysis_provider ?? 'track analysis')}).
            </p>
          )}
        </section>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <InfoCard label="BPM" value={t.effective_bpm?.toFixed(1) ?? '—'} />
        <InfoCard label="Key" value={t.effective_key ?? '—'} />
        <InfoCard label="Genre" value={t.genre ?? '—'} />
        <InfoCard
          label="Duration"
          value={
            t.duration_seconds != null
              ? `${Math.floor(t.duration_seconds / 60)}:${String(Math.floor(t.duration_seconds % 60)).padStart(2, '0')}`
              : '—'
          }
        />
      </div>

          {analysisStatus.status === 'failed' && (
        <div className="rounded-lg border border-orange-800/60 bg-orange-950/30 px-4 py-3 text-sm text-orange-200">
          Track analysis failed
          {analysisStatus.error && `: ${analysisStatus.error}`}
          {analysisStatus.statusCode != null && ` (HTTP ${analysisStatus.statusCode})`}
          . Try &quot;Analyze (free / local)&quot; or add BPM/key manually below.
        </div>
      )}
      {analysisStatus.status === 'missing' && (
        <div className="rounded-lg border border-slate-700 bg-slate-900/50 px-4 py-3 text-sm text-slate-400">
          No BPM/key yet — re-import with analyze enabled to fetch from RapidAPI.
        </div>
      )}

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-3 font-medium text-white">Locations</h3>
        {t.locations.length === 0 ? (
          <p className="text-slate-400 text-sm">No locations recorded</p>
        ) : (
          <ul className="space-y-2 text-sm">
            {t.locations.map((loc) => (
              <li key={loc.id ?? loc.uri} className="rounded bg-slate-800/50 px-3 py-2">
                <span className={loc.available ? 'text-emerald-300' : 'text-red-300'}>
                  {loc.available ? '●' : '○'}
                </span>
                <span className="ml-2 text-slate-300">{loc.uri}</span>
                <span className="ml-2 text-slate-500">(source {loc.source_id})</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      {t.analyses.length > 0 && (
        <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
          <h3 className="mb-3 font-medium text-white">Analysis</h3>
          <ul className="space-y-2 text-sm text-slate-300">
            {t.analyses.map((a) => (
              <li key={a.id ?? a.pipeline} className="rounded bg-slate-800/50 px-3 py-2">
                <strong className="text-white">{a.pipeline}</strong> v{a.pipeline_version}
                {a.bpm != null && ` · BPM ${a.bpm.toFixed(1)}`}
                {a.musical_key && ` · Key ${a.musical_key}`}
                {a.energy != null && ` · Energy ${a.energy.toFixed(2)}`}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-3 font-medium text-white">User metadata</h3>
        <form
          className="grid gap-4 sm:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault()
            if (!canEdit) return
            saveMetadata.mutate()
          }}
        >
          <fieldset disabled={!canEdit} className="contents">
          <label className="block text-sm">
            <span className="text-slate-400">Rating (0–5)</span>
            <input
              type="number"
              min={0}
              max={5}
              value={rating}
              onChange={(e) => setRating(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            />
          </label>
          <label className="block text-sm">
            <span className="text-slate-400">BPM override</span>
            <input
              type="number"
              step="0.1"
              value={bpmOverride}
              onChange={(e) => setBpmOverride(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            />
          </label>
          <label className="block text-sm">
            <span className="text-slate-400">Key override</span>
            <input
              type="text"
              placeholder="e.g. 8A"
              value={keyOverride}
              onChange={(e) => setKeyOverride(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            />
          </label>
          <label className="block text-sm">
            <span className="text-slate-400">Energy override</span>
            <input
              type="number"
              step="0.01"
              min={0}
              max={1}
              value={energyOverride}
              onChange={(e) => setEnergyOverride(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            />
          </label>
          <label className="block text-sm sm:col-span-2">
            <span className="text-slate-400">Tags (comma-separated)</span>
            <input
              type="text"
              value={tags}
              onChange={(e) => setTags(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            />
          </label>
          <label className="block text-sm sm:col-span-2">
            <span className="text-slate-400">Notes</span>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            />
          </label>
          </fieldset>
          <div className="sm:col-span-2">
            <button
              type="submit"
              disabled={!canEdit || saveMetadata.isPending}
              className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
            >
              {saveMetadata.isPending ? 'Saving…' : 'Save metadata'}
            </button>
            {saveMetadata.error && (
              <p className="mt-2 text-sm text-red-400">{(saveMetadata.error as Error).message}</p>
            )}
            {saveMetadata.isSuccess && (
              <p className="mt-2 text-sm text-emerald-400">Saved</p>
            )}
          </div>
        </form>
      </section>

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-3 font-medium text-white">Mixes well with</h3>
        {compatible.isLoading && <p className="text-sm text-slate-400">Finding compatible tracks…</p>}
        {compatible.error && (
          <p className="text-sm text-slate-400">{(compatible.error as Error).message}</p>
        )}
        {compatible.data && compatible.data.length === 0 && (
          <p className="text-sm text-slate-400">No compatible tracks found in your library.</p>
        )}
        <ul className="space-y-2">
          {(compatible.data ?? []).map((ct) => (
            <li key={ct.id} className="flex items-center justify-between text-sm">
              <Link to={`/tracks/${ct.id}`} className="text-blue-400 hover:text-blue-300">
                {ct.title} — {ct.artist ?? 'Unknown'}
              </Link>
              <span className="text-slate-500">
                {ct.effective_bpm?.toFixed(0) ?? '—'} BPM · {ct.effective_key ?? '—'}
              </span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

function InfoCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-slate-700 bg-slate-900/50 p-3">
      <p className="text-xs text-slate-400">{label}</p>
      <p className="text-lg font-medium text-white">{value}</p>
    </div>
  )
}

function MetaItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded bg-slate-800/50 px-3 py-2">
      <dt className="text-xs text-slate-400">{label}</dt>
      <dd className="text-slate-200">{value}</dd>
    </div>
  )
}

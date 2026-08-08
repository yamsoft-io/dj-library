import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import type { SourceKind } from '../api/types'
import {
  readStoredSpotifyTokens,
  SPOTIFY_OAUTH_STATE_KEY,
  SPOTIFY_TOKENS_KEY,
} from './SpotifyCallback'
import { useWorkspaceRole } from '../hooks/useWorkspaceRole'

const SOURCE_KINDS: SourceKind[] = [
  'local_folder',
  'csv_manifest',
  'm3u_playlist',
  'rekordbox_xml',
  'itunes_xml',
  'spotify_playlist',
  'spotify_liked',
]

function isSpotifyKind(kind: SourceKind): boolean {
  return kind === 'spotify_playlist' || kind === 'spotify_liked'
}

const BEATPORT_CSV_TEMPLATE = `beatport_id,title,artist,bpm,musical_key,genre,isrc,purchase_date
12345678,Track Name,Artist Name,128,4A,Techno,USXXX1234567,2025-01-15
`

export default function Sources() {
  const { canEdit } = useWorkspaceRole()
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const sources = useQuery({ queryKey: ['sources'], queryFn: api.listSources })
  const adapters = useQuery({ queryKey: ['adapters'], queryFn: api.adapters })
  const spotifyStatus = useQuery({ queryKey: ['spotify-status'], queryFn: api.spotifyStatus })

  const [name, setName] = useState('')
  const [kind, setKind] = useState<SourceKind>('local_folder')
  const [location, setLocation] = useState('')
  const [recursive, setRecursive] = useState(true)
  const [autoSync, setAutoSync] = useState(true)
  const [spotifyAccessToken, setSpotifyAccessToken] = useState('')
  const [spotifyRefreshToken, setSpotifyRefreshToken] = useState('')
  const [spotifyConnected, setSpotifyConnected] = useState(false)
  const [importMessage, setImportMessage] = useState<string | null>(null)

  useEffect(() => {
    const tokens = readStoredSpotifyTokens()
    if (tokens?.access_token) {
      setSpotifyAccessToken(tokens.access_token)
      setSpotifyRefreshToken(tokens.refresh_token || '')
      setSpotifyConnected(true)
      setKind('spotify_playlist')
    }
  }, [])

  useEffect(() => {
    if (searchParams.get('spotify') === 'connected') {
      const tokens = readStoredSpotifyTokens()
      if (tokens?.access_token) {
        setSpotifyAccessToken(tokens.access_token)
        setSpotifyRefreshToken(tokens.refresh_token || '')
        setSpotifyConnected(true)
        setKind('spotify_playlist')
      }
      searchParams.delete('spotify')
      setSearchParams(searchParams, { replace: true })
    }
  }, [searchParams, setSearchParams])

  useEffect(() => {
    if (kind === 'spotify_liked') {
      setLocation('liked')
      if (!name.trim()) {
        setName('Spotify Liked Songs')
      }
    }
  }, [kind, name])

  const spotifyConnect = useMutation({
    mutationFn: async () => {
      const { url, state } = await api.spotifyAuthUrl()
      sessionStorage.setItem(SPOTIFY_OAUTH_STATE_KEY, state)
      window.location.href = url
    },
  })

  const spotifyDisconnect = () => {
    sessionStorage.removeItem(SPOTIFY_TOKENS_KEY)
    sessionStorage.removeItem(SPOTIFY_OAUTH_STATE_KEY)
    setSpotifyAccessToken('')
    setSpotifyRefreshToken('')
    setSpotifyConnected(false)
    setLocation('')
  }

  const mySpotifyPlaylists = useQuery({
    queryKey: ['spotify-playlists', spotifyRefreshToken],
    queryFn: () => api.spotifyPlaylists(spotifyRefreshToken),
    enabled: spotifyConnected && Boolean(spotifyRefreshToken),
  })

  const createSource = useMutation({
    mutationFn: () =>
      api.createSource({
        name,
        kind,
        location,
        config:
          kind === 'local_folder'
            ? { recursive }
            : isSpotifyKind(kind)
              ? {
                  access_token: spotifyAccessToken,
                  refresh_token: spotifyRefreshToken || undefined,
                  auto_sync: autoSync,
                }
              : {},
        enabled: true,
      }),
    onSuccess: async (source) => {
      queryClient.invalidateQueries({ queryKey: ['sources'] })
      setName('')
      setLocation('')
      setImportMessage(null)
      if (isSpotifyKind(source.kind)) {
        try {
          const job = await api.createImportJob({
            source_id: source.id,
            analyze: true,
            run_sync: true,
          })
          queryClient.invalidateQueries({ queryKey: ['tracks'] })
          queryClient.invalidateQueries({ queryKey: ['import-jobs'] })
          if (job.status === 'completed' || job.status === 'completed_with_errors') {
            setImportMessage(
              `Imported ${job.inserted + job.updated + job.linked} tracks from Spotify ` +
                `(${job.discovered} discovered, ${job.failed} failed).`,
            )
          } else if (job.status === 'failed') {
            setImportMessage(
              job.errors.length > 0 ? job.errors.join('; ') : 'Spotify import failed.',
            )
          }
        } catch (err) {
          setImportMessage((err as Error).message)
        }
      }
    },
  })

  const importSpotifySource = useMutation({
    mutationFn: (sourceId: number) =>
      api.createImportJob({ source_id: sourceId, analyze: true, run_sync: true }),
    onSuccess: (job) => {
      queryClient.invalidateQueries({ queryKey: ['tracks'] })
      queryClient.invalidateQueries({ queryKey: ['import-jobs'] })
      if (job.status === 'failed') {
        setImportMessage(job.errors.length > 0 ? job.errors.join('; ') : 'Spotify import failed.')
      } else {
        setImportMessage(
          `Imported ${job.inserted + job.updated + job.linked} tracks ` +
            `(${job.discovered} discovered, ${job.failed} failed).`,
        )
      }
    },
    onError: (err) => setImportMessage((err as Error).message),
  })

  const toggleSource = useMutation({
    mutationFn: ({ id, enabled }: { id: number; enabled: boolean }) =>
      api.patchSource(id, { enabled }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sources'] }),
  })

  const toggleAutoSync = useMutation({
    mutationFn: ({ id, config }: { id: number; config: Record<string, unknown> }) =>
      api.patchSource(id, { config }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sources'] }),
  })

  const spotifyConfigured = spotifyStatus.data?.configured ?? false

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Sources</h2>
        <p className="text-slate-400">
          Register folders, manifests, playlists, library exports, or connect streaming services
        </p>
      </div>

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-2 font-medium text-white">Desktop companion (local analysis)</h3>
        <p className="mb-3 text-sm text-slate-400">
          For on-device BPM/key analysis, install the desktop companion. It scans folders on your
          machine and syncs metadata to your cloud catalog without uploading audio files.
        </p>
        <div className="space-y-2 text-sm text-slate-300">
          <p>
            CLI (available now):{' '}
            <code className="text-slate-200">
              djlib agent sync --folder /path/to/music --token &lt;jwt&gt;
            </code>
          </p>
          <p className="text-slate-500">
            Electron app packaging lives in <code className="text-slate-400">desktop/</code> for
            downloadable builds.
          </p>
        </div>
      </section>

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-2 font-medium text-white">Upload rekordbox XML</h3>
        <p className="mb-3 text-sm text-slate-400">
          Export your collection from rekordbox, upload here, then import to enrich BPM/key metadata.
        </p>
        <input
          type="file"
          accept=".xml,text/xml"
          onChange={async (e) => {
            const file = e.target.files?.[0]
            if (!file) return
            setImportMessage(null)
            try {
              const source = await api.uploadRekordboxXml(file, file.name.replace(/\.xml$/i, ''))
              const job = await api.createImportJob({ source_id: source.id, analyze: true, run_sync: true })
              queryClient.invalidateQueries({ queryKey: ['sources'] })
              setImportMessage(`Uploaded and imported ${job.discovered} tracks from rekordbox XML.`)
            } catch (err) {
              setImportMessage((err as Error).message)
            }
            e.target.value = ''
          }}
          className="text-sm text-slate-300"
        />
      </section>

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-2 font-medium text-white">Upload iTunes / Music library XML</h3>
        <p className="mb-3 text-sm text-slate-400">
          In the Music app: File → Library → Export Library… then upload the generated Library.xml.
        </p>
        <input
          type="file"
          accept=".xml,text/xml"
          onChange={async (e) => {
            const file = e.target.files?.[0]
            if (!file) return
            setImportMessage(null)
            try {
              const source = await api.uploadItunesXml(file, file.name.replace(/\.xml$/i, ''))
              const job = await api.createImportJob({ source_id: source.id, analyze: true, run_sync: true })
              queryClient.invalidateQueries({ queryKey: ['sources'] })
              setImportMessage(`Uploaded and imported ${job.discovered} tracks from iTunes XML.`)
            } catch (err) {
              setImportMessage((err as Error).message)
            }
            e.target.value = ''
          }}
          className="text-sm text-slate-300"
        />
      </section>

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-2 font-medium text-white">Import Beatport purchases (CSV)</h3>
        <p className="mb-3 text-sm text-slate-400">
          Upload a CSV manifest with Beatport track metadata. Audio stays on your machine; only
          catalog metadata is stored in the cloud.
        </p>
        <button
          type="button"
          className="mb-3 rounded-md border border-slate-600 px-3 py-2 text-sm text-slate-200 hover:bg-slate-800"
          onClick={() => {
            const blob = new Blob([BEATPORT_CSV_TEMPLATE], { type: 'text/csv' })
            const url = URL.createObjectURL(blob)
            const link = document.createElement('a')
            link.href = url
            link.download = 'beatport-import-template.csv'
            link.click()
            URL.revokeObjectURL(url)
          }}
        >
          Download CSV template
        </button>
        <input
          type="file"
          accept=".csv,text/csv"
          onChange={async (e) => {
            const file = e.target.files?.[0]
            if (!file) return
            setImportMessage(null)
            try {
              const source = await api.uploadCsvManifest(file, file.name.replace(/\.csv$/i, ''))
              const job = await api.createImportJob({ source_id: source.id, analyze: true, run_sync: true })
              queryClient.invalidateQueries({ queryKey: ['sources'] })
              queryClient.invalidateQueries({ queryKey: ['tracks'] })
              setImportMessage(`Imported ${job.discovered} tracks from Beatport CSV.`)
            } catch (err) {
              setImportMessage((err as Error).message)
            }
            e.target.value = ''
          }}
          className="text-sm text-slate-300"
        />
      </section>

      {canEdit && (
      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
        <h3 className="mb-4 font-medium text-white">Add source</h3>
        <form
          className="grid gap-4 sm:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault()
            createSource.mutate()
          }}
        >
          <label className="block text-sm">
            <span className="text-slate-400">Name</span>
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            />
          </label>
          <label className="block text-sm">
            <span className="text-slate-400">Kind</span>
            <select
              value={kind}
              onChange={(e) => setKind(e.target.value as SourceKind)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            >
              {(adapters.data?.sources ?? SOURCE_KINDS).map((k) => (
                <option key={k} value={k}>{k}</option>
              ))}
            </select>
          </label>
          {kind === 'local_folder' && (
            <p className="sm:col-span-2 rounded-md border border-amber-800/60 bg-amber-950/40 px-3 py-2 text-sm text-amber-200">
              Local folder paths only work when the API can read them (self-hosted). For cloud
              hosting, use the desktop companion or upload a library export above.
            </p>
          )}
          {kind !== 'spotify_playlist' && kind !== 'spotify_liked' && (
            <label className="block text-sm sm:col-span-2">
              <span className="text-slate-400">Location (path to folder, file, or manifest)</span>
              <input
                required
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="/Users/you/Music/DJ Library"
                className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
              />
            </label>
          )}
          {isSpotifyKind(kind) && (
            <div className="sm:col-span-2 space-y-3">
              {!spotifyConfigured && (
                <p className="rounded-md border border-amber-800/60 bg-amber-950/40 px-3 py-2 text-sm text-amber-200">
                  Spotify is not configured on the API. Add{' '}
                  <code className="text-amber-100">DJLIB_SPOTIFY_CLIENT_ID</code> and{' '}
                  <code className="text-amber-100">DJLIB_SPOTIFY_CLIENT_SECRET</code> to your{' '}
                  <code className="text-amber-100">.env</code>, then restart the API server.
                </p>
              )}
              {spotifyConfigured && spotifyStatus.data?.redirect_uri && (
                <p className="text-xs text-slate-500">
                  Redirect URI (must match Spotify Developer Dashboard):{' '}
                  <code className="text-slate-400">{spotifyStatus.data.redirect_uri}</code>
                </p>
              )}
              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  disabled={!spotifyConfigured || spotifyConnect.isPending}
                  onClick={() => spotifyConnect.mutate()}
                  className="rounded-md border border-emerald-700 px-3 py-2 text-sm text-emerald-300 hover:bg-emerald-950 disabled:opacity-50"
                >
                  {spotifyConnect.isPending ? 'Redirecting…' : 'Connect Spotify (OAuth)'}
                </button>
                {spotifyConnected && (
                  <>
                    <span className="text-sm text-emerald-400">Connected</span>
                    <button
                      type="button"
                      onClick={spotifyDisconnect}
                      className="text-sm text-slate-400 hover:text-slate-200"
                    >
                      Disconnect
                    </button>
                  </>
                )}
              </div>
              {spotifyConnect.error && (
                <p className="text-sm text-red-400">{(spotifyConnect.error as Error).message}</p>
              )}
              {kind === 'spotify_liked' && (
                <p className="text-sm text-slate-400">
                  Imports your full <strong className="text-slate-300">Liked Songs</strong> library
                  from Spotify (all saved tracks). If you connected Spotify before this feature,
                  disconnect and reconnect once to grant library read permission.
                </p>
              )}
              {kind === 'spotify_playlist' && spotifyConnected && (
                <label className="block text-sm">
                  <span className="text-slate-400">Your playlists (you must be the owner)</span>
                  <select
                    value={
                      mySpotifyPlaylists.data?.some((p) => location.includes(p.id))
                        ? mySpotifyPlaylists.data.find((p) => location.includes(p.id))?.id ?? ''
                        : ''
                    }
                    onChange={(e) => {
                      const id = e.target.value
                      if (!id) {
                        setLocation('')
                        return
                      }
                      const playlist = mySpotifyPlaylists.data?.find((p) => p.id === id)
                      setLocation(`https://open.spotify.com/playlist/${id}`)
                      if (playlist && !name.trim()) {
                        setName(playlist.name)
                      }
                    }}
                    className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
                  >
                    <option value="">
                      {mySpotifyPlaylists.isLoading
                        ? 'Loading your playlists…'
                        : 'Select a playlist you created…'}
                    </option>
                    {mySpotifyPlaylists.data?.map((playlist) => (
                      <option key={playlist.id} value={playlist.id}>
                        {playlist.name}
                        {playlist.track_count != null ? ` (${playlist.track_count} tracks)` : ''}
                      </option>
                    ))}
                  </select>
                  {mySpotifyPlaylists.error && (
                    <p className="mt-1 text-xs text-red-400">
                      {(mySpotifyPlaylists.error as Error).message}
                    </p>
                  )}
                  {mySpotifyPlaylists.data?.length === 0 && !mySpotifyPlaylists.isLoading && (
                    <p className="mt-1 text-xs text-amber-300">
                      No owned playlists found for this Spotify account.
                    </p>
                  )}
                </label>
              )}
              {kind === 'spotify_playlist' && (
              <label className="block text-sm">
                <span className="text-slate-400">Or paste playlist URL / ID</span>
                <input
                  required
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="https://open.spotify.com/playlist/..."
                  className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
                />
                <p className="mt-1 text-xs text-slate-500">
                  Spotify only allows importing playlists <strong className="text-slate-400">you
                  created</strong> on this account (not followed playlists or someone else&apos;s
                  links). To import a followed playlist: in Spotify → ⋯ → Duplicate playlist, then
                  pick the copy here.
                </p>
              </label>
              )}
              {kind === 'spotify_playlist' && !spotifyConnected && (
                <p className="text-xs text-slate-500">
                  Connect Spotify above to authorize access. After you create the source, tracks
                  are imported automatically from the playlist.
                </p>
              )}
              {kind === 'spotify_liked' && !spotifyConnected && (
                <p className="text-xs text-slate-500">
                  Connect Spotify above to authorize access. After you create the source, liked
                  songs are imported automatically.
                </p>
              )}
              <label className="flex items-center gap-2 text-sm text-slate-300">
                <input
                  type="checkbox"
                  checked={autoSync}
                  onChange={(e) => setAutoSync(e.target.checked)}
                />
                {kind === 'spotify_liked'
                  ? 'Auto-sync liked songs hourly (queues re-import for new saves)'
                  : 'Auto-sync playlist hourly (queues re-import for new tracks)'}
              </label>
            </div>
          )}
          {kind === 'local_folder' && (
            <label className="flex items-center gap-2 text-sm text-slate-300 sm:col-span-2">
              <input
                type="checkbox"
                checked={recursive}
                onChange={(e) => setRecursive(e.target.checked)}
              />
              Scan subfolders recursively
            </label>
          )}
          <div className="sm:col-span-2">
            <button
              type="submit"
              disabled={
                createSource.isPending ||
                (isSpotifyKind(kind) && !spotifyAccessToken)
              }
              className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
            >
              {createSource.isPending ? 'Creating…' : 'Create source'}
            </button>
            {createSource.error && (
              <p className="mt-2 text-sm text-red-400">{(createSource.error as Error).message}</p>
            )}
            {importMessage && (
              <p
                className={`mt-2 text-sm ${
                  importMessage.includes('failed') || importMessage.includes('Failed')
                    ? 'text-red-400'
                    : 'text-emerald-400'
                }`}
              >
                {importMessage}
              </p>
            )}
          </div>
        </form>
      </section>
      )}

      <section className="rounded-lg border border-slate-700 overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-800/80 text-slate-300">
            <tr>
              <th className="px-4 py-2">Name</th>
              <th className="px-4 py-2">Kind</th>
              <th className="px-4 py-2">Location</th>
              <th className="px-4 py-2">Enabled</th>
              <th className="px-4 py-2">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {sources.data?.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-slate-400">
                  No sources yet
                </td>
              </tr>
            )}
            {sources.data?.map((source) => (
              <tr key={source.id} className="hover:bg-slate-800/50">
                <td className="px-4 py-2 font-medium text-white">{source.name}</td>
                <td className="px-4 py-2 text-slate-300">{source.kind}</td>
                <td className="px-4 py-2 text-slate-400 max-w-xs truncate" title={source.location}>
                  {source.location}
                </td>
                <td className="px-4 py-2">
                  <button
                    type="button"
                    onClick={() =>
                      toggleSource.mutate({ id: source.id, enabled: !source.enabled })
                    }
                    className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                      source.enabled
                        ? 'bg-emerald-900/50 text-emerald-200'
                        : 'bg-slate-700 text-slate-300'
                    }`}
                  >
                    {source.enabled ? 'Enabled' : 'Disabled'}
                  </button>
                  {isSpotifyKind(source.kind) && (
                    <button
                      type="button"
                      onClick={() =>
                        toggleAutoSync.mutate({
                          id: source.id,
                          config: {
                            ...source.config,
                            auto_sync: !source.config.auto_sync,
                          },
                        })
                      }
                      className="ml-2 rounded-full px-2.5 py-0.5 text-xs font-medium bg-slate-700 text-slate-300"
                    >
                      {source.config.auto_sync ? 'Auto-sync on' : 'Auto-sync off'}
                    </button>
                  )}
                </td>
                <td className="px-4 py-2">
                  {isSpotifyKind(source.kind) && (
                    <button
                      type="button"
                      disabled={importSpotifySource.isPending}
                      onClick={() => importSpotifySource.mutate(source.id)}
                      className="text-xs text-blue-400 hover:text-blue-300 disabled:opacity-50"
                    >
                      {importSpotifySource.isPending ? 'Importing…' : 'Import now'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {importMessage && (
          <p className="border-t border-slate-700 px-4 py-3 text-sm text-emerald-400">{importMessage}</p>
        )}
      </section>
    </div>
  )
}

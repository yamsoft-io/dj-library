import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, exportFilenameFromPath } from '../api/client'

export default function ExportPage() {
  const [searchParams] = useSearchParams()
  const initialPlaylistId = searchParams.get('playlist_id') ?? ''
  const sources = useQuery({ queryKey: ['sources'], queryFn: api.listSources })
  const playlists = useQuery({ queryKey: ['playlists'], queryFn: api.listPlaylists })
  const adapters = useQuery({ queryKey: ['adapters'], queryFn: api.adapters })

  const [format, setFormat] = useState('rekordbox_xml')
  const [playlistName, setPlaylistName] = useState('DJ Library Copilot')
  const [sourceId, setSourceId] = useState<string>('')
  const [playlistId, setPlaylistId] = useState<string>(initialPlaylistId)
  const [lastExportPath, setLastExportPath] = useState<string | null>(null)

  const exportMutation = useMutation({
    mutationFn: () => {
      const ext = format === 'm3u' ? 'm3u' : 'xml'
      const filename = `export-${Date.now()}.${ext}`
      return api.exportLibrary({
        format,
        destination: filename,
        playlist_name: playlistName,
        source_id: sourceId ? Number(sourceId) : undefined,
        playlist_id: playlistId ? Number(playlistId) : undefined,
      })
    },
    onSuccess: (data) => setLastExportPath(data.path),
  })

  const downloadFilename = lastExportPath ? exportFilenameFromPath(lastExportPath) : null

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold text-white">Export</h2>
        <p className="text-slate-400">Export a set or full catalog to rekordbox XML or M3U</p>
      </div>

      <section className="rounded-lg border border-slate-700 bg-slate-900/50 p-4 max-w-lg">
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault()
            exportMutation.mutate()
          }}
        >
          <label className="block text-sm">
            <span className="text-slate-400">Format</span>
            <select
              value={format}
              onChange={(e) => setFormat(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            >
              {(adapters.data?.exporters ?? ['rekordbox_xml', 'm3u']).map((f) => (
                <option key={f} value={f}>{f}</option>
              ))}
            </select>
          </label>
          <label className="block text-sm">
            <span className="text-slate-400">Export set (optional)</span>
            <select
              value={playlistId}
              onChange={(e) => setPlaylistId(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            >
              <option value="">All tracks / filter by source</option>
              {playlists.data?.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </label>
          <label className="block text-sm">
            <span className="text-slate-400">Playlist name (in export file)</span>
            <input
              value={playlistName}
              onChange={(e) => setPlaylistName(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
            />
          </label>
          <label className="block text-sm">
            <span className="text-slate-400">Filter by source (optional)</span>
            <select
              value={sourceId}
              onChange={(e) => setSourceId(e.target.value)}
              className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-3 py-2"
              disabled={!!playlistId}
            >
              <option value="">All tracks</option>
              {sources.data?.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </label>
          <p className="text-xs text-amber-200/80">
            Spotify-only tracks are skipped in rekordbox export unless a local file is linked.
          </p>
          <button
            type="submit"
            disabled={exportMutation.isPending}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium hover:bg-blue-500 disabled:opacity-50"
          >
            {exportMutation.isPending ? 'Exporting…' : 'Export'}
          </button>
        </form>

        {exportMutation.error && (
          <p className="mt-4 text-sm text-red-400">{(exportMutation.error as Error).message}</p>
        )}

        {lastExportPath && downloadFilename && (
          <div className="mt-4 rounded border border-emerald-800/50 bg-emerald-950/30 p-3 text-sm">
            <p className="text-emerald-200">Export complete</p>
            <a
              href={api.downloadExportUrl(downloadFilename)}
              download={downloadFilename}
              className="mt-3 inline-block rounded-md bg-emerald-700 px-4 py-2 text-sm font-medium hover:bg-emerald-600"
            >
              Download {downloadFilename}
            </a>
          </div>
        )}
      </section>
    </div>
  )
}

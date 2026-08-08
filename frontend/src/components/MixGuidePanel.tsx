import type { MixGuideResponse } from '../api/types'
import { mixFeature, mixStatus } from '../hooks/useMixGuide'

export default function MixGuidePanel({ guide }: { guide: MixGuideResponse }) {
  const transition = mixFeature(guide, 'transition')
  const harmonic = mixFeature(guide, 'harmonic_matches')

  return (
    <details className="rounded-lg border border-slate-700 bg-slate-900/40 text-sm">
      <summary className="cursor-pointer px-4 py-3 font-medium text-slate-200">
        How mixing hints work
      </summary>
      <div className="space-y-4 border-t border-slate-700 px-4 py-3 text-slate-400">
        <p className="text-xs text-slate-500">{guide.camelot_rule}</p>
        <p className="text-xs text-slate-500">
          Default BPM tolerance: {guide.bpm_tolerance_percent}% (from server rules).
        </p>

        {transition && (
          <section>
            <h4 className="font-medium text-white">{transition.title}</h4>
            <p className="mt-1">{transition.description}</p>
            <p className="mt-1 text-xs text-slate-500">{transition.reference_track}</p>
          </section>
        )}

        {harmonic && (
          <section>
            <h4 className="font-medium text-white">{harmonic.title}</h4>
            <p className="mt-1">{harmonic.description}</p>
            <p className="mt-1 text-xs text-slate-500">{harmonic.reference_track}</p>
            <p className="mt-2 text-xs text-amber-200/90">
              This is different from the Mix column: the filter hides non-matching tracks, while
              Mix scores each visible row against its reference track.
            </p>
          </section>
        )}

        {(guide.dj_tips?.length ?? 0) > 0 && (
          <section>
            <h4 className="font-medium text-white">DJ tips</h4>
            <ul className="mt-2 space-y-3">
              {guide.dj_tips!.map((tip) => (
                <li key={tip.id}>
                  <p className="text-slate-300">{tip.title}</p>
                  <p className="mt-0.5 text-xs text-slate-500">{tip.body}</p>
                </li>
              ))}
            </ul>
          </section>
        )}

        <section>
          <h4 className="font-medium text-white">Symbols</h4>
          <ul className="mt-2 space-y-2">
            {guide.statuses.map((status) => (
              <li key={status.id} className="flex gap-2">
                <span className="w-4 shrink-0 text-center text-slate-300">{status.symbol}</span>
                <span>
                  <span className="text-slate-300">{status.label}</span> — {status.description}
                </span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </details>
  )
}

export function mixStatusDisplay(
  guide: MixGuideResponse | undefined,
  status: 'good' | 'warn' | 'unknown' | null | undefined,
) {
  if (!status || !guide) return { symbol: '—', label: 'Unknown', description: '' }
  const row = mixStatus(guide, status)
  return {
    symbol: row?.symbol ?? '—',
    label: row?.label ?? status,
    description: row?.description ?? '',
  }
}

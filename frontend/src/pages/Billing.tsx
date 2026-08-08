import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

function UsageMeter({
  label,
  used,
  limit,
}: {
  label: string
  used: number
  limit: number
}) {
  const pct = limit > 0 ? Math.min(100, Math.round((used / limit) * 100)) : 0
  const warn = pct >= 85
  return (
    <div>
      <div className="flex justify-between text-sm">
        <span className="text-slate-400">{label}</span>
        <span className={warn ? 'text-amber-400' : 'text-slate-300'}>
          {used} / {limit}
        </span>
      </div>
      <div className="mt-1 h-2 rounded-full bg-slate-800">
        <div
          className={`h-2 rounded-full ${warn ? 'bg-amber-500' : 'bg-violet-600'}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}

export default function BillingPage() {
  const queryClient = useQueryClient()
  const billing = useQuery({ queryKey: ['billing-status'], queryFn: api.billingStatus })

  const checkout = useMutation({
    mutationFn: () => api.createCheckout(),
    onSuccess: (data) => {
      if (data.checkout_url) window.location.href = data.checkout_url
    },
  })

  const portal = useMutation({
    mutationFn: () => api.createBillingPortal(),
    onSuccess: (data) => {
      if (data.portal_url) window.location.href = data.portal_url
    },
  })

  const trial = useMutation({
    mutationFn: () => api.startProTrial(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['billing-status'] }),
  })

  if (billing.isLoading) return <p className="text-slate-400">Loading billing…</p>
  if (!billing.data) return null

  const { subscription_tier, limits, usage } = billing.data
  const isPro = subscription_tier === 'pro'

  return (
    <div className="mx-auto max-w-2xl space-y-8">
      <div>
        <h2 className="text-2xl font-semibold text-white">Billing & usage</h2>
        <p className="text-slate-400">
          Current plan: <span className="text-white">{subscription_tier}</span>
        </p>
      </div>

      <div className="space-y-4 rounded-lg border border-slate-700 bg-slate-900/50 p-6">
        <h3 className="font-medium text-white">Usage</h3>
        <UsageMeter label="Tracks" used={usage.tracks} limit={limits.max_tracks as number} />
        <UsageMeter label="Sources" used={usage.sources} limit={limits.max_sources as number} />
        <UsageMeter label="Sets" used={usage.playlists} limit={limits.max_playlists as number} />
        <div className="flex flex-wrap gap-4 text-sm text-slate-400">
          <span>Export: {limits.export_enabled ? 'enabled' : 'Pro only'}</span>
          <span>
            Harmonic discovery: {limits.harmonic_discovery ? 'enabled' : 'Pro only'}
          </span>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-lg border border-slate-700 p-6">
          <h3 className="font-medium text-white">Free</h3>
          <p className="mt-1 text-sm text-slate-400">500 tracks · 3 sets · share links</p>
          <ul className="mt-3 space-y-1 text-xs text-slate-500">
            <li>Browse & plan sets</li>
            <li>Public share links</li>
          </ul>
        </div>
        <div className="rounded-lg border border-violet-700/50 bg-violet-950/20 p-6">
          <h3 className="font-medium text-white">Pro</h3>
          <p className="mt-1 text-sm text-slate-400">
            Export · harmonic tools · gig mode · smart crates
          </p>
          <ul className="mt-3 space-y-1 text-xs text-slate-400">
            <li>rekordbox export</li>
            <li>Auto-optimize & energy arc</li>
            <li>Spotify auto-sync</li>
            <li>14-day trial on signup</li>
          </ul>
          <div className="mt-4 flex flex-wrap gap-2">
            {!isPro && (
              <>
                <button
                  type="button"
                  onClick={() => trial.mutate()}
                  disabled={trial.isPending}
                  className="rounded-md bg-violet-600 px-3 py-2 text-sm font-medium hover:bg-violet-500"
                >
                  Start free trial
                </button>
                <button
                  type="button"
                  onClick={() => checkout.mutate()}
                  disabled={checkout.isPending}
                  className="rounded-md border border-violet-600 px-3 py-2 text-sm hover:bg-violet-950/50"
                >
                  Subscribe
                </button>
              </>
            )}
            {isPro && (
              <button
                type="button"
                onClick={() => portal.mutate()}
                disabled={portal.isPending}
                className="rounded-md border border-slate-600 px-3 py-2 text-sm hover:bg-slate-800"
              >
                Manage subscription
              </button>
            )}
          </div>
        </div>
      </div>

      <p className="text-xs text-slate-500">
        <Link to="/" className="text-blue-400 hover:text-blue-300">← Dashboard</Link>
      </p>
    </div>
  )
}

import { useQuery } from '@tanstack/react-query'
import { api } from '../api/client'
import type { CamelotWheelResponse } from '../api/types'

function polar(cx: number, cy: number, radius: number, angleDeg: number) {
  const rad = ((angleDeg - 90) * Math.PI) / 180
  return {
    x: cx + radius * Math.cos(rad),
    y: cy + radius * Math.sin(rad),
  }
}

function annulusWedgePath(
  cx: number,
  cy: number,
  innerR: number,
  outerR: number,
  startDeg: number,
  endDeg: number,
) {
  const startOuter = polar(cx, cy, outerR, startDeg)
  const endOuter = polar(cx, cy, outerR, endDeg)
  const startInner = polar(cx, cy, innerR, endDeg)
  const endInner = polar(cx, cy, innerR, startDeg)
  const largeArc = endDeg - startDeg > 180 ? 1 : 0
  return [
    `M ${startOuter.x} ${startOuter.y}`,
    `A ${outerR} ${outerR} 0 ${largeArc} 1 ${endOuter.x} ${endOuter.y}`,
    `L ${startInner.x} ${startInner.y}`,
    `A ${innerR} ${innerR} 0 ${largeArc} 0 ${endInner.x} ${endInner.y}`,
    'Z',
  ].join(' ')
}

type Props = {
  trackId?: number | null
  selectedKey?: string
  onSelectKey: (key: string) => void
  title?: string
}

export default function CamelotMiniWheel({ trackId, selectedKey, onSelectKey, title }: Props) {
  const wheel = useQuery({
    queryKey: ['camelot-wheel', trackId],
    queryFn: () => api.camelotWheel({ track_id: trackId! }),
    enabled: trackId != null,
  })

  if (!trackId) {
    return (
      <p className="text-xs text-slate-500">
        Add a track to your set to see the Camelot wheel.
      </p>
    )
  }

  if (wheel.isLoading) {
    return <p className="text-xs text-slate-400">Loading wheel…</p>
  }

  if (wheel.error || !wheel.data?.active_key) {
    return (
      <p className="text-xs text-slate-500">
        No Camelot key for the last track — BPM matching still works.
      </p>
    )
  }

  return (
    <CamelotWheelSvg
      data={wheel.data}
      selectedKey={selectedKey}
      onSelectKey={onSelectKey}
      title={title}
    />
  )
}

export function CamelotWheelSvg({
  data,
  selectedKey,
  onSelectKey,
  title,
}: {
  data: CamelotWheelResponse
  selectedKey?: string
  onSelectKey: (key: string) => void
  title?: string
}) {
  const cx = 80
  const cy = 80
  const innerR = 26
  const midR = 48
  const outerR = 72

  const slotsByKey = new Map(data.slots.map((s) => [s.key, s]))

  return (
    <div className="flex flex-col items-center gap-2 sm:flex-row sm:items-start sm:gap-4">
      <svg viewBox="0 0 160 160" className="h-36 w-36 shrink-0" role="img" aria-label="Camelot wheel">
        <circle cx={cx} cy={cy} r={outerR + 2} fill="none" stroke="#334155" strokeWidth="1" />
        {Array.from({ length: 12 }, (_, i) => i + 1).flatMap((number) => {
          const startDeg = (number - 1) * 30
          const endDeg = number * 30
          return (['A', 'B'] as const).map((mode) => {
            const key = `${number}${mode}`
            const slot = slotsByKey.get(key)
            if (!slot) return null
            const isInner = mode === 'A'
            const path = annulusWedgePath(
              cx,
              cy,
              isInner ? innerR : midR,
              isInner ? midR : outerR,
              startDeg,
              endDeg,
            )
            const isSelected = selectedKey?.toUpperCase() === key
            const lightness = isInner ? 38 : 48
            let fill = `hsl(${slot.hue} 65% ${lightness}%)`
            if (slot.is_active) fill = `hsl(${slot.hue} 80% 58%)`
            else if (slot.is_compatible) fill = `hsl(${slot.hue} 70% ${lightness + 8}%)`
            else fill = `hsl(${slot.hue} 35% ${lightness - 6}%)`

            const labelR = isInner ? (innerR + midR) / 2 : (midR + outerR) / 2
            const labelAngle = startDeg + 15
            const label = polar(cx, cy, labelR, labelAngle)

            return (
              <g key={key}>
                <path
                  d={path}
                  fill={fill}
                  stroke={isSelected ? '#f8fafc' : slot.is_active ? '#fff' : '#0f172a'}
                  strokeWidth={isSelected ? 2 : slot.is_active ? 1.5 : 0.5}
                  className="cursor-pointer transition-opacity hover:opacity-90"
                  onClick={() => onSelectKey(key)}
                >
                  <title>{key}{slot.is_compatible ? ' · compatible' : ''}</title>
                </path>
                <text
                  x={label.x}
                  y={label.y}
                  textAnchor="middle"
                  dominantBaseline="middle"
                  className="pointer-events-none select-none fill-slate-100 text-[7px] font-medium"
                >
                  {key}
                </text>
              </g>
            )
          })
        })}
      </svg>
      <div className="min-w-0 text-xs text-slate-400">
        {title && <p className="font-medium text-slate-200">{title}</p>}
        <p className="mt-1">
          Anchor: <span className="text-white">{data.active_key}</span>
        </p>
        <p className="mt-1 text-slate-500">{data.hint}</p>
        <p className="mt-2">
          Compatible:{' '}
          <span className="text-emerald-300">{data.compatible_keys.join(', ')}</span>
        </p>
      </div>
    </div>
  )
}

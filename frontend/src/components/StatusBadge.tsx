import type { ImportJobStatus } from '../api/types'

const statusStyles: Record<ImportJobStatus, string> = {
  queued: 'bg-amber-900/50 text-amber-200',
  running: 'bg-blue-900/50 text-blue-200',
  completed: 'bg-emerald-900/50 text-emerald-200',
  completed_with_errors: 'bg-orange-900/50 text-orange-200',
  dry_run: 'bg-slate-700 text-slate-200',
  failed: 'bg-red-900/50 text-red-200',
}

export default function StatusBadge({ status }: { status: ImportJobStatus }) {
  return (
    <span
      className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium ${statusStyles[status]}`}
    >
      {status.replace(/_/g, ' ')}
    </span>
  )
}

export default function Pagination({
  total,
  limit,
  offset,
  onPageChange,
}: {
  total: number
  limit: number
  offset: number
  onPageChange: (offset: number) => void
}) {
  const page = Math.floor(offset / limit) + 1
  const totalPages = Math.max(1, Math.ceil(total / limit))
  const canPrev = offset > 0
  const canNext = offset + limit < total

  return (
    <div className="flex items-center justify-between gap-4 text-sm text-slate-400">
      <span>
        {total === 0 ? 'No tracks' : `${offset + 1}–${Math.min(offset + limit, total)} of ${total}`}
      </span>
      <div className="flex items-center gap-2">
        <button
          type="button"
          disabled={!canPrev}
          onClick={() => onPageChange(Math.max(0, offset - limit))}
          className="rounded-md border border-slate-600 px-3 py-1 disabled:opacity-40 hover:bg-slate-800"
        >
          Previous
        </button>
        <span>Page {page} of {totalPages}</span>
        <button
          type="button"
          disabled={!canNext}
          onClick={() => onPageChange(offset + limit)}
          className="rounded-md border border-slate-600 px-3 py-1 disabled:opacity-40 hover:bg-slate-800"
        >
          Next
        </button>
      </div>
    </div>
  )
}

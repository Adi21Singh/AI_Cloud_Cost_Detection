import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '../lib/api'
import type { HistoryItem } from '../types'

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export default function History() {
  const navigate = useNavigate()
  const [items, setItems] = useState<HistoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .getHistory()
      .then((data) => setItems(data.analyses))
      .catch((err) => {
        setError(err instanceof ApiError ? err.message : 'Failed to load history.')
      })
      .finally(() => setLoading(false))
  }, [])

  function openReport(item: HistoryItem) {
    navigate('/report', {
      state: {
        projectId: item.project_id,
        analysis: item.analysis_result,
        analysisId: item.id,
        resourceCount: item.resources_scanned,
      },
    })
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-10">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Analysis History</h1>
        <p className="mt-2 text-slate-400">Past cost analyses for your account.</p>
      </div>

      {loading && <p className="text-slate-400">Loading history…</p>}
      {error && <p className="text-red-300">{error}</p>}

      {!loading && !error && items.length === 0 && (
        <div className="rounded-xl border border-surface-border bg-surface-raised/40 p-10 text-center text-slate-400">
          No analyses yet. Run your first scan from the Dashboard.
        </div>
      )}

      <div className="space-y-3">
        {items.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => openReport(item)}
            className="w-full rounded-xl border border-surface-border bg-surface-raised/40 p-5 text-left transition hover:border-accent/40 hover:bg-surface-raised/80"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="font-semibold text-white">{item.project_id}</p>
                <p className="mt-1 text-sm text-slate-500">{formatDate(item.created_at)}</p>
              </div>
              <div className="flex flex-wrap gap-4 text-sm">
                <span className="text-slate-400">
                  <span className="font-medium text-slate-200">{item.issues_found}</span> issues
                </span>
                <span className="text-emerald-400">{item.estimated_savings}</span>
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  )
}

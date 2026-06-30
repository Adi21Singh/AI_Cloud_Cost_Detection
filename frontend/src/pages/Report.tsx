import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import type { AnalysisIssue, ReportState } from '../types'

function SeverityBadge({ severity }: { severity: AnalysisIssue['severity'] }) {
  const styles = {
    high: 'bg-red-500/20 text-red-300 border-red-500/30',
    medium: 'bg-amber-500/20 text-amber-300 border-amber-500/30',
    low: 'bg-blue-500/20 text-blue-300 border-blue-500/30',
  }
  return (
    <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase ${styles[severity]}`}>
      {severity}
    </span>
  )
}

function CopyBlock({ command }: { command: string }) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    await navigator.clipboard.writeText(command)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  if (!command) return null

  return (
    <div className="relative mt-3">
      <pre className="overflow-x-auto rounded-lg border border-surface-border bg-surface p-4 pr-20 text-xs leading-relaxed text-emerald-300">
        <code>{command}</code>
      </pre>
      <button
        type="button"
        onClick={copy}
        className="absolute right-2 top-2 rounded-md border border-surface-border bg-surface-raised px-2.5 py-1 text-xs text-slate-300 transition hover:text-white"
      >
        {copied ? 'Copied!' : 'Copy'}
      </button>
    </div>
  )
}

export default function Report() {
  const location = useLocation()
  const state = location.state as ReportState | null

  if (!state?.analysis) {
    return <Navigate to="/" replace />
  }

  const { projectId, analysis, resourceCount } = state
  const issues = analysis.issues ?? []

  return (
    <div className="mx-auto max-w-4xl px-4 py-10">
      <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to="/history" className="text-sm text-accent hover:text-cyan-300">
            ← Back to history
          </Link>
          <h1 className="mt-2 text-3xl font-bold text-white">Analysis Report</h1>
          <p className="mt-1 text-slate-400">Project: {projectId}</p>
        </div>
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-5 py-3 text-right">
          <p className="text-xs uppercase tracking-wider text-emerald-400/80">Est. savings</p>
          <p className="text-xl font-bold text-emerald-300">{analysis.estimated_total_savings}</p>
        </div>
      </div>

      <div className="mb-8 rounded-xl border border-surface-border bg-surface-raised/60 p-6">
        <h2 className="mb-3 text-lg font-semibold text-white">Summary</h2>
        <p className="leading-relaxed text-slate-300">{analysis.summary}</p>
        {resourceCount !== undefined && (
          <p className="mt-4 text-sm text-slate-500">{resourceCount} resources scanned</p>
        )}
      </div>

      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white">Issues found ({issues.length})</h2>
      </div>

      {issues.length === 0 ? (
        <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-8 text-center text-slate-300">
          No cost issues detected. Your project looks well optimized.
        </div>
      ) : (
        <div className="space-y-4">
          {issues.map((issue, index) => (
            <article
              key={`${issue.title}-${index}`}
              className="rounded-xl border border-surface-border bg-surface-raised/40 p-6"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="font-semibold text-white">{issue.title}</h3>
                  {(issue.resource || issue.resource_type) && (
                    <p className="mt-1 text-sm text-slate-500">
                      {[issue.resource_type, issue.resource].filter(Boolean).join(' · ')}
                    </p>
                  )}
                </div>
                <SeverityBadge severity={issue.severity} />
              </div>

              <p className="mt-3 text-sm leading-relaxed text-slate-300">{issue.description}</p>

              {issue.estimated_monthly_savings && (
                <p className="mt-3 text-sm font-medium text-emerald-400">
                  Potential savings: {issue.estimated_monthly_savings}
                </p>
              )}

              {issue.fix_command && (
                <div>
                  <p className="mt-4 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Fix command
                  </p>
                  <CopyBlock command={issue.fix_command} />
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  )
}

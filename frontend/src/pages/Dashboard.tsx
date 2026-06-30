import { useEffect, useState } from 'react'
import ProgressTracker from '../components/ProgressTracker'
import { useAnalysis } from '../context/AnalysisContext'
import { api, ApiError } from '../lib/api'
import type { GcpProject } from '../types'

export default function Dashboard() {
  const { analyzing, analyzeError, startAnalysis } = useAnalysis()
  const [projects, setProjects] = useState<GcpProject[]>([])
  const [selectedProject, setSelectedProject] = useState('')
  const [loadingProjects, setLoadingProjects] = useState(true)
  const [projectError, setProjectError] = useState('')

  useEffect(() => {
    api
      .getProjects()
      .then((data) => {
        setProjects(data.projects)
        if (data.projects.length > 0) setSelectedProject(data.projects[0].project_id)
      })
      .catch((err) => {
        setProjectError(err instanceof ApiError ? err.message : 'Failed to load projects.')
      })
      .finally(() => setLoadingProjects(false))
  }, [])

  return (
    <div className="mx-auto max-w-3xl px-4 py-10">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Dashboard</h1>
        <p className="mt-2 text-slate-400">
          Select a GCP project and run an AI-powered cost analysis.
        </p>
      </div>

      <div className="space-y-6">
        <div className="rounded-xl border border-surface-border bg-surface-raised/60 p-6">
          <label htmlFor="project" className="mb-2 block text-sm font-medium text-slate-300">
            GCP Project
          </label>
          {loadingProjects ? (
            <p className="text-sm text-slate-400">Loading projects…</p>
          ) : projectError ? (
            <p className="text-sm text-red-300">{projectError}</p>
          ) : projects.length === 0 ? (
            <p className="text-sm text-slate-400">No GCP projects found. Check your gcloud auth.</p>
          ) : (
            <select
              id="project"
              value={selectedProject}
              onChange={(e) => setSelectedProject(e.target.value)}
              disabled={analyzing}
              className="w-full rounded-lg border border-surface-border bg-surface px-4 py-2.5 text-slate-100 outline-none transition focus:border-accent focus:ring-1 focus:ring-accent disabled:opacity-60"
            >
              {projects.map((p) => (
                <option key={p.project_id} value={p.project_id}>
                  {p.name || p.project_id} ({p.project_id})
                </option>
              ))}
            </select>
          )}

          <button
            type="button"
            onClick={() => startAnalysis(selectedProject)}
            disabled={analyzing || !selectedProject || loadingProjects}
            className="mt-5 rounded-lg bg-accent px-6 py-2.5 font-semibold text-surface transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {analyzing ? 'Running analysis…' : 'Run Analysis'}
          </button>

          {analyzeError && <p className="mt-4 text-sm text-red-300">{analyzeError}</p>}
        </div>

        <ProgressTracker />
      </div>
    </div>
  )
}

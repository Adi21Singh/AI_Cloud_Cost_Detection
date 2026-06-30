import { Link, useLocation } from 'react-router-dom'
import { useAnalysis } from '../context/AnalysisContext'
import { useAuth } from '../context/AuthContext'

export default function Navbar() {
  const { user, logout } = useAuth()
  const { analyzing } = useAnalysis()
  const location = useLocation()

  const linkClass = (path: string) =>
    `rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
      location.pathname === path
        ? 'bg-accent/15 text-accent'
        : 'text-slate-400 hover:bg-surface-border/50 hover:text-slate-200'
    }`

  return (
    <header className="border-b border-surface-border/60 bg-surface-raised/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
        <Link to="/" className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent/20 text-sm font-bold text-accent">
            AI
          </span>
          <span className="font-semibold tracking-tight text-slate-100">Cloud Cost Detective</span>
        </Link>

        <nav className="flex items-center gap-1">
          <Link to="/" className={linkClass('/')}>
            Dashboard
          </Link>
          <Link to="/history" className={linkClass('/history')}>
            History
          </Link>
        </nav>

        <div className="flex items-center gap-3">
          {analyzing && (
            <span className="flex items-center gap-1.5 rounded-full border border-accent/30 bg-accent/10 px-3 py-1 text-xs font-medium text-accent">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent" />
              Analysing…
            </span>
          )}
          <span className="hidden text-sm text-slate-400 sm:inline">{user?.email}</span>
          <button
            type="button"
            onClick={logout}
            className="rounded-lg border border-surface-border px-3 py-1.5 text-sm text-slate-300 transition hover:border-slate-500 hover:text-white"
          >
            Log out
          </button>
        </div>
      </div>
    </header>
  )
}

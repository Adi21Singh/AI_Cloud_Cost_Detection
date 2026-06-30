import { useAnalysis } from '../context/AnalysisContext'

export default function ProgressTracker() {
  const { analyzing, messages } = useAnalysis()

  if (!analyzing) return null

  return (
    <div className="rounded-xl border border-surface-border bg-surface-raised/60 p-5">
      <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-400">
        Live Progress
      </h3>
      <ol className="space-y-3">
        {messages.length === 0 && (
          <li className="flex items-center gap-3 text-sm text-slate-400">
            <span className="h-2 w-2 animate-pulse rounded-full bg-accent" />
            Connecting to progress stream…
          </li>
        )}
        {messages.map((message, index) => {
          const isComplete = message === 'Analysis complete'
          const isError = message.startsWith('Error:')
          const isLatest = index === messages.length - 1

          return (
            <li key={`${message}-${index}`} className="flex items-start gap-3 text-sm">
              <span
                className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                  isError
                    ? 'bg-red-400'
                    : isComplete
                      ? 'bg-emerald-400'
                      : isLatest
                        ? 'animate-pulse bg-accent'
                        : 'bg-slate-500'
                }`}
              />
              <span
                className={
                  isError ? 'text-red-300' : isComplete ? 'text-emerald-300' : 'text-slate-300'
                }
              >
                {message}
              </span>
            </li>
          )
        })}
      </ol>
    </div>
  )
}

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError, progressWebSocketUrl } from '../lib/api'
import type { AnalyzeResponse, ReportState } from '../types'

interface AnalysisContextValue {
  analyzing: boolean
  messages: string[]
  analyzeError: string
  startAnalysis: (projectId: string) => Promise<void>
}

const AnalysisContext = createContext<AnalysisContextValue | null>(null)

export function AnalysisProvider({ children }: { children: ReactNode }) {
  const navigate = useNavigate()
  const [analyzing, setAnalyzing] = useState(false)
  const [analysisId, setAnalysisId] = useState('')
  const [messages, setMessages] = useState<string[]>([])
  const [analyzeError, setAnalyzeError] = useState('')
  const [result, setResult] = useState<AnalyzeResponse | null>(null)
  const [progressDone, setProgressDone] = useState(false)

  // WebSocket lives here — survives page navigation
  useEffect(() => {
    if (!analyzing || !analysisId) return
    const ws = new WebSocket(progressWebSocketUrl(analysisId))

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data as string) as { message?: string }
        const msg = data.message ?? String(event.data)
        setMessages((prev) => (prev.includes(msg) ? prev : [...prev, msg]))
        if (msg === 'Analysis complete') setProgressDone(true)
      } catch {
        setMessages((prev) => [...prev, String(event.data)])
      }
    }

    return () => ws.close()
  }, [analyzing, analysisId])

  // Navigate to report when fetch result + WebSocket "complete" both arrive
  useEffect(() => {
    if (!result || !progressDone) return
    const state: ReportState = {
      projectId: result.project_id,
      analysis: result.analysis,
      analysisId: result.analysis_id,
      resourceCount: result.resource_count,
    }
    setAnalyzing(false)
    setAnalysisId('')
    setMessages([])
    setResult(null)
    setProgressDone(false)
    navigate('/report', { state })
  }, [result, progressDone, navigate])

  // Fallback: if WebSocket "complete" never fires, auto-proceed 3s after fetch returns
  useEffect(() => {
    if (!result || progressDone) return
    const t = setTimeout(() => setProgressDone(true), 3000)
    return () => clearTimeout(t)
  }, [result, progressDone])

  const startAnalysis = useCallback(async (projectId: string) => {
    setAnalyzeError('')
    setMessages([])
    setResult(null)
    setProgressDone(false)
    const id = crypto.randomUUID()
    setAnalysisId(id)
    setAnalyzing(true)

    // Brief delay so the WebSocket connects before the backend starts pushing messages
    await new Promise((r) => setTimeout(r, 300))

    try {
      const data = await api.analyze(projectId, id)
      setResult(data)
    } catch (err) {
      setAnalyzeError(err instanceof ApiError ? err.message : 'Analysis failed.')
      setAnalyzing(false)
      setAnalysisId('')
    }
  }, [])

  const value = useMemo(
    () => ({ analyzing, messages, analyzeError, startAnalysis }),
    [analyzing, messages, analyzeError, startAnalysis],
  )

  return <AnalysisContext.Provider value={value}>{children}</AnalysisContext.Provider>
}

export function useAnalysis(): AnalysisContextValue {
  const ctx = useContext(AnalysisContext)
  if (!ctx) throw new Error('useAnalysis must be used within AnalysisProvider')
  return ctx
}

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

const TOKEN_KEY = 'token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  status: number
  code?: string

  constructor(message: string, status: number, code?: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers })

  if (!response.ok) {
    let message = response.statusText
    let code: string | undefined
    try {
      const body = await response.json()
      message = body.detail?.message ?? body.message ?? message
      code = body.detail?.error ?? body.error
    } catch {
      // ignore parse errors
    }
    throw new ApiError(message, response.status, code)
  }

  return response.json() as Promise<T>
}

export const api = {
  signup: (email: string, password: string) =>
    request<{ token: string; user: { id: number; email: string } }>('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  login: (email: string, password: string) =>
    request<{ token: string; user: { id: number; email: string } }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  getProjects: () => request<{ projects: import('../types').GcpProject[] }>('/api/projects'),

  analyze: (projectId: string, analysisId: string) =>
    request<import('../types').AnalyzeResponse>('/api/analyze', {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId, analysis_id: analysisId }),
    }),

  getHistory: () => request<{ analyses: import('../types').HistoryItem[] }>('/api/history'),
}

export function progressWebSocketUrl(analysisId: string): string {
  const base = API_BASE.replace(/^http/, 'ws')
  return `${base}/ws/progress/${analysisId}`
}

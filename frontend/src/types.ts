export interface User {
  id: number
  email: string
}

export interface AuthResponse {
  token: string
  user: User
}

export interface GcpProject {
  project_id: string
  name: string
  project_number: string
  state: string
}

export interface AnalysisIssue {
  title: string
  description: string
  severity: 'high' | 'medium' | 'low'
  resource: string
  resource_type: string
  estimated_monthly_savings: string
  fix_command: string
}

export interface AnalysisResult {
  summary: string
  estimated_total_savings: string
  issues: AnalysisIssue[]
}

export interface AnalyzeResponse {
  analysis_id: string
  project_id: string
  resource_count: number
  analysis: AnalysisResult
}

export interface HistoryItem {
  id: string
  user_id: number
  project_id: string
  resources_scanned: number
  issues_found: number
  estimated_savings: string
  analysis_result: AnalysisResult
  status: string
  created_at: string
}

export interface ReportState {
  projectId: string
  analysis: AnalysisResult
  analysisId?: string
  resourceCount?: number
}

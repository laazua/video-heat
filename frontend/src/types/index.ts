export type VideoStatus = 'pending' | 'generating' | 'completed' | 'failed'

export interface VideoResponse {
  id: string
  title: string
  script: string
  status: VideoStatus
  video_path: string | null
  duration: number | null
  error_message: string | null
  created_at: string
  updated_at: string
}

export interface VideoCreateRequest {
  script: string
  title?: string
}

export interface PaginatedResponse<T> {
  total: number
  items: T[]
}

export interface HotspotResponse {
  id: string
  title: string
  priority_score: number
  created_at: string
}

export interface ComplianceCheckResult {
  video_id: string
  passed: boolean
  issues: string[]
  checks: Record<string, boolean>
}

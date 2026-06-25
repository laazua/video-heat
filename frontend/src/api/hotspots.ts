import client from './client'
import type { HotspotResponse, PaginatedResponse, VideoResponse } from '@/types'

export async function listHotspots(skip = 0, limit = 20) {
  const res = await client.get<PaginatedResponse<HotspotResponse>>('/hotspots', { params: { skip, limit } })
  return res.data
}

export async function generateFromHotspot(hotspotId: string) {
  const res = await client.post<VideoResponse>(`/hotspots/${hotspotId}/generate`)
  return res.data
}

export interface PipelineRunResult {
  total: number
  passed_filter: number
  high_priority: number
  normal_priority: number
  generated: number
}

export interface PipelineStatusResult {
  queue_pending: number
  today_generated: number
  daily_limit: number
}

export async function runPipeline() {
  const res = await client.post<PipelineRunResult>('/hotspots/pipeline/run')
  return res.data
}

export async function getPipelineStatus() {
  const res = await client.get<PipelineStatusResult>('/hotspots/pipeline/status')
  return res.data
}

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

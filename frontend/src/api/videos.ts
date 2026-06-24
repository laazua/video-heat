import client from './client'
import type { VideoResponse, VideoCreateRequest, PaginatedResponse } from '@/types'

export async function listVideos(skip = 0, limit = 20) {
  const res = await client.get<PaginatedResponse<VideoResponse>>('/videos', { params: { skip, limit } })
  return res.data
}

export async function getVideo(id: string) {
  const res = await client.get<VideoResponse>(`/videos/${id}`)
  return res.data
}

export async function generateVideo(data: VideoCreateRequest) {
  const res = await client.post<VideoResponse>('/videos/generate', data)
  return res.data
}

export async function deleteVideo(id: string) {
  const res = await client.delete(`/videos/${id}`)
  return res.data
}

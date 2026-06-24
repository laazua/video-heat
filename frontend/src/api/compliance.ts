import client from './client'
import type { ComplianceCheckResult } from '@/types'

export async function checkCompliance(videoId: string) {
  const res = await client.post<ComplianceCheckResult>('/compliance/check', { video_id: videoId })
  return res.data
}

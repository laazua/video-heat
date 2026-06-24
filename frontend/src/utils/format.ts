export function formatDuration(seconds: number | null): string {
  if (seconds === null) return '-'
  const m = Math.floor(seconds / 60)
  const s = Math.floor(seconds % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

export function formatDateTime(iso: string | null): string {
  if (!iso) return '-'
  const d = new Date(iso)
  return d.toLocaleString('zh-CN')
}

export const statusLabels: Record<string, string> = {
  pending: '等待中',
  generating: '生成中',
  completed: '已完成',
  failed: '失败',
}

import axios from 'axios'

export const api = axios.create({
  baseURL: '/api/v1',
  timeout: 120_000,
})

export type DrawingStatus = 'uploaded' | 'processed' | 'failed'

export interface Drawing {
  id: number
  original_name: string
  mime_type: string
  size_bytes: number
  page_count: number
  width_px: number | null
  height_px: number | null
  dpi: number | null
  status: DrawingStatus
  error_message: string | null
  created_at: string
  file_url: string
  thumb_url: string | null
}

export interface DrawingListResponse {
  items: Drawing[]
  total: number
  page: number
  page_size: number
}

export interface DrawingStats {
  total: number
  processed: number
  failed: number
  uploaded: number
}

export async function fetchDrawings(page = 1, pageSize = 20): Promise<DrawingListResponse> {
  const { data } = await api.get<DrawingListResponse>('/drawings', {
    params: { page, page_size: pageSize },
  })
  return data
}

export async function fetchDrawing(id: number): Promise<Drawing> {
  const { data } = await api.get<Drawing>(`/drawings/${id}`)
  return data
}

export async function fetchStats(): Promise<DrawingStats> {
  const { data } = await api.get<DrawingStats>('/drawings/stats')
  return data
}

export async function uploadDrawing(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<Drawing> {
  const form = new FormData()
  form.append('file', file)

  const { data } = await api.post<Drawing>('/drawings', form, {
    onUploadProgress: (event) => {
      if (!onProgress || !event.total) return
      onProgress(Math.round((event.loaded / event.total) * 100))
    },
  })
  return data
}

export async function deleteDrawing(id: number): Promise<void> {
  await api.delete(`/drawings/${id}`)
}

export function apiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const payload = error.response?.data as { detail?: unknown } | undefined
    const detail = payload?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string }
      if (first?.msg) return first.msg
    }
    if (error.code === 'ERR_NETWORK') {
      return 'Cannot reach the API. Is the backend running on port 8000?'
    }
    return error.message
  }
  return error instanceof Error ? error.message : 'Something went wrong'
}

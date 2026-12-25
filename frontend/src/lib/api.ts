import axios from 'axios'

export const api = axios.create({
  baseURL: '/api/v1',
  timeout: 120_000,
})

// --------------------------------------------------------------------------- //
// Drawings
// --------------------------------------------------------------------------- //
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

// --------------------------------------------------------------------------- //
// Dimensions
// --------------------------------------------------------------------------- //
export type DimensionKind = 'linear' | 'diameter' | 'radius' | 'angle' | 'position' | 'other'
export type DimensionSource = 'manual' | 'pdf_text' | 'ocr'

export interface Dimension {
  id: number
  drawing_id: number
  label: string
  nominal: number
  tol_plus: number
  tol_minus: number
  unit: string
  kind: DimensionKind
  source: DimensionSource
  confidence: number | null
  bbox_x: number | null
  bbox_y: number | null
  bbox_w: number | null
  bbox_h: number | null
  raw_text: string | null
  notes: string | null
  created_at: string
}

export interface DimensionInput {
  label: string
  nominal: number
  tol_plus: number
  tol_minus: number
  unit: string
  kind: DimensionKind
  notes?: string | null
}

export interface DimensionCreateInput extends DimensionInput {
  source?: DimensionSource
  confidence?: number | null
  bbox_x?: number | null
  bbox_y?: number | null
  bbox_w?: number | null
  bbox_h?: number | null
  raw_text?: string | null
}

export interface ExtractionProposal {
  label: string
  nominal: number
  tol_plus: number
  tol_minus: number
  unit: string
  kind: DimensionKind
  confidence: number
  raw_text: string
  bbox_x: number | null
  bbox_y: number | null
  bbox_w: number | null
  bbox_h: number | null
}

export interface ExtractionResult {
  method: string
  proposals: ExtractionProposal[]
  message: string
}

export async function fetchDimensions(drawingId: number): Promise<Dimension[]> {
  const { data } = await api.get<Dimension[]>(`/drawings/${drawingId}/dimensions`)
  return data
}

export async function createDimension(
  drawingId: number,
  input: DimensionInput,
): Promise<Dimension> {
  const { data } = await api.post<Dimension>(`/drawings/${drawingId}/dimensions`, input)
  return data
}

export async function updateDimension(
  id: number,
  input: Partial<DimensionInput>,
): Promise<Dimension> {
  const { data } = await api.patch<Dimension>(`/dimensions/${id}`, input)
  return data
}

export async function deleteDimension(id: number): Promise<void> {
  await api.delete(`/dimensions/${id}`)
}

export async function extractDimensions(drawingId: number): Promise<ExtractionResult> {
  const { data } = await api.post<ExtractionResult>(`/drawings/${drawingId}/extract`)
  return data
}

export async function bulkCreateDimensions(
  drawingId: number,
  items: DimensionCreateInput[],
): Promise<Dimension[]> {
  const { data } = await api.post<Dimension[]>(`/drawings/${drawingId}/dimensions/bulk`, {
    items,
  })
  return data
}

// --------------------------------------------------------------------------- //
// Captures & calibration
// --------------------------------------------------------------------------- //
export type CaptureStatus = 'uploaded' | 'calibrated' | 'failed'

export interface Calibration {
  id: number
  marker_size_mm: number
  px_per_mm: number
  source_px_per_mm: number
  homography: number[]
  markers_detected: number
  marker_px: number
  sharpness: number
  reprojection_error: number
  quality_score: number
  warnings: string[]
  marker_rect: number[] | null
  rectified_width: number | null
  rectified_height: number | null
  created_at: string
}

export interface Capture {
  id: number
  drawing_id: number
  original_name: string
  mime_type: string
  size_bytes: number
  status: CaptureStatus
  error_message: string | null
  created_at: string
  original_url: string
  rectified_url: string | null
  calibration: Calibration | null
}

export async function fetchCaptures(drawingId: number): Promise<Capture[]> {
  const { data } = await api.get<Capture[]>(`/drawings/${drawingId}/captures`)
  return data
}

export async function fetchCapture(id: number): Promise<Capture> {
  const { data } = await api.get<Capture>(`/captures/${id}`)
  return data
}

export async function uploadCapture(
  drawingId: number,
  file: File,
  markerSizeMm: number,
  onProgress?: (percent: number) => void,
): Promise<Capture> {
  const form = new FormData()
  form.append('file', file)
  form.append('marker_size_mm', String(markerSizeMm))

  const { data } = await api.post<Capture>(`/drawings/${drawingId}/captures`, form, {
    onUploadProgress: (event) => {
      if (!onProgress || !event.total) return
      onProgress(Math.round((event.loaded / event.total) * 100))
    },
  })
  return data
}

export async function deleteCapture(id: number): Promise<void> {
  await api.delete(`/captures/${id}`)
}

export function boardUrl(markerSizeMm = 50): string {
  return `/api/v1/calibration/board?marker_size_mm=${markerSizeMm}`
}

// --------------------------------------------------------------------------- //
// Measurements & comparison
// --------------------------------------------------------------------------- //
export type MeasurementMethod = 'auto' | 'manual'

export interface Measurement {
  id: number
  capture_id: number
  dimension_id: number | null
  method: MeasurementMethod
  kind: DimensionKind
  value_mm: number
  points: number[][]
  label: string | null
  confidence: number | null
  created_at: string
}

export interface DetectionResult {
  features: Measurement[]
  message: string
}

export interface MeasurementCreateInput {
  dimension_id?: number | null
  kind: DimensionKind
  points: number[][]
  label?: string | null
}

export interface ComparisonItem {
  dimension_id: number
  label: string
  kind: DimensionKind
  nominal: number
  tol_plus: number
  tol_minus: number
  unit: string
  measured: number | null
  deviation: number | null
  accuracy_pct: number | null
  status: 'pass' | 'fail' | 'unmeasured'
  measurement_id: number | null
}

export interface ComparisonSummary {
  total: number
  measured: number
  passed: number
  failed: number
  unmeasured: number
  pass_rate: number | null
  max_abs_deviation: number | null
  rms_deviation: number | null
  overall_accuracy: number | null
}

export interface ComparisonResult {
  capture_id: number
  drawing_id: number
  items: ComparisonItem[]
  summary: ComparisonSummary
}

export async function fetchMeasurements(captureId: number): Promise<Measurement[]> {
  const { data } = await api.get<Measurement[]>(`/captures/${captureId}/measurements`)
  return data
}

export async function detectFeatures(captureId: number): Promise<DetectionResult> {
  const { data } = await api.post<DetectionResult>(`/captures/${captureId}/detect`)
  return data
}

export async function createMeasurement(
  captureId: number,
  input: MeasurementCreateInput,
): Promise<Measurement> {
  const { data } = await api.post<Measurement>(`/captures/${captureId}/measurements`, input)
  return data
}

export async function updateMeasurement(
  id: number,
  input: { dimension_id?: number | null; label?: string | null },
): Promise<Measurement> {
  const { data } = await api.patch<Measurement>(`/measurements/${id}`, input)
  return data
}

export async function deleteMeasurement(id: number): Promise<void> {
  await api.delete(`/measurements/${id}`)
}

export async function fetchComparison(captureId: number): Promise<ComparisonResult> {
  const { data } = await api.get<ComparisonResult>(`/captures/${captureId}/comparison`)
  return data
}

// --------------------------------------------------------------------------- //
// Reports
// --------------------------------------------------------------------------- //
export interface Report {
  id: number
  capture_id: number
  drawing_id: number
  title: string
  summary: ComparisonSummary
  items: ComparisonItem[]
  calibration: Record<string, unknown> | null
  annotated_url: string | null
  pdf_url: string | null
  created_at: string
}

export async function generateReport(captureId: number): Promise<Report> {
  const { data } = await api.post<Report>(`/captures/${captureId}/reports`)
  return data
}

export async function fetchReports(captureId: number): Promise<Report[]> {
  const { data } = await api.get<Report[]>(`/captures/${captureId}/reports`)
  return data
}

export async function fetchReport(id: number): Promise<Report> {
  const { data } = await api.get<Report>(`/reports/${id}`)
  return data
}

export async function deleteReport(id: number): Promise<void> {
  await api.delete(`/reports/${id}`)
}

export function reportJsonUrl(id: number): string {
  return `/api/v1/reports/${id}/json`
}

// --------------------------------------------------------------------------- //
// Errors
// --------------------------------------------------------------------------- //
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

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  createMeasurement,
  deleteMeasurement,
  detectFeatures,
  fetchComparison,
  fetchMeasurements,
  updateMeasurement,
} from '@/lib/api'
import type { MeasurementCreateInput } from '@/lib/api'

export function useMeasurements(captureId: number | undefined) {
  return useQuery({
    queryKey: ['measurements', captureId],
    queryFn: () => fetchMeasurements(captureId as number),
    enabled: typeof captureId === 'number' && Number.isFinite(captureId),
  })
}

export function useComparison(captureId: number | undefined) {
  return useQuery({
    queryKey: ['comparison', captureId],
    queryFn: () => fetchComparison(captureId as number),
    enabled: typeof captureId === 'number' && Number.isFinite(captureId),
  })
}

function useInvalidateMeasurements(captureId: number) {
  const queryClient = useQueryClient()
  return () => {
    void queryClient.invalidateQueries({ queryKey: ['measurements', captureId] })
    void queryClient.invalidateQueries({ queryKey: ['comparison', captureId] })
  }
}

export function useDetectFeatures(captureId: number) {
  const invalidate = useInvalidateMeasurements(captureId)
  return useMutation({
    mutationFn: () => detectFeatures(captureId),
    onSuccess: invalidate,
  })
}

export function useCreateMeasurement(captureId: number) {
  const invalidate = useInvalidateMeasurements(captureId)
  return useMutation({
    mutationFn: (input: MeasurementCreateInput) => createMeasurement(captureId, input),
    onSuccess: invalidate,
  })
}

export function useUpdateMeasurement(captureId: number) {
  const invalidate = useInvalidateMeasurements(captureId)
  return useMutation({
    mutationFn: ({
      id,
      input,
    }: {
      id: number
      input: { dimension_id?: number | null; label?: string | null }
    }) => updateMeasurement(id, input),
    onSuccess: invalidate,
  })
}

export function useDeleteMeasurement(captureId: number) {
  const invalidate = useInvalidateMeasurements(captureId)
  return useMutation({
    mutationFn: (id: number) => deleteMeasurement(id),
    onSuccess: invalidate,
  })
}

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  bulkCreateDimensions,
  createDimension,
  deleteDimension,
  extractDimensions,
  fetchDimensions,
  updateDimension,
} from '@/lib/api'
import type { DimensionCreateInput, DimensionInput } from '@/lib/api'

export function useDimensions(drawingId: number | undefined) {
  return useQuery({
    queryKey: ['dimensions', drawingId],
    queryFn: () => fetchDimensions(drawingId as number),
    enabled: typeof drawingId === 'number' && Number.isFinite(drawingId),
  })
}

export function useCreateDimension(drawingId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: DimensionInput) => createDimension(drawingId, input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['dimensions', drawingId] })
    },
  })
}

export function useUpdateDimension(drawingId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, input }: { id: number; input: Partial<DimensionInput> }) =>
      updateDimension(id, input),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['dimensions', drawingId] })
    },
  })
}

export function useDeleteDimension(drawingId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteDimension(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['dimensions', drawingId] })
    },
  })
}

export function useExtractDimensions() {
  return useMutation({
    mutationFn: (drawingId: number) => extractDimensions(drawingId),
  })
}

export function useBulkCreateDimensions(drawingId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (items: DimensionCreateInput[]) => bulkCreateDimensions(drawingId, items),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['dimensions', drawingId] })
    },
  })
}

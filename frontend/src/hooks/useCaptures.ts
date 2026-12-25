import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { deleteCapture, fetchCapture, fetchCaptures, uploadCapture } from '@/lib/api'

export function useCaptures(drawingId: number | undefined) {
  return useQuery({
    queryKey: ['captures', 'list', drawingId],
    queryFn: () => fetchCaptures(drawingId as number),
    enabled: typeof drawingId === 'number' && Number.isFinite(drawingId),
  })
}

export function useCapture(id: number | undefined) {
  return useQuery({
    queryKey: ['captures', 'detail', id],
    queryFn: () => fetchCapture(id as number),
    enabled: typeof id === 'number' && Number.isFinite(id),
  })
}

export function useUploadCapture(drawingId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      file,
      markerSizeMm,
      onProgress,
    }: {
      file: File
      markerSizeMm: number
      onProgress?: (percent: number) => void
    }) => uploadCapture(drawingId, file, markerSizeMm, onProgress),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['captures', 'list', drawingId] })
    },
  })
}

export function useDeleteCapture(drawingId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteCapture(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['captures', 'list', drawingId] })
    },
  })
}

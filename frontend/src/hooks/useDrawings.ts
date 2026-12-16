import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  deleteDrawing,
  fetchDrawing,
  fetchDrawings,
  fetchStats,
  uploadDrawing,
} from '@/lib/api'

export function useDrawings(page: number, pageSize = 20) {
  return useQuery({
    queryKey: ['drawings', 'list', page, pageSize],
    queryFn: () => fetchDrawings(page, pageSize),
  })
}

export function useDrawing(id: number | undefined) {
  return useQuery({
    queryKey: ['drawings', 'detail', id],
    queryFn: () => fetchDrawing(id as number),
    enabled: typeof id === 'number' && Number.isFinite(id),
  })
}

export function useStats() {
  return useQuery({
    queryKey: ['drawings', 'stats'],
    queryFn: fetchStats,
  })
}

export function useUploadDrawing() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      file,
      onProgress,
    }: {
      file: File
      onProgress?: (percent: number) => void
    }) => uploadDrawing(file, onProgress),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['drawings'] })
    },
  })
}

export function useDeleteDrawing() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteDrawing(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['drawings'] })
    },
  })
}

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { deleteReport, fetchReport, fetchReports, generateReport } from '@/lib/api'

export function useReports(captureId: number | undefined) {
  return useQuery({
    queryKey: ['reports', 'list', captureId],
    queryFn: () => fetchReports(captureId as number),
    enabled: typeof captureId === 'number' && Number.isFinite(captureId),
  })
}

export function useReport(id: number | undefined) {
  return useQuery({
    queryKey: ['reports', 'detail', id],
    queryFn: () => fetchReport(id as number),
    enabled: typeof id === 'number' && Number.isFinite(id),
  })
}

export function useGenerateReport(captureId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => generateReport(captureId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['reports', 'list', captureId] })
    },
  })
}

export function useDeleteReport(captureId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteReport(id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['reports', 'list', captureId] })
    },
  })
}

import { useState } from 'react'
import { ExternalLinkIcon, Trash2Icon } from 'lucide-react'
import { useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { CapturesCard } from '@/components/captures/CapturesCard'
import { DimensionsCard } from '@/components/dimensions/DimensionsCard'
import { StatusBadge } from '@/components/drawings/StatusBadge'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useDeleteDrawing, useDrawing } from '@/hooks/useDrawings'
import { apiErrorMessage } from '@/lib/api'
import { fileKind, formatBytes, formatDate, formatDimensions } from '@/lib/format'

export default function DrawingDetail() {
  const { id } = useParams()
  const drawingId = Number(id)
  const navigate = useNavigate()

  const drawing = useDrawing(drawingId)
  const remove = useDeleteDrawing()
  const [confirmOpen, setConfirmOpen] = useState(false)

  if (Number.isFinite(drawingId) && drawing.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-64" />
        <div className="grid gap-4 lg:grid-cols-3">
          <Skeleton className="h-96 rounded-2xl lg:col-span-2" />
          <Skeleton className="h-96 rounded-2xl" />
        </div>
      </div>
    )
  }

  if (drawing.isError || !drawing.data) {
    return (
      <div className="space-y-6">
        <PageHeader title="Drawing not found" back={{ to: '/drawings', label: 'Back to drawings' }} />
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-sm font-medium text-destructive">Drawing not found</p>
            <p className="mt-1 text-xs text-muted-foreground">{apiErrorMessage(drawing.error)}</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  const data = drawing.data

  const metadata = [
    { label: 'File name', value: data.original_name },
    { label: 'Type', value: fileKind(data.mime_type).toUpperCase() },
    { label: 'File size', value: formatBytes(data.size_bytes) },
    { label: 'Pages', value: String(data.page_count) },
    { label: 'Resolution', value: formatDimensions(data.width_px, data.height_px) },
    { label: 'DPI', value: data.dpi ? String(data.dpi) : '—' },
    { label: 'Uploaded', value: formatDate(data.created_at) },
  ]

  const handleDelete = () => {
    remove.mutate(data.id, {
      onSuccess: () => {
        toast.success('Drawing deleted', { description: data.original_name })
        navigate('/drawings')
      },
      onError: (error) => toast.error(apiErrorMessage(error)),
    })
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Reference drawing"
        title={data.original_name}
        back={{ to: '/drawings', label: 'Back to drawings' }}
        actions={
          <>
            <Button
              variant="outline"
              nativeButton={false}
              render={<a href={data.file_url} target="_blank" rel="noreferrer" />}
            >
              <ExternalLinkIcon />
              Open original
            </Button>
            <Button variant="destructive" onClick={() => setConfirmOpen(true)}>
              <Trash2Icon />
              Delete
            </Button>
          </>
        }
      />

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Preview</CardTitle>
            <CardDescription>Page 1 rendered from the uploaded file.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="surface-grid flex items-center justify-center overflow-hidden rounded-xl border border-border/70 bg-muted/30 p-3">
              <img
                src={data.file_url}
                alt={data.original_name}
                className="max-h-[70vh] w-auto max-w-full rounded-lg object-contain shadow-[0_10px_40px_-12px_rgb(0_0_0/0.35)]"
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Details</CardTitle>
            <CardDescription className="flex items-center gap-2">
              Status <StatusBadge status={data.status} />
            </CardDescription>
          </CardHeader>
          <CardContent>
            <dl>
              {metadata.map((item) => (
                <div
                  key={item.label}
                  className="flex items-start justify-between gap-4 border-b border-border/50 py-2.5 last:border-0"
                >
                  <dt className="text-xs text-muted-foreground">{item.label}</dt>
                  <dd className="max-w-[60%] truncate text-right text-sm font-medium">
                    {item.value}
                  </dd>
                </div>
              ))}
            </dl>

            {data.error_message ? (
              <p className="mt-4 rounded-lg bg-destructive/10 px-3 py-2 text-xs text-destructive">
                {data.error_message}
              </p>
            ) : null}
          </CardContent>
        </Card>
      </div>

      <DimensionsCard drawingId={data.id} />

      <CapturesCard drawingId={data.id} />

      <ConfirmDialog
        open={confirmOpen}
        onOpenChange={setConfirmOpen}
        title="Delete this drawing?"
        description={`"${data.original_name}" and its generated files will be permanently removed.`}
        loading={remove.isPending}
        onConfirm={handleDelete}
      />
    </div>
  )
}

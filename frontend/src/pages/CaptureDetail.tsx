import { useState } from 'react'
import { ArrowLeftIcon, ExternalLinkIcon, Trash2Icon, TriangleAlertIcon } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { CaptureStatusBadge } from '@/components/captures/CapturesCard'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { ComparisonCard } from '@/components/measure/ComparisonCard'
import { MeasureWorkspace } from '@/components/measure/MeasureWorkspace'
import { ReportsCard } from '@/components/reports/ReportsCard'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useCapture, useDeleteCapture } from '@/hooks/useCaptures'
import { apiErrorMessage } from '@/lib/api'
import { formatDate } from '@/lib/format'

export default function CaptureDetail() {
  const { id } = useParams()
  const captureId = Number(id)
  const navigate = useNavigate()

  const capture = useCapture(captureId)
  const remove = useDeleteCapture(capture.data?.drawing_id ?? 0)
  const [confirmOpen, setConfirmOpen] = useState(false)

  if (Number.isFinite(captureId) && capture.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-56" />
        <div className="grid gap-4 lg:grid-cols-2">
          <Skeleton className="h-80" />
          <Skeleton className="h-80" />
        </div>
      </div>
    )
  }

  if (capture.isError || !capture.data) {
    return (
      <div className="space-y-4">
        <Button variant="ghost" size="sm" nativeButton={false} render={<Link to="/drawings" />}>
          <ArrowLeftIcon />
          Back to drawings
        </Button>
        <Card>
          <CardContent className="py-10 text-center">
            <p className="text-sm font-medium text-destructive">Capture not found</p>
            <p className="mt-1 text-xs text-muted-foreground">{apiErrorMessage(capture.error)}</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  const data = capture.data
  const calibration = data.calibration

  const handleDelete = () => {
    remove.mutate(data.id, {
      onSuccess: () => {
        toast.success('Capture deleted', { description: data.original_name })
        navigate(`/drawings/${data.drawing_id}`)
      },
      onError: (error) => toast.error(apiErrorMessage(error)),
    })
  }

  const metrics = calibration
    ? [
        { label: 'Quality score', value: `${calibration.quality_score} / 100` },
        { label: 'Rectified scale', value: `${calibration.px_per_mm} px/mm` },
        { label: 'Photo scale', value: `${calibration.source_px_per_mm} px/mm` },
        { label: 'Markers detected', value: String(calibration.markers_detected) },
        { label: 'Marker side in photo', value: `${calibration.marker_px} px` },
        { label: 'Printed marker size', value: `${calibration.marker_size_mm} mm` },
        { label: 'Sharpness', value: String(calibration.sharpness) },
        { label: 'Reprojection error', value: `${calibration.reprojection_error} px` },
      ]
    : []

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0">
          <Button
            variant="ghost"
            size="sm"
            className="-ml-2 mb-1"
            nativeButton={false}
            render={<Link to={`/drawings/${data.drawing_id}`} />}
          >
            <ArrowLeftIcon />
            Back to drawing
          </Button>
          <div className="flex items-center gap-2">
            <h1 className="truncate text-2xl font-semibold tracking-tight">
              {data.original_name}
            </h1>
            <CaptureStatusBadge status={data.status} />
          </div>
          <p className="text-sm text-muted-foreground">Uploaded {formatDate(data.created_at)}</p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            nativeButton={false}
            render={<a href={data.original_url} target="_blank" rel="noreferrer" />}
          >
            <ExternalLinkIcon />
            Open original
          </Button>
          <Button variant="destructive" onClick={() => setConfirmOpen(true)}>
            <Trash2Icon />
            Delete
          </Button>
        </div>
      </div>

      {data.status === 'failed' ? (
        <Card className="border-destructive/30">
          <CardContent className="flex items-start gap-3 py-4">
            <TriangleAlertIcon className="mt-0.5 size-5 shrink-0 text-destructive" />
            <div>
              <p className="text-sm font-medium text-destructive">Calibration failed</p>
              <p className="mt-1 text-sm text-muted-foreground">{data.error_message}</p>
            </div>
          </CardContent>
        </Card>
      ) : null}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Original photo</CardTitle>
            <CardDescription>As uploaded, before perspective correction.</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-center overflow-hidden rounded-lg border bg-muted/40 p-2">
              <img
                src={data.original_url}
                alt={data.original_name}
                className="max-h-[60vh] w-auto max-w-full object-contain"
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Rectified view</CardTitle>
            <CardDescription>
              Top-down millimetre plane at {calibration?.px_per_mm ?? '—'} px/mm.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {data.rectified_url ? (
              <div className="flex items-center justify-center overflow-hidden rounded-lg border bg-muted/40 p-2">
                <img
                  src={data.rectified_url}
                  alt="Rectified top-down view"
                  className="max-h-[60vh] w-auto max-w-full object-contain"
                />
              </div>
            ) : (
              <div className="flex h-48 items-center justify-center rounded-lg border border-dashed text-sm text-muted-foreground">
                No rectified image — calibration did not succeed.
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {calibration ? (
        <Card>
          <CardHeader>
            <CardTitle>Calibration</CardTitle>
            <CardDescription>
              ArUco marker detection and perspective rectification result.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {metrics.map((metric) => (
                <div key={metric.label} className="rounded-lg border p-3">
                  <dt className="text-xs text-muted-foreground">{metric.label}</dt>
                  <dd className="mt-1 text-lg font-semibold tabular-nums">{metric.value}</dd>
                </div>
              ))}
            </dl>

            {calibration.warnings.length > 0 ? (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-3">
                <p className="flex items-center gap-1.5 text-sm font-medium text-amber-700 dark:text-amber-400">
                  <TriangleAlertIcon className="size-4" />
                  Quality warnings
                </p>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted-foreground">
                  {calibration.warnings.map((warning) => (
                    <li key={warning}>{warning}</li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="text-sm text-emerald-700 dark:text-emerald-400">
                No quality warnings — this photo is suitable for measurement.
              </p>
            )}
          </CardContent>
        </Card>
      ) : null}

      {data.status === 'calibrated' && data.rectified_url ? (
        <>
          <MeasureWorkspace capture={data} />
          <ComparisonCard captureId={data.id} />
          <ReportsCard captureId={data.id} />
        </>
      ) : null}

      <ConfirmDialog
        open={confirmOpen}
        onOpenChange={setConfirmOpen}
        title="Delete this capture?"
        description={`"${data.original_name}" and its rectified image will be permanently removed.`}
        loading={remove.isPending}
        onConfirm={handleDelete}
      />
    </div>
  )
}

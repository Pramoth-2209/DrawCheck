import { useState } from 'react'
import { ArrowLeftIcon, DownloadIcon, FileJsonIcon, Trash2Icon } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { ResultsTable } from '@/components/measure/ResultsTable'
import { SummaryTiles } from '@/components/measure/SummaryTiles'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useDeleteReport, useReport } from '@/hooks/useReports'
import { apiErrorMessage, reportJsonUrl } from '@/lib/api'
import { formatDate } from '@/lib/format'

interface CalibrationSnapshot {
  px_per_mm?: number
  source_px_per_mm?: number
  marker_size_mm?: number
  markers_detected?: number
  quality_score?: number
  sharpness?: number
  warnings?: string[]
}

export default function ReportDetail() {
  const { id } = useParams()
  const reportId = Number(id)
  const navigate = useNavigate()

  const report = useReport(reportId)
  const remove = useDeleteReport(report.data?.capture_id ?? 0)
  const [confirmOpen, setConfirmOpen] = useState(false)

  if (Number.isFinite(reportId) && report.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-24 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    )
  }

  if (report.isError || !report.data) {
    return (
      <div className="space-y-4">
        <Button variant="ghost" size="sm" nativeButton={false} render={<Link to="/" />}>
          <ArrowLeftIcon />
          Back to dashboard
        </Button>
        <Card>
          <CardContent className="py-10 text-center">
            <p className="text-sm font-medium text-destructive">Report not found</p>
            <p className="mt-1 text-xs text-muted-foreground">{apiErrorMessage(report.error)}</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  const data = report.data
  const calibration = data.calibration as CalibrationSnapshot | null

  const handleDelete = () => {
    remove.mutate(data.id, {
      onSuccess: () => {
        toast.success('Report deleted')
        navigate(`/captures/${data.capture_id}`)
      },
      onError: (error) => toast.error(apiErrorMessage(error)),
    })
  }

  const calibrationMetrics = calibration
    ? [
        { label: 'Rectified scale', value: `${calibration.px_per_mm ?? '—'} px/mm` },
        { label: 'Photo scale', value: `${calibration.source_px_per_mm ?? '—'} px/mm` },
        { label: 'Marker size', value: `${calibration.marker_size_mm ?? '—'} mm` },
        { label: 'Quality score', value: `${calibration.quality_score ?? '—'} / 100` },
        { label: 'Sharpness', value: String(calibration.sharpness ?? '—') },
        { label: 'Markers detected', value: String(calibration.markers_detected ?? '—') },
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
            render={<Link to={`/captures/${data.capture_id}`} />}
          >
            <ArrowLeftIcon />
            Back to capture
          </Button>
          <h1 className="truncate text-2xl font-semibold tracking-tight">Accuracy report</h1>
          <p className="truncate text-sm text-muted-foreground">
            {data.title} · generated {formatDate(data.created_at)}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {data.pdf_url ? (
            <Button nativeButton={false} render={<a href={data.pdf_url} target="_blank" rel="noreferrer" />}>
              <DownloadIcon />
              Download PDF
            </Button>
          ) : null}
          <Button
            variant="outline"
            nativeButton={false}
            render={<a href={reportJsonUrl(data.id)} />}
          >
            <FileJsonIcon />
            JSON
          </Button>
          <Button variant="destructive" onClick={() => setConfirmOpen(true)}>
            <Trash2Icon />
            Delete
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Summary</CardTitle>
          <CardDescription>Snapshot taken when the report was generated.</CardDescription>
        </CardHeader>
        <CardContent>
          <SummaryTiles summary={data.summary} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Annotated capture</CardTitle>
          <CardDescription>
            Measurement lines coloured by result: green = PASS, red = FAIL, blue = unlinked.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {data.annotated_url ? (
            <div className="flex items-center justify-center overflow-hidden rounded-lg border bg-muted/40 p-2">
              <img
                src={data.annotated_url}
                alt="Annotated capture"
                className="max-h-[70vh] w-auto max-w-full object-contain"
              />
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No annotated image available.</p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Dimension results</CardTitle>
          <CardDescription>
            {data.items.length} dimension(s) compared against the measured values.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {data.items.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              This report has no dimensions. Add dimensions to the drawing and regenerate.
            </p>
          ) : (
            <ResultsTable items={data.items} />
          )}
        </CardContent>
      </Card>

      {calibration ? (
        <Card>
          <CardHeader>
            <CardTitle>Calibration</CardTitle>
            <CardDescription>ArUco calibration used for this report.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {calibrationMetrics.map((metric) => (
                <div key={metric.label} className="rounded-lg border p-3">
                  <dt className="text-xs text-muted-foreground">{metric.label}</dt>
                  <dd className="mt-1 text-lg font-semibold tabular-nums">{metric.value}</dd>
                </div>
              ))}
            </dl>
            {calibration.warnings && calibration.warnings.length > 0 ? (
              <ul className="list-disc space-y-1 pl-5 text-sm text-muted-foreground">
                {calibration.warnings.map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </ul>
            ) : null}
          </CardContent>
        </Card>
      ) : null}

      <ConfirmDialog
        open={confirmOpen}
        onOpenChange={setConfirmOpen}
        title="Delete this report?"
        description="The PDF, annotated image and saved snapshot will be permanently removed."
        loading={remove.isPending}
        onConfirm={handleDelete}
      />
    </div>
  )
}

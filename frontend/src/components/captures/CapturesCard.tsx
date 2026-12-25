import { useState } from 'react'
import { CircleCheckIcon, CircleXIcon, ClockIcon, DownloadIcon, UploadIcon } from 'lucide-react'
import { Link } from 'react-router-dom'

import { CaptureUploadDialog } from '@/components/captures/CaptureUploadDialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useCaptures } from '@/hooks/useCaptures'
import type { CaptureStatus } from '@/lib/api'
import { apiErrorMessage, boardUrl } from '@/lib/api'
import { formatDate } from '@/lib/format'

export function CaptureStatusBadge({ status }: { status: CaptureStatus }) {
  if (status === 'calibrated') {
    return (
      <Badge
        variant="outline"
        className="border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400"
      >
        <CircleCheckIcon />
        Calibrated
      </Badge>
    )
  }
  if (status === 'failed') {
    return (
      <Badge variant="outline" className="border-destructive/30 bg-destructive/10 text-destructive">
        <CircleXIcon />
        Failed
      </Badge>
    )
  }
  return (
    <Badge variant="outline" className="text-muted-foreground">
      <ClockIcon />
      Pending
    </Badge>
  )
}

export function CapturesCard({ drawingId }: { drawingId: number }) {
  const captures = useCaptures(drawingId)
  const [uploadOpen, setUploadOpen] = useState(false)
  const items = captures.data ?? []

  return (
    <Card>
      <CardHeader>
        <CardTitle>Capture &amp; calibrate</CardTitle>
        <CardDescription>
          Photograph the finished part with the ArUco marker visible. The photo is rectified
          to a top-down millimetre view.
        </CardDescription>
        <CardAction className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            nativeButton={false}
            render={<a href={boardUrl(50)} target="_blank" rel="noreferrer" />}
          >
            <DownloadIcon />
            Marker PDF
          </Button>
          <Button size="sm" onClick={() => setUploadOpen(true)}>
            <UploadIcon />
            Upload photo
          </Button>
        </CardAction>
      </CardHeader>

      <CardContent>
        {captures.isLoading ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 3 }).map((_, index) => (
              <Skeleton key={index} className="h-40 w-full" />
            ))}
          </div>
        ) : captures.isError ? (
          <p className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {apiErrorMessage(captures.error)}
          </p>
        ) : items.length === 0 ? (
          <div className="rounded-lg border border-dashed px-4 py-8">
            <p className="text-center text-sm font-medium">No photos yet</p>
            <ol className="mx-auto mt-3 max-w-md list-decimal space-y-1 pl-5 text-xs text-muted-foreground">
              <li>Download and print the marker PDF at 100% scale.</li>
              <li>Place the marker flat on the same plane as the part.</li>
              <li>Photograph from directly above with the marker fully visible.</li>
              <li>Upload the photo and enter the printed marker size in millimetres.</li>
            </ol>
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {items.map((capture) => (
              <Link
                key={capture.id}
                to={`/captures/${capture.id}`}
                className="group overflow-hidden rounded-lg border transition-colors hover:border-primary/40"
              >
                <div className="flex h-36 items-center justify-center overflow-hidden bg-muted/40">
                  <img
                    src={capture.rectified_url ?? capture.original_url}
                    alt={capture.original_name}
                    loading="lazy"
                    className="h-full w-full object-cover transition-transform group-hover:scale-[1.02]"
                  />
                </div>
                <div className="space-y-1.5 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="truncate text-sm font-medium">{capture.original_name}</p>
                    <CaptureStatusBadge status={capture.status} />
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {formatDate(capture.created_at)}
                    {capture.calibration
                      ? ` · quality ${capture.calibration.quality_score}`
                      : ''}
                  </p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </CardContent>

      <CaptureUploadDialog
        open={uploadOpen}
        onOpenChange={setUploadOpen}
        drawingId={drawingId}
      />
    </Card>
  )
}

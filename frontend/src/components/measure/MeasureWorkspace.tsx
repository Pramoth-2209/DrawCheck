import { useState } from 'react'
import type { MouseEvent as ReactMouseEvent } from 'react'
import { Loader2Icon, RulerIcon, ScanLineIcon, Trash2Icon } from 'lucide-react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { useDimensions } from '@/hooks/useDimensions'
import {
  useCreateMeasurement,
  useDeleteMeasurement,
  useDetectFeatures,
  useMeasurements,
  useUpdateMeasurement,
} from '@/hooks/useMeasurements'
import type { Capture, Measurement } from '@/lib/api'
import { apiErrorMessage } from '@/lib/api'

const COLOR_LINKED = '#059669'
const COLOR_AUTO = '#0284c7'
const COLOR_MANUAL = '#d97706'
const COLOR_PENDING = '#7c3aed'

function distance(p1: number[], p2: number[]): number {
  return Math.hypot(p2[0] - p1[0], p2[1] - p1[1])
}

function angleAt(p1: number[], p2: number[], p3: number[]): number {
  const v1 = [p1[0] - p2[0], p1[1] - p2[1]]
  const v2 = [p3[0] - p2[0], p3[1] - p2[1]]
  const n1 = Math.hypot(v1[0], v1[1])
  const n2 = Math.hypot(v2[0], v2[1])
  if (n1 === 0 || n2 === 0) return 0
  const cosine = Math.max(-1, Math.min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
  return (Math.acos(cosine) * 180) / Math.PI
}

function previewValue(kind: string, points: number[][], pxPerMm: number): number | null {
  if (kind === 'angle') {
    if (points.length < 3) return null
    return angleAt(points[0], points[1], points[2])
  }
  if (points.length < 2) return null
  return distance(points[0], points[1]) / pxPerMm
}

function measurementColor(measurement: Measurement): string {
  if (measurement.dimension_id !== null) return COLOR_LINKED
  return measurement.method === 'auto' ? COLOR_AUTO : COLOR_MANUAL
}

function formatValue(measurement: Measurement): string {
  const unit = measurement.kind === 'angle' ? '°' : ' mm'
  return `${measurement.value_mm}${unit}`
}

function labelPosition(points: number[][], kind: string, offset: number): [number, number] {
  if (kind === 'angle' && points.length === 3) {
    return [points[1][0], points[1][1] - offset]
  }
  const [a, b] = points
  return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - offset]
}

export function MeasureWorkspace({ capture }: { capture: Capture }) {
  const calibration = capture.calibration
  const pxPerMm = calibration?.px_per_mm ?? 1

  const [imageSize, setImageSize] = useState<{ width: number; height: number } | null>(
    calibration?.rectified_width && calibration?.rectified_height
      ? { width: calibration.rectified_width, height: calibration.rectified_height }
      : null,
  )
  const [pendingPoints, setPendingPoints] = useState<number[][]>([])
  const [selectedDimensionId, setSelectedDimensionId] = useState('none')

  const dimensions = useDimensions(capture.drawing_id)
  const measurements = useMeasurements(capture.id)
  const detect = useDetectFeatures(capture.id)
  const create = useCreateMeasurement(capture.id)
  const update = useUpdateMeasurement(capture.id)
  const remove = useDeleteMeasurement(capture.id)

  const dims = dimensions.data ?? []
  const items = measurements.data ?? []
  const selectedDimension = dims.find((item) => String(item.id) === selectedDimensionId)
  const pendingKind = selectedDimension?.kind ?? 'linear'
  const requiredPoints = pendingKind === 'angle' ? 3 : 2
  const preview = previewValue(pendingKind, pendingPoints, pxPerMm)

  const dimensionItems = [
    { value: 'none', label: 'Free measurement (no dimension)' },
    ...dims.map((dimension) => ({
      value: String(dimension.id),
      label: `${dimension.label} — ${dimension.nominal} ${dimension.unit}`,
    })),
  ]
  const linkItems = [
    { value: 'none', label: 'Not linked' },
    ...dims.map((dimension) => ({ value: String(dimension.id), label: dimension.label })),
  ]

  const handleImageClick = (event: ReactMouseEvent<SVGSVGElement>) => {
    if (!imageSize) return
    const rect = event.currentTarget.getBoundingClientRect()
    const x = ((event.clientX - rect.left) / rect.width) * imageSize.width
    const y = ((event.clientY - rect.top) / rect.height) * imageSize.height
    setPendingPoints((current) =>
      current.length >= requiredPoints ? [[x, y]] : [...current, [x, y]],
    )
  }

  const handleDetect = () => {
    detect.mutate(undefined, {
      onSuccess: (result) => toast.success(result.message),
      onError: (error) => toast.error(apiErrorMessage(error)),
    })
  }

  const handleSave = () => {
    if (pendingPoints.length !== requiredPoints) return
    create.mutate(
      {
        dimension_id: selectedDimension ? selectedDimension.id : null,
        kind: pendingKind,
        points: pendingPoints,
        label: selectedDimension?.label ?? null,
      },
      {
        onSuccess: (measurement) => {
          setPendingPoints([])
          toast.success(`Measurement saved: ${formatValue(measurement)}`)
        },
        onError: (error) => toast.error(apiErrorMessage(error)),
      },
    )
  }

  const handleLink = (id: number, value: string) => {
    update.mutate(
      { id, input: { dimension_id: value === 'none' ? null : Number(value) } },
      { onError: (error) => toast.error(apiErrorMessage(error)) },
    )
  }

  const handleDelete = (id: number) => {
    remove.mutate(id, { onError: (error) => toast.error(apiErrorMessage(error)) })
  }

  const fontSize = imageSize ? Math.max(18, imageSize.width / 55) : 22
  const strokeWidth = imageSize ? Math.max(2, imageSize.width / 380) : 3
  const pointRadius = strokeWidth * 2.4

  return (
    <Card>
      <CardHeader>
        <CardTitle>Measure &amp; compare</CardTitle>
        <CardDescription>
          Detect features automatically, or pick points on the rectified image. Values are
          computed at {pxPerMm} px/mm.
        </CardDescription>
        <CardAction>
          <Button variant="outline" size="sm" onClick={handleDetect} disabled={detect.isPending}>
            {detect.isPending ? (
              <Loader2Icon className="animate-spin" />
            ) : (
              <ScanLineIcon />
            )}
            Detect features
          </Button>
        </CardAction>
      </CardHeader>

      <CardContent>
        {measurements.isLoading ? (
          <div className="grid gap-4 lg:grid-cols-5">
            <Skeleton className="h-80 lg:col-span-3" />
            <Skeleton className="h-80 lg:col-span-2" />
          </div>
        ) : (
          <div className="grid gap-4 lg:grid-cols-5">
            {/* Image + SVG overlay */}
            <div className="lg:col-span-3">
              <div className="relative overflow-hidden rounded-xl border border-border/70 bg-muted/30">
                <img
                  src={capture.rectified_url ?? capture.original_url}
                  alt="Rectified capture"
                  className="block h-auto w-full select-none"
                  draggable={false}
                  onLoad={(event) => {
                    const image = event.currentTarget
                    if (!imageSize) {
                      setImageSize({
                        width: image.naturalWidth,
                        height: image.naturalHeight,
                      })
                    }
                  }}
                />
                {imageSize ? (
                  <svg
                    viewBox={`0 0 ${imageSize.width} ${imageSize.height}`}
                    preserveAspectRatio="none"
                    className="absolute inset-0 h-full w-full cursor-crosshair"
                    onClick={handleImageClick}
                  >
                    {items.map((measurement) => {
                      const color = measurementColor(measurement)
                      const [labelX, labelY] = labelPosition(
                        measurement.points,
                        measurement.kind,
                        fontSize * 0.7,
                      )
                      return (
                        <g key={measurement.id}>
                          {measurement.kind === 'angle' && measurement.points.length === 3 ? (
                            <polyline
                              points={measurement.points.map((p) => p.join(',')).join(' ')}
                              fill="none"
                              stroke={color}
                              strokeWidth={strokeWidth}
                            />
                          ) : (
                            <line
                              x1={measurement.points[0][0]}
                              y1={measurement.points[0][1]}
                              x2={measurement.points[1][0]}
                              y2={measurement.points[1][1]}
                              stroke={color}
                              strokeWidth={strokeWidth}
                            />
                          )}
                          {measurement.points.map((point, index) => (
                            <circle
                              key={index}
                              cx={point[0]}
                              cy={point[1]}
                              r={pointRadius}
                              fill={color}
                              stroke="#ffffff"
                              strokeWidth={strokeWidth / 2}
                            />
                          ))}
                          <text
                            x={labelX}
                            y={labelY}
                            fontSize={fontSize}
                            fontWeight={700}
                            fill={color}
                            stroke="#ffffff"
                            strokeWidth={fontSize / 5}
                            paintOrder="stroke"
                            textAnchor="middle"
                          >
                            {formatValue(measurement)}
                          </text>
                        </g>
                      )
                    })}

                    {pendingPoints.length > 0 ? (
                      <g>
                        {pendingKind === 'angle' && pendingPoints.length >= 2 ? (
                          <polyline
                            points={pendingPoints.map((p) => p.join(',')).join(' ')}
                            fill="none"
                            stroke={COLOR_PENDING}
                            strokeWidth={strokeWidth}
                            strokeDasharray={`${strokeWidth * 4} ${strokeWidth * 3}`}
                          />
                        ) : pendingPoints.length === 2 ? (
                          <line
                            x1={pendingPoints[0][0]}
                            y1={pendingPoints[0][1]}
                            x2={pendingPoints[1][0]}
                            y2={pendingPoints[1][1]}
                            stroke={COLOR_PENDING}
                            strokeWidth={strokeWidth}
                            strokeDasharray={`${strokeWidth * 4} ${strokeWidth * 3}`}
                          />
                        ) : null}
                        {pendingPoints.map((point, index) => (
                          <circle
                            key={index}
                            cx={point[0]}
                            cy={point[1]}
                            r={pointRadius}
                            fill={COLOR_PENDING}
                            stroke="#ffffff"
                            strokeWidth={strokeWidth / 2}
                          />
                        ))}
                      </g>
                    ) : null}
                  </svg>
                ) : null}
              </div>
              <p className="mt-2 text-xs text-muted-foreground">
                Click on the image to pick points. Blue = auto-detected, amber = manual,
                green = linked to a dimension.
              </p>
            </div>

            {/* Controls + measurement list */}
            <div className="space-y-4 lg:col-span-2">
              <div className="space-y-3 rounded-xl border border-border/70 bg-muted/20 p-4">
                <p className="text-sm font-semibold">New measurement</p>

                <div className="grid gap-1.5">
                  <Label htmlFor="measure-dimension">Measure against</Label>
                  <Select
                    items={dimensionItems}
                    value={selectedDimensionId}
                    onValueChange={(value) => {
                      setSelectedDimensionId(value as string)
                      setPendingPoints([])
                    }}
                  >
                    <SelectTrigger id="measure-dimension" className="w-full">
                      <SelectValue placeholder="Free measurement" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="none">Free measurement (no dimension)</SelectItem>
                      {dims.map((dimension) => (
                        <SelectItem key={dimension.id} value={String(dimension.id)}>
                          {dimension.label} — {dimension.nominal} {dimension.unit}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <p className="text-xs text-muted-foreground">
                  {pendingKind === 'angle'
                    ? 'Click 3 points: first arm, vertex, second arm.'
                    : 'Click 2 points on the image.'}
                </p>

                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">Points picked</span>
                  <span className="tabular-nums">
                    {pendingPoints.length} / {requiredPoints}
                  </span>
                </div>

                {preview !== null ? (
                  <div className="rounded-md bg-muted px-3 py-2 text-sm">
                    Measured:{' '}
                    <span className="font-semibold tabular-nums">
                      {preview.toFixed(2)}
                      {pendingKind === 'angle' ? '°' : ' mm'}
                    </span>
                  </div>
                ) : null}

                <div className="flex gap-2">
                  <Button
                    size="sm"
                    onClick={handleSave}
                    disabled={pendingPoints.length !== requiredPoints || create.isPending}
                  >
                    {create.isPending ? (
                      <Loader2Icon className="animate-spin" />
                    ) : (
                      <RulerIcon />
                    )}
                    Save measurement
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setPendingPoints([])}
                    disabled={pendingPoints.length === 0}
                  >
                    Clear
                  </Button>
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-sm font-medium">Measurements ({items.length})</p>
                {items.length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    No measurements yet. Use “Detect features” or pick points on the image.
                  </p>
                ) : (
                  <ul className="space-y-2">
                    {items.map((measurement) => (
                      <li key={measurement.id} className="space-y-2 rounded-xl border border-border/70 p-3">
                        <div className="flex items-center justify-between gap-2">
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium">
                              {measurement.label ?? 'Measurement'}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              {formatValue(measurement)} · {measurement.method}
                            </p>
                          </div>
                          <Button
                            variant="ghost"
                            size="icon-sm"
                            onClick={() => handleDelete(measurement.id)}
                            aria-label="Delete measurement"
                          >
                            <Trash2Icon className="text-destructive" />
                          </Button>
                        </div>
                        <Select
                          items={linkItems}
                          value={
                            measurement.dimension_id !== null
                              ? String(measurement.dimension_id)
                              : 'none'
                          }
                          onValueChange={(value) => handleLink(measurement.id, value as string)}
                        >
                          <SelectTrigger size="sm" className="w-full">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="none">Not linked</SelectItem>
                            {dims.map((dimension) => (
                              <SelectItem key={dimension.id} value={String(dimension.id)}>
                                {dimension.label}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

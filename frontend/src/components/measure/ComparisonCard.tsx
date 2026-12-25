import { CircleCheckIcon, CircleXIcon, MinusCircleIcon } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useComparison } from '@/hooks/useMeasurements'
import type { ComparisonItem } from '@/lib/api'
import { apiErrorMessage } from '@/lib/api'

function formatTolerance(item: ComparisonItem): string {
  if (item.tol_plus === 0 && item.tol_minus === 0) return '—'
  if (item.tol_plus === item.tol_minus) return `±${item.tol_plus}`
  return `+${item.tol_plus} / −${item.tol_minus}`
}

function formatSigned(value: number): string {
  const rounded = Math.round(value * 100) / 100
  if (rounded > 0) return `+${rounded}`
  if (rounded < 0) return `−${Math.abs(rounded)}`
  return '0'
}

function StatusBadge({ status }: { status: ComparisonItem['status'] }) {
  if (status === 'pass') {
    return (
      <Badge
        variant="outline"
        className="border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400"
      >
        <CircleCheckIcon />
        PASS
      </Badge>
    )
  }
  if (status === 'fail') {
    return (
      <Badge variant="outline" className="border-destructive/30 bg-destructive/10 text-destructive">
        <CircleXIcon />
        FAIL
      </Badge>
    )
  }
  return (
    <Badge variant="outline" className="text-muted-foreground">
      <MinusCircleIcon />
      Unmeasured
    </Badge>
  )
}

export function ComparisonCard({ captureId }: { captureId: number }) {
  const comparison = useComparison(captureId)

  if (comparison.isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Accuracy results</CardTitle>
          <CardDescription>Comparing drawing dimensions with measured values.</CardDescription>
        </CardHeader>
        <CardContent>
          <Skeleton className="h-40 w-full" />
        </CardContent>
      </Card>
    )
  }

  if (comparison.isError || !comparison.data) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Accuracy results</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {apiErrorMessage(comparison.error)}
          </p>
        </CardContent>
      </Card>
    )
  }

  const { items, summary } = comparison.data

  const tiles = [
    { label: 'Passed', value: String(summary.passed), tone: 'text-emerald-600 dark:text-emerald-400' },
    {
      label: 'Failed',
      value: String(summary.failed),
      tone: summary.failed > 0 ? 'text-destructive' : undefined,
    },
    { label: 'Unmeasured', value: String(summary.unmeasured), tone: undefined },
    {
      label: 'Pass rate',
      value: summary.pass_rate !== null ? `${summary.pass_rate}%` : '—',
      tone: undefined,
    },
    {
      label: 'Overall accuracy',
      value: summary.overall_accuracy !== null ? `${summary.overall_accuracy}%` : '—',
      tone: undefined,
    },
    {
      label: 'Max deviation',
      value: summary.max_abs_deviation !== null ? `${summary.max_abs_deviation} mm` : '—',
      tone: undefined,
    },
  ]

  return (
    <Card>
      <CardHeader>
        <CardTitle>Accuracy results</CardTitle>
        <CardDescription>
          Drawing dimensions compared with the measurements linked to them on this capture.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {tiles.map((tile) => (
            <div key={tile.label} className="rounded-lg border p-3">
              <dt className="text-xs text-muted-foreground">{tile.label}</dt>
              <dd className={`mt-1 text-xl font-semibold tabular-nums ${tile.tone ?? ''}`}>
                {tile.value}
              </dd>
            </div>
          ))}
        </dl>

        {items.length === 0 ? (
          <div className="rounded-lg border border-dashed px-4 py-8 text-center">
            <p className="text-sm font-medium">No dimensions on this drawing yet</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Add dimensions to the drawing, then link measurements to them.
            </p>
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Dimension</TableHead>
                <TableHead>Nominal</TableHead>
                <TableHead>Tolerance</TableHead>
                <TableHead>Measured</TableHead>
                <TableHead>Deviation</TableHead>
                <TableHead>Accuracy</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((item) => (
                <TableRow key={item.dimension_id}>
                  <TableCell className="max-w-[220px]">
                    <span className="block truncate font-medium">{item.label}</span>
                    <span className="text-xs text-muted-foreground capitalize">{item.kind}</span>
                  </TableCell>
                  <TableCell className="tabular-nums">
                    {item.nominal} {item.unit}
                  </TableCell>
                  <TableCell className="tabular-nums">{formatTolerance(item)}</TableCell>
                  <TableCell className="tabular-nums">
                    {item.measured !== null ? `${item.measured} ${item.unit}` : '—'}
                  </TableCell>
                  <TableCell className="tabular-nums">
                    {item.deviation !== null
                      ? `${formatSigned(item.deviation)} ${item.unit}`
                      : '—'}
                  </TableCell>
                  <TableCell className="tabular-nums">
                    {item.accuracy_pct !== null ? `${item.accuracy_pct}%` : '—'}
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={item.status} />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  )
}

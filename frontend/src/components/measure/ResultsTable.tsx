import { CircleCheckIcon, CircleXIcon, MinusCircleIcon } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import type { ComparisonItem } from '@/lib/api'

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

export function StatusBadge({ status }: { status: ComparisonItem['status'] }) {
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

export function ResultsTable({ items }: { items: ComparisonItem[] }) {
  return (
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
              {item.deviation !== null ? `${formatSigned(item.deviation)} ${item.unit}` : '—'}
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
  )
}

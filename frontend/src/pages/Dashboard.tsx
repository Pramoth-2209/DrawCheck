import { ArrowRightIcon, CircleCheckIcon, CircleXIcon, ClockIcon, FileStackIcon } from 'lucide-react'
import { Link } from 'react-router-dom'

import { StatusBadge } from '@/components/drawings/StatusBadge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useDrawings, useStats } from '@/hooks/useDrawings'
import { formatDate } from '@/lib/format'

const PIPELINE = [
  { module: 'M0', name: 'Foundation', state: 'done' },
  { module: 'M1', name: 'Drawing ingestion', state: 'done' },
  { module: 'M2', name: 'Parameter extraction', state: 'next' },
  { module: 'M3', name: 'Calibration (ArUco)', state: 'planned' },
  { module: 'M4', name: 'Measurement engine', state: 'planned' },
  { module: 'M5', name: 'Comparison & tolerance', state: 'planned' },
  { module: 'M6', name: 'Accuracy report', state: 'planned' },
]

export default function Dashboard() {
  const stats = useStats()
  const recent = useDrawings(1, 5)

  const cards = [
    {
      label: 'Total drawings',
      value: stats.data?.total,
      icon: FileStackIcon,
      hint: 'Uploaded reference drawings',
    },
    {
      label: 'Processed',
      value: stats.data?.processed,
      icon: CircleCheckIcon,
      hint: 'Ready for extraction',
    },
    {
      label: 'Failed',
      value: stats.data?.failed,
      icon: CircleXIcon,
      hint: 'Could not be rasterized',
    },
    {
      label: 'Pending',
      value: stats.data?.uploaded,
      icon: ClockIcon,
      hint: 'Awaiting processing',
    },
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
          <p className="text-sm text-muted-foreground">
            Drawing-based measurement and accuracy verification.
          </p>
        </div>
        <Button nativeButton={false} render={<Link to="/drawings" />}>
          Manage drawings
          <ArrowRightIcon />
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((card) => (
          <Card key={card.label} size="sm">
            <CardHeader>
              <CardDescription className="flex items-center gap-1.5">
                <card.icon className="size-3.5" />
                {card.label}
              </CardDescription>
              <CardTitle className="text-2xl tabular-nums">
                {stats.isLoading ? <Skeleton className="h-7 w-10" /> : (card.value ?? 0)}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-xs text-muted-foreground">{card.hint}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <CardHeader>
            <CardTitle>Recent drawings</CardTitle>
            <CardDescription>The five most recent uploads.</CardDescription>
          </CardHeader>
          <CardContent>
            {recent.isLoading ? (
              <div className="space-y-2">
                {Array.from({ length: 3 }).map((_, index) => (
                  <Skeleton key={index} className="h-12 w-full" />
                ))}
              </div>
            ) : recent.data && recent.data.items.length > 0 ? (
              <ul className="divide-y">
                {recent.data.items.map((drawing) => (
                  <li key={drawing.id}>
                    <Link
                      to={`/drawings/${drawing.id}`}
                      className="flex items-center gap-3 py-2.5 transition-colors hover:text-foreground"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium">{drawing.original_name}</p>
                        <p className="text-xs text-muted-foreground">
                          {formatDate(drawing.created_at)}
                        </p>
                      </div>
                      <StatusBadge status={drawing.status} />
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="rounded-lg border border-dashed px-4 py-8 text-center">
                <p className="text-sm font-medium">No drawings yet</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Upload a JPG, PNG or PDF to get started.
                </p>
                <Button
                  className="mt-3"
                  size="sm"
                  nativeButton={false}
                  render={<Link to="/drawings" />}
                >
                  Upload a drawing
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Build pipeline</CardTitle>
            <CardDescription>Modules delivered so far.</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="space-y-2">
              {PIPELINE.map((item) => (
                <li key={item.module} className="flex items-center gap-2 text-sm">
                  <span className="w-8 shrink-0 font-mono text-xs text-muted-foreground">
                    {item.module}
                  </span>
                  <span className="flex-1 truncate">{item.name}</span>
                  <span
                    className={
                      item.state === 'done'
                        ? 'text-xs font-medium text-emerald-600 dark:text-emerald-400'
                        : item.state === 'next'
                          ? 'text-xs font-medium text-amber-600 dark:text-amber-400'
                          : 'text-xs text-muted-foreground'
                    }
                  >
                    {item.state}
                  </span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

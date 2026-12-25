import {
  ArrowRightIcon,
  BookOpenIcon,
  CheckIcon,
  CircleCheckIcon,
  CircleXIcon,
  ClockIcon,
  FileStackIcon,
  FileTextIcon,
  ImageIcon,
  SparklesIcon,
} from 'lucide-react'
import { Link } from 'react-router-dom'

import { EmptyState } from '@/components/common/EmptyState'
import { StatusBadge } from '@/components/drawings/StatusBadge'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Skeleton } from '@/components/ui/skeleton'
import { useDrawings, useStats } from '@/hooks/useDrawings'
import { fileKind, formatDate } from '@/lib/format'
import { cn } from '@/lib/utils'

const API_DOCS_URL = 'http://127.0.0.1:8000/docs'

const PIPELINE = [
  { module: 'M0', name: 'Foundation' },
  { module: 'M1', name: 'Drawing ingestion' },
  { module: 'M2', name: 'Parameter extraction' },
  { module: 'M3', name: 'Calibration (ArUco)' },
  { module: 'M4', name: 'Measurement engine' },
  { module: 'M5', name: 'Comparison & tolerance' },
  { module: 'M6', name: 'Accuracy report' },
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
      tone: 'bg-primary/10 text-primary',
    },
    {
      label: 'Processed',
      value: stats.data?.processed,
      icon: CircleCheckIcon,
      hint: 'Ready for extraction',
      tone: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400',
    },
    {
      label: 'Failed',
      value: stats.data?.failed,
      icon: CircleXIcon,
      hint: 'Could not be rasterized',
      tone: 'bg-destructive/10 text-destructive',
    },
    {
      label: 'Pending',
      value: stats.data?.uploaded,
      icon: ClockIcon,
      hint: 'Awaiting processing',
      tone: 'bg-amber-500/10 text-amber-600 dark:text-amber-400',
    },
  ]

  return (
    <div className="space-y-8">
      {/* Hero */}
      <section className="animate-rise relative overflow-hidden rounded-3xl border border-border/70 bg-card p-6 shadow-[0_1px_2px_0_rgb(0_0_0/0.04),0_24px_60px_-30px_rgb(0_0_0/0.25)] md:p-10">
        <div
          aria-hidden
          className="surface-grid pointer-events-none absolute inset-0 opacity-60 [mask-image:radial-gradient(70%_70%_at_100%_0%,black,transparent)]"
        />
        <div
          aria-hidden
          className="pointer-events-none absolute -top-24 -right-24 size-72 rounded-full bg-primary/20 blur-3xl"
        />
        <div className="relative max-w-2xl">
          <Badge variant="outline" className="mb-4 border-primary/20 bg-primary/5 text-primary">
            <SparklesIcon />
            Drawing-based verification
          </Badge>
          <h1 className="text-3xl font-semibold tracking-tight text-balance md:text-4xl">
            From drawing to verified part, in one photo.
          </h1>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-muted-foreground md:text-base">
            Upload a drawing, photograph the finished part with the ArUco marker, and get a
            dimension-by-dimension PASS / FAIL accuracy report.
          </p>
          <div className="mt-6 flex flex-wrap items-center gap-2">
            <Button size="lg" nativeButton={false} render={<Link to="/drawings" />}>
              Open drawings
              <ArrowRightIcon />
            </Button>
            <Button
              size="lg"
              variant="outline"
              nativeButton={false}
              render={<a href={API_DOCS_URL} target="_blank" rel="noreferrer" />}
            >
              <BookOpenIcon />
              API reference
            </Button>
          </div>
        </div>
      </section>

      {/* Stats */}
      <div className="animate-rise-delay-1 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((card) => (
          <Card
            key={card.label}
            size="sm"
            className="transition-shadow duration-300 hover:shadow-[0_1px_2px_0_rgb(0_0_0/0.04),0_18px_40px_-20px_rgb(0_0_0/0.25)]"
          >
            <CardContent className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-xs font-medium text-muted-foreground">{card.label}</p>
                <div className="mt-1.5 text-3xl font-semibold tracking-tight tabular-nums">
                  {stats.isLoading ? <Skeleton className="h-8 w-12" /> : (card.value ?? 0)}
                </div>
                <p className="mt-1 truncate text-xs text-muted-foreground">{card.hint}</p>
              </div>
              <div
                className={cn(
                  'flex size-10 shrink-0 items-center justify-center rounded-xl',
                  card.tone,
                )}
              >
                <card.icon className="size-5" />
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="animate-rise-delay-2 grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <CardHeader>
            <CardTitle>Recent drawings</CardTitle>
            <CardDescription>The five most recent uploads.</CardDescription>
          </CardHeader>
          <CardContent>
            {recent.isLoading ? (
              <div className="space-y-2">
                {Array.from({ length: 3 }).map((_, index) => (
                  <Skeleton key={index} className="h-14 w-full rounded-xl" />
                ))}
              </div>
            ) : recent.data && recent.data.items.length > 0 ? (
              <ul className="-mx-2 space-y-1">
                {recent.data.items.map((drawing) => (
                  <li key={drawing.id}>
                    <Link
                      to={`/drawings/${drawing.id}`}
                      className="group flex items-center gap-3 rounded-xl px-2 py-2 transition-colors hover:bg-muted/60"
                    >
                      <div className="flex size-11 shrink-0 items-center justify-center overflow-hidden rounded-lg border bg-muted/40">
                        {drawing.thumb_url ? (
                          <img
                            src={drawing.thumb_url}
                            alt=""
                            loading="lazy"
                            className="h-full w-full object-cover"
                          />
                        ) : fileKind(drawing.mime_type) === 'pdf' ? (
                          <FileTextIcon className="size-4 text-muted-foreground" />
                        ) : (
                          <ImageIcon className="size-4 text-muted-foreground" />
                        )}
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-medium">{drawing.original_name}</p>
                        <p className="text-xs text-muted-foreground">
                          {formatDate(drawing.created_at)}
                        </p>
                      </div>
                      <StatusBadge status={drawing.status} />
                      <ArrowRightIcon className="size-4 -translate-x-1 text-muted-foreground/0 transition-all group-hover:translate-x-0 group-hover:text-muted-foreground" />
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState
                icon={FileStackIcon}
                title="No drawings yet"
                description="Upload a JPG, PNG or PDF drawing to get started."
                action={
                  <Button size="sm" nativeButton={false} render={<Link to="/drawings" />}>
                    Upload a drawing
                  </Button>
                }
              />
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Build pipeline</CardTitle>
            <CardDescription>All seven modules delivered.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <div className="mb-1.5 flex items-center justify-between text-xs">
                <span className="text-muted-foreground">Completion</span>
                <span className="font-semibold tabular-nums">7 / 7</span>
              </div>
              <Progress value={100} />
            </div>
            <ul className="space-y-0.5">
              {PIPELINE.map((item) => (
                <li key={item.module} className="flex items-center gap-3 rounded-lg px-1 py-1.5 text-sm">
                  <span className="flex size-5 shrink-0 items-center justify-center rounded-full bg-emerald-500/12 text-emerald-600 dark:text-emerald-400">
                    <CheckIcon className="size-3" />
                  </span>
                  <span className="w-7 shrink-0 font-mono text-[11px] text-muted-foreground">
                    {item.module}
                  </span>
                  <span className="flex-1 truncate">{item.name}</span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

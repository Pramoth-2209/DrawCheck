import type { ComparisonSummary } from '@/lib/api'

export function SummaryTiles({ summary }: { summary: ComparisonSummary }) {
  const tiles = [
    {
      label: 'Passed',
      value: String(summary.passed),
      tone: 'text-emerald-600 dark:text-emerald-400',
    },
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
  )
}

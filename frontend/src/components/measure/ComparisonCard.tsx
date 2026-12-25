import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { ResultsTable } from '@/components/measure/ResultsTable'
import { SummaryTiles } from '@/components/measure/SummaryTiles'
import { useComparison } from '@/hooks/useMeasurements'
import { apiErrorMessage } from '@/lib/api'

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

  return (
    <Card>
      <CardHeader>
        <CardTitle>Accuracy results</CardTitle>
        <CardDescription>
          Drawing dimensions compared with the measurements linked to them on this capture.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        <SummaryTiles summary={summary} />

        {items.length === 0 ? (
          <div className="rounded-lg border border-dashed px-4 py-8 text-center">
            <p className="text-sm font-medium">No dimensions on this drawing yet</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Add dimensions to the drawing, then link measurements to them.
            </p>
          </div>
        ) : (
          <ResultsTable items={items} />
        )}
      </CardContent>
    </Card>
  )
}

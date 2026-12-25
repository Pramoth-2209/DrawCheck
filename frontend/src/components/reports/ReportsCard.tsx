import { FileTextIcon, Loader2Icon } from 'lucide-react'
import { Link } from 'react-router-dom'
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
import { Skeleton } from '@/components/ui/skeleton'
import { useGenerateReport, useReports } from '@/hooks/useReports'
import { apiErrorMessage } from '@/lib/api'
import { formatDate } from '@/lib/format'

export function ReportsCard({ captureId }: { captureId: number }) {
  const reports = useReports(captureId)
  const generate = useGenerateReport(captureId)

  const handleGenerate = () => {
    generate.mutate(undefined, {
      onSuccess: (report) => toast.success('Report generated', { description: report.title }),
      onError: (error) => toast.error(apiErrorMessage(error)),
    })
  }

  const items = reports.data ?? []

  return (
    <Card>
      <CardHeader>
        <CardTitle>Accuracy report</CardTitle>
        <CardDescription>
          Generate a PDF with the annotated capture, results table and calibration summary.
        </CardDescription>
        <CardAction>
          <Button size="sm" onClick={handleGenerate} disabled={generate.isPending}>
            {generate.isPending ? (
              <Loader2Icon className="animate-spin" />
            ) : (
              <FileTextIcon />
            )}
            Generate report
          </Button>
        </CardAction>
      </CardHeader>

      <CardContent>
        {reports.isLoading ? (
          <Skeleton className="h-16 w-full" />
        ) : reports.isError ? (
          <p className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {apiErrorMessage(reports.error)}
          </p>
        ) : items.length === 0 ? (
          <div className="rounded-lg border border-dashed px-4 py-6 text-center">
            <p className="text-sm font-medium">No reports yet</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Generate a report once measurements are linked to dimensions.
            </p>
          </div>
        ) : (
          <ul className="divide-y">
            {items.map((report) => (
              <li key={report.id} className="flex flex-wrap items-center gap-3 py-3">
                <div className="min-w-0 flex-1">
                  <Link
                    to={`/reports/${report.id}`}
                    className="block truncate text-sm font-medium hover:underline"
                  >
                    {report.title}
                  </Link>
                  <p className="text-xs text-muted-foreground">
                    {formatDate(report.created_at)} · {report.summary.passed} passed ·{' '}
                    {report.summary.failed} failed · {report.summary.unmeasured} unmeasured
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    nativeButton={false}
                    render={<Link to={`/reports/${report.id}`} />}
                  >
                    View
                  </Button>
                  {report.pdf_url ? (
                    <Button
                      variant="outline"
                      size="sm"
                      nativeButton={false}
                      render={
                        <a href={report.pdf_url} target="_blank" rel="noreferrer" />
                      }
                    >
                      PDF
                    </Button>
                  ) : null}
                </div>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}

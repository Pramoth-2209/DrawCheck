import { useState } from 'react'
import { ChevronLeftIcon, ChevronRightIcon, FileStackIcon, UploadIcon } from 'lucide-react'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { EmptyState } from '@/components/common/EmptyState'
import { DrawingTable } from '@/components/drawings/DrawingTable'
import { UploadDialog } from '@/components/drawings/UploadDialog'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useDeleteDrawing, useDrawings } from '@/hooks/useDrawings'
import type { Drawing } from '@/lib/api'
import { apiErrorMessage } from '@/lib/api'

const PAGE_SIZE = 10

export default function Drawings() {
  const [page, setPage] = useState(1)
  const [uploadOpen, setUploadOpen] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState<Drawing | null>(null)

  const drawings = useDrawings(page, PAGE_SIZE)
  const remove = useDeleteDrawing()

  const total = drawings.data?.total ?? 0
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const items = drawings.data?.items ?? []

  const handleDelete = () => {
    if (!deleteTarget) return
    remove.mutate(deleteTarget.id, {
      onSuccess: () => {
        toast.success('Drawing deleted', { description: deleteTarget.original_name })
        setDeleteTarget(null)
        if (items.length === 1 && page > 1) setPage((current) => current - 1)
      },
      onError: (error) => toast.error(apiErrorMessage(error)),
    })
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Library"
        title="Drawings"
        description="Upload reference drawings. PDFs are rasterized at 300 DPI for later extraction."
        actions={
          <Button onClick={() => setUploadOpen(true)}>
            <UploadIcon />
            Upload drawing
          </Button>
        }
      />

      <Card>
        <CardContent>
          {drawings.isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 5 }).map((_, index) => (
                <Skeleton key={index} className="h-14 w-full rounded-xl" />
              ))}
            </div>
          ) : drawings.isError ? (
            <div className="rounded-xl border border-destructive/30 bg-destructive/5 px-4 py-8 text-center">
              <p className="text-sm font-medium text-destructive">Could not load drawings</p>
              <p className="mt-1 text-xs text-muted-foreground">{apiErrorMessage(drawings.error)}</p>
              <Button className="mt-3" size="sm" variant="outline" onClick={() => drawings.refetch()}>
                Try again
              </Button>
            </div>
          ) : items.length === 0 ? (
            <EmptyState
              icon={FileStackIcon}
              title="No drawings uploaded yet"
              description="Add a JPG, PNG or PDF drawing to begin."
              action={
                <Button size="sm" onClick={() => setUploadOpen(true)}>
                  Upload your first drawing
                </Button>
              }
            />
          ) : (
            <DrawingTable
              items={items}
              onDelete={setDeleteTarget}
              deletingId={remove.isPending ? remove.variables : null}
            />
          )}
        </CardContent>
      </Card>

      {total > 0 ? (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <p>
            Showing {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, total)} of {total}
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((current) => Math.max(1, current - 1))}
              disabled={page <= 1}
            >
              <ChevronLeftIcon />
              Previous
            </Button>
            <span className="tabular-nums">
              {page} / {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((current) => Math.min(totalPages, current + 1))}
              disabled={page >= totalPages}
            >
              Next
              <ChevronRightIcon />
            </Button>
          </div>
        </div>
      ) : null}

      <UploadDialog open={uploadOpen} onOpenChange={setUploadOpen} />

      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null)
        }}
        title="Delete this drawing?"
        description={
          deleteTarget
            ? `"${deleteTarget.original_name}" and its generated files will be permanently removed.`
            : ''
        }
        loading={remove.isPending}
        onConfirm={handleDelete}
      />
    </div>
  )
}

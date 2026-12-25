import { useState } from 'react'
import { PencilIcon, PlusIcon, SparklesIcon, Trash2Icon } from 'lucide-react'
import { toast } from 'sonner'

import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { DimensionFormDialog } from '@/components/dimensions/DimensionFormDialog'
import { ExtractDialog } from '@/components/dimensions/ExtractDialog'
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useDeleteDimension, useDimensions } from '@/hooks/useDimensions'
import type { Dimension, DimensionSource } from '@/lib/api'
import { apiErrorMessage } from '@/lib/api'

function formatTolerance(dimension: Dimension): string {
  if (dimension.tol_plus === 0 && dimension.tol_minus === 0) return '—'
  if (dimension.tol_plus === dimension.tol_minus) return `±${dimension.tol_plus}`
  return `+${dimension.tol_plus} / −${dimension.tol_minus}`
}

function SourceBadge({ source }: { source: DimensionSource }) {
  if (source === 'pdf_text') {
    return (
      <Badge variant="outline" className="border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-400">
        PDF text
      </Badge>
    )
  }
  if (source === 'ocr') {
    return (
      <Badge variant="outline" className="border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-400">
        OCR
      </Badge>
    )
  }
  return <Badge variant="outline">Manual</Badge>
}

export function DimensionsCard({ drawingId }: { drawingId: number }) {
  const dimensions = useDimensions(drawingId)
  const remove = useDeleteDimension(drawingId)

  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState<Dimension | null>(null)
  const [extractOpen, setExtractOpen] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState<Dimension | null>(null)

  const items = dimensions.data ?? []

  const openCreate = () => {
    setEditing(null)
    setFormOpen(true)
  }

  const openEdit = (dimension: Dimension) => {
    setEditing(dimension)
    setFormOpen(true)
  }

  const handleDelete = () => {
    if (!deleteTarget) return
    remove.mutate(deleteTarget.id, {
      onSuccess: () => {
        toast.success('Dimension deleted', { description: deleteTarget.label })
        setDeleteTarget(null)
      },
      onError: (error) => toast.error(apiErrorMessage(error)),
    })
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Dimensions</CardTitle>
        <CardDescription>
          Specified dimensions from the drawing — the reference for the accuracy check.
        </CardDescription>
        <CardAction className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => setExtractOpen(true)}>
            <SparklesIcon />
            Extract from drawing
          </Button>
          <Button size="sm" onClick={openCreate}>
            <PlusIcon />
            Add dimension
          </Button>
        </CardAction>
      </CardHeader>

      <CardContent>
        {dimensions.isLoading ? (
          <div className="space-y-2">
            {Array.from({ length: 3 }).map((_, index) => (
              <Skeleton key={index} className="h-10 w-full" />
            ))}
          </div>
        ) : dimensions.isError ? (
          <p className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {apiErrorMessage(dimensions.error)}
          </p>
        ) : items.length === 0 ? (
          <div className="rounded-lg border border-dashed px-4 py-8 text-center">
            <p className="text-sm font-medium">No dimensions yet</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Extract them from a PDF drawing, or add them manually.
            </p>
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Label</TableHead>
                <TableHead>Nominal</TableHead>
                <TableHead>Tolerance</TableHead>
                <TableHead>Kind</TableHead>
                <TableHead>Source</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((dimension) => (
                <TableRow key={dimension.id}>
                  <TableCell className="max-w-[260px]">
                    <span className="block truncate font-medium">{dimension.label}</span>
                    {dimension.notes ? (
                      <span className="block truncate text-xs text-muted-foreground">
                        {dimension.notes}
                      </span>
                    ) : null}
                  </TableCell>
                  <TableCell className="tabular-nums">
                    {dimension.nominal} {dimension.unit}
                  </TableCell>
                  <TableCell className="tabular-nums">
                    {formatTolerance(dimension)}
                  </TableCell>
                  <TableCell>
                    <Badge variant="secondary" className="capitalize">
                      {dimension.kind}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <SourceBadge source={dimension.source} />
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center justify-end gap-1">
                      <Button
                        variant="ghost"
                        size="icon-sm"
                        onClick={() => openEdit(dimension)}
                        aria-label="Edit dimension"
                      >
                        <PencilIcon />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon-sm"
                        onClick={() => setDeleteTarget(dimension)}
                        aria-label="Delete dimension"
                      >
                        <Trash2Icon className="text-destructive" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>

      <DimensionFormDialog
        open={formOpen}
        onOpenChange={setFormOpen}
        drawingId={drawingId}
        dimension={editing}
      />

      <ExtractDialog open={extractOpen} onOpenChange={setExtractOpen} drawingId={drawingId} />

      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null)
        }}
        title="Delete this dimension?"
        description={
          deleteTarget
            ? `"${deleteTarget.label}" will be removed from the drawing's dimension list.`
            : ''
        }
        loading={remove.isPending}
        onConfirm={handleDelete}
      />
    </Card>
  )
}

import { useEffect, useState } from 'react'
import { Loader2Icon, SparklesIcon } from 'lucide-react'
import { toast } from 'sonner'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { useBulkCreateDimensions, useExtractDimensions } from '@/hooks/useDimensions'
import type { ExtractionResult } from '@/lib/api'
import { apiErrorMessage } from '@/lib/api'

interface ExtractDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  drawingId: number
}

function formatTolerance(plus: number, minus: number): string {
  if (plus === 0 && minus === 0) return 'no tolerance'
  if (plus === minus) return `±${plus}`
  return `+${plus} / −${minus}`
}

export function ExtractDialog({ open, onOpenChange, drawingId }: ExtractDialogProps) {
  const [result, setResult] = useState<ExtractionResult | null>(null)
  const [selected, setSelected] = useState<Set<number>>(new Set())
  const [error, setError] = useState<string | null>(null)

  const extract = useExtractDimensions()
  const bulk = useBulkCreateDimensions(drawingId)

  useEffect(() => {
    if (!open) return
    setResult(null)
    setError(null)
    setSelected(new Set())
    extract.mutate(drawingId, {
      onSuccess: (data) => {
        setResult(data)
        setSelected(new Set(data.proposals.map((_, index) => index)))
      },
      onError: (err) => setError(apiErrorMessage(err)),
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, drawingId])

  const toggle = (index: number) => {
    setSelected((current) => {
      const next = new Set(current)
      if (next.has(index)) next.delete(index)
      else next.add(index)
      return next
    })
  }

  const proposals = result?.proposals ?? []

  const handleAdd = () => {
    const items = proposals
      .filter((_, index) => selected.has(index))
      .map((proposal) => ({
        label: proposal.label,
        nominal: proposal.nominal,
        tol_plus: proposal.tol_plus,
        tol_minus: proposal.tol_minus,
        unit: proposal.unit,
        kind: proposal.kind,
        source: 'pdf_text' as const,
        confidence: proposal.confidence,
        bbox_x: proposal.bbox_x,
        bbox_y: proposal.bbox_y,
        bbox_w: proposal.bbox_w,
        bbox_h: proposal.bbox_h,
        raw_text: proposal.raw_text,
      }))
    if (items.length === 0) return

    bulk.mutate(items, {
      onSuccess: (created) => {
        toast.success(`${created.length} dimension(s) added`)
        onOpenChange(false)
      },
      onError: (err) => setError(apiErrorMessage(err)),
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Extract dimensions from drawing</DialogTitle>
          <DialogDescription>
            Reads the PDF text layer and proposes dimension callouts. Nothing is saved until
            you accept it.
          </DialogDescription>
        </DialogHeader>

        {extract.isPending ? (
          <div className="flex items-center gap-2 rounded-lg border bg-muted/40 px-4 py-6 text-sm text-muted-foreground">
            <Loader2Icon className="size-4 animate-spin" />
            Reading the PDF text layer…
          </div>
        ) : error ? (
          <p className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {error}
          </p>
        ) : result ? (
          <div className="space-y-3">
            <p className="text-sm text-muted-foreground">{result.message}</p>

            {proposals.length > 0 ? (
              <div className="max-h-72 space-y-1 overflow-y-auto rounded-lg border p-1">
                {proposals.map((proposal, index) => (
                  <label
                    key={`${proposal.raw_text}-${index}`}
                    className="flex cursor-pointer items-center gap-3 rounded-md px-2 py-2 hover:bg-muted/60"
                  >
                    <Checkbox
                      checked={selected.has(index)}
                      onCheckedChange={() => toggle(index)}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium">
                        {proposal.label}
                      </span>
                      <span className="block text-xs text-muted-foreground">
                        {proposal.nominal} {proposal.unit} ·{' '}
                        {formatTolerance(proposal.tol_plus, proposal.tol_minus)}
                      </span>
                    </span>
                    <Badge variant="outline" className="capitalize">
                      {proposal.kind}
                    </Badge>
                    <span className="w-10 text-right text-xs tabular-nums text-muted-foreground">
                      {Math.round(proposal.confidence * 100)}%
                    </span>
                  </label>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={bulk.isPending}>
            Cancel
          </Button>
          <Button
            onClick={handleAdd}
            disabled={selected.size === 0 || bulk.isPending || extract.isPending}
          >
            {bulk.isPending ? (
              <Loader2Icon className="animate-spin" />
            ) : (
              <SparklesIcon />
            )}
            Add selected ({selected.size})
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

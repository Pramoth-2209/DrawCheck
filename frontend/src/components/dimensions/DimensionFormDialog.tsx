import { useEffect, useState } from 'react'
import { Loader2Icon } from 'lucide-react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { useCreateDimension, useUpdateDimension } from '@/hooks/useDimensions'
import type { Dimension, DimensionKind } from '@/lib/api'
import { apiErrorMessage } from '@/lib/api'

const DIMENSION_KINDS: { value: DimensionKind; label: string }[] = [
  { value: 'linear', label: 'Linear' },
  { value: 'diameter', label: 'Diameter' },
  { value: 'radius', label: 'Radius' },
  { value: 'angle', label: 'Angle' },
  { value: 'position', label: 'Position' },
  { value: 'other', label: 'Other' },
]

interface DimensionFormDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  drawingId: number
  dimension: Dimension | null
}

export function DimensionFormDialog({
  open,
  onOpenChange,
  drawingId,
  dimension,
}: DimensionFormDialogProps) {
  const [label, setLabel] = useState('')
  const [kind, setKind] = useState<DimensionKind>('linear')
  const [nominal, setNominal] = useState('')
  const [tolPlus, setTolPlus] = useState('0')
  const [tolMinus, setTolMinus] = useState('0')
  const [unit, setUnit] = useState('mm')
  const [notes, setNotes] = useState('')
  const [error, setError] = useState<string | null>(null)

  const create = useCreateDimension(drawingId)
  const update = useUpdateDimension(drawingId)
  const saving = create.isPending || update.isPending

  useEffect(() => {
    if (!open) return
    setError(null)
    if (dimension) {
      setLabel(dimension.label)
      setKind(dimension.kind)
      setNominal(String(dimension.nominal))
      setTolPlus(String(dimension.tol_plus))
      setTolMinus(String(dimension.tol_minus))
      setUnit(dimension.unit)
      setNotes(dimension.notes ?? '')
    } else {
      setLabel('')
      setKind('linear')
      setNominal('')
      setTolPlus('0')
      setTolMinus('0')
      setUnit('mm')
      setNotes('')
    }
  }, [open, dimension])

  const handleSubmit = () => {
    const nominalValue = Number(nominal)
    const tolPlusValue = Number(tolPlus || 0)
    const tolMinusValue = Number(tolMinus || 0)

    if (!label.trim()) {
      setError('Give the dimension a label, e.g. "Overall length".')
      return
    }
    if (!Number.isFinite(nominalValue) || nominalValue <= 0) {
      setError('Nominal value must be a positive number.')
      return
    }
    if (!Number.isFinite(tolPlusValue) || !Number.isFinite(tolMinusValue)) {
      setError('Tolerances must be numbers.')
      return
    }
    if (tolPlusValue < 0 || tolMinusValue < 0) {
      setError('Tolerances cannot be negative.')
      return
    }

    const input = {
      label: label.trim(),
      nominal: nominalValue,
      tol_plus: tolPlusValue,
      tol_minus: tolMinusValue,
      unit: unit.trim() || 'mm',
      kind,
      notes: notes.trim() || null,
    }

    const onSuccess = () => {
      toast.success(dimension ? 'Dimension updated' : 'Dimension added')
      onOpenChange(false)
    }
    const onError = (err: unknown) => setError(apiErrorMessage(err))

    if (dimension) {
      update.mutate({ id: dimension.id, input }, { onSuccess, onError })
    } else {
      create.mutate(input, { onSuccess, onError })
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{dimension ? 'Edit dimension' : 'Add dimension'}</DialogTitle>
          <DialogDescription>
            The specified value from the drawing. Tolerances are positive magnitudes: the
            acceptable range is nominal − minus to nominal + plus.
          </DialogDescription>
        </DialogHeader>

        <div className="grid gap-4">
          <div className="grid gap-1.5">
            <Label htmlFor="dim-label">Label</Label>
            <Input
              id="dim-label"
              value={label}
              onChange={(event) => setLabel(event.target.value)}
              placeholder="Overall length"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="grid gap-1.5">
              <Label htmlFor="dim-kind">Kind</Label>
              <Select
                items={DIMENSION_KINDS}
                value={kind}
                onValueChange={(value) => setKind(value as DimensionKind)}
              >
                <SelectTrigger id="dim-kind" className="w-full">
                  <SelectValue placeholder="Select kind" />
                </SelectTrigger>
                <SelectContent>
                  {DIMENSION_KINDS.map((item) => (
                    <SelectItem key={item.value} value={item.value}>
                      {item.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid gap-1.5">
              <Label htmlFor="dim-unit">Unit</Label>
              <Input
                id="dim-unit"
                value={unit}
                onChange={(event) => setUnit(event.target.value)}
                placeholder="mm"
              />
            </div>
          </div>

          <div className="grid gap-1.5">
            <Label htmlFor="dim-nominal">Nominal value</Label>
            <Input
              id="dim-nominal"
              type="number"
              step="any"
              min="0"
              value={nominal}
              onChange={(event) => setNominal(event.target.value)}
              placeholder="120"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="grid gap-1.5">
              <Label htmlFor="dim-plus">Tolerance +</Label>
              <Input
                id="dim-plus"
                type="number"
                step="any"
                min="0"
                value={tolPlus}
                onChange={(event) => setTolPlus(event.target.value)}
              />
            </div>
            <div className="grid gap-1.5">
              <Label htmlFor="dim-minus">Tolerance −</Label>
              <Input
                id="dim-minus"
                type="number"
                step="any"
                min="0"
                value={tolMinus}
                onChange={(event) => setTolMinus(event.target.value)}
              />
            </div>
          </div>

          <div className="grid gap-1.5">
            <Label htmlFor="dim-notes">Notes</Label>
            <Textarea
              id="dim-notes"
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              placeholder="Optional — which feature this dimension refers to"
              rows={2}
            />
          </div>

          {error ? (
            <p className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
              {error}
            </p>
          ) : null}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)} disabled={saving}>
            Cancel
          </Button>
          <Button onClick={handleSubmit} disabled={saving}>
            {saving ? <Loader2Icon className="animate-spin" /> : null}
            {dimension ? 'Save changes' : 'Add dimension'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

import { CircleCheckIcon, CircleXIcon, ClockIcon } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import type { DrawingStatus } from '@/lib/api'

export function StatusBadge({ status }: { status: DrawingStatus }) {
  if (status === 'processed') {
    return (
      <Badge
        variant="outline"
        className="border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-400"
      >
        <CircleCheckIcon />
        Processed
      </Badge>
    )
  }

  if (status === 'failed') {
    return (
      <Badge
        variant="outline"
        className="border-destructive/30 bg-destructive/10 text-destructive"
      >
        <CircleXIcon />
        Failed
      </Badge>
    )
  }

  return (
    <Badge variant="outline" className="text-muted-foreground">
      <ClockIcon />
      Pending
    </Badge>
  )
}

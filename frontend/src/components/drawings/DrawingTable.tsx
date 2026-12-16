import { ExternalLinkIcon, FileTextIcon, ImageIcon, Trash2Icon } from 'lucide-react'
import { Link } from 'react-router-dom'

import { StatusBadge } from '@/components/drawings/StatusBadge'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import type { Drawing } from '@/lib/api'
import { fileKind, formatBytes, formatDate, formatDimensions } from '@/lib/format'

interface DrawingTableProps {
  items: Drawing[]
  onDelete: (drawing: Drawing) => void
  deletingId?: number | null
}

export function DrawingTable({ items, onDelete, deletingId }: DrawingTableProps) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead className="w-16">Preview</TableHead>
          <TableHead>Drawing</TableHead>
          <TableHead>Pages</TableHead>
          <TableHead>Size</TableHead>
          <TableHead>Resolution</TableHead>
          <TableHead>Uploaded</TableHead>
          <TableHead>Status</TableHead>
          <TableHead className="text-right">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((drawing) => (
          <TableRow key={drawing.id}>
            <TableCell>
              <Link to={`/drawings/${drawing.id}`} className="block">
                {drawing.thumb_url ? (
                  <img
                    src={drawing.thumb_url}
                    alt=""
                    loading="lazy"
                    className="h-10 w-14 rounded border bg-muted object-cover"
                  />
                ) : (
                  <div className="flex h-10 w-14 items-center justify-center rounded border bg-muted">
                    {fileKind(drawing.mime_type) === 'pdf' ? (
                      <FileTextIcon className="size-4 text-muted-foreground" />
                    ) : (
                      <ImageIcon className="size-4 text-muted-foreground" />
                    )}
                  </div>
                )}
              </Link>
            </TableCell>

            <TableCell className="max-w-[260px]">
              <Link
                to={`/drawings/${drawing.id}`}
                className="block truncate font-medium hover:underline"
              >
                {drawing.original_name}
              </Link>
              <span className="text-xs text-muted-foreground uppercase">
                {fileKind(drawing.mime_type)}
              </span>
            </TableCell>

            <TableCell className="tabular-nums">{drawing.page_count}</TableCell>
            <TableCell className="tabular-nums">{formatBytes(drawing.size_bytes)}</TableCell>
            <TableCell className="tabular-nums">
              {formatDimensions(drawing.width_px, drawing.height_px)}
            </TableCell>
            <TableCell className="text-muted-foreground">{formatDate(drawing.created_at)}</TableCell>
            <TableCell>
              <StatusBadge status={drawing.status} />
            </TableCell>
            <TableCell>
              <div className="flex items-center justify-end gap-1">
                <Button
                  variant="ghost"
                  size="icon-sm"
                  nativeButton={false}
                  render={<Link to={`/drawings/${drawing.id}`} />}
                  aria-label="Open drawing"
                >
                  <ExternalLinkIcon />
                </Button>
                <Button
                  variant="ghost"
                  size="icon-sm"
                  onClick={() => onDelete(drawing)}
                  disabled={deletingId === drawing.id}
                  aria-label="Delete drawing"
                >
                  <Trash2Icon className="text-destructive" />
                </Button>
              </div>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}

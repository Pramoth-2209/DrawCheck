import { useCallback, useState } from 'react'
import type { FileRejection } from 'react-dropzone'
import { useDropzone } from 'react-dropzone'
import {
  FileTextIcon,
  ImageIcon,
  Loader2Icon,
  UploadCloudIcon,
  XIcon,
} from 'lucide-react'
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
import { Progress } from '@/components/ui/progress'
import { useUploadDrawing } from '@/hooks/useDrawings'
import { apiErrorMessage } from '@/lib/api'
import { formatBytes } from '@/lib/format'
import { cn } from '@/lib/utils'

const MAX_BYTES = 20 * 1024 * 1024

interface UploadDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function UploadDialog({ open, onOpenChange }: UploadDialogProps) {
  const [file, setFile] = useState<File | null>(null)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const upload = useUploadDrawing()

  const handleOpenChange = (next: boolean) => {
    if (!next) {
      setFile(null)
      setProgress(0)
      setError(null)
      upload.reset()
    }
    onOpenChange(next)
  }

  const onDrop = useCallback((accepted: File[]) => {
    setError(null)
    setProgress(0)
    setFile(accepted[0] ?? null)
  }, [])

  const onDropRejected = useCallback((rejections: FileRejection[]) => {
    const first = rejections[0]
    if (!first) return
    const code = first.errors[0]?.code
    if (code === 'file-too-large') {
      setError(`File is too large. Maximum size is ${formatBytes(MAX_BYTES)}.`)
    } else if (code === 'file-invalid-type') {
      setError('Unsupported file type. Use JPG, PNG or PDF.')
    } else {
      setError(first.errors[0]?.message ?? 'Could not accept that file.')
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    onDropRejected,
    accept: {
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/png': ['.png'],
      'application/pdf': ['.pdf'],
    },
    maxSize: MAX_BYTES,
    multiple: false,
    disabled: upload.isPending,
  })

  const handleUpload = () => {
    if (!file) return
    setError(null)
    upload.mutate(
      { file, onProgress: setProgress },
      {
        onSuccess: (drawing) => {
          toast.success('Drawing uploaded', { description: drawing.original_name })
          handleOpenChange(false)
        },
        onError: (err) => setError(apiErrorMessage(err)),
      },
    )
  }

  const isPdf = file?.type === 'application/pdf'

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Upload reference drawing</DialogTitle>
          <DialogDescription>
            JPG, PNG or PDF up to {formatBytes(MAX_BYTES)}. PDFs are rasterized at 300 DPI.
          </DialogDescription>
        </DialogHeader>

        {file ? (
          <div className="flex items-center gap-3 rounded-lg border bg-muted/40 p-3">
            <div className="flex size-10 shrink-0 items-center justify-center rounded-md bg-background ring-1 ring-foreground/10">
              {isPdf ? (
                <FileTextIcon className="size-5 text-muted-foreground" />
              ) : (
                <ImageIcon className="size-5 text-muted-foreground" />
              )}
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">{file.name}</p>
              <p className="text-xs text-muted-foreground">
                {formatBytes(file.size)} · {isPdf ? 'PDF' : file.type.replace('image/', '').toUpperCase()}
              </p>
            </div>
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={() => setFile(null)}
              disabled={upload.isPending}
              aria-label="Remove file"
            >
              <XIcon />
            </Button>
          </div>
        ) : (
          <div
            {...getRootProps()}
            className={cn(
              'flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed px-6 py-10 text-center transition-colors',
              isDragActive
                ? 'border-primary bg-primary/5'
                : 'border-border hover:border-primary/40 hover:bg-muted/40',
            )}
          >
            <input {...getInputProps()} />
            <UploadCloudIcon className="size-8 text-muted-foreground" />
            <p className="text-sm font-medium">
              {isDragActive ? 'Drop the file here' : 'Drag & drop a drawing, or click to browse'}
            </p>
            <p className="text-xs text-muted-foreground">JPG · PNG · PDF</p>
          </div>
        )}

        {upload.isPending ? (
          <div className="space-y-1.5">
            <Progress value={progress} />
            <p className="text-xs text-muted-foreground">
              {progress < 100 ? `Uploading… ${progress}%` : 'Processing drawing…'}
            </p>
          </div>
        ) : null}

        {error ? (
          <p className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</p>
        ) : null}

        <DialogFooter>
          <Button variant="outline" onClick={() => handleOpenChange(false)} disabled={upload.isPending}>
            Cancel
          </Button>
          <Button onClick={handleUpload} disabled={!file || upload.isPending}>
            {upload.isPending ? <Loader2Icon className="animate-spin" /> : null}
            Upload
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

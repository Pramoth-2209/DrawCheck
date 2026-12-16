export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  const units = ['KB', 'MB', 'GB']
  let value = bytes / 1024
  let index = 0
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024
    index += 1
  }
  return `${value.toFixed(value >= 10 ? 0 : 1)} ${units[index]}`
}

function parseDate(iso: string): Date {
  // SQLite stores naive UTC timestamps; treat them as UTC.
  const hasTimezone = /[zZ]|[+-]\d{2}:?\d{2}$/.test(iso)
  return new Date(hasTimezone ? iso : `${iso}Z`)
}

export function formatDate(iso: string): string {
  return parseDate(iso).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export function formatDimensions(width: number | null, height: number | null): string {
  if (!width || !height) return '—'
  return `${width} × ${height} px`
}

export function fileKind(mimeType: string): 'pdf' | 'image' {
  return mimeType === 'application/pdf' ? 'pdf' : 'image'
}

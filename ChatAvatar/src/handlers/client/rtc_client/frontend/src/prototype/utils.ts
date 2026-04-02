export function formatError(error: unknown): string {
  if (error instanceof Error) {
    return error.message
  }
  return String(error)
}

export function formatDate(value?: string | null): string {
  if (!value) {
    return '--'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  return new Intl.DateTimeFormat('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function clip(value?: string | null, max = 120): string {
  if (!value) {
    return ''
  }
  if (value.length <= max) {
    return value
  }
  return `${value.slice(0, max)}...`
}

export function initialsOf(name?: string | null): string {
  if (!name) {
    return 'AV'
  }
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('')
}

export function resolveImage(url?: string | null): string | null {
  if (!url) {
    return null
  }
  if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('data:')) {
    return url
  }
  return url
}

export function safeJson(value: unknown): string {
  try {
    return JSON.stringify(value, null, 2)
  } catch (error) {
    return `Unable to stringify value: ${formatError(error)}`
  }
}

export function makeRequestId(prefix = 'req'): string {
  const uuid = globalThis.crypto?.randomUUID?.()
  if (uuid) {
    return `${prefix}_${uuid}`
  }
  return `${prefix}_${Date.now()}_${Math.random().toString(16).slice(2)}`
}

export async function listMediaDevices() {
  if (!navigator.mediaDevices?.enumerateDevices) {
    return [] as MediaDeviceInfo[]
  }
  try {
    return await navigator.mediaDevices.enumerateDevices()
  } catch {
    return [] as MediaDeviceInfo[]
  }
}

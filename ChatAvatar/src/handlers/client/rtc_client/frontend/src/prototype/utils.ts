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

export type AccentRgb = {
  r: number
  g: number
  b: number
}

function clampColor(value: number): number {
  return Math.max(0, Math.min(255, Math.round(value)))
}

export function accentRgbFromSeed(seed?: string | null): AccentRgb {
  const source = seed?.trim() || 'openavatar'
  let hash = 0
  for (let index = 0; index < source.length; index += 1) {
    hash = (hash * 31 + source.charCodeAt(index)) >>> 0
  }

  return {
    r: clampColor(110 + (hash & 63)),
    g: clampColor(130 + ((hash >> 6) & 63)),
    b: clampColor(160 + ((hash >> 12) & 63)),
  }
}

export function accentChroma(color: AccentRgb): number {
  return Math.max(color.r, color.g, color.b) - Math.min(color.r, color.g, color.b)
}

export function blendAccentRgb(base: AccentRgb, tint: AccentRgb, mixAmount = 0.24): AccentRgb {
  const amount = Math.max(0, Math.min(1, mixAmount))
  return {
    r: clampColor(base.r * (1 - amount) + tint.r * amount),
    g: clampColor(base.g * (1 - amount) + tint.g * amount),
    b: clampColor(base.b * (1 - amount) + tint.b * amount),
  }
}

export function enhanceAccentRgb(color: AccentRgb): AccentRgb {
  const average = (color.r + color.g + color.b) / 3
  const chroma = accentChroma(color)
  const spread = chroma < 18 ? 2.05 : chroma < 42 ? 1.72 : 1.42
  const lift = chroma < 18 ? 18 : 12

  const boosted = {
    r: average + (color.r - average) * spread + lift,
    g: average + (color.g - average) * spread + lift,
    b: average + (color.b - average) * spread + lift,
  }

  const minChannel = Math.min(boosted.r, boosted.g, boosted.b)
  const floorLift = minChannel < 72 ? 72 - minChannel : 0

  return {
    r: clampColor(boosted.r + floorLift),
    g: clampColor(boosted.g + floorLift),
    b: clampColor(boosted.b + floorLift),
  }
}

export function rgbaFromAccent(color: AccentRgb, alpha: number): string {
  return `rgba(${color.r}, ${color.g}, ${color.b}, ${alpha})`
}

export function accentStyleVars(color: AccentRgb): Record<string, string> {
  const vivid = enhanceAccentRgb(color)
  const strong = {
    r: clampColor(vivid.r - 16),
    g: clampColor(vivid.g - 10),
    b: clampColor(vivid.b - 6),
  }

  return {
    '--avatar-accent': rgbaFromAccent(vivid, 1),
    '--avatar-accent-soft': rgbaFromAccent(vivid, 0.18),
    '--avatar-accent-surface': rgbaFromAccent(vivid, 0.28),
    '--avatar-accent-border': rgbaFromAccent(vivid, 0.42),
    '--avatar-accent-glow': rgbaFromAccent(vivid, 0.56),
    '--avatar-accent-strong': rgbaFromAccent(strong, 1),
  }
}

export async function sampleImageAccent(url?: string | null): Promise<AccentRgb | null> {
  if (!url) {
    return null
  }

  return new Promise((resolve) => {
    const image = new Image()
    image.crossOrigin = 'anonymous'
    image.decoding = 'async'

    image.onload = () => {
      try {
        const canvas = document.createElement('canvas')
        const context = canvas.getContext('2d', { willReadFrequently: true })
        if (!context) {
          resolve(null)
          return
        }

        const width = Math.max(1, Math.min(36, image.naturalWidth || 36))
        const height = Math.max(1, Math.min(36, image.naturalHeight || 36))
        canvas.width = width
        canvas.height = height
        context.drawImage(image, 0, 0, width, height)

        const { data } = context.getImageData(0, 0, width, height)
        let red = 0
        let green = 0
        let blue = 0
        let count = 0

        for (let index = 0; index < data.length; index += 16) {
          const alpha = data[index + 3]
          if (alpha < 32) continue
          red += data[index]
          green += data[index + 1]
          blue += data[index + 2]
          count += 1
        }

        if (!count) {
          resolve(null)
          return
        }

        resolve({
          r: clampColor(red / count),
          g: clampColor(green / count),
          b: clampColor(blue / count),
        })
      } catch {
        resolve(null)
      }
    }

    image.onerror = () => resolve(null)
    image.src = url
  })
}

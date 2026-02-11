export type AvatarLike = {
  avatar_url?: string | null
  avatar_custom_url?: string | null
  avatar_whatsapp_url?: string | null
  avatar_email_url?: string | null
  name?: string | null
}

export const resolveAvatarUrl = (
  source: AvatarLike | null | undefined,
  fallback?: string | null
) => {
  if (!source) return fallback || ''
  return (
    source.avatar_custom_url ||
    source.avatar_url ||
    source.avatar_whatsapp_url ||
    source.avatar_email_url ||
    fallback ||
    ''
  )
}

export const avatarInitials = (name?: string | null) => {
  const cleaned = (name || '').trim()
  if (!cleaned) return '??'
  const parts = cleaned.split(/\s+/).filter(Boolean)
  const first = parts[0] || ''
  const second = parts[1] || ''
  if (!second) return first.slice(0, 2).toUpperCase()
  return `${first.charAt(0)}${second.charAt(0)}`.toUpperCase()
}

export const imageFileToAvatarDataUrl = async (
  file: File,
  options?: { maxSize?: number; quality?: number }
) => {
  const maxSize = options?.maxSize ?? 512
  const quality = options?.quality ?? 0.82

  if (!file.type.startsWith('image/')) {
    throw new Error('Selecione um arquivo de imagem válido.')
  }

  const dataUrl = await new Promise<string>((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result || ''))
    reader.onerror = () => reject(new Error('Falha ao ler a imagem.'))
    reader.readAsDataURL(file)
  })

  const image = await new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error('Falha ao processar a imagem.'))
    img.src = dataUrl
  })

  const scale = Math.min(1, maxSize / Math.max(image.width, image.height))
  const width = Math.max(1, Math.round(image.width * scale))
  const height = Math.max(1, Math.round(image.height * scale))

  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  if (!ctx) {
    throw new Error('Falha ao preparar canvas para redimensionar imagem.')
  }

  ctx.drawImage(image, 0, 0, width, height)
  return canvas.toDataURL('image/jpeg', quality)
}

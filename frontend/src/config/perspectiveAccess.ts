import type { Perspective } from '@/composables/usePerspective'

type PerspectiveAccessMap = Record<Perspective, RegExp[]>

const PERSPECTIVE_ROUTE_PATTERNS: PerspectiveAccessMap = {
  owner: [
    /^\/finance$/,
    /^\/settings$/,
    /^\/agenda$/,
    /^\/patients$/,
    /^\/patients\/[^/]+$/,
    /^\/records$/,
  ],
  psychologist: [
    /^\/agenda$/,
    /^\/patients$/,
    /^\/patients\/[^/]+$/,
    /^\/finance$/,
    /^\/records$/,
    /^\/settings$/,
  ],
  // DORMANT: patient perspective disabled (2026-05-30)
  patient: [],
  // DORMANT: accountant perspective disabled (2026-05-30)
  accountant: [],
}

const normalizePath = (rawPath: string): string => {
  if (!rawPath) return '/'
  if (rawPath.length > 1 && rawPath.endsWith('/')) return rawPath.slice(0, -1)
  return rawPath
}

export const resolveDefaultPathByPerspective = (
  perspective: Perspective,
  options?: { isOwner?: boolean; isAccountantMode?: boolean }
): string => {
  if (perspective === 'owner' && options?.isOwner) return '/agenda'
  if (perspective === 'psychologist') return '/agenda'
  // DORMANT: patient, accountant perspectives redirect to landing
  return '/'
}

export const isRouteAllowedForPerspective = ({
  perspective,
  path,
  isOwner,
  isAccountantMode,
}: {
  perspective: Perspective
  path: string
  isOwner: boolean
  isAccountantMode: boolean
}): boolean => {
  const normalizedPath = normalizePath(path)

  if (isAccountantMode) {
    return PERSPECTIVE_ROUTE_PATTERNS.accountant.some((pattern) => pattern.test(normalizedPath))
  }

  if (perspective === 'owner' && !isOwner) return false

  const patterns = PERSPECTIVE_ROUTE_PATTERNS[perspective]
  if (!patterns?.length) return false
  return patterns.some((pattern) => pattern.test(normalizedPath))
}

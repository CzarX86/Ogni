import type { Perspective } from '@/composables/usePerspective'

type PerspectiveAccessMap = Record<Perspective, RegExp[]>

const PERSPECTIVE_ROUTE_PATTERNS: PerspectiveAccessMap = {
  owner: [
    /^\/dashboard$/,
    /^\/admin\/overview$/,
    /^\/admin\/operations$/,
    /^\/admin\/integrations$/,
    /^\/admin\/accounting$/,
    /^\/admin\/onboarding$/,
    /^\/admin\/ai$/,
    /^\/admin\/billing-matrix$/,
    /^\/admin\/approvals$/,
    /^\/admin\/ai-logs$/,
    /^\/admin\/design-system$/,
    /^\/finance$/,
    /^\/settings$/,
    /^\/supervision$/,
    /^\/ai\/extrato$/,
    /^\/curator$/,
    /^\/admin\/orb$/,
    /^\/onboarding$/,
  ],
  psychologist: [
    /^\/dashboard$/,
    /^\/patients$/,
    /^\/patients\/[^/]+$/,
    /^\/finance$/,
    /^\/records$/,
    /^\/settings$/,
    /^\/supervision$/,
    /^\/subscription$/,
    /^\/ai\/extrato$/,
    /^\/financeiro\/extrato\/[^/]+$/,
    /^\/onboarding$/,
  ],
  patient: [
    /^\/patient\/agenda$/,
    /^\/patient\/contracts$/,
    /^\/finance$/,
    /^\/settings$/,
    /^\/financeiro\/extrato\/[^/]+$/,
  ],
  accountant: [
    /^\/finance$/,
    /^\/accountant$/,
    /^\/settings$/,
  ],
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
  if (options?.isAccountantMode) return '/finance'
  if (perspective === 'accountant') return '/finance'
  if (perspective === 'patient') return '/patient/agenda'
  if (perspective === 'owner') return options?.isOwner ? '/admin/overview' : '/dashboard'
  return '/dashboard'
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

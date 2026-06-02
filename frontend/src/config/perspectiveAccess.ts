import type { Perspective } from '@/composables/usePerspective'

// ── Declarative route data (strings, not RegExp) ──
// To re-enable patient or accountant perspectives, add routes to their arrays.
// Pattern syntax:
//   /exact-path        → matches only /exact-path
//   /prefix/:param     → matches /prefix/<any-segment>
//   /prefix/:param/*   → matches /prefix/<any>/<sub-path>

type PerspectiveAccessMap = Record<Perspective, string[]>

const PERSPECTIVE_ROUTES: PerspectiveAccessMap = {
  owner: [
    '/finance',
    '/settings',
    '/agenda',
    '/agenda-premium',
    '/patients',
    '/patients/:id',
    '/records',
    '/admin/integrations',
    '/admin/webhook-log',
  ],
  psychologist: [
    '/agenda',
    '/agenda-premium',
    '/patients',
    '/patients/:id',
    '/finance',
    '/records',
    '/settings',
  ],
  // DORMANT: patient perspective disabled (2026-05-30)
  patient: [],
  // DORMANT: accountant perspective disabled (2026-05-30)
  accountant: [],
}

// ── Route matching logic ──

const _compiledCache = new Map<string, RegExp>()

const _compilePattern = (pattern: string): RegExp => {
  const cached = _compiledCache.get(pattern)
  if (cached) return cached

  // Escape literal segments, replace :param → [^/]+, /* → /.*
  const escaped = pattern
    .replace(/[.+?^${}()|[\]\\]/g, '\\$&')
    .replace(/:(\w+)/g, '[^/]+')
    .replace(/\/\*$/, '/.*')

  const regex = new RegExp(`^${escaped}$`)
  _compiledCache.set(pattern, regex)
  return regex
}

const _matchRoute = (path: string, pattern: string): boolean =>
  _compilePattern(pattern).test(path)

const normalizePath = (rawPath: string): string => {
  if (!rawPath) return '/'
  if (rawPath.length > 1 && rawPath.endsWith('/')) return rawPath.slice(0, -1)
  return rawPath
}

// ── Public API (unchanged) ──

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
    return PERSPECTIVE_ROUTES.accountant.some((pattern) => _matchRoute(normalizedPath, pattern))
  }

  if (perspective === 'owner' && !isOwner) return false

  const patterns = PERSPECTIVE_ROUTES[perspective]
  if (!patterns?.length) return false
  return patterns.some((pattern) => _matchRoute(normalizedPath, pattern))
}

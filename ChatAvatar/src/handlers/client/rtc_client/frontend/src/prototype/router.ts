import { onMounted, onUnmounted, ref } from 'vue'

export type AppRoute =
  | { name: 'avatars'; path: '/avatars' }
  | { name: 'avatar-new'; path: '/avatars/new' }
  | { name: 'avatar-detail'; path: string; avatarId: string }
  | { name: 'avatar-edit'; path: string; avatarId: string }
  | { name: 'avatar-chat'; path: string; avatarId: string }
  | { name: 'avatar-debug-chat'; path: string; avatarId: string }
  | { name: 'avatar-debug-knowledge'; path: string; avatarId: string }
  | { name: 'sessions'; path: '/sessions' }
  | { name: 'admin-configs'; path: '/admin/configs' }
  | { name: 'admin-health'; path: '/admin/health' }

function normalizePath(path: string): string {
  const trimmed = path.trim()
  if (!trimmed || trimmed === '#') {
    return '/avatars'
  }
  const hashless = trimmed.startsWith('#') ? trimmed.slice(1) : trimmed
  return hashless.startsWith('/') ? hashless : `/${hashless}`
}

export function parseRoute(rawPath: string): AppRoute {
  const path = normalizePath(rawPath)
  if (path === '/avatars') {
    return { name: 'avatars', path: '/avatars' }
  }
  if (path === '/avatars/new') {
    return { name: 'avatar-new', path: '/avatars/new' }
  }
  if (path === '/sessions') {
    return { name: 'sessions', path: '/sessions' }
  }
  if (path === '/admin/configs') {
    return { name: 'admin-configs', path: '/admin/configs' }
  }
  if (path === '/admin/health') {
    return { name: 'admin-health', path: '/admin/health' }
  }

  const debugChatMatch = path.match(/^\/debug\/avatars\/([^/]+)\/chat$/)
  if (debugChatMatch) {
    return { name: 'avatar-debug-chat', path, avatarId: decodeURIComponent(debugChatMatch[1]) }
  }

  const debugKnowledgeMatch = path.match(/^\/debug\/avatars\/([^/]+)\/knowledge$/)
  if (debugKnowledgeMatch) {
    return { name: 'avatar-debug-knowledge', path, avatarId: decodeURIComponent(debugKnowledgeMatch[1]) }
  }

  const editMatch = path.match(/^\/avatars\/([^/]+)\/edit$/)
  if (editMatch) {
    return { name: 'avatar-edit', path, avatarId: decodeURIComponent(editMatch[1]) }
  }

  const chatMatch = path.match(/^\/avatars\/([^/]+)\/chat$/)
  if (chatMatch) {
    return { name: 'avatar-chat', path, avatarId: decodeURIComponent(chatMatch[1]) }
  }

  const legacyKnowledgeMatch = path.match(/^\/avatars\/([^/]+)\/knowledge$/)
  if (legacyKnowledgeMatch) {
    return { name: 'avatar-debug-knowledge', path, avatarId: decodeURIComponent(legacyKnowledgeMatch[1]) }
  }

  const detailMatch = path.match(/^\/avatars\/([^/]+)$/)
  if (detailMatch) {
    return { name: 'avatar-detail', path, avatarId: decodeURIComponent(detailMatch[1]) }
  }

  return { name: 'avatars', path: '/avatars' }
}

function currentPath(): string {
  return normalizePath(window.location.hash.slice(1))
}

export function navigate(path: string, replace = false) {
  const target = normalizePath(path)
  const applyNavigation = () => {
    if (replace) {
      window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}#${target}`)
      return
    }
    window.location.hash = target
  }

  const transitionDocument = document as Document & {
    startViewTransition?: (callback: () => void) => void
  }

  if (transitionDocument.startViewTransition) {
    transitionDocument.startViewTransition(() => {
      applyNavigation()
    })
    return
  }

  applyNavigation()
}

export function useHashRoute() {
  const route = ref<AppRoute>(parseRoute(currentPath()))

  const sync = () => {
    route.value = parseRoute(currentPath())
  }

  onMounted(() => {
    if (!window.location.hash) {
      navigate('/avatars', true)
    }
    sync()
    window.addEventListener('hashchange', sync)
  })

  onUnmounted(() => {
    window.removeEventListener('hashchange', sync)
  })

  return route
}

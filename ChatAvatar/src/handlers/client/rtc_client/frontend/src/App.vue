<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import DesignLabHubPage from './design-lab/pages/DesignLabHubPage.vue'
import DesignLabLandingPage from './design-lab/pages/DesignLabLandingPage.vue'
import DesignLabWorkspacePage from './design-lab/pages/DesignLabWorkspacePage.vue'
import AvatarChatPage from './prototype/pages/AvatarChatPage.vue'
import AvatarCreateGuidePage from './prototype/pages/AvatarCreateGuidePage.vue'
import AvatarDebugChatPage from './prototype/pages/AvatarDebugChatPage.vue'
import AvatarDetailPage from './prototype/pages/AvatarDetailPage.vue'
import AvatarFormPage from './prototype/pages/AvatarFormPage.vue'
import AvatarKnowledgePage from './prototype/pages/AvatarKnowledgePage.vue'
import AvatarListPage from './prototype/pages/AvatarListPage.vue'
import ConfigsPage from './prototype/pages/ConfigsPage.vue'
import HealthPage from './prototype/pages/HealthPage.vue'
import SessionsPage from './prototype/pages/SessionsPage.vue'
import HealthStatusPopover from './prototype/components/HealthStatusPopover.vue'
import KineticBackground from './prototype/components/KineticBackground.vue'
import { getManagementHealth, getRagReadyHealth, getRtcInitConfig } from './prototype/api'
import { navigate, useHashRoute, type AppRoute } from './prototype/router'

type RouteDescriptor = {
  title: string
  summary: string
  eyebrow: string
}

type RailItem = {
  key: string
  label: string
  caption: string
  marker: string
  path: string
  match: (route: AppRoute) => boolean
}

type SectionLink = {
  label: string
  path: string
  active: boolean
}

const route = useHashRoute()
const sidebarExpanded = ref(true)

const routeDescriptors: Record<AppRoute['name'], RouteDescriptor> = {
  'design-lab': {
    title: '设计试验区',
    summary: '这一组页面只看视觉和跳转，不调用接口，用来放前端尝试稿。',
    eyebrow: 'Design Lab',
  },
  'design-landing': {
    title: '启动页预演',
    summary: '用来试品牌首屏、文案、动效和从启动页进入主页面的节奏。',
    eyebrow: 'Design Lab',
  },
  'design-workspace': {
    title: '主页面预演',
    summary: '用静态数据模拟工作台、卡片和信息层级，不影响真实链路。',
    eyebrow: 'Design Lab',
  },
  avatars: {
    title: '数字人矩阵',
    summary: '从这里进入主路径：查看数字人、判断可用状态，再进入实时会话或详情。',
    eyebrow: 'Soft Tech Workspace',
  },
  'avatar-create-guide': {
    title: '数字人创建引导',
    summary: '这里预留给创建数字人的教学内容与步骤说明，当前先保留为空白引导页。',
    eyebrow: 'Avatar Guide',
  },
  'avatar-new': {
    title: '创建数字人',
    summary: '保持当前创建能力不变，只把信息分组、节奏和视觉层次重构为更稳定的用户表单页。',
    eyebrow: 'Avatar Composer',
  },
  'avatar-detail': {
    title: '数字人详情',
    summary: '作为单个数字人的个人档案中枢，承接总览、配置摘要和进入实时会话的主入口。',
    eyebrow: 'Avatar Profile',
  },
  'avatar-edit': {
    title: '编辑数字人',
    summary: '与创建页共享结构，但继续保留原有知识、音色和形象配置链路。',
    eyebrow: 'Avatar Revision',
  },
  'avatar-chat': {
    title: '实时会话',
    summary: '实时页维持当前 RTC / LAM 渲染内核，只在壳层、信息区和视觉节奏上做重构。',
    eyebrow: 'Realtime Chat',
  },
  'avatar-debug-chat': {
    title: '文本调试台',
    summary: '保留 RAG 文本链路排查能力，用更清晰的结构承接对话流和结构化输出。',
    eyebrow: 'Debug Workspace',
  },
  'avatar-debug-knowledge': {
    title: '知识库调试台',
    summary: '用于知识写入、导入任务和检索调试，不与普通用户主路径混在一起。',
    eyebrow: 'Debug Workspace',
  },
  sessions: {
    title: '运行会话总览',
    summary: '集中查看当前运行中的会话状态，作为联调和运维的次级入口。',
    eyebrow: 'Debug Workspace',
  },
  'admin-configs': {
    title: '配置中心',
    summary: '维护配置模板，保证用户页和运行时配置的来源可追溯。',
    eyebrow: 'System Console',
  },
  'admin-health': {
    title: '系统状态',
    summary: '观察管理、RAG 和 RTC 链路是否健康，为本地联调和故障定位服务。',
    eyebrow: 'System Console',
  },
}

const currentPage = computed(() => {
  switch (route.value.name) {
    case 'design-lab':
      return DesignLabHubPage
    case 'design-landing':
      return DesignLabLandingPage
    case 'design-workspace':
      return DesignLabWorkspacePage
    case 'avatar-new':
      return AvatarFormPage
    case 'avatar-create-guide':
      return AvatarCreateGuidePage
    case 'avatar-detail':
      return AvatarDetailPage
    case 'avatar-edit':
      return AvatarFormPage
    case 'avatar-chat':
      return AvatarChatPage
    case 'avatar-debug-chat':
      return AvatarDebugChatPage
    case 'avatar-debug-knowledge':
      return AvatarKnowledgePage
    case 'sessions':
      return SessionsPage
    case 'admin-configs':
      return ConfigsPage
    case 'admin-health':
      return HealthPage
    case 'avatars':
    default:
      return AvatarListPage
  }
})

const componentProps = computed(() => {
  if (route.value.name === 'avatar-new') {
    return { mode: 'create' as const }
  }
  if (route.value.name === 'avatar-edit') {
    return { mode: 'edit' as const, avatarId: route.value.avatarId }
  }
  if (
    route.value.name === 'avatar-detail' ||
    route.value.name === 'avatar-chat' ||
    route.value.name === 'avatar-debug-chat' ||
    route.value.name === 'avatar-debug-knowledge'
  ) {
    return { avatarId: route.value.avatarId }
  }
  return {}
})

const pageDescriptor = computed(() => routeDescriptors[route.value.name])

const railItems: RailItem[] = [
  {
    key: 'avatars',
    label: '数字人工作台',
    caption: '工作台',
    marker: 'GD',
    path: '/avatars',
    match: (currentRoute) =>
      ['avatars', 'avatar-new', 'avatar-detail', 'avatar-edit', 'avatar-chat'].includes(currentRoute.name),
  },
  {
    key: 'new',
    label: '创建数字人',
    caption: 'Composer',
    marker: 'NW',
    path: '/avatars/new',
    match: (currentRoute) => currentRoute.name === 'avatar-new',
  },
  {
    key: 'sessions',
    label: '运行会话',
    caption: 'Debug',
    marker: 'SE',
    path: '/sessions',
    match: (currentRoute) =>
      ['avatar-debug-chat', 'avatar-debug-knowledge', 'sessions'].includes(currentRoute.name),
  },
  {
    key: 'health',
    label: '系统状态',
    caption: 'Health',
    marker: 'HL',
    path: '/admin/health',
    match: (currentRoute) => currentRoute.name === 'admin-health',
  },
  {
    key: 'configs',
    label: '配置中心',
    caption: 'Config',
    marker: 'CF',
    path: '/admin/configs',
    match: (currentRoute) => currentRoute.name === 'admin-configs',
  },
]

const bottomRailItem: RailItem = {
  key: 'create-guide',
  label: '数字人创建引导',
  caption: 'Guide',
  marker: 'CG',
  path: '/avatars/guide/create',
  match: (currentRoute) => currentRoute.name === 'avatar-create-guide',
}

function isHealthyStatus(status?: string | null) {
  const normalized = (status || 'unknown').toLowerCase()
  return ['healthy', 'ready', 'active', 'ok', 'created', 'reachable'].includes(normalized)
}

const isDebugRoute = computed(() =>
  ['avatar-debug-chat', 'avatar-debug-knowledge', 'sessions', 'admin-configs', 'admin-health'].includes(route.value.name),
)
const isDesignRoute = computed(() => ['design-lab', 'design-landing', 'design-workspace'].includes(route.value.name))
const isChatRoute = computed(() => route.value.name === 'avatar-chat')
const isAvatarGalleryRoute = computed(
  () => !['design-lab', 'design-landing', 'design-workspace', 'avatar-chat'].includes(route.value.name),
)
const showWorkspaceHeader = computed(() => route.value.name !== 'avatars')

const sectionLinks = computed<SectionLink[]>(() => {
  if (route.value.name === 'avatar-debug-chat' || route.value.name === 'avatar-debug-knowledge') {
    return [
      {
        label: '返回数字人',
        path: `/avatars/${route.value.avatarId}`,
        active: false,
      },
      {
        label: '文本调试',
        path: `/debug/avatars/${route.value.avatarId}/chat`,
        active: route.value.name === 'avatar-debug-chat',
      },
      {
        label: '知识调试',
        path: `/debug/avatars/${route.value.avatarId}/knowledge`,
        active: route.value.name === 'avatar-debug-knowledge',
      },
      {
        label: '实时会话',
        path: `/avatars/${route.value.avatarId}/chat`,
        active: false,
      },
    ]
  }

  if (
    route.value.name === 'avatars' ||
    route.value.name === 'avatar-create-guide' ||
    route.value.name === 'avatar-new' ||
    route.value.name === 'avatar-detail' ||
    route.value.name === 'avatar-edit' ||
    route.value.name === 'avatar-chat'
  ) {
    const links: SectionLink[] = [
      { label: '创建数字人', path: '/avatars/new', active: route.value.name === 'avatar-new' },
      { label: '创建引导', path: '/avatars/guide/create', active: route.value.name === 'avatar-create-guide' },
    ]
    if (
      route.value.name === 'avatar-detail' ||
      route.value.name === 'avatar-edit' ||
      route.value.name === 'avatar-chat'
    ) {
      links.push({
        label: '当前详情',
        path: `/avatars/${route.value.avatarId}`,
        active: route.value.name === 'avatar-detail',
      })
      links.push({
        label: '实时会话',
        path: `/avatars/${route.value.avatarId}/chat`,
        active: route.value.name === 'avatar-chat',
      })
    }
    return links
  }

  return [
    { label: '运行会话', path: '/sessions', active: route.value.name === 'sessions' },
    { label: '系统状态', path: '/admin/health', active: route.value.name === 'admin-health' },
    { label: '配置中心', path: '/admin/configs', active: route.value.name === 'admin-configs' },
  ]
})

const secondaryAction = computed(() => {
  if (
    route.value.name === 'avatar-chat' ||
    route.value.name === 'avatar-debug-chat' ||
    route.value.name === 'avatar-debug-knowledge' ||
    route.value.name === 'avatar-edit'
  ) {
    return {
      label: '返回详情',
      path: `/avatars/${route.value.avatarId}`,
    }
  }

  if (route.value.name === 'avatar-new') {
    return {
      label: '返回列表',
      path: '/avatars',
    }
  }

  if (route.value.name === 'sessions' || route.value.name === 'admin-configs' || route.value.name === 'admin-health') {
    return {
      label: '数字人首页',
      path: '/avatars',
    }
  }

  return {
    label: '运行会话',
    path: '/sessions',
  }
})

const primaryAction = computed(() => {
  if (route.value.name === 'avatar-detail') {
    return {
      label: '进入实时会话',
      path: `/avatars/${route.value.avatarId}/chat`,
    }
  }
  if (route.value.name === 'avatar-chat') {
    return {
      label: '文本调试',
      path: `/debug/avatars/${route.value.avatarId}/chat`,
    }
  }
  if (route.value.name === 'avatar-debug-chat' || route.value.name === 'avatar-debug-knowledge') {
    return {
      label: '返回用户界面',
      path: `/avatars/${route.value.avatarId}/chat`,
    }
  }
  if (route.value.name === 'sessions' || route.value.name === 'admin-configs' || route.value.name === 'admin-health') {
    return {
      label: '系统状态',
      path: '/admin/health',
    }
  }
  return {
    label: '创建数字人',
    path: '/avatars/new',
  }
})

const routeTrail = computed(() => {
  const trail: string[] = ['OpenAvatar']
  trail.push(isDebugRoute.value ? '调试工作台' : '数字人工作台')

  switch (route.value.name) {
    case 'avatar-new':
      trail.push('创建数字人')
      break
    case 'avatar-create-guide':
      trail.push('创建引导')
      break
    case 'avatar-detail':
      trail.push(route.value.avatarId ?? '详情')
      break
    case 'avatar-edit':
      trail.push(route.value.avatarId ?? '编辑', '配置')
      break
    case 'avatar-chat':
      trail.push(route.value.avatarId ?? '实时会话')
      break
    case 'avatar-debug-chat':
      trail.push(route.value.avatarId ?? '文本调试')
      break
    case 'avatar-debug-knowledge':
      trail.push(route.value.avatarId ?? '知识调试')
      break
    case 'sessions':
      trail.push('运行会话')
      break
    case 'admin-configs':
      trail.push('配置中心')
      break
    case 'admin-health':
      trail.push('系统状态')
      break
    case 'avatars':
    default:
      trail.push('数字人列表')
      break
  }
  return trail
})

const healthStatuses = ref({
  management: 'unknown',
  rag: 'unknown',
  rtc: 'unknown',
})

const healthCheckedAt = ref<string | null>(null)
let timerId: number | undefined

const sidebarFooterAction = computed(() => {
  if (isDebugRoute.value) {
    return {
      label: '回到数字人',
      caption: 'Workspace',
      marker: 'WK',
      path: '/avatars',
    }
  }
  return {
    label: '开发入口',
    caption: 'Health',
    marker: 'DV',
    path: '/admin/health',
  }
})

async function refreshHealth() {
  const [managementResult, ragResult, rtcResult] = await Promise.allSettled([
    getManagementHealth(),
    getRagReadyHealth(),
    getRtcInitConfig(),
  ])

  healthStatuses.value.management =
    managementResult.status === 'fulfilled' ? managementResult.value.status || 'ready' : 'error'
  healthStatuses.value.rag = ragResult.status === 'fulfilled' ? ragResult.value.payload.status || 'ready' : 'error'
  healthStatuses.value.rtc =
    rtcResult.status === 'fulfilled' ? (rtcResult.value.avatar_config ? 'ready' : 'reachable') : 'error'
  healthCheckedAt.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
}

const healthItems = computed(() => [
  {
    key: 'management',
    label: '管理后端',
    status: healthStatuses.value.management,
    detail: '数字人列表、详情、创建与 RTC 切换准备',
  },
  {
    key: 'rag',
    label: 'RAG 服务',
    status: healthStatuses.value.rag,
    detail: '文本调试、知识调试与心理状态评估链路',
  },
  {
    key: 'rtc',
    label: 'RTC / LAM',
    status: healthStatuses.value.rtc,
    detail: '实时会话初始化配置与数字人渲染舞台',
  },
])

const navBadges = computed<Record<string, string | null>>(() => {
  const unhealthyCount = healthItems.value.filter((item) => !isHealthyStatus(item.status)).length
  return {
    health: unhealthyCount ? String(unhealthyCount) : null,
    'create-guide': 'i',
  }
})

function badgeFor(itemKey: string) {
  return navBadges.value[itemKey] || null
}

onMounted(() => {
  void refreshHealth()
  timerId = window.setInterval(() => {
    void refreshHealth()
  }, 45000)
})

onUnmounted(() => {
  if (timerId) {
    window.clearInterval(timerId)
  }
})
</script>

<template>
  <div v-if="isChatRoute" class="immersive-shell immersive-shell--chat">
    <KineticBackground />

    <main class="immersive-shell__content">
      <transition name="shell-fade" mode="out-in">
        <component :is="currentPage" :key="route.path" v-bind="componentProps" />
      </transition>
    </main>
  </div>

  <div v-else-if="isDesignRoute" class="design-shell">
    <KineticBackground />

    <main class="design-shell__content">
      <transition name="shell-fade" mode="out-in">
        <component :is="currentPage" :key="route.path" v-bind="componentProps" />
      </transition>
    </main>
  </div>

  <div
    v-else
    class="soft-shell"
    :class="{
      'soft-shell--debug': isDebugRoute,
      'soft-shell--sidebar-expanded': sidebarExpanded,
      'soft-shell--avatar-showcase': isAvatarGalleryRoute,
    }"
  >
    <KineticBackground />

    <aside class="design-dashboard-sidebar design-dashboard-sidebar--app" :class="{ 'design-dashboard-sidebar--collapsed': !sidebarExpanded }">
      <div class="design-dashboard-sidebar__top">
        <button class="design-dashboard-sidebar__brand" type="button" @click="sidebarExpanded = !sidebarExpanded">
          <span class="design-dashboard-sidebar__brand-mark">CM</span>
          <div v-if="sidebarExpanded" class="design-dashboard-sidebar__brand-copy">
            <strong>Chat with Me</strong>
            <span>数字人工作台</span>
          </div>
          <span v-if="sidebarExpanded" class="design-dashboard-sidebar__brand-chevron" :class="{ 'design-dashboard-sidebar__brand-chevron--collapsed': !sidebarExpanded }"></span>
        </button>
      </div>

      <nav class="design-dashboard-sidebar__nav">
        <button
          v-for="item in railItems"
          :key="item.key"
          class="design-dashboard-sidebar__nav-button"
          :class="{ 'design-dashboard-sidebar__nav-button--active': item.match(route) }"
          type="button"
          :title="item.label"
          @click="navigate(item.path)"
        >
          <span class="design-dashboard-sidebar__marker">{{ item.marker }}</span>
          <span v-if="sidebarExpanded" class="design-dashboard-sidebar__nav-copy">
            <strong>{{ item.label }}</strong>
            <small>{{ item.caption }}</small>
          </span>
          <span v-if="badgeFor(item.key)" class="design-dashboard-sidebar__badge">{{ badgeFor(item.key) }}</span>
        </button>
      </nav>

      <button
        class="design-dashboard-sidebar__footer"
        type="button"
        :title="sidebarFooterAction.label"
        @click="navigate(sidebarFooterAction.path)"
      >
        <span class="design-dashboard-sidebar__marker">{{ sidebarFooterAction.marker }}</span>
        <span v-if="sidebarExpanded" class="design-dashboard-sidebar__nav-copy">
          <strong>{{ sidebarFooterAction.label }}</strong>
          <small>{{ sidebarFooterAction.caption }}</small>
        </span>
      </button>

      <button
        class="design-dashboard-sidebar__nav-button design-dashboard-sidebar__nav-button--bottom"
        :class="{ 'design-dashboard-sidebar__nav-button--active': bottomRailItem.match(route) }"
        type="button"
        :title="bottomRailItem.label"
        @click="navigate(bottomRailItem.path)"
      >
        <span class="design-dashboard-sidebar__marker">{{ bottomRailItem.marker }}</span>
        <span v-if="sidebarExpanded" class="design-dashboard-sidebar__nav-copy">
          <strong>{{ bottomRailItem.label }}</strong>
          <small>{{ bottomRailItem.caption }}</small>
        </span>
        <span v-if="badgeFor(bottomRailItem.key)" class="design-dashboard-sidebar__badge">{{ badgeFor(bottomRailItem.key) }}</span>
      </button>
    </aside>

    <main class="soft-shell__main">
      <header v-if="showWorkspaceHeader" class="soft-topbar" :class="{ 'soft-topbar--avatar-showcase': isAvatarGalleryRoute }">
        <div class="soft-topbar__main">
          <div class="soft-topbar__copy">
            <p class="soft-topbar__eyebrow">{{ pageDescriptor.eyebrow }}</p>
            <h1 class="soft-topbar__title">{{ pageDescriptor.title }}</h1>
            <p class="soft-topbar__summary">{{ pageDescriptor.summary }}</p>
          </div>

          <div class="soft-topbar__aside">
            <HealthStatusPopover :items="healthItems" :checked-at="healthCheckedAt" />
            <div class="hero-actions">
              <button class="ghost-button" type="button" @click="navigate(secondaryAction.path)">
                {{ secondaryAction.label }}
              </button>
              <button class="primary-button" type="button" @click="navigate(primaryAction.path)">
                {{ primaryAction.label }}
              </button>
            </div>
          </div>
        </div>

        <div class="soft-topbar__meta-row">
          <div class="soft-topbar__subnav">
            <button
              v-for="item in sectionLinks"
              :key="item.path"
              class="section-link"
              :class="{ 'section-link--active': item.active }"
              type="button"
              @click="navigate(item.path)"
            >
              {{ item.label }}
            </button>
          </div>

          <div class="soft-topbar__trail">
            <span v-for="(item, index) in routeTrail" :key="`${item}-${index}`" class="crumb-chip">
              {{ item }}
            </span>
          </div>
        </div>
      </header>

      <section class="soft-shell__content">
        <transition name="shell-fade" mode="out-in">
          <component :is="currentPage" :key="route.path" v-bind="componentProps" />
        </transition>
      </section>
    </main>
  </div>
</template>

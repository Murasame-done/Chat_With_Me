<script setup lang="ts">
import WebcamPermission from '@/components/WebcamPermission.vue'
import { useVideoChatStore } from '@/store'
import { stop } from '@/utils/webrtcUtils'
import VideoChatView from '@/views/VideoChat/index.vue'
import { storeToRefs } from 'pinia'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import StatusBadge from '../components/StatusBadge.vue'
import { getAvatar, getManagementHealth, getRagReadyHealth, getRtcInitConfig } from '../api'
import { navigate } from '../router'
import type { AvatarResponse, ManagementHealthResponse, RagReadyPayload } from '../types'
import { clip, formatDate, formatError } from '../utils'

const props = defineProps<{ avatarId: string }>()

const loading = ref(false)
const avatar = ref<AvatarResponse | null>(null)
const health = ref<ManagementHealthResponse | null>(null)
const ragHealth = ref<RagReadyPayload | null>(null)
const rtcLoading = ref(false)
const rtcError = ref('')
const showDrawer = ref(false)
const showDebug = ref(false)

const videoChatState = useVideoChatStore()
const {
  webcamAccessed,
  streamState,
  hasCamera,
  hasMic,
  micMuted,
  cameraOff,
  volumeMuted,
  replying,
  chatRecords,
  connectionState,
  iceConnectionState,
  dataChannelState,
  lastStatusPhase,
  lastHumanText,
  lastAvatarText,
  lastLatencyMs,
  lastError,
  busyReason,
  statusEvents,
  avatarType,
  avatarAssetsPath,
} = storeToRefs(videoChatState)

const activeKnowledgeBaseId = computed(() => avatar.value?.knowledge_base_id || avatar.value?.template_base_id || '')
const usingTemplateBase = computed(() => {
  if (!avatar.value?.template_base_id) return false
  return !avatar.value.knowledge_base_id && avatar.value.template_base_id === activeKnowledgeBaseId.value
})
const stageStatusLabel = computed(() => {
  if (rtcLoading.value) return '初始化中'
  if (rtcError.value) return 'RTC 异常'
  if (!webcamAccessed.value) return '等待授权'
  if (streamState.value === 'waiting') return '连接中'
  if (streamState.value === 'open') return replying.value ? '数字人回复中' : '会话中'
  return '会话未开始'
})
const permissionItems = computed(() => [
  { label: '摄像头', value: hasCamera.value ? (cameraOff.value ? '已关闭' : '已就绪') : '未检测到' },
  { label: '麦克风', value: hasMic.value ? (micMuted.value ? '已静音' : '已就绪') : '未检测到' },
  { label: '扬声器', value: volumeMuted.value ? '已静音' : '已开启' },
  { label: 'RTC', value: streamState.value },
])
const stageFacts = computed(() => [
  { label: '当前数字人', value: avatar.value?.name || '--' },
  { label: '知识来源', value: activeKnowledgeBaseId.value || '未绑定' },
  { label: '渲染模式', value: avatarType.value || avatar.value?.render_model || '--' },
  { label: '形象资产', value: clip(avatar.value?.selected_lam_asset_name || avatar.value?.selected_lam_asset_id || avatarAssetsPath.value || '未绑定', 28) },
])
const summaryItems = computed(() => [
  { label: '会话状态', value: stageStatusLabel.value },
  { label: '最近阶段', value: lastStatusPhase.value || 'idle' },
  { label: '消息记录', value: `${chatRecords.value.length}` },
  { label: '首包时延', value: lastLatencyMs.value !== null ? `${lastLatencyMs.value} ms` : '--' },
])
const stageHint = computed(() => {
  if (rtcLoading.value) return '正在准备实时链路'
  if (rtcError.value) return '链路异常，当前无法进入'
  if (!webcamAccessed.value) return '点击唤醒设备权限后进入实时对话'
  if (streamState.value === 'waiting') return '实时链路建立中'
  if (streamState.value === 'open') return replying.value ? '数字人正在回复' : '实时链路已开启'
  return '等待开始实时对话'
})
const transitionName = computed(() => `avatar-focus-${props.avatarId.replace(/[^a-zA-Z0-9_-]/g, '_')}`)
const handlerFlow = computed(() => {
  const phase = (lastStatusPhase.value || '').toLowerCase()
  const isActive = (keywords: string[]) => keywords.some((keyword) => phase.includes(keyword))

  return [
    {
      label: 'ASR',
      detail: lastHumanText.value ? clip(lastHumanText.value, 26) : '语音识别',
      active: isActive(['human', 'asr', 'speech']) || Boolean(lastHumanText.value),
    },
    {
      label: 'LLM',
      detail: busyReason.value || '内容生成',
      active: isActive(['llm', 'thinking', 'busy', 'reply']) || replying.value,
    },
    {
      label: 'TTS',
      detail: lastAvatarText.value ? clip(lastAvatarText.value, 26) : '语音合成',
      active: isActive(['avatar', 'tts', 'audio']) || Boolean(lastAvatarText.value),
    },
  ]
})

function toggleDrawer(force?: boolean) {
  showDrawer.value = typeof force === 'boolean' ? force : !showDrawer.value
}

async function loadPage() {
  loading.value = true
  rtcLoading.value = true
  rtcError.value = ''
  try {
    const [avatarResult, healthResult, ragResult] = await Promise.all([
      getAvatar(props.avatarId),
      getManagementHealth().catch(() => null),
      getRagReadyHealth().catch(() => null),
    ])
    avatar.value = avatarResult
    health.value = healthResult
    ragHealth.value = ragResult?.payload || null

    const rtcConfig = await getRtcInitConfig()
    videoChatState.rtcConfig = rtcConfig.rtc_configuration || undefined
    if (rtcConfig.track_constraints) {
      videoChatState.trackConstraints = rtcConfig.track_constraints as any
    }
    videoChatState.avatarType = rtcConfig.avatar_config?.avatar_type === 'lam' ? 'lam' : ''
    videoChatState.avatarWSRoute = rtcConfig.avatar_config?.avatar_ws_route || ''
    videoChatState.avatarAssetsPath = rtcConfig.avatar_config?.avatar_assets_path || ''
  } catch (error) {
    const errorMessage = formatError(error)
    rtcError.value = errorMessage
    message.error(errorMessage)
  } finally {
    loading.value = false
    rtcLoading.value = false
  }
}

function cleanupRtc() {
  try {
    videoChatState.chatDataChannel?.close()
  } catch {}
  if (videoChatState.peerConnection) {
    stop(videoChatState.peerConnection)
  }
  videoChatState.localStream?.getTracks().forEach((track) => track.stop())
  videoChatState.stream?.getTracks().forEach((track) => track.stop())
  videoChatState.peerConnection = null
  videoChatState.localStream = null
  videoChatState.stream = null
  videoChatState.chatDataChannel = null
  videoChatState.streamState = 'closed' as any
  videoChatState.replying = false
  videoChatState.chatRecords = []
  videoChatState.webcamAccessed = false
  videoChatState.resetRealtimeDebugState()
}

onMounted(loadPage)
onUnmounted(cleanupRtc)
</script>

<template>
  <section v-if="loading" class="realtime-loading">
    <div class="realtime-loading__panel">
      <span class="realtime-loading__ring" />
      <strong>正在加载实时对话页</strong>
      <p>先读取数字人信息和当前 RTC 初始化配置。</p>
    </div>
  </section>

  <section v-else-if="avatar" class="realtime-page">
    <div class="realtime-experience">
      <button class="ghost-button realtime-back" type="button" @click="navigate(`/avatars/${avatar.id}`)">
        退出实时对话
      </button>

      <button
        class="realtime-drawer-handle"
        :class="{ 'realtime-drawer-handle--open': showDrawer }"
        type="button"
        @click="toggleDrawer()"
      >
        <span class="realtime-drawer-handle__line" />
        <span class="realtime-drawer-handle__copy">{{ showDrawer ? '收起信息' : '展开信息' }}</span>
      </button>

      <transition name="drawer-scrim-fade">
        <button v-if="showDrawer" class="realtime-drawer-scrim" type="button" aria-label="关闭信息面板" @click="toggleDrawer(false)" />
      </transition>

      <aside class="realtime-drawer" :class="{ 'realtime-drawer--open': showDrawer }">
        <div class="realtime-drawer__header">
          <div>
            <p class="realtime-drawer__eyebrow">Realtime Chat</p>
            <h2>{{ avatar.name }}</h2>
            <p class="realtime-drawer__summary">{{ clip(avatar.persona || '未填写角色设定', 84) }}</p>
          </div>
          <button class="ghost-button realtime-drawer__close" type="button" @click="toggleDrawer(false)">关闭</button>
        </div>

        <div class="realtime-drawer__scroll">
          <section class="realtime-drawer__section">
            <div class="realtime-drawer__section-head">
              <h3>即时摘要</h3>
              <StatusBadge :status="rtcError ? 'error' : streamState" :label="stageStatusLabel" />
            </div>
            <div class="realtime-facts">
              <div v-for="item in summaryItems" :key="item.label" class="realtime-fact">
                <span>{{ item.label }}</span>
                <strong>{{ item.value }}</strong>
              </div>
            </div>
            <div class="realtime-note">
              <strong>当前提示</strong>
              <p>{{ stageHint }}</p>
            </div>
            <div class="realtime-drawer__actions">
              <button class="primary-button" type="button" :disabled="Boolean(rtcError)" @click="navigate(`/avatars/${avatar.id}`)">
                返回详情
              </button>
              <button class="ghost-button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/chat`)">文本调试</button>
              <button class="ghost-button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/knowledge`)">知识调试</button>
            </div>
          </section>

          <section class="realtime-drawer__section">
            <div class="realtime-drawer__section-head">
              <h3>数字人与服务</h3>
              <div class="inline-meta">
                <StatusBadge :status="health?.status" :label="health ? `管理 ${health.status}` : '管理未知'" />
                <StatusBadge :status="ragHealth?.status" :label="ragHealth ? `RAG ${ragHealth.status}` : 'RAG 未知'" />
              </div>
            </div>
            <div class="realtime-facts">
              <div v-for="item in stageFacts" :key="item.label" class="realtime-fact">
                <span>{{ item.label }}</span>
                <strong>{{ item.value }}</strong>
              </div>
            </div>
          </section>

          <section class="realtime-drawer__section">
            <div class="realtime-drawer__section-head">
              <h3>设备与权限</h3>
              <span class="meta-chip">{{ webcamAccessed ? '已授权' : '等待授权' }}</span>
            </div>
            <div class="realtime-facts realtime-facts--compact">
              <div v-for="item in permissionItems" :key="item.label" class="realtime-fact">
                <span>{{ item.label }}</span>
                <strong>{{ item.value }}</strong>
              </div>
            </div>
            <div class="realtime-note">
              <strong>知识来源</strong>
              <p>{{ usingTemplateBase ? '当前仍使用模板知识库作为默认来源。' : '当前优先使用数字人专属知识库。' }}</p>
            </div>
          </section>

          <section class="realtime-drawer__section">
            <button class="rail-toggle" type="button" @click="showDebug = !showDebug">
              <span>ASR / VAD / 内容状态</span>
              <span>{{ showDebug ? '收起' : '展开' }}</span>
            </button>

            <div v-if="showDebug" class="debug-stack">
              <div class="realtime-facts realtime-facts--compact">
                <div class="realtime-fact">
                  <span>RTC / ICE / DC</span>
                  <strong>{{ connectionState }} / {{ iceConnectionState }} / {{ dataChannelState }}</strong>
                </div>
                <div class="realtime-fact">
                  <span>phase</span>
                  <strong>{{ lastStatusPhase || 'idle' }}</strong>
                </div>
                <div class="realtime-fact">
                  <span>首包时延</span>
                  <strong>{{ lastLatencyMs !== null ? `${lastLatencyMs} ms` : '--' }}</strong>
                </div>
                <div class="realtime-fact">
                  <span>最近错误</span>
                  <strong>{{ lastError || '当前无错误' }}</strong>
                </div>
              </div>

              <div class="realtime-note">
                <strong>ASR</strong>
                <p>{{ lastHumanText || '等待语音识别结果' }}</p>
              </div>
              <div class="realtime-note">
                <strong>VAD / 通道</strong>
                <p>{{ busyReason || lastStatusPhase || '当前空闲' }}</p>
              </div>
              <div class="realtime-note">
                <strong>内容生成</strong>
                <p>{{ lastAvatarText || '等待数字人内容返回' }}</p>
              </div>

              <div class="timeline-card">
                <span class="field__label">状态时间线</span>
                <div v-if="statusEvents.length" class="timeline-list">
                  <div
                    v-for="event in statusEvents"
                    :key="`${event.timestamp}-${event.phase}-${event.detail}`"
                    class="timeline-item"
                  >
                    <span class="timeline-item__time">{{ event.timestamp }}</span>
                    <div>
                      <strong>{{ event.label }}</strong>
                      <p>{{ event.detail || '等待下一步状态' }}</p>
                    </div>
                  </div>
                </div>
                <p v-else class="timeline-empty">进入实时对话后，这里会显示识别、VAD 和回复阶段。</p>
              </div>
            </div>
          </section>
        </div>
      </aside>

      <div class="realtime-stage-shell" :style="{ viewTransitionName: transitionName }">
        <div class="realtime-stage-shell__top">
          <div class="realtime-stage-shell__identity">
            <span class="meta-chip">Realtime Chat</span>
            <strong class="realtime-stage-shell__name">{{ avatar.name }}</strong>
            <span v-if="replying" class="meta-chip">数字人回复中</span>
          </div>
          <StatusBadge :status="rtcError ? 'error' : streamState" :label="stageStatusLabel" />
        </div>

        <div v-if="rtcError" class="realtime-stage-overlay realtime-stage-overlay--error">
          <div class="realtime-stage-overlay__panel">
            <span class="realtime-stage-overlay__eyebrow">RTC Error</span>
            <h3>实时链路当前不可进入</h3>
            <p>Request failed: {{ rtcError }}</p>
            <p>这通常意味着远端 `8282` 没启动，或本地到远端的 `8282` SSH 隧道未连通。</p>
            <div class="inline-meta">
              <button class="primary-button" type="button" @click="loadPage">重试 RTC 检查</button>
              <button class="ghost-button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/chat`)">先去文本调试</button>
            </div>
          </div>
        </div>

        <div v-else-if="rtcLoading" class="realtime-stage-overlay">
          <div class="realtime-stage-overlay__panel">
            <span class="realtime-stage-overlay__eyebrow">RTC Prepare</span>
            <span class="realtime-stage-overlay__ring" />
            <h3>正在准备实时链路</h3>
            <p>先加载当前数字人的 RTC 配置和渲染资产。</p>
          </div>
        </div>

        <div v-else class="realtime-stage-canvas">
          <VideoChatView />
        </div>

        <div class="realtime-stage-shell__bottom">
          <div class="handler-flow handler-flow--inline">
            <div
              v-for="item in handlerFlow"
              :key="item.label"
              class="handler-flow__node"
              :class="{ 'handler-flow__node--active': item.active }"
            >
              <span class="handler-flow__pulse" />
              <div>
                <strong>{{ item.label }}</strong>
                <p>{{ item.detail }}</p>
              </div>
            </div>
          </div>
          <p class="realtime-stage-shell__hint">{{ stageHint }}</p>
        </div>
      </div>
    </div>
  </section>

  <section v-else class="empty-state">未找到该数字人。</section>
</template>

<style scoped>
.realtime-loading {
  height: 100%;
  display: grid;
  place-items: center;
}

.realtime-loading__panel {
  width: min(360px, calc(100vw - 48px));
  display: grid;
  justify-items: center;
  gap: 12px;
  padding: 32px 28px;
  border-radius: 30px;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(16, 32, 51, 0.08);
  box-shadow: var(--shadow-float);
  backdrop-filter: blur(24px);
  text-align: center;
}

.realtime-loading__panel strong {
  font-size: 20px;
}

.realtime-loading__panel p {
  margin: 0;
  color: var(--text-secondary);
}

.realtime-loading__ring,
.realtime-stage-overlay__ring {
  width: 34px;
  height: 34px;
  border-radius: 999px;
  border: 3px solid rgba(109, 167, 199, 0.16);
  border-top-color: var(--brand-primary-strong);
  animation: spin-ring 1s linear infinite;
}

.realtime-page {
  height: 100%;
  min-height: 0;
  overflow: hidden;
}

.realtime-experience {
  position: relative;
  height: 100%;
  min-height: 0;
  overflow: hidden;
}

.realtime-back {
  position: absolute;
  top: 20px;
  left: 20px;
  z-index: 7;
  backdrop-filter: blur(18px);
}

.realtime-drawer-handle {
  position: absolute;
  top: 50%;
  left: 20px;
  z-index: 7;
  width: 28px;
  height: 168px;
  padding: 14px 0;
  border: 0;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.22);
  box-shadow: 0 18px 44px rgba(16, 32, 51, 0.18);
  backdrop-filter: blur(24px);
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  transition:
    transform 220ms ease,
    background-color 220ms ease,
    left 220ms ease;
}

.realtime-drawer-handle:hover,
.realtime-drawer-handle--open {
  background: rgba(255, 255, 255, 0.3);
}

.realtime-drawer-handle--open {
  left: 344px;
}

.realtime-drawer-handle__line {
  width: 4px;
  height: 54px;
  border-radius: 999px;
  background: linear-gradient(180deg, var(--brand-primary), var(--brand-accent));
}

.realtime-drawer-handle__copy {
  writing-mode: vertical-rl;
  text-orientation: mixed;
  font-size: 12px;
  letter-spacing: 0.12em;
  color: rgba(255, 255, 255, 0.86);
}

.realtime-drawer-scrim {
  position: absolute;
  inset: 0;
  z-index: 5;
  border: 0;
  padding: 0;
  background: linear-gradient(90deg, rgba(8, 14, 20, 0.24), rgba(8, 14, 20, 0.06) 38%, transparent 58%);
}

.realtime-drawer {
  position: absolute;
  top: 18px;
  bottom: 18px;
  left: 18px;
  z-index: 6;
  width: min(322px, calc(100vw - 56px));
  border-radius: 30px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.54), rgba(255, 255, 255, 0.34)),
    rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.28);
  box-shadow: 0 26px 72px rgba(16, 32, 51, 0.18);
  backdrop-filter: blur(30px);
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  transform: translateX(calc(-100% - 18px));
  opacity: 0;
  pointer-events: none;
  transition:
    transform 260ms ease,
    opacity 260ms ease;
}

.realtime-drawer--open {
  transform: translateX(0);
  opacity: 1;
  pointer-events: auto;
}

.realtime-drawer__header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  padding: 22px 20px 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.2);
}

.realtime-drawer__header h2 {
  margin: 6px 0 0;
  font-size: 26px;
  line-height: 1.04;
}

.realtime-drawer__eyebrow {
  margin: 0;
  color: var(--brand-primary-strong);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.realtime-drawer__summary {
  margin: 10px 0 0;
  color: var(--text-secondary);
  font-size: 13px;
}

.realtime-drawer__close {
  padding: 10px 12px;
}

.realtime-drawer__scroll,
.debug-stack,
.timeline-list {
  display: grid;
  gap: 16px;
}

.realtime-drawer__scroll {
  min-height: 0;
  overflow: auto;
  padding: 18px;
}

.realtime-drawer__section {
  display: grid;
  gap: 14px;
  padding: 16px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.42);
  border: 1px solid rgba(255, 255, 255, 0.34);
}

.realtime-drawer__section-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
  flex-wrap: wrap;
}

.realtime-drawer__section-head h3 {
  margin: 0;
  font-size: 15px;
}

.realtime-drawer__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.realtime-facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.realtime-facts--compact {
  grid-template-columns: minmax(0, 1fr);
}

.realtime-fact,
.realtime-note,
.timeline-card {
  padding: 16px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(16, 32, 51, 0.05);
}

.realtime-fact span {
  display: block;
  color: var(--text-tertiary);
  font-size: 12px;
}

.realtime-fact strong {
  display: block;
  margin-top: 8px;
  font-size: 14px;
  word-break: break-word;
}

.realtime-note p,
.timeline-item p {
  margin: 8px 0 0;
  color: var(--text-secondary);
}

.rail-toggle {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 0;
  border: 0;
  background: transparent;
  font-weight: 600;
  color: var(--text-primary);
}

.realtime-stage-shell {
  position: relative;
  height: 100%;
  min-height: 0;
  overflow: hidden;
  border-radius: 34px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  overflow: hidden;
  background:
    radial-gradient(circle at top left, rgba(109, 167, 199, 0.18), transparent 26%),
    radial-gradient(circle at top right, rgba(143, 210, 194, 0.14), transparent 22%),
    linear-gradient(180deg, rgba(18, 24, 34, 0.92), rgba(25, 33, 44, 0.96));
  box-shadow: 0 28px 72px rgba(16, 32, 51, 0.22);
}

.realtime-stage-shell__top {
  position: absolute;
  top: 18px;
  right: 18px;
  left: 72px;
  z-index: 4;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.realtime-stage-shell__identity {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.realtime-stage-shell__identity :deep(.meta-chip),
.realtime-stage-shell__identity .meta-chip {
  background: rgba(8, 14, 20, 0.3);
  border-color: rgba(255, 255, 255, 0.12);
  color: rgba(245, 251, 255, 0.8);
}

.realtime-stage-shell__name {
  color: #f5fbff;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 0.01em;
}

.realtime-stage-canvas {
  height: 100%;
  min-height: 0;
}

.realtime-stage-overlay {
  position: absolute;
  inset: 0;
  z-index: 5;
  display: grid;
  place-items: center;
  padding: 28px;
  background: linear-gradient(180deg, rgba(13, 19, 29, 0.46), rgba(13, 19, 29, 0.62));
}

.realtime-stage-overlay__panel {
  width: min(420px, 100%);
  display: grid;
  justify-items: center;
  gap: 12px;
  padding: 30px 28px;
  border-radius: 28px;
  text-align: center;
  background: rgba(255, 255, 255, 0.14);
  border: 1px solid rgba(255, 255, 255, 0.16);
  box-shadow: 0 22px 52px rgba(0, 0, 0, 0.18);
  backdrop-filter: blur(20px);
}

.realtime-stage-overlay__panel h3 {
  margin: 0;
  color: #f5fbff;
  font-size: 28px;
}

.realtime-stage-overlay__panel p {
  margin: 0;
  color: rgba(245, 251, 255, 0.82);
}

.realtime-stage-overlay__eyebrow {
  color: rgba(245, 251, 255, 0.7);
  font-size: 12px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.realtime-stage-shell__bottom {
  position: absolute;
  left: 50%;
  bottom: 18px;
  z-index: 4;
  transform: translateX(-50%);
  width: min(calc(100% - 40px), 960px);
  display: grid;
  justify-items: center;
  gap: 12px;
}

.realtime-stage-shell__hint {
  margin: 0;
  padding: 8px 14px;
  border-radius: 999px;
  background: rgba(8, 14, 20, 0.24);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: rgba(245, 251, 255, 0.82);
  font-size: 12px;
  backdrop-filter: blur(18px);
}

.handler-flow {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
}

.handler-flow__node {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 148px;
  max-width: 220px;
  padding: 10px 14px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(8, 14, 20, 0.28);
  backdrop-filter: blur(20px);
  overflow: hidden;
}

.handler-flow__node strong {
  display: block;
  color: #f2f8fc;
  font-size: 12px;
  letter-spacing: 0.08em;
}

.handler-flow__node p {
  margin: 4px 0 0;
  color: rgba(242, 248, 252, 0.72);
  font-size: 12px;
}

.handler-flow__node--active {
  border-color: rgba(109, 167, 199, 0.28);
  box-shadow: 0 12px 34px rgba(109, 167, 199, 0.18);
}

.handler-flow__pulse {
  position: relative;
  width: 10px;
  height: 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.22);
  flex: 0 0 auto;
}

.handler-flow__node--active .handler-flow__pulse {
  background: linear-gradient(135deg, var(--brand-primary), var(--brand-accent));
  box-shadow:
    0 0 0 0 rgba(109, 167, 199, 0.28),
      0 0 20px rgba(109, 167, 199, 0.26);
  animation: handler-pulse 1.8s ease-in-out infinite;
}

.timeline-item {
  display: grid;
  grid-template-columns: 84px minmax(0, 1fr);
  gap: 12px;
  align-items: start;
  padding: 12px 0;
  border-top: 1px solid rgba(16, 32, 51, 0.06);
}

.timeline-item:first-child {
  padding-top: 0;
  border-top: 0;
}

.timeline-item__time {
  color: var(--text-tertiary);
  font-size: 13px;
}

.timeline-empty {
  margin: 10px 0 0;
  color: var(--text-secondary);
}

.realtime-stage-shell :deep(.page-container) {
  height: 100%;
  min-height: 0;
}

.realtime-stage-shell :deep(.content-container) {
  height: 100%;
}

@media (max-width: 900px) {
  .realtime-back {
    top: 12px;
    left: 12px;
  }

  .realtime-drawer {
    top: 12px;
    bottom: 12px;
    left: 12px;
    width: min(360px, calc(100vw - 24px));
  }

  .realtime-drawer-handle {
    left: 12px;
    height: 148px;
  }

  .realtime-drawer-handle--open {
    left: calc(min(360px, calc(100vw - 24px)) + 8px);
  }

  .realtime-stage-shell__top {
    left: 56px;
    right: 12px;
    top: 12px;
  }

  .realtime-stage-shell__bottom {
    width: calc(100% - 24px);
    bottom: 12px;
  }

  .realtime-facts,
  .timeline-item {
    grid-template-columns: minmax(0, 1fr);
  }

  .handler-flow__node {
    min-width: 0;
    flex: 1 1 32%;
  }
}

@keyframes handler-pulse {
  0%,
  100% {
    box-shadow:
      0 0 0 0 rgba(109, 167, 199, 0.28),
      0 0 20px rgba(109, 167, 199, 0.26);
  }
  50% {
    box-shadow:
      0 0 0 10px rgba(109, 167, 199, 0.08),
      0 0 26px rgba(143, 210, 194, 0.24);
  }
}

@keyframes spin-ring {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.drawer-scrim-fade-enter-active,
.drawer-scrim-fade-leave-active {
  transition: opacity 220ms ease;
}

.drawer-scrim-fade-enter-from,
.drawer-scrim-fade-leave-to {
  opacity: 0;
}
</style>

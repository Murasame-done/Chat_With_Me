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
const showDebug = ref(true)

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
  <section v-if="loading" class="empty-state">正在加载实时会话页...</section>

  <section v-else-if="avatar" class="page-grid">
    <div class="realtime-shell">
      <aside class="realtime-rail">
        <article class="surface-card realtime-rail__card">
          <div class="realtime-rail__hero">
            <div>
              <p class="realtime-rail__eyebrow">Realtime Chat</p>
              <h2 class="surface-card__title">{{ avatar.name }}</h2>
              <p class="surface-card__subtitle">{{ clip(avatar.persona, 84) }}</p>
            </div>
            <StatusBadge :status="streamState" :label="stageStatusLabel" />
          </div>

          <div class="realtime-rail__actions">
            <button class="primary-button" type="button" :disabled="Boolean(rtcError)" @click="navigate(`/avatars/${avatar.id}`)">
              返回详情
            </button>
            <button class="ghost-button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/chat`)">文本调试</button>
            <button class="ghost-button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/knowledge`)">知识调试</button>
          </div>
        </article>

        <article class="surface-card realtime-rail__card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">状态摘要</h3>
              <p class="surface-card__subtitle">这里保留权限、链路和知识来源，避免沉浸页失去可解释性。</p>
            </div>
          </div>

          <div class="realtime-facts">
            <div v-for="item in stageFacts" :key="item.label" class="realtime-fact">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>

          <div class="inline-meta">
            <StatusBadge :status="health?.status" :label="health ? `管理 ${health.status}` : '管理未知'" />
            <StatusBadge :status="ragHealth?.status" :label="ragHealth ? `RAG ${ragHealth.status}` : 'RAG 未知'" />
          </div>
        </article>

        <article class="surface-card realtime-rail__card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">设备与权限</h3>
              <p class="surface-card__subtitle">设备权限必须显式触发，未授权前不会自动进入会话。</p>
            </div>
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
        </article>

        <article class="surface-card realtime-rail__card">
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
        </article>
      </aside>

      <div class="realtime-stage-wrap">
        <article v-if="rtcError" class="surface-card realtime-stage-card realtime-stage-card--error">
          <div class="realtime-stage-card__header">
            <div>
              <h3 class="surface-card__title">RTC 当前不可进入</h3>
              <p class="surface-card__subtitle">当前链路返回错误，先保留文本调试入口，不影响后续排查。</p>
            </div>
          </div>
          <div class="empty-state">
            <p>Request failed: {{ rtcError }}</p>
            <p>这通常意味着远端 `8282` 没启动，或本地到远端的 `8282` SSH 隧道未连通。</p>
            <div class="inline-meta" style="margin-top: 12px">
              <button class="primary-button" type="button" @click="loadPage">重试 RTC 检查</button>
              <button class="ghost-button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/chat`)">先去文本调试</button>
            </div>
          </div>
        </article>

        <article v-else class="surface-card realtime-stage-card">
          <div class="realtime-stage-card__header">
            <div>
              <h3 class="surface-card__title">实时对话</h3>
              <p class="surface-card__subtitle">
                {{ webcamAccessed ? '设备权限已拿到，可以进入实时链路。' : '先点击舞台中央区域，显式允许访问摄像头和麦克风。' }}
              </p>
            </div>
            <div class="inline-meta">
              <span class="meta-chip">updated {{ formatDate(avatar.updated_at || avatar.created_at) }}</span>
              <span class="meta-chip">records {{ chatRecords.length }}</span>
              <span v-if="replying" class="meta-chip">数字人回复中</span>
            </div>
          </div>

          <div class="realtime-stage">
            <VideoChatView />
            <div v-if="!webcamAccessed && !rtcLoading" class="realtime-stage__permission">
              <WebcamPermission />
            </div>
          </div>
        </article>
      </div>
    </div>
  </section>

  <section v-else class="empty-state">未找到该数字人。</section>
</template>

<style scoped>
.realtime-shell {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 18px;
  min-height: calc(100vh - 232px);
}

.realtime-rail,
.debug-stack,
.timeline-list {
  display: grid;
  gap: 18px;
}

.realtime-rail__card {
  display: grid;
  gap: 16px;
}

.realtime-rail__hero {
  display: grid;
  gap: 14px;
}

.realtime-rail__eyebrow {
  margin: 0 0 8px;
  color: var(--brand-primary-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.realtime-rail__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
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

.realtime-stage-wrap {
  min-width: 0;
}

.realtime-stage-card {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 16px;
  height: 100%;
  min-height: calc(100vh - 232px);
}

.realtime-stage-card__header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}

.realtime-stage {
  position: relative;
  min-height: 0;
  flex: 1;
  border-radius: 28px;
  overflow: hidden;
  background:
    radial-gradient(circle at top left, rgba(109, 167, 199, 0.18), transparent 26%),
    radial-gradient(circle at top right, rgba(143, 210, 194, 0.14), transparent 22%),
    linear-gradient(180deg, rgba(18, 24, 34, 0.92), rgba(25, 33, 44, 0.96));
}

.realtime-stage__permission {
  position: absolute;
  inset: 0;
  z-index: 6;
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

.realtime-stage :deep(.page-container) {
  height: 100%;
  min-height: 0;
}

@media (max-width: 1200px) {
  .realtime-shell {
    grid-template-columns: minmax(0, 1fr);
    min-height: auto;
  }

  .realtime-stage-card {
    min-height: 760px;
  }
}

@media (max-width: 900px) {
  .realtime-facts {
    grid-template-columns: minmax(0, 1fr);
  }

  .timeline-item {
    grid-template-columns: minmax(0, 1fr);
  }

  .realtime-stage-card {
    min-height: 620px;
  }
}
</style>

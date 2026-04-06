<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import JsonPanel from '../components/JsonPanel.vue'
import StatusBadge from '../components/StatusBadge.vue'
import {
  createChatSession,
  createChatTurn,
  createRunSession,
  endChatSession,
  getAvatar,
  getManagementHealth,
  getRagReadyHealth,
  updateRunSessionStatus,
} from '../api'
import type { AvatarResponse, ManagementHealthResponse, RagEnvelope, RagReadyPayload } from '../types'
import { formatError } from '../utils'

type UiMessage = {
  id: string
  role: 'user' | 'assistant' | 'system'
  text: string
  followUp?: string
  pending?: boolean
  error?: boolean
}

const props = defineProps<{ avatarId: string }>()

const loading = ref(false)
const starting = ref(false)
const sending = ref(false)
const avatar = ref<AvatarResponse | null>(null)
const health = ref<ManagementHealthResponse | null>(null)
const ragHealth = ref<RagReadyPayload | null>(null)
const messages = ref<UiMessage[]>([])
const debugPayload = ref<unknown>(null)
const userId = ref(`debug_${Date.now()}`)
const inputText = ref('')
const runtimeSessionId = ref('')
const runtimeStatus = ref<'idle' | 'active' | 'paused' | 'ended'>('idle')
const runtimeWarning = ref('')
const chatSessionId = ref('')
const chatEnded = ref(false)
const messagePane = ref<HTMLElement | null>(null)
const fastPathEnabled = ref(true)
const deferOutputBEnabled = ref(true)

const activeKnowledgeBaseId = computed(() => avatar.value?.knowledge_base_id || avatar.value?.template_base_id || '')
const usingTemplateBase = computed(() => {
  if (!avatar.value?.template_base_id) return false
  return !avatar.value.knowledge_base_id && avatar.value.template_base_id === activeKnowledgeBaseId.value
})
const turnPayload = computed(() => {
  const payload = (debugPayload.value as RagEnvelope<Record<string, any>> | null)?.payload
  if (payload && typeof payload === 'object' && 'output_a' in payload) {
    return payload
  }
  return null
})
const sessionFacts = computed(() => [
  { label: '当前数字人', value: avatar.value?.name || '--' },
  { label: 'active_base', value: activeKnowledgeBaseId.value || '未绑定' },
  { label: 'chat_session', value: chatSessionId.value || '--' },
  { label: 'runtime_session', value: runtimeSessionId.value || '--' },
])
const payloadFacts = computed(() => [
  {
    label: 'output_a',
    value: turnPayload.value?.output_a?.response?.reply_text || '等待本轮回复',
  },
  {
    label: 'follow_up',
    value: turnPayload.value?.output_a?.response?.follow_up_question || '当前无 follow_up_question',
  },
  {
    label: 'current_psych_state',
    value: turnPayload.value?.current_psych_state ? '已返回' : '等待返回',
  },
  {
    label: 'retrieval_context',
    value: turnPayload.value?.retrieval_context ? '已返回' : '等待返回',
  },
])

function scrollToBottom() {
  nextTick(() => {
    messagePane.value?.scrollTo({ top: messagePane.value.scrollHeight, behavior: 'smooth' })
  })
}

function replaceMessage(messageId: string, patch: Partial<UiMessage>) {
  const index = messages.value.findIndex((item) => item.id === messageId)
  if (index === -1) return
  messages.value.splice(index, 1, { ...messages.value[index], ...patch })
}

async function load() {
  loading.value = true
  try {
    const [avatarResult, healthResult, ragResult] = await Promise.all([
      getAvatar(props.avatarId),
      getManagementHealth().catch(() => null),
      getRagReadyHealth().catch(() => null),
    ])
    avatar.value = avatarResult
    health.value = healthResult
    ragHealth.value = ragResult?.payload || null
  } catch (error) {
    message.error(formatError(error))
  } finally {
    loading.value = false
  }
}

async function startSession() {
  if (!avatar.value) return
  starting.value = true
  runtimeWarning.value = ''
  try {
    const runtime = await createRunSession(avatar.value.id, `${avatar.value.name} Debug Console`).catch((error) => {
      runtimeWarning.value = `运行会话创建失败，已仅保留 RAG 文本调试：${formatError(error)}`
      return null
    })
    if (runtime) {
      runtimeSessionId.value = runtime.id
      runtimeStatus.value = runtime.status as 'active' | 'paused' | 'ended'
    } else {
      runtimeSessionId.value = ''
      runtimeStatus.value = 'idle'
    }

    const activeBaseId = activeKnowledgeBaseId.value || undefined
    const chat = await createChatSession(userId.value, avatar.value.id, {
      avatar_id: avatar.value.id,
      avatar_name: avatar.value.name,
      user_id: userId.value,
      scene: 'text_debug',
      knowledge_base_id: activeBaseId,
      base_id: activeBaseId,
      template_base_id: avatar.value.template_base_id || undefined,
    })

    chatSessionId.value = chat.payload.session_id
    chatEnded.value = false
    debugPayload.value = chat
    messages.value = [
      {
        id: `system-${Date.now()}`,
        role: 'system',
        text: activeBaseId
          ? `调试会话已建立，当前默认知识库为 ${activeBaseId}。`
          : '调试会话已建立，当前未绑定知识库，将只走通用对话链路。',
      },
    ]
    scrollToBottom()
  } catch (error) {
    message.error(formatError(error))
  } finally {
    starting.value = false
  }
}

async function sendTurn() {
  if (!chatSessionId.value || !inputText.value.trim()) return

  const text = inputText.value.trim()
  const pendingId = `assistant-${Date.now()}`
  inputText.value = ''
  messages.value.push({ id: `user-${Date.now()}`, role: 'user', text })
  messages.value.push({
    id: pendingId,
    role: 'assistant',
    text: '正在等待后端返回...',
    pending: true,
  })
  scrollToBottom()
  sending.value = true

  try {
    const turn = await createChatTurn(
      chatSessionId.value,
      userId.value,
      text,
      {
        rtc_mode: 'text-debug',
        camera_enabled: false,
        mic_enabled: false,
      },
      {
        realtimeFastPath: fastPathEnabled.value,
        deferOutputB: !fastPathEnabled.value && deferOutputBEnabled.value,
      },
    )
    debugPayload.value = turn
    const response = turn.payload.output_a?.response || {}
    replaceMessage(pendingId, {
      text: response.reply_text || '接口已返回，但没有 reply_text。',
      followUp: response.follow_up_question,
      pending: false,
      error: false,
    })
    scrollToBottom()
  } catch (error) {
    const errorMessage = formatError(error)
    debugPayload.value = {
      type: 'turn_error',
      message: errorMessage,
      session_id: chatSessionId.value,
      user_id: userId.value,
      timestamp: new Date().toISOString(),
    }
    replaceMessage(pendingId, {
      text: `本轮请求失败：${errorMessage}`,
      pending: false,
      error: true,
    })
    message.error(errorMessage)
    scrollToBottom()
  } finally {
    sending.value = false
  }
}

async function patchRuntime(status: 'active' | 'paused' | 'ended') {
  if (!runtimeSessionId.value) return
  try {
    await updateRunSessionStatus(runtimeSessionId.value, status)
    runtimeStatus.value = status
    message.success(`运行会话已切换到 ${status}`)
  } catch (error) {
    message.error(formatError(error))
  }
}

async function finishChat() {
  try {
    if (chatSessionId.value && !chatEnded.value) {
      const result = await endChatSession(chatSessionId.value, userId.value)
      debugPayload.value = result
      chatEnded.value = true
    }
    if (runtimeSessionId.value && runtimeStatus.value !== 'ended') {
      await patchRuntime('ended')
    }
    message.success('调试会话已结束')
  } catch (error) {
    message.error(formatError(error))
  }
}

onMounted(load)
</script>

<template>
  <section v-if="loading" class="empty-state">正在加载文本调试台...</section>

  <section v-else-if="avatar" class="page-grid">
    <article class="surface-card debug-hero">
      <div>
        <p class="debug-hero__eyebrow">Debug Workspace</p>
        <h2 class="surface-card__title">文本调试</h2>
        <p class="surface-card__subtitle">这一页只验证 RAG 会话、知识库过滤和文本 turn 回包，不混入 RTC 设备问题。</p>
      </div>
      <div class="inline-meta">
        <StatusBadge :status="health?.status" :label="health ? `管理 ${health.status}` : '管理未知'" />
        <StatusBadge :status="ragHealth?.status" :label="ragHealth ? `RAG ${ragHealth.status}` : 'RAG 未知'" />
        <StatusBadge :status="runtimeStatus" :label="`运行态 ${runtimeStatus}`" />
      </div>
    </article>

    <div v-if="runtimeWarning" class="empty-state">{{ runtimeWarning }}</div>

    <section class="debug-chat-layout">
      <div class="debug-chat-main">
        <article class="surface-card debug-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">会话控制</h3>
              <p class="surface-card__subtitle">建立会话后，这里直接调 `/api/v1/sessions/{id}/turns` 验证文本链路。</p>
            </div>
            <span class="meta-chip">user_id {{ userId }}</span>
          </div>

          <div class="debug-facts">
            <div v-for="item in sessionFacts" :key="item.label" class="debug-fact">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>

          <div class="field-grid field-grid--single">
            <div class="field">
              <label for="debug-user-id">调试 user_id</label>
              <input id="debug-user-id" v-model="userId" class="text-input" />
            </div>
          </div>

          <div class="debug-toggle-list">
            <label class="debug-toggle">
              <input v-model="fastPathEnabled" type="checkbox" />
              <span>发送文本时启用 realtime fast path</span>
            </label>
            <label class="debug-toggle">
              <input v-model="deferOutputBEnabled" :disabled="fastPathEnabled" type="checkbox" />
              <span>关闭 fast path 时，把 output_b 和 writeback 放到后台</span>
            </label>
          </div>

          <div class="debug-actions">
            <button class="primary-button" type="button" :disabled="starting || !!chatSessionId" @click="startSession">
              {{ starting ? '建立中...' : '开始文本调试' }}
            </button>
            <button class="ghost-button" type="button" :disabled="!runtimeSessionId" @click="patchRuntime('paused')">暂停运行</button>
            <button class="tonal-button" type="button" :disabled="!runtimeSessionId" @click="patchRuntime('active')">恢复运行</button>
            <button class="danger-button" type="button" :disabled="!runtimeSessionId && !chatSessionId" @click="finishChat">结束会话</button>
          </div>
        </article>

        <article class="surface-card debug-board">
          <div ref="messagePane" class="message-pane">
            <div v-if="!messages.length" class="empty-state">点击“开始文本调试”后，这里会显示消息流、错误回包和 follow-up 信息。</div>
            <div
              v-for="item in messages"
              :key="item.id"
              class="message-bubble"
              :class="[
                `message-bubble--${item.role}`,
                { 'message-bubble--pending': item.pending, 'message-bubble--error': item.error },
              ]"
            >
              <strong>{{ item.role === 'user' ? '你' : item.role === 'system' ? '系统' : avatar.name }}</strong>
              <p>{{ item.text }}</p>
              <span v-if="item.followUp" class="message-followup">建议追问：{{ item.followUp }}</span>
            </div>
          </div>

          <div class="chat-composer">
            <textarea
              v-model="inputText"
              class="text-area"
              placeholder="输入一条测试消息，调用 /api/v1/sessions/{id}/turns"
            />
            <div class="section-toolbar" style="margin: 0">
              <div class="inline-meta">
                <span class="meta-chip">文本调试不依赖摄像头和麦克风</span>
                <span class="meta-chip">fast_path {{ fastPathEnabled ? 'on' : 'off' }}</span>
                <span class="meta-chip">defer_output_b {{ !fastPathEnabled && deferOutputBEnabled ? 'on' : 'off' }}</span>
              </div>
              <button class="primary-button" type="button" :disabled="!chatSessionId || sending" @click="sendTurn">
                {{ sending ? '发送中...' : '发送文本' }}
              </button>
            </div>
          </div>
        </article>
      </div>

      <aside class="debug-chat-side">
        <article class="surface-card debug-card">
          <h3 class="surface-card__title">结构化输出摘要</h3>
          <div class="debug-facts debug-facts--single">
            <div v-for="item in payloadFacts" :key="item.label" class="debug-fact">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>
          <div class="debug-note-list">
            <div class="debug-note">知识库优先级：`knowledge_base_id` > `template_base_id`。</div>
            <div class="debug-note">开启 fast path 后，请求会带 `extensions.realtime_fast_path=true`。</div>
            <div class="debug-note">关闭 fast path 但开启后台 output_b 时，首包只同步跑 OutputA。</div>
          </div>
        </article>

        <article class="surface-card debug-card">
          <h3 class="surface-card__title">调试面板</h3>
          <p class="surface-card__subtitle">这里保留原始 envelope，用于核对 `output_a / output_b / current_psych_state / retrieval_context`。</p>
          <JsonPanel :value="debugPayload" />
        </article>
      </aside>
    </section>
  </section>

  <section v-else class="empty-state">未找到该数字人。</section>
</template>

<style scoped>
.debug-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}

.debug-hero__eyebrow {
  margin: 0 0 10px;
  color: var(--brand-primary-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.debug-chat-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) 400px;
  gap: 18px;
}

.debug-chat-main,
.debug-chat-side,
.debug-card,
.debug-note-list {
  display: grid;
  gap: 18px;
}

.debug-facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.debug-facts--single {
  grid-template-columns: minmax(0, 1fr);
}

.debug-fact,
.debug-note {
  padding: 16px;
  border-radius: 20px;
  background:
    linear-gradient(180deg, rgba(17, 28, 41, 0.72), rgba(9, 15, 24, 0.86)),
    rgba(8, 14, 22, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 20px 40px rgba(3, 7, 18, 0.14);
}

.debug-fact span {
  display: block;
  color: var(--text-tertiary);
  font-size: 12px;
}

.debug-fact strong {
  display: block;
  margin-top: 8px;
  font-size: 14px;
  word-break: break-word;
}

.debug-toggle-list,
.debug-actions {
  display: grid;
  gap: 12px;
}

.debug-toggle {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 14px;
}

.debug-board {
  display: grid;
  gap: 16px;
}

.message-pane {
  min-height: 460px;
  max-height: 640px;
  overflow: auto;
  display: grid;
  gap: 12px;
}

.message-bubble {
  padding: 16px;
  border-radius: 22px;
  max-width: 88%;
}

.message-bubble strong {
  display: block;
  margin-bottom: 6px;
}

.message-bubble p {
  margin: 0;
  white-space: pre-wrap;
}

.message-bubble--user {
  justify-self: end;
  background: rgba(122, 182, 223, 0.18);
}

.message-bubble--assistant {
  justify-self: start;
  background: rgba(217, 184, 125, 0.14);
}

.message-bubble--system {
  justify-self: center;
  max-width: 100%;
  background: rgba(255, 255, 255, 0.06);
  border: 1px dashed rgba(255, 255, 255, 0.14);
}

.message-bubble--pending {
  opacity: 0.72;
}

.message-bubble--error {
  border: 1px solid rgba(221, 107, 107, 0.22);
  background: rgba(221, 107, 107, 0.12);
}

.message-followup {
  display: block;
  margin-top: 10px;
  color: var(--text-secondary);
  font-size: 13px;
}

.chat-composer {
  display: grid;
  gap: 12px;
}

@media (max-width: 1200px) {
  .debug-chat-layout {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 900px) {
  .debug-facts {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

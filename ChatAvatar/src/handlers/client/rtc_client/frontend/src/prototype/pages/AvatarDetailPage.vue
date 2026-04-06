<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import StatusBadge from '../components/StatusBadge.vue'
import { getAvatar, getManagementHealth, getRagReadyHealth, listBaseConfigs } from '../api'
import { navigate } from '../router'
import type { AvatarResponse, BaseConfigResponse, ManagementHealthResponse, RagReadyPayload } from '../types'
import { clip, formatDate, formatError, initialsOf, resolveImage } from '../utils'

const props = defineProps<{
  avatarId: string
}>()

const loading = ref(false)
const avatar = ref<AvatarResponse | null>(null)
const health = ref<ManagementHealthResponse | null>(null)
const ragHealth = ref<RagReadyPayload | null>(null)
const baseConfigs = ref<BaseConfigResponse[]>([])

const selectedBaseConfig = computed(() => baseConfigs.value.find((item) => item.id === avatar.value?.base_config) || null)
const activeKnowledgeBaseId = computed(() => avatar.value?.knowledge_base_id || avatar.value?.template_base_id || '')
const usingTemplateBase = computed(() => {
  if (!avatar.value?.template_base_id) {
    return false
  }
  return !avatar.value.knowledge_base_id && avatar.value.template_base_id === activeKnowledgeBaseId.value
})

const overviewFacts = computed(() => {
  if (!avatar.value) {
    return []
  }
  return [
    { label: '会话模式', value: avatar.value.session_type || '--' },
    { label: 'LLM', value: avatar.value.llm_type || '未设置' },
    { label: '基础配置', value: selectedBaseConfig.value?.name || avatar.value.base_config || '--' },
    { label: '音色', value: avatar.value.tts_voice || '--' },
  ]
})

const knowledgeFacts = computed(() => {
  if (!avatar.value) {
    return []
  }
  return [
    { label: '当前知识来源', value: activeKnowledgeBaseId.value || '未绑定' },
    { label: '模板知识库', value: avatar.value.template_base_id || '未设置' },
    { label: '专属知识库', value: avatar.value.knowledge_base_id || '尚未生成或未绑定' },
    { label: 'RAG URL', value: avatar.value.rag_api_url || '使用默认联调地址' },
  ]
})

const assetFacts = computed(() => {
  if (!avatar.value) {
    return []
  }
  return [
    { label: '形象模式', value: avatar.value.avatar_source_mode || '默认模式' },
    {
      label: 'LAM 资产',
      value: avatar.value.selected_lam_asset_name || avatar.value.selected_lam_asset_id || '未绑定',
    },
    { label: 'LAM 状态', value: avatar.value.selected_lam_asset_status || '--' },
    { label: '参考音色文本', value: avatar.value.voice_reference_text || '未填写' },
  ]
})

const dependencyItems = computed(() => {
  if (!ragHealth.value) {
    return []
  }
  return Object.entries(ragHealth.value.services || {}).map(([name, service]) => ({
    name,
    status: service.status,
    reachable: service.reachable,
    detail: service.error_code || 'reachable / no error',
    configured: service.configured,
    lastSuccessAt: service.last_success_at,
  }))
})

const transitionName = computed(() => `avatar-focus-${props.avatarId.replace(/[^a-zA-Z0-9_-]/g, '_')}`)

async function load() {
  loading.value = true
  try {
    const [avatarResult, healthResult, ragResult, configsResult] = await Promise.all([
      getAvatar(props.avatarId),
      getManagementHealth().catch(() => null),
      getRagReadyHealth().catch(() => null),
      listBaseConfigs().catch(() => []),
    ])
    avatar.value = avatarResult
    health.value = healthResult
    ragHealth.value = ragResult?.payload || null
    baseConfigs.value = configsResult
  } catch (error) {
    message.error(formatError(error))
  } finally {
    loading.value = false
  }
}

function enterRealtime() {
  if (!avatar.value) {
    return
  }
  if (!avatar.value.realtime_available) {
    message.warning(
      avatar.value.realtime_status === 'initializing'
        ? '当前数字人仍在初始化，暂不可进入实时会话'
        : '当前数字人不可用于实时会话',
    )
    return
  }
  navigate(`/avatars/${avatar.value.id}/chat`)
}

onMounted(load)
</script>

<template>
  <section v-if="loading" class="empty-state">正在加载数字人详情...</section>

  <section v-else-if="avatar" class="page-grid">
    <article class="surface-card profile-hero">
      <div class="profile-hero__visual" :style="{ viewTransitionName: transitionName }">
        <img
          v-if="resolveImage(avatar.avatar_image_url || avatar.selected_lam_asset_preview_url)"
          class="profile-hero__image"
          :src="resolveImage(avatar.avatar_image_url || avatar.selected_lam_asset_preview_url) || ''"
          :alt="avatar.name"
        />
        <div v-else class="profile-hero__fallback">{{ initialsOf(avatar.name) }}</div>

        <div class="profile-hero__visual-footer">
          <span class="meta-chip">更新于 {{ formatDate(avatar.updated_at || avatar.created_at) }}</span>
          <StatusBadge :status="avatar.realtime_status" :label="avatar.realtime_available ? '可实时对话' : avatar.realtime_status || 'unknown'" />
        </div>
      </div>

      <div class="profile-hero__content">
        <div class="profile-hero__heading">
          <div>
            <p class="profile-hero__eyebrow">Avatar Profile</p>
            <h2 class="surface-card__title">{{ avatar.name }}</h2>
            <p class="surface-card__subtitle">{{ avatar.persona }}</p>
          </div>

          <div class="inline-meta">
            <StatusBadge :status="health?.status" :label="health ? `管理 ${health.status}` : '管理未知'" />
            <StatusBadge :status="ragHealth?.status" :label="ragHealth ? `RAG ${ragHealth.status}` : 'RAG 未知'" />
            <span v-if="usingTemplateBase" class="meta-chip">当前使用模板知识库</span>
          </div>
        </div>

        <div class="profile-hero__facts">
          <div v-for="item in overviewFacts" :key="item.label" class="profile-fact">
            <span>{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
          </div>
        </div>

        <div class="profile-hero__summary">
          <div class="profile-summary-card">
            <span class="profile-summary-card__label">实时状态</span>
            <strong>{{ avatar.realtime_available ? '已就绪' : avatar.realtime_status || 'unknown' }}</strong>
            <p>
              {{ avatar.realtime_available ? '当前可直接进入实时会话页。' : '当前仍处于不可用或构筑中状态，实时入口会受保护。' }}
            </p>
          </div>
          <div class="profile-summary-card">
            <span class="profile-summary-card__label">当前形象</span>
            <strong>{{ avatar.selected_lam_asset_name || avatar.selected_lam_asset_id || '未绑定 LAM 资产' }}</strong>
            <p>{{ avatar.selected_lam_asset_status || '当前未使用 LAM 或尚未初始化完成。' }}</p>
          </div>
        </div>

        <div class="profile-hero__actions">
          <button class="primary-button" type="button" :disabled="!avatar.realtime_available" @click="enterRealtime">
            {{ avatar.realtime_available ? '进入实时会话' : '暂不可进入' }}
          </button>
          <button class="ghost-button" type="button" @click="navigate(`/avatars/${avatar.id}/edit`)">编辑配置</button>
          <button class="tonal-button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/chat`)">文本调试</button>
          <button class="tonal-button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/knowledge`)">知识调试</button>
        </div>
      </div>
    </article>

    <section class="detail-grid">
      <div class="detail-grid__main">
        <article class="surface-card detail-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">身份与设定</h3>
              <p class="surface-card__subtitle">这里保留数字人的基础信息、人设摘要和运行配置映射。</p>
            </div>
            <span class="meta-chip">ID {{ clip(avatar.id, 18) }}</span>
          </div>

          <div class="detail-card__facts">
            <div v-for="item in overviewFacts" :key="item.label" class="detail-card__fact">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>

          <div class="detail-card__persona">
            <span class="field__label">Persona</span>
            <p>{{ avatar.persona }}</p>
          </div>
        </article>

        <article class="surface-card detail-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">知识与对话链路</h3>
              <p class="surface-card__subtitle">调试页和实时页都会以这里的知识来源与 RAG 地址为基础。</p>
            </div>
          </div>

          <div class="detail-card__facts detail-card__facts--two">
            <div v-for="item in knowledgeFacts" :key="item.label" class="detail-card__fact">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>

          <div class="detail-card__hint">
            <strong>说明</strong>
            <p>文本调试页优先验证 RAG 和知识链路，实时页进入前则会先切换到当前数字人的 RTC 配置。</p>
          </div>
        </article>

        <article class="surface-card detail-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">依赖服务摘要</h3>
              <p class="surface-card__subtitle">这里只展示对该数字人最关键的服务依赖，便于快速判断链路卡点。</p>
            </div>
          </div>

          <div v-if="dependencyItems.length" class="dependency-list">
            <div v-for="item in dependencyItems" :key="item.name" class="dependency-item">
              <div>
                <strong>{{ item.name }}</strong>
                <p>{{ item.detail }}</p>
                <small>configured: {{ item.configured ? 'yes' : 'no' }}，reachable: {{ item.reachable ? 'yes' : 'no' }}</small>
              </div>
              <StatusBadge :status="item.status" :label="item.status" />
            </div>
          </div>
          <div v-else class="empty-state">当前无法读取 RAG ready 状态。</div>
        </article>
      </div>

      <aside class="detail-grid__aside">
        <article class="surface-card detail-side-card">
          <h3 class="surface-card__title">资产状态</h3>
          <div class="detail-side-card__stack">
            <div v-for="item in assetFacts" :key="item.label" class="detail-side-card__item">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>
        </article>

        <article class="surface-card detail-side-card">
          <h3 class="surface-card__title">开发入口</h3>
          <div class="detail-side-card__stack">
            <button class="ghost-button detail-side-card__button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/chat`)">
              打开文本调试
            </button>
            <button class="ghost-button detail-side-card__button" type="button" @click="navigate(`/debug/avatars/${avatar.id}/knowledge`)">
              打开知识调试
            </button>
            <button class="ghost-button detail-side-card__button" type="button" @click="navigate(`/avatars/${avatar.id}/edit`)">
              编辑数字人配置
            </button>
          </div>
        </article>

        <article class="surface-card detail-side-card">
          <h3 class="surface-card__title">体验提示</h3>
          <div class="detail-side-card__stack">
            <div class="detail-side-card__item">
              <span>实时会话</span>
              <strong>{{ avatar.realtime_available ? '可以进入' : '需要等待状态恢复' }}</strong>
            </div>
            <div class="detail-side-card__item">
              <span>形象预热</span>
              <strong>{{ avatar.selected_lam_asset_status || '无额外 LAM 状态' }}</strong>
            </div>
            <div class="detail-side-card__item">
              <span>知识源</span>
              <strong>{{ activeKnowledgeBaseId || '未绑定知识库' }}</strong>
            </div>
          </div>
        </article>
      </aside>
    </section>
  </section>

  <section v-else class="empty-state">未找到该数字人。</section>
</template>

<style scoped>
.profile-hero {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 24px;
}

.profile-hero__visual {
  position: relative;
  min-height: 420px;
  overflow: hidden;
  border-radius: 28px;
  background:
    radial-gradient(circle at top left, rgba(122, 182, 223, 0.22), transparent 28%),
    linear-gradient(180deg, rgba(17, 28, 41, 0.8), rgba(9, 15, 24, 0.92));
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.profile-hero__image,
.profile-hero__fallback {
  width: 100%;
  height: 100%;
}

.profile-hero__image {
  object-fit: cover;
}

.profile-hero__fallback {
  display: grid;
  place-items: center;
  font-size: 72px;
  font-weight: 700;
  color: var(--brand-primary-strong);
}

.profile-hero__visual-footer {
  position: absolute;
  inset: auto 16px 16px 16px;
  display: flex;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
}

.profile-hero__content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.profile-hero__heading {
  display: flex;
  justify-content: space-between;
  gap: 18px;
  flex-wrap: wrap;
}

.profile-hero__eyebrow {
  margin: 0 0 10px;
  color: var(--brand-primary-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.profile-hero__facts,
.detail-card__facts {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.detail-card__facts--two {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.profile-fact,
.detail-card__fact,
.detail-side-card__item,
.profile-summary-card {
  padding: 16px;
  border-radius: 20px;
  background:
    linear-gradient(180deg, rgba(17, 28, 41, 0.72), rgba(9, 15, 24, 0.86)),
    rgba(8, 14, 22, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 20px 40px rgba(3, 7, 18, 0.14);
}

.profile-fact span,
.detail-card__fact span,
.detail-side-card__item span,
.profile-summary-card__label {
  display: block;
  color: var(--text-tertiary);
  font-size: 12px;
}

.profile-fact strong,
.detail-card__fact strong,
.detail-side-card__item strong,
.profile-summary-card strong {
  display: block;
  margin-top: 8px;
  font-size: 14px;
  word-break: break-word;
}

.profile-hero__summary {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.profile-summary-card p,
.detail-card__persona p,
.detail-card__hint p,
.dependency-item p,
.dependency-item small {
  margin: 8px 0 0;
  color: var(--text-secondary);
}

.profile-hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: auto;
}

.detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) 340px;
  gap: 18px;
}

.detail-grid__main,
.detail-grid__aside,
.detail-side-card__stack {
  display: grid;
  gap: 18px;
}

.detail-card__persona,
.detail-card__hint {
  margin-top: 16px;
  padding: 16px 18px;
  border-radius: 22px;
  background:
    linear-gradient(180deg, rgba(17, 28, 41, 0.68), rgba(9, 15, 24, 0.82)),
    rgba(8, 14, 22, 0.76);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.dependency-list {
  display: grid;
  gap: 14px;
}

.dependency-item {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 14px;
  padding: 16px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}

.dependency-item:first-child {
  padding-top: 0;
  border-top: 0;
}

.detail-side-card__button {
  width: 100%;
  text-align: left;
}

@media (max-width: 1200px) {
  .profile-hero {
    grid-template-columns: minmax(0, 1fr);
  }

  .detail-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 900px) {
  .profile-hero__facts,
  .detail-card__facts,
  .profile-hero__summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .profile-hero__facts,
  .detail-card__facts,
  .profile-hero__summary {
    grid-template-columns: minmax(0, 1fr);
  }

  .profile-hero__visual {
    min-height: 280px;
  }
}
</style>

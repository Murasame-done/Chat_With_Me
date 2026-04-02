<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import StatusBadge from '../components/StatusBadge.vue'
import { deleteAvatar, listAvatars } from '../api'
import { navigate } from '../router'
import type { AvatarResponse } from '../types'
import { clip, formatDate, formatError, initialsOf, resolveImage } from '../utils'

const loading = ref(false)
const avatars = ref<AvatarResponse[]>([])
const filterText = ref('')

const filteredAvatars = computed(() => {
  const keyword = filterText.value.trim().toLowerCase()
  if (!keyword) {
    return avatars.value
  }
  return avatars.value.filter((avatar) => {
    return [
      avatar.name,
      avatar.persona,
      avatar.llm_type,
      avatar.session_type,
      avatar.knowledge_base_id,
      avatar.template_base_id,
      avatar.selected_lam_asset_name,
      avatar.selected_lam_asset_status,
      avatar.realtime_status,
      avatar.base_config,
    ]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase().includes(keyword))
  })
})

const metrics = computed(() => {
  const total = avatars.value.length
  const ready = avatars.value.filter((avatar) => avatar.realtime_available).length
  const initializing = avatars.value.filter((avatar) => isInitializing(avatar)).length
  const customLam = avatars.value.filter((avatar) => avatar.selected_lam_asset_source_type === 'generated').length
  return { total, ready, initializing, customLam }
})

function isInitializing(avatar: AvatarResponse) {
  return avatar.realtime_status === 'initializing' || avatar.selected_lam_asset_status === 'initializing'
}

function realtimeLabel(avatar: AvatarResponse) {
  if (avatar.realtime_available) {
    return '可实时对话'
  }
  if (isInitializing(avatar)) {
    return '构筑中'
  }
  return '暂不可用'
}

function lamSourceLabel(avatar: AvatarResponse) {
  if (avatar.selected_lam_asset_source_type === 'generated') {
    return '自定义形象'
  }
  if (avatar.selected_lam_asset_name || avatar.selected_lam_asset_id) {
    return '现有形象'
  }
  return '未绑定形象'
}

function knowledgeLabel(avatar: AvatarResponse) {
  return avatar.knowledge_base_id || avatar.template_base_id || '未绑定知识'
}

function imageSource(avatar: AvatarResponse) {
  return resolveImage(avatar.avatar_image_url || avatar.selected_lam_asset_preview_url)
}

async function load() {
  loading.value = true
  try {
    avatars.value = await listAvatars()
  } catch (error) {
    message.error(formatError(error))
  } finally {
    loading.value = false
  }
}

async function removeAvatar(avatar: AvatarResponse) {
  if (!window.confirm(`确认删除数字人“${avatar.name}”？`)) {
    return
  }
  try {
    await deleteAvatar(avatar.id)
    message.success('数字人已删除')
    await load()
  } catch (error) {
    message.error(formatError(error))
  }
}

function openDetail(avatar: AvatarResponse) {
  navigate(`/avatars/${avatar.id}`)
}

function enterRealtime(avatar: AvatarResponse) {
  if (!avatar.realtime_available) {
    message.warning(isInitializing(avatar) ? '当前数字人仍在初始化，暂不可进入实时会话' : '当前数字人不可用于实时会话')
    return
  }
  navigate(`/avatars/${avatar.id}/chat`)
}

onMounted(load)
</script>

<template>
  <section class="page-grid">
    <div class="surface-card matrix-overview">
      <div class="matrix-overview__copy">
        <p class="matrix-overview__eyebrow">Avatar Gallery</p>
        <h2 class="surface-card__title">数字人首页</h2>
        <p class="surface-card__subtitle">
          从这里判断数字人当前是否可用、自定义 LAM 是否仍在生成，以及该进入详情、实时会话还是调试链路。
        </p>
      </div>

      <div class="matrix-overview__actions">
        <div class="field matrix-overview__search">
          <label for="avatar-filter">搜索数字人</label>
          <input
            id="avatar-filter"
            v-model="filterText"
            class="text-input"
            placeholder="按名称、人设、知识库、LAM 形象、状态或配置搜索"
          />
        </div>
        <div class="inline-meta">
          <button class="ghost-button" type="button" @click="load">刷新列表</button>
          <button class="primary-button" type="button" @click="navigate('/avatars/new')">创建数字人</button>
        </div>
      </div>

      <div class="matrix-metrics">
        <article class="metric-card">
          <span class="metric-card__label">数字人总数</span>
          <strong class="metric-card__value">{{ metrics.total }}</strong>
          <p>主路径当前可管理的数字人配置总量。</p>
        </article>
        <article class="metric-card">
          <span class="metric-card__label">可实时对话</span>
          <strong class="metric-card__value">{{ metrics.ready }}</strong>
          <p>已经就绪，可直接进入 RTC 与数字人舞台。</p>
        </article>
        <article class="metric-card">
          <span class="metric-card__label">构筑中</span>
          <strong class="metric-card__value">{{ metrics.initializing }}</strong>
          <p>LAM 或实时链路仍在初始化，卡片会保持禁用态。</p>
        </article>
        <article class="metric-card">
          <span class="metric-card__label">自定义形象</span>
          <strong class="metric-card__value">{{ metrics.customLam }}</strong>
          <p>当前绑定生成资产的数字人数量。</p>
        </article>
      </div>
    </div>

    <div v-if="loading" class="empty-state">正在加载数字人列表...</div>

    <div v-else-if="!filteredAvatars.length" class="empty-state">
      当前没有符合条件的数字人。可以先创建一个新数字人，或调整搜索条件后重试。
    </div>

    <div v-else class="avatar-gallery">
      <article
        v-for="avatar in filteredAvatars"
        :key="avatar.id"
        class="avatar-gallery-card"
        :class="{ 'avatar-gallery-card--disabled': !avatar.realtime_available }"
        role="button"
        tabindex="0"
        @click="openDetail(avatar)"
      >
        <div class="avatar-gallery-card__visual">
          <img
            v-if="imageSource(avatar)"
            class="avatar-gallery-card__image"
            :src="imageSource(avatar) || ''"
            :alt="avatar.name"
          />
          <div v-else class="avatar-gallery-card__fallback">{{ initialsOf(avatar.name) }}</div>

          <div class="avatar-gallery-card__overlay">
            <div class="avatar-gallery-card__glow" :class="{ 'avatar-gallery-card__glow--warn': isInitializing(avatar) }" />
            <StatusBadge :status="avatar.realtime_status" :label="realtimeLabel(avatar)" />
          </div>
        </div>

        <div class="avatar-gallery-card__body">
          <div class="avatar-gallery-card__headline">
            <div>
              <h3>{{ avatar.name }}</h3>
              <p>{{ clip(avatar.persona, 72) }}</p>
            </div>
            <span class="avatar-gallery-card__stamp">{{ formatDate(avatar.updated_at || avatar.created_at) }}</span>
          </div>

          <div class="inline-meta">
            <span class="meta-chip">{{ avatar.base_config }}</span>
            <span class="meta-chip">{{ avatar.llm_type || '未配置 LLM' }}</span>
            <span class="meta-chip">{{ avatar.session_type }}</span>
          </div>

          <div class="avatar-gallery-card__facts">
            <div class="avatar-gallery-card__fact">
              <span>知识库</span>
              <strong>{{ knowledgeLabel(avatar) }}</strong>
            </div>
            <div class="avatar-gallery-card__fact">
              <span>LAM 来源</span>
              <strong>{{ lamSourceLabel(avatar) }}</strong>
            </div>
            <div class="avatar-gallery-card__fact">
              <span>形象资产</span>
              <strong>{{ avatar.selected_lam_asset_name || avatar.selected_lam_asset_id || '未设置' }}</strong>
            </div>
            <div class="avatar-gallery-card__fact">
              <span>当前状态</span>
              <strong>{{ realtimeLabel(avatar) }}</strong>
            </div>
          </div>

          <div class="avatar-gallery-card__actions">
            <button class="ghost-button" type="button" @click.stop="openDetail(avatar)">查看详情</button>
            <button
              class="primary-button"
              type="button"
              :disabled="!avatar.realtime_available"
              @click.stop="enterRealtime(avatar)"
            >
              {{ avatar.realtime_available ? '进入会话' : '构筑中' }}
            </button>
            <button class="tonal-button" type="button" @click.stop="navigate(`/avatars/${avatar.id}/edit`)">编辑</button>
            <button class="tonal-button" type="button" @click.stop="navigate(`/debug/avatars/${avatar.id}/chat`)">
              文本调试
            </button>
            <button class="danger-button" type="button" @click.stop="removeAvatar(avatar)">删除</button>
          </div>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.matrix-overview {
  display: grid;
  gap: 22px;
}

.matrix-overview__copy {
  max-width: 720px;
}

.matrix-overview__eyebrow {
  margin: 0 0 10px;
  color: var(--brand-primary-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.matrix-overview__actions {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 16px;
  align-items: end;
}

.matrix-overview__search {
  max-width: 580px;
}

.matrix-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.metric-card {
  padding: 18px;
  border-radius: 24px;
  border: 1px solid rgba(16, 32, 51, 0.06);
  background: rgba(255, 255, 255, 0.62);
}

.metric-card__label {
  display: inline-block;
  color: var(--text-secondary);
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.metric-card__value {
  display: block;
  margin-top: 12px;
  font-size: clamp(28px, 3vw, 42px);
  line-height: 1;
}

.metric-card p {
  margin: 10px 0 0;
  color: var(--text-secondary);
  font-size: 13px;
}

.avatar-gallery {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}

.avatar-gallery-card {
  display: grid;
  grid-template-columns: 228px minmax(0, 1fr);
  gap: 0;
  min-height: 340px;
  overflow: hidden;
  border-radius: 28px;
  border: 1px solid rgba(16, 32, 51, 0.08);
  background: var(--bg-elevated);
  box-shadow: var(--shadow-soft);
  backdrop-filter: blur(var(--blur-panel));
  transition:
    transform 180ms ease,
    box-shadow 180ms ease,
    border-color 180ms ease;
}

.avatar-gallery-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-float);
  border-color: rgba(79, 143, 183, 0.2);
}

.avatar-gallery-card--disabled {
  opacity: 0.88;
}

.avatar-gallery-card__visual {
  position: relative;
  min-height: 100%;
  background:
    radial-gradient(circle at top left, rgba(109, 167, 199, 0.22), transparent 34%),
    linear-gradient(180deg, rgba(246, 249, 251, 0.82), rgba(229, 236, 242, 0.94));
}

.avatar-gallery-card__image,
.avatar-gallery-card__fallback {
  width: 100%;
  height: 100%;
}

.avatar-gallery-card__image {
  object-fit: cover;
}

.avatar-gallery-card__fallback {
  display: grid;
  place-items: center;
  font-size: 58px;
  font-weight: 700;
  color: var(--brand-primary-strong);
  background:
    radial-gradient(circle at 30% 30%, rgba(143, 210, 194, 0.45), transparent 28%),
    linear-gradient(160deg, rgba(255, 255, 255, 0.92), rgba(220, 232, 240, 0.96));
}

.avatar-gallery-card__overlay {
  position: absolute;
  inset: 18px 18px auto 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.avatar-gallery-card__glow {
  width: 18px;
  height: 18px;
  border-radius: 999px;
  background: var(--state-success);
  box-shadow:
    0 0 0 10px rgba(99, 195, 155, 0.12),
    0 0 32px rgba(99, 195, 155, 0.24);
}

.avatar-gallery-card__glow--warn {
  background: var(--state-warning);
  box-shadow:
    0 0 0 10px rgba(231, 182, 91, 0.14),
    0 0 32px rgba(231, 182, 91, 0.26);
}

.avatar-gallery-card__body {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 22px;
}

.avatar-gallery-card__headline {
  display: flex;
  justify-content: space-between;
  gap: 14px;
}

.avatar-gallery-card__headline h3 {
  margin: 0;
  font-size: 28px;
  line-height: 1.05;
}

.avatar-gallery-card__headline p {
  margin: 10px 0 0;
  color: var(--text-secondary);
}

.avatar-gallery-card__stamp {
  color: var(--text-tertiary);
  font-size: 12px;
  white-space: nowrap;
}

.avatar-gallery-card__facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.avatar-gallery-card__fact {
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.58);
  border: 1px solid rgba(16, 32, 51, 0.05);
}

.avatar-gallery-card__fact span {
  display: block;
  color: var(--text-tertiary);
  font-size: 12px;
}

.avatar-gallery-card__fact strong {
  display: block;
  margin-top: 8px;
  font-size: 14px;
  word-break: break-word;
}

.avatar-gallery-card__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: auto;
}

@media (max-width: 1200px) {
  .matrix-metrics,
  .avatar-gallery {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .matrix-overview__actions,
  .avatar-gallery,
  .matrix-metrics {
    grid-template-columns: minmax(0, 1fr);
  }

  .avatar-gallery-card {
    grid-template-columns: minmax(0, 1fr);
  }

  .avatar-gallery-card__visual {
    min-height: 280px;
  }
}

@media (max-width: 640px) {
  .avatar-gallery-card__facts {
    grid-template-columns: minmax(0, 1fr);
  }

  .avatar-gallery-card__headline {
    flex-direction: column;
  }
}
</style>

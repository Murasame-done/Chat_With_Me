<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import StatusBadge from '../components/StatusBadge.vue'
import { deleteAvatar, listAvatars } from '../api'
import { navigate } from '../router'
import type { AvatarResponse } from '../types'
import {
  accentChroma,
  accentRgbFromSeed,
  accentStyleVars,
  blendAccentRgb,
  clip,
  enhanceAccentRgb,
  formatDate,
  formatError,
  initialsOf,
  resolveImage,
  sampleImageAccent,
} from '../utils'

const loading = ref(false)
const avatars = ref<AvatarResponse[]>([])
const filterText = ref('')
const accentStyleMap = ref<Record<string, Record<string, string>>>({})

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

function transitionNameForAvatar(avatar: AvatarResponse) {
  return `avatar-focus-${avatar.id.replace(/[^a-zA-Z0-9_-]/g, '_')}`
}

function cardToneStyle(avatar: AvatarResponse) {
  return accentStyleMap.value[avatar.id] || accentStyleVars(enhanceAccentRgb(accentRgbFromSeed(avatar.name || avatar.id)))
}

async function hydrateAccentStyles(items: AvatarResponse[]) {
  const nextMap: Record<string, Record<string, string>> = {}

  await Promise.all(
    items.map(async (avatar) => {
      const image = imageSource(avatar)
      const sampled = await sampleImageAccent(image)
      const seeded = accentRgbFromSeed(avatar.name || avatar.id)
      const mixed = sampled
        ? blendAccentRgb(
            enhanceAccentRgb(sampled),
            seeded,
            accentChroma(sampled) < 22 ? 0.38 : 0.18,
          )
        : seeded
      nextMap[avatar.id] = accentStyleVars(mixed)
    }),
  )

  accentStyleMap.value = nextMap
}

async function load() {
  loading.value = true
  try {
    const result = await listAvatars()
    avatars.value = result
    void hydrateAccentStyles(result)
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
  <section class="page-grid avatar-gallery-page">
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
        :style="cardToneStyle(avatar)"
        role="button"
        tabindex="0"
        @click="openDetail(avatar)"
        @keyup.enter="openDetail(avatar)"
      >
        <div class="avatar-gallery-card__visual">
          <div class="avatar-gallery-card__ambient" />
          <StatusBadge
            class="avatar-gallery-card__status"
            :status="avatar.realtime_status"
            :label="realtimeLabel(avatar)"
          />
          <div class="avatar-gallery-card__portrait" :style="{ viewTransitionName: transitionNameForAvatar(avatar) }">
            <img
              v-if="imageSource(avatar)"
              class="avatar-gallery-card__image"
              :src="imageSource(avatar) || ''"
              :alt="avatar.name"
            />
            <div v-else class="avatar-gallery-card__fallback">{{ initialsOf(avatar.name) }}</div>
          </div>
        </div>

        <div class="avatar-gallery-card__body">
          <div class="avatar-gallery-card__headline">
            <div class="avatar-gallery-card__identity">
              <h3>{{ avatar.name }}</h3>
              <p>{{ clip(avatar.persona || '未填写角色设定', 30) }}</p>
            </div>
            <div class="avatar-gallery-card__headline-meta">
              <div
                class="avatar-gallery-card__glow"
                :class="{ 'avatar-gallery-card__glow--warn': isInitializing(avatar) }"
              />
              <span class="avatar-gallery-card__stamp">{{ formatDate(avatar.updated_at || avatar.created_at) }}</span>
            </div>
          </div>

          <div class="avatar-gallery-card__meta">
            <span class="meta-chip">{{ lamSourceLabel(avatar) }}</span>
            <span class="meta-chip">{{ clip(knowledgeLabel(avatar), 20) }}</span>
            <span class="meta-chip">{{ avatar.base_config }}</span>
          </div>

          <div class="avatar-gallery-card__footer">
            <div class="avatar-gallery-card__asset">
              <span>形象资产</span>
              <strong>{{ clip(avatar.selected_lam_asset_name || avatar.selected_lam_asset_id || '未设置', 28) }}</strong>
            </div>

            <div class="avatar-gallery-card__action-cluster">
              <div class="avatar-gallery-card__actions avatar-gallery-card__actions--primary">
                <button
                  class="primary-button"
                  type="button"
                  :disabled="!avatar.realtime_available"
                  @click.stop="enterRealtime(avatar)"
                >
                  {{ avatar.realtime_available ? '进入会话' : '构筑中' }}
                </button>
                <button class="ghost-button" type="button" @click.stop="openDetail(avatar)">查看详情</button>
              </div>

              <div class="avatar-gallery-card__actions avatar-gallery-card__actions--secondary">
                <button class="tonal-button" type="button" title="编辑数字人" @click.stop="navigate(`/avatars/${avatar.id}/edit`)">
                  编辑
                </button>
                <button
                  class="tonal-button"
                  type="button"
                  title="文本调试"
                  @click.stop="navigate(`/debug/avatars/${avatar.id}/chat`)"
                >
                  调试
                </button>
                <button class="danger-button" type="button" title="删除数字人" @click.stop="removeAvatar(avatar)">删除</button>
              </div>
            </div>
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
  color: rgba(227, 190, 116, 0.84);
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
  border: 1px solid rgba(255, 255, 255, 0.08);
  background:
    linear-gradient(180deg, rgba(17, 28, 41, 0.72), rgba(9, 15, 24, 0.86)),
    rgba(8, 14, 22, 0.8);
  box-shadow: 0 20px 40px rgba(3, 7, 18, 0.18);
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
  gap: 24px;
}

.avatar-gallery-card {
  display: grid;
  grid-template-columns: minmax(138px, 30%) minmax(0, 1fr);
  gap: 0;
  min-height: 176px;
  overflow: hidden;
  border-radius: 28px;
  border: 1px solid var(--avatar-accent-border, rgba(16, 32, 51, 0.08));
  background:
    radial-gradient(circle at top left, var(--avatar-accent-surface, rgba(109, 167, 199, 0.18)), transparent 48%),
    linear-gradient(160deg, rgba(17, 28, 41, 0.84), rgba(9, 15, 24, 0.72)),
    var(--avatar-accent-soft, rgba(109, 167, 199, 0.08));
  box-shadow: 0 28px 64px rgba(3, 7, 18, 0.3);
  backdrop-filter: blur(var(--blur-panel));
  transition:
    transform 220ms ease,
    box-shadow 220ms ease,
    border-color 220ms ease,
    background-color 220ms ease;
}

.avatar-gallery-card:hover {
  transform: translate3d(0, -3px, 0);
  box-shadow: 0 22px 54px var(--avatar-accent-glow, rgba(79, 143, 183, 0.16));
  border-color: var(--avatar-accent-border, rgba(79, 143, 183, 0.2));
}

.avatar-gallery-card--disabled {
  opacity: 0.88;
}

.avatar-gallery-card__visual {
  position: relative;
  min-height: 100%;
  display: block;
  padding: 0;
  background:
    radial-gradient(circle at top left, var(--avatar-accent-surface, rgba(109, 167, 199, 0.18)), transparent 34%),
    linear-gradient(180deg, rgba(15, 27, 42, 0.88), rgba(10, 18, 30, 0.94));
}

.avatar-gallery-card__visual::after {
  content: '';
  position: absolute;
  inset: 0;
  z-index: 1;
  background:
    linear-gradient(180deg, rgba(6, 10, 16, 0.12), rgba(6, 10, 16, 0.34)),
    linear-gradient(110deg, rgba(8, 14, 22, 0) 0%, rgba(8, 14, 22, 0.16) 58%, rgba(8, 14, 22, 0.42) 100%);
  pointer-events: none;
}

.avatar-gallery-card__ambient {
  position: absolute;
  inset: 16% 12%;
  border-radius: 42% 58% 62% 38% / 46% 38% 62% 54%;
  background:
    radial-gradient(circle at 38% 32%, rgba(255, 255, 255, 0.32), transparent 42%),
    var(--avatar-accent-surface, rgba(109, 167, 199, 0.18));
  filter: blur(14px);
  opacity: 0.46;
  pointer-events: none;
}

.avatar-gallery-card__status {
  position: absolute;
  top: 14px;
  left: 14px;
  z-index: 2;
}

.avatar-gallery-card__portrait {
  position: absolute;
  inset: 0;
  z-index: 0;
  width: 100%;
  height: 100%;
  overflow: hidden;
  border-radius: 0;
  padding: 0;
  background: none;
  box-shadow: none;
}

.avatar-gallery-card__image,
.avatar-gallery-card__fallback {
  width: 100%;
  height: 100%;
  border-radius: 0;
}

.avatar-gallery-card__image {
  object-fit: cover;
}

.avatar-gallery-card__fallback {
  display: grid;
  place-items: center;
  font-size: 40px;
  font-weight: 700;
  color: var(--avatar-accent-strong, var(--brand-primary-strong));
  background:
    radial-gradient(circle at 30% 30%, rgba(255, 255, 255, 0.18), transparent 28%),
    linear-gradient(160deg, rgba(20, 34, 50, 0.96), rgba(12, 21, 33, 0.96));
}

.avatar-gallery-card__glow {
  width: 12px;
  height: 12px;
  border-radius: 999px;
  background: var(--state-success);
  box-shadow:
    0 0 0 8px rgba(99, 195, 155, 0.12),
    0 0 24px rgba(99, 195, 155, 0.24);
}

.avatar-gallery-card__glow--warn {
  background: var(--state-warning);
  box-shadow:
    0 0 0 8px rgba(231, 182, 91, 0.14),
    0 0 24px rgba(231, 182, 91, 0.26);
}

.avatar-gallery-card__body {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px 18px;
  background:
    radial-gradient(circle at top left, var(--avatar-accent-soft, rgba(109, 167, 199, 0.12)), transparent 54%),
    linear-gradient(180deg, rgba(14, 24, 36, 0.92), rgba(8, 14, 22, 0.96));
  border-left: 1px solid var(--avatar-accent-border, rgba(255, 255, 255, 0.08));
}

.avatar-gallery-card__headline {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.avatar-gallery-card__identity {
  min-width: 0;
}

.avatar-gallery-card__identity h3 {
  margin: 0;
  font-size: 22px;
  line-height: 1.05;
  color: rgba(247, 250, 252, 0.97);
}

.avatar-gallery-card__identity p {
  margin: 6px 0 0;
  color: rgba(225, 232, 240, 0.82);
  font-size: 13px;
  line-height: 1.45;
}

.avatar-gallery-card__headline-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 0 0 auto;
}

.avatar-gallery-card__stamp {
  color: rgba(201, 213, 225, 0.72);
  font-size: 12px;
  white-space: nowrap;
}

.avatar-gallery-card__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.avatar-gallery-card__meta .meta-chip {
  color: rgba(240, 245, 250, 0.86);
  background: rgba(255, 255, 255, 0.08);
  border-color: var(--avatar-accent-border, rgba(255, 255, 255, 0.08));
}

.avatar-gallery-card__footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: auto;
}

.avatar-gallery-card__asset {
  min-width: 0;
  max-width: 38%;
}

.avatar-gallery-card__asset span {
  display: block;
  color: rgba(191, 203, 216, 0.72);
  font-size: 12px;
}

.avatar-gallery-card__asset strong {
  display: block;
  margin-top: 6px;
  font-size: 14px;
  color: rgba(246, 249, 252, 0.95);
  word-break: break-word;
}

.avatar-gallery-card__action-cluster {
  display: grid;
  justify-items: end;
  gap: 8px;
}

.avatar-gallery-card__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 6px;
}

.avatar-gallery-card__actions :deep(button),
.avatar-gallery-card__actions button {
  padding: 8px 11px;
  font-size: 13px;
}

.avatar-gallery-card__actions--primary :deep(button),
.avatar-gallery-card__actions--primary button {
  min-width: 92px;
}

.avatar-gallery-card__actions--secondary :deep(button),
.avatar-gallery-card__actions--secondary button {
  min-width: 0;
  padding: 7px 10px;
  font-size: 12px;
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
    min-height: 180px;
  }

  .avatar-gallery-card__footer {
    flex-direction: column;
    align-items: stretch;
  }

  .avatar-gallery-card__asset {
    max-width: none;
  }

  .avatar-gallery-card__action-cluster {
    justify-items: stretch;
  }

  .avatar-gallery-card__actions {
    justify-content: flex-start;
  }
}

@media (max-width: 640px) {
  .avatar-gallery-card__headline {
    flex-direction: column;
  }

  .avatar-gallery-card__headline-meta {
    justify-content: space-between;
    width: 100%;
  }
}
</style>

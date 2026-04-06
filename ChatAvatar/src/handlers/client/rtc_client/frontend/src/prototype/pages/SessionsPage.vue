<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import StatusBadge from '../components/StatusBadge.vue'
import { deleteRunSession, listRunSessions, updateRunSessionStatus } from '../api'
import type { RunSessionResponse } from '../types'
import { formatDate, formatError } from '../utils'

const loading = ref(false)
const sessions = ref<RunSessionResponse[]>([])

const metrics = computed(() => ({
  total: sessions.value.length,
  active: sessions.value.filter((item) => item.status === 'active').length,
  paused: sessions.value.filter((item) => item.status === 'paused').length,
  ended: sessions.value.filter((item) => item.status === 'ended').length,
}))

async function load() {
  loading.value = true
  try {
    sessions.value = await listRunSessions()
  } catch (error) {
    message.error(formatError(error))
  } finally {
    loading.value = false
  }
}

async function patchStatus(sessionId: string, status: 'active' | 'paused' | 'ended') {
  try {
    await updateRunSessionStatus(sessionId, status)
    message.success(`会话已切换到 ${status}`)
    await load()
  } catch (error) {
    message.error(formatError(error))
  }
}

async function removeSession(sessionId: string) {
  if (!window.confirm(`确认删除运行会话 ${sessionId}？`)) return
  try {
    await deleteRunSession(sessionId)
    message.success('会话已删除')
    await load()
  } catch (error) {
    message.error(formatError(error))
  }
}

onMounted(load)
</script>

<template>
  <section class="page-grid">
    <article class="surface-card system-hero">
      <div>
        <p class="system-hero__eyebrow">Debug Workspace</p>
        <h2 class="surface-card__title">运行会话</h2>
        <p class="surface-card__subtitle">这里对接管理服务 `/api/sessions/`，用于暂停、恢复、结束和删除运行会话。</p>
      </div>
      <button class="ghost-button" type="button" @click="load">刷新</button>
    </article>

    <div class="system-metrics">
      <article class="metric-card">
        <span class="metric-card__label">总会话</span>
        <strong class="metric-card__value">{{ metrics.total }}</strong>
      </article>
      <article class="metric-card">
        <span class="metric-card__label">运行中</span>
        <strong class="metric-card__value">{{ metrics.active }}</strong>
      </article>
      <article class="metric-card">
        <span class="metric-card__label">暂停中</span>
        <strong class="metric-card__value">{{ metrics.paused }}</strong>
      </article>
      <article class="metric-card">
        <span class="metric-card__label">已结束</span>
        <strong class="metric-card__value">{{ metrics.ended }}</strong>
      </article>
    </div>

    <div v-if="loading" class="empty-state">正在加载运行会话...</div>
    <div v-else-if="!sessions.length" class="empty-state">当前没有运行会话。</div>
    <div v-else class="surface-card table-shell">
      <table class="data-table">
        <thead>
          <tr>
            <th>ID</th>
            <th>avatar_id</th>
            <th>session_name</th>
            <th>status</th>
            <th>created_at</th>
            <th>updated_at</th>
            <th>actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="session in sessions" :key="session.id">
            <td>{{ session.id }}</td>
            <td>{{ session.avatar_id }}</td>
            <td>{{ session.session_name }}</td>
            <td><StatusBadge :status="session.status" /></td>
            <td>{{ formatDate(session.created_at) }}</td>
            <td>{{ formatDate(session.updated_at || session.created_at) }}</td>
            <td>
              <div class="table-actions">
                <button class="ghost-button" type="button" @click="patchStatus(session.id, 'paused')">暂停</button>
                <button class="tonal-button" type="button" @click="patchStatus(session.id, 'active')">恢复</button>
                <button class="tonal-button" type="button" @click="patchStatus(session.id, 'ended')">结束</button>
                <button class="danger-button" type="button" @click="removeSession(session.id)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.system-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}

.system-hero__eyebrow {
  margin: 0 0 10px;
  color: var(--brand-primary-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.system-metrics {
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

.table-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

@media (max-width: 900px) {
  .system-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .system-metrics {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

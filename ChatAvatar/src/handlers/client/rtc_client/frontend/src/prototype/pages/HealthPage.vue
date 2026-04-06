<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import JsonPanel from '../components/JsonPanel.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { getManagementHealth, getRagReadyHealth } from '../api'
import type { ManagementHealthResponse, RagReadyPayload } from '../types'
import { formatError } from '../utils'

const loading = ref(false)
const health = ref<ManagementHealthResponse | null>(null)
const ragHealth = ref<RagReadyPayload | null>(null)

const dependencyItems = computed(() =>
  ragHealth.value
    ? Object.entries(ragHealth.value.services).map(([name, service]) => ({
        name,
        status: service.status,
        detail: service.error_code || 'reachable / no error',
        reachable: service.reachable,
        configured: service.configured,
      }))
    : [],
)

async function load() {
  loading.value = true
  try {
    const [healthResult, ragResult] = await Promise.all([getManagementHealth(), getRagReadyHealth()])
    health.value = healthResult
    ragHealth.value = ragResult.payload
  } catch (error) {
    message.error(formatError(error))
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <section class="page-grid">
    <article class="surface-card system-hero">
      <div>
        <p class="system-hero__eyebrow">System Console</p>
        <h2 class="surface-card__title">系统状态</h2>
        <p class="surface-card__subtitle">联调前先确认管理服务、RAG 服务及其依赖是否都在正常状态。</p>
      </div>
      <button class="ghost-button" type="button" @click="load">刷新</button>
    </article>

    <div v-if="loading" class="empty-state">正在检查系统状态...</div>

    <template v-else>
      <div class="system-metrics">
        <article class="metric-card">
          <span class="metric-card__label">管理服务</span>
          <strong class="metric-card__value">{{ health?.status || '--' }}</strong>
          <p>{{ health?.service || '未获取到服务信息' }}</p>
        </article>
        <article class="metric-card">
          <span class="metric-card__label">RAG 服务</span>
          <strong class="metric-card__value">{{ ragHealth?.status || '--' }}</strong>
          <p>{{ ragHealth?.name || '未获取到服务信息' }}</p>
        </article>
        <article class="metric-card">
          <span class="metric-card__label">运行环境</span>
          <strong class="metric-card__value">{{ ragHealth?.env || '--' }}</strong>
          <p>当前 ready 响应中的环境标识。</p>
        </article>
      </div>

      <div class="page-grid page-grid--two">
        <article class="surface-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">总体状态</h3>
              <p class="surface-card__subtitle">这里给出管理服务和 RAG 服务的总体可用性。</p>
            </div>
          </div>
          <div class="inline-meta">
            <StatusBadge :status="health?.status" :label="health ? `管理服务 ${health.status}` : '管理服务未知'" />
            <StatusBadge :status="ragHealth?.status" :label="ragHealth ? `RAG ${ragHealth.status}` : 'RAG 未知'" />
          </div>
        </article>

        <article class="surface-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">依赖摘要</h3>
              <p class="surface-card__subtitle">用于快速判断卡在哪一个依赖节点。</p>
            </div>
          </div>
          <div v-if="dependencyItems.length" class="dependency-list">
            <div v-for="item in dependencyItems" :key="item.name" class="dependency-item">
              <div>
                <strong>{{ item.name }}</strong>
                <p>{{ item.detail }}</p>
                <small>configured: {{ item.configured ? 'yes' : 'no' }}，reachable: {{ item.reachable ? 'yes' : 'no' }}</small>
              </div>
              <StatusBadge :status="item.status" />
            </div>
          </div>
          <div v-else class="empty-state">无法读取依赖细项。</div>
        </article>
      </div>

      <div class="page-grid page-grid--two">
        <article class="surface-card">
          <h3 class="surface-card__title">管理服务原始响应</h3>
          <JsonPanel :value="health" />
        </article>
        <article class="surface-card">
          <h3 class="surface-card__title">RAG Ready 原始响应</h3>
          <JsonPanel :value="ragHealth" />
        </article>
      </div>
    </template>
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
  grid-template-columns: repeat(3, minmax(0, 1fr));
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
}

.dependency-list {
  display: grid;
  gap: 12px;
}

.dependency-item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 12px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}

.dependency-item:first-child {
  padding-top: 0;
  border-top: 0;
}

.dependency-item p,
.dependency-item small {
  margin: 6px 0 0;
  color: var(--text-secondary);
}

@media (max-width: 900px) {
  .system-metrics {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

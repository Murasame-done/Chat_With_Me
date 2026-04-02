<script setup lang="ts">
import { computed, ref } from 'vue'

interface HealthItem {
  key: string
  label: string
  status: string
  detail?: string
}

const props = defineProps<{
  items: HealthItem[]
  checkedAt?: string | null
}>()

const open = ref(false)

function normalize(status?: string | null) {
  return (status || 'unknown').toLowerCase()
}

function toneOf(status?: string | null) {
  const normalized = normalize(status)
  if (['healthy', 'ready', 'active', 'ok', 'created', 'reachable'].includes(normalized)) {
    return 'ok'
  }
  if (['paused', 'degraded', 'warning', 'initializing', 'queued', 'running', 'loading'].includes(normalized)) {
    return 'warn'
  }
  if (['error', 'failed', 'ended', 'offline'].includes(normalized)) {
    return 'danger'
  }
  return 'neutral'
}

const summaryLabel = computed(() => {
  if (!props.items.length) {
    return '系统状态未知'
  }
  if (props.items.every((item) => toneOf(item.status) === 'ok')) {
    return '系统链路正常'
  }
  if (props.items.some((item) => toneOf(item.status) === 'danger')) {
    return '存在异常链路'
  }
  if (props.items.some((item) => toneOf(item.status) === 'warn')) {
    return '链路部分波动'
  }
  return '系统状态待确认'
})
</script>

<template>
  <div class="health-popover">
    <button class="health-trigger" type="button" @click="open = !open">
      <div class="health-trigger__dots">
        <span
          v-for="item in items"
          :key="item.key"
          class="health-trigger__dot"
          :class="`health-trigger__dot--${toneOf(item.status)}`"
        />
      </div>
      <div class="health-trigger__copy">
        <span class="health-trigger__title">系统健康</span>
        <span class="health-trigger__summary">{{ summaryLabel }}</span>
      </div>
    </button>

    <div v-if="open" class="health-panel">
      <div v-for="item in items" :key="item.key" class="health-panel__row">
        <div class="health-panel__meta">
          <span class="health-trigger__dot" :class="`health-trigger__dot--${toneOf(item.status)}`" />
          <div>
            <p>{{ item.label }}</p>
            <small>{{ item.detail || '已纳入本地联调链路检查' }}</small>
          </div>
        </div>
        <strong>{{ item.status || 'unknown' }}</strong>
      </div>
      <p v-if="checkedAt" class="health-panel__foot">最近检查 {{ checkedAt }}</p>
    </div>
  </div>
</template>

<style scoped>
.health-popover {
  position: relative;
}

.health-trigger {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  min-width: 196px;
  padding: 12px 14px;
  border-radius: 999px;
  border: 1px solid var(--line-soft);
  background: var(--bg-elevated);
  color: var(--text-primary);
  box-shadow: var(--shadow-soft);
  backdrop-filter: blur(var(--blur-panel));
}

.health-trigger__dots {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.health-trigger__dot {
  width: 10px;
  height: 10px;
  border-radius: 999px;
  box-shadow: 0 0 0 6px rgba(255, 255, 255, 0.34);
}

.health-trigger__dot--ok {
  background: var(--state-success);
}

.health-trigger__dot--warn {
  background: var(--state-warning);
}

.health-trigger__dot--danger {
  background: var(--state-error);
}

.health-trigger__dot--neutral {
  background: rgba(128, 142, 156, 0.9);
}

.health-trigger__copy {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.health-trigger__title {
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-tertiary);
}

.health-trigger__summary {
  font-size: 13px;
  font-weight: 600;
}

.health-panel {
  position: absolute;
  right: 0;
  top: calc(100% + 12px);
  z-index: 20;
  width: min(320px, calc(100vw - 32px));
  padding: 14px;
  border-radius: 24px;
  border: 1px solid var(--line-soft);
  background: var(--bg-elevated-strong);
  box-shadow: var(--shadow-float);
  backdrop-filter: blur(var(--blur-panel));
}

.health-panel__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 10px 0;
}

.health-panel__row + .health-panel__row {
  border-top: 1px solid rgba(16, 32, 51, 0.06);
}

.health-panel__meta {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.health-panel__meta p {
  margin: 0;
  font-weight: 600;
}

.health-panel__meta small {
  display: block;
  margin-top: 2px;
  color: var(--text-secondary);
}

.health-panel__row strong {
  color: var(--text-secondary);
  text-transform: lowercase;
}

.health-panel__foot {
  margin: 10px 0 0;
  color: var(--text-tertiary);
  font-size: 12px;
}
</style>

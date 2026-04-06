<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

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

function closePanel() {
  open.value = false
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    closePanel()
  }
}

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

watch(open, (value) => {
  document.body.style.overflow = value ? 'hidden' : ''
})

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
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

    <Teleport to="body">
      <div v-if="open" class="health-dialog">
        <button class="health-dialog__backdrop" type="button" aria-label="关闭系统健康窗口" @click="closePanel" />

        <div class="health-panel" role="dialog" aria-modal="true" aria-label="系统健康">
          <div class="health-panel__header">
            <div>
              <span class="health-panel__eyebrow">System Health</span>
              <h3>系统健康</h3>
              <p>{{ summaryLabel }}</p>
            </div>
            <button class="health-panel__close" type="button" aria-label="关闭系统健康窗口" @click="closePanel">
              关闭
            </button>
          </div>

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
    </Teleport>
  </div>
</template>

<style scoped>
.health-popover {
  position: relative;
}

.health-trigger {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-width: 170px;
  min-height: 42px;
  padding: 9px 12px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.04);
  color: rgba(241, 245, 251, 0.96);
  box-shadow: none;
  backdrop-filter: blur(var(--blur-panel));
}

.health-trigger__dots {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.health-trigger__dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  box-shadow: 0 0 0 4px rgba(122, 182, 223, 0.08);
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
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: rgba(173, 187, 203, 0.58);
}

.health-trigger__summary {
  font-size: 12px;
  font-weight: 600;
  color: rgba(241, 245, 251, 0.94);
}

.health-panel {
  position: relative;
  z-index: 1;
  width: min(380px, calc(100vw - 32px));
  max-height: min(78vh, 560px);
  overflow: auto;
  padding: 18px;
  border-radius: 26px;
  border: 1px solid var(--line-soft);
  background: var(--bg-elevated-strong);
  box-shadow: var(--shadow-float);
  backdrop-filter: blur(var(--blur-panel));
}

.health-dialog {
  position: fixed;
  inset: 0;
  z-index: 1400;
  display: grid;
  place-items: start end;
  padding: 96px 28px 28px;
}

.health-dialog__backdrop {
  position: absolute;
  inset: 0;
  border: 0;
  background: rgba(7, 12, 20, 0.36);
  backdrop-filter: blur(4px);
}

.health-panel__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(16, 32, 51, 0.08);
}

.health-panel__eyebrow {
  display: inline-block;
  color: var(--text-tertiary);
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.health-panel__header h3 {
  margin: 8px 0 0;
  font-size: 20px;
}

.health-panel__header p {
  margin: 8px 0 0;
  color: var(--text-secondary);
  font-size: 13px;
}

.health-panel__close {
  padding: 9px 12px;
  border-radius: 999px;
  border: 1px solid var(--line-soft);
  background: rgba(255, 255, 255, 0.72);
  color: var(--text-primary);
  white-space: nowrap;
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

@media (max-width: 640px) {
  .health-dialog {
    place-items: end stretch;
    padding: 16px;
  }

  .health-panel {
    width: 100%;
    max-height: min(82vh, 640px);
  }
}
</style>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status?: string | null
  label?: string | null
}>()

const normalized = computed(() => (props.status || 'unknown').toLowerCase())

const toneClass = computed(() => {
  if (['healthy', 'ready', 'active', 'ok', 'created', 'reachable'].includes(normalized.value)) {
    return 'status-badge--ok'
  }
  if (['paused', 'degraded', 'warning', 'initializing', 'queued', 'running', 'loading'].includes(normalized.value)) {
    return 'status-badge--warn'
  }
  if (['error', 'failed', 'ended', 'offline'].includes(normalized.value)) {
    return 'status-badge--danger'
  }
  return 'status-badge--neutral'
})
</script>

<template>
  <span class="status-badge" :class="toneClass">
    <span class="status-badge__dot" />
    <span>{{ label || status || 'unknown' }}</span>
  </span>
</template>

<style scoped>
.status-badge--ok {
  color: var(--ok);
  background: rgba(26, 127, 90, 0.12);
}

.status-badge--warn {
  color: var(--warn);
  background: rgba(183, 121, 31, 0.14);
}

.status-badge--danger {
  color: var(--danger);
  background: rgba(177, 63, 63, 0.14);
}

.status-badge--neutral {
  color: var(--ink-soft);
}
</style>

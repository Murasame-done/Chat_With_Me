<script setup lang="ts">
import { computed } from 'vue'
import { safeJson } from '../utils'

const props = defineProps<{
  value: unknown
}>()

const text = computed(() => safeJson(props.value))
</script>

<template>
  <pre class="json-panel">{{ text }}</pre>
</template>

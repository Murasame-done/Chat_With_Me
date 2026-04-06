<script setup lang="ts">
import { ref } from 'vue'
import GlassmorphismTrustHero from '@/components/ui/glassmorphism-trust-hero.vue'
import { navigate } from '@/prototype/router'

const exiting = ref(false)

function handleStart() {
  if (exiting.value) {
    return
  }
  exiting.value = true
  window.setTimeout(() => {
    navigate('/design/workspace')
  }, 920)
}
</script>

<template>
  <div class="design-landing-page">
    <GlassmorphismTrustHero :exiting="exiting" @start="handleStart" />
  </div>
</template>

<style scoped>
.design-landing-page {
  min-height: 100vh;
}
</style>

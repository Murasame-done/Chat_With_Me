<script setup lang="ts">
const blobs = [
  { id: 'a', size: '30vw', top: '72vh', left: '-4vw', color: 'rgba(173, 214, 237, 0.34)', duration: '24s', delay: '-6s', drift: '42px' },
  { id: 'b', size: '24vw', top: '82vh', left: '64vw', color: 'rgba(188, 232, 205, 0.3)', duration: '22s', delay: '-10s', drift: '48px' },
  { id: 'c', size: '20vw', top: '92vh', left: '18vw', color: 'rgba(255, 223, 176, 0.24)', duration: '28s', delay: '-14s', drift: '36px' },
  { id: 'd', size: '22vw', top: '78vh', left: '76vw', color: 'rgba(210, 203, 255, 0.2)', duration: '26s', delay: '-3s', drift: '54px' },
  { id: 'e', size: '18vw', top: '88vh', left: '40vw', color: 'rgba(241, 197, 220, 0.18)', duration: '30s', delay: '-18s', drift: '40px' },
]
</script>

<template>
  <div class="kinetic-background" aria-hidden="true">
    <span
      v-for="blob in blobs"
      :key="blob.id"
      class="kinetic-background__blob"
      :style="{
        '--blob-size': blob.size,
        '--blob-top': blob.top,
        '--blob-left': blob.left,
        '--blob-color': blob.color,
        '--blob-duration': blob.duration,
        '--blob-delay': blob.delay,
        '--blob-drift': blob.drift,
      }"
    />
    <span class="kinetic-background__mesh" />
  </div>
</template>

<style scoped>
.kinetic-background {
  position: fixed;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
  z-index: 0;
}

.kinetic-background__blob {
  position: absolute;
  top: var(--blob-top);
  left: var(--blob-left);
  width: var(--blob-size);
  height: var(--blob-size);
  border-radius: 42% 58% 49% 51% / 50% 34% 66% 50%;
  background: var(--blob-color);
  filter: blur(24px);
  opacity: 0.78;
  animation:
    blob-drift var(--blob-duration) linear infinite,
    blob-morph calc(var(--blob-duration) * 0.72) ease-in-out infinite;
  animation-delay: var(--blob-delay);
  mix-blend-mode: soft-light;
}

.kinetic-background__mesh {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(circle at center, rgba(255, 255, 255, 0.36), transparent 55%),
    linear-gradient(135deg, rgba(255, 255, 255, 0.18), transparent 42%);
  opacity: 0.7;
}

@keyframes blob-drift {
  0% {
    transform: translate3d(0, 10vh, 0) rotate(0deg);
  }
  25% {
    transform: translate3d(var(--blob-drift), -12vh, 0) rotate(8deg);
  }
  50% {
    transform: translate3d(calc(var(--blob-drift) * -0.6), -34vh, 0) rotate(-5deg);
  }
  75% {
    transform: translate3d(calc(var(--blob-drift) * 0.8), -56vh, 0) rotate(4deg);
  }
  100% {
    transform: translate3d(0, -82vh, 0) rotate(0deg);
  }
}

@keyframes blob-morph {
  0%,
  100% {
    border-radius: 42% 58% 49% 51% / 50% 34% 66% 50%;
  }
  50% {
    border-radius: 57% 43% 62% 38% / 42% 58% 40% 60%;
  }
}

@media (max-width: 900px) {
  .kinetic-background__blob {
    filter: blur(18px);
    opacity: 0.62;
  }
}
</style>

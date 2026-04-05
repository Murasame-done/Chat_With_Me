<script setup lang="ts">
const worms = [
  { id: 'top', color: '#b8d7ff', length: '220px', thickness: '34px', edge: 'top' },
  { id: 'right', color: '#ffe29a', length: '188px', thickness: '28px', edge: 'right' },
  { id: 'bottom', color: '#b7e8c3', length: '210px', thickness: '38px', edge: 'bottom' },
  { id: 'left', color: '#f7bfd6', length: '170px', thickness: '24px', edge: 'left' },
]
</script>

<template>
  <div class="awakening-overlay" aria-hidden="true">
    <div class="awakening-overlay__center">
      <h1 class="awakening-overlay__title">chat with me</h1>
    </div>

    <div
      v-for="worm in worms"
      :key="worm.id"
      class="awakening-overlay__worm"
      :class="`awakening-overlay__worm--${worm.edge}`"
      :style="{
        '--worm-color': worm.color,
        '--worm-length': worm.length,
        '--worm-thickness': worm.thickness,
      }"
    >
      <span class="awakening-overlay__worm-eye awakening-overlay__worm-eye--left" />
      <span class="awakening-overlay__worm-eye awakening-overlay__worm-eye--right" />
    </div>
  </div>
</template>

<style scoped>
.awakening-overlay {
  position: fixed;
  inset: 0;
  z-index: 24;
  overflow: hidden;
  background: rgba(251, 251, 254, 0.98);
}

.awakening-overlay__center {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
}

.awakening-overlay__title {
  margin: 0;
  color: rgba(16, 32, 51, 0.9);
  font-size: clamp(28px, 4vw, 54px);
  font-weight: 300;
  letter-spacing: 0.24em;
  text-transform: lowercase;
  animation:
    title-fade 0.8s ease forwards,
    title-split 1.3s ease forwards 1.2s;
}

.awakening-overlay__worm {
  position: absolute;
  width: var(--worm-length);
  height: var(--worm-thickness);
  border-radius: 999px;
  background: var(--worm-color);
  box-shadow: 0 14px 34px rgba(16, 32, 51, 0.08);
  opacity: 0;
}

.awakening-overlay__worm::after {
  content: '';
  position: absolute;
  inset: 16% 10%;
  border-radius: inherit;
  background: rgba(255, 255, 255, 0.12);
}

.awakening-overlay__worm-eye {
  position: absolute;
  top: 34%;
  width: 4px;
  height: 4px;
  border-radius: 999px;
  background: #151515;
  z-index: 1;
  animation: eye-blink 2s ease-in-out 1.2s;
}

.awakening-overlay__worm-eye--left {
  right: 18px;
}

.awakening-overlay__worm-eye--right {
  right: 10px;
}

.awakening-overlay__worm--top {
  top: 6%;
  left: 18%;
  transform-origin: left center;
  animation:
    worm-enter-top 1.2s cubic-bezier(0.22, 1, 0.36, 1) forwards,
    worm-exit-top 0.72s cubic-bezier(0.55, 0, 1, 0.45) forwards 2.1s;
}

.awakening-overlay__worm--right {
  top: 30%;
  right: -120px;
  transform-origin: right center;
  animation:
    worm-enter-right 1.1s cubic-bezier(0.22, 1, 0.36, 1) forwards 0.16s,
    worm-exit-right 0.68s cubic-bezier(0.55, 0, 1, 0.45) forwards 2.06s;
}

.awakening-overlay__worm--bottom {
  bottom: 10%;
  left: 22%;
  transform-origin: left center;
  animation:
    worm-enter-bottom 1.16s cubic-bezier(0.22, 1, 0.36, 1) forwards 0.24s,
    worm-exit-bottom 0.72s cubic-bezier(0.55, 0, 1, 0.45) forwards 2.12s;
}

.awakening-overlay__worm--left {
  top: 54%;
  left: -110px;
  transform-origin: left center;
  animation:
    worm-enter-left 1.04s cubic-bezier(0.22, 1, 0.36, 1) forwards 0.32s,
    worm-exit-left 0.66s cubic-bezier(0.55, 0, 1, 0.45) forwards 2.08s;
}

@keyframes title-fade {
  from {
    opacity: 0;
    transform: translateY(16px);
    filter: blur(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
    filter: blur(0);
  }
}

@keyframes title-split {
  0%,
  55% {
    opacity: 1;
    letter-spacing: 0.24em;
    transform: scale(1);
  }
  100% {
    opacity: 0;
    letter-spacing: 0.42em;
    transform: scale(1.02);
    filter: blur(8px);
  }
}

@keyframes eye-blink {
  0%,
  42%,
  100% {
    transform: scaleY(1);
  }
  45%,
  48% {
    transform: scaleY(0.16);
  }
}

@keyframes worm-enter-top {
  from {
    opacity: 0;
    transform: translate3d(0, -70px, 0) rotate(-8deg) scaleX(0.3);
  }
  70% {
    opacity: 1;
    transform: translate3d(0, 0, 0) rotate(4deg) scaleX(1);
  }
  to {
    opacity: 1;
    transform: translate3d(0, 0, 0) rotate(2deg) scaleX(1);
  }
}

@keyframes worm-enter-right {
  from {
    opacity: 0;
    transform: translate3d(110px, 0, 0) rotate(88deg) scaleX(0.28);
  }
  70% {
    opacity: 1;
    transform: translate3d(-66px, 0, 0) rotate(82deg) scaleX(1);
  }
  to {
    opacity: 1;
    transform: translate3d(-54px, 0, 0) rotate(84deg) scaleX(1);
  }
}

@keyframes worm-enter-bottom {
  from {
    opacity: 0;
    transform: translate3d(0, 80px, 0) rotate(8deg) scaleX(0.3);
  }
  70% {
    opacity: 1;
    transform: translate3d(0, 0, 0) rotate(-5deg) scaleX(1);
  }
  to {
    opacity: 1;
    transform: translate3d(0, 0, 0) rotate(-3deg) scaleX(1);
  }
}

@keyframes worm-enter-left {
  from {
    opacity: 0;
    transform: translate3d(-110px, 0, 0) rotate(-88deg) scaleX(0.32);
  }
  70% {
    opacity: 1;
    transform: translate3d(58px, 0, 0) rotate(-82deg) scaleX(1);
  }
  to {
    opacity: 1;
    transform: translate3d(48px, 0, 0) rotate(-84deg) scaleX(1);
  }
}

@keyframes worm-exit-top {
  to {
    opacity: 0;
    transform: translate3d(0, -92px, 0) rotate(-6deg) scaleX(0.2);
  }
}

@keyframes worm-exit-right {
  to {
    opacity: 0;
    transform: translate3d(130px, 0, 0) rotate(92deg) scaleX(0.18);
  }
}

@keyframes worm-exit-bottom {
  to {
    opacity: 0;
    transform: translate3d(0, 102px, 0) rotate(6deg) scaleX(0.2);
  }
}

@keyframes worm-exit-left {
  to {
    opacity: 0;
    transform: translate3d(-120px, 0, 0) rotate(-92deg) scaleX(0.18);
  }
}

@media (max-width: 900px) {
  .awakening-overlay__worm--top {
    left: 8%;
  }

  .awakening-overlay__worm--bottom {
    left: 10%;
  }
}
</style>

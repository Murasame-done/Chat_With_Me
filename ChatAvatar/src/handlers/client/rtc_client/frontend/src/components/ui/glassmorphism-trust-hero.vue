<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    title?: string
    subtitle?: string
    primaryLabel?: string
    exiting?: boolean
  }>(),
  {
    title: 'Chat with Me',
    subtitle: "Experience a digital human that's truly yours.",
    primaryLabel: 'Start Now',
    exiting: false,
  },
)

const emit = defineEmits<{
  start: []
}>()

const brands = ['OpenAvatar', 'LAM Render', 'Realtime RTC', 'Digital Human RAG', 'Voice Clone', 'Design Lab']
</script>

<template>
  <section class="trust-hero" :class="{ 'trust-hero--exiting': props.exiting }">
    <div class="trust-hero__backdrop"></div>
    <div class="trust-hero__glow trust-hero__glow--left"></div>
    <div class="trust-hero__glow trust-hero__glow--right"></div>

    <div class="trust-hero__content">
      <div class="trust-hero__main">
        <div class="trust-hero__badge">
          <span class="trust-hero__badge-dot"></span>
          设计预览模式
        </div>

        <h1 class="trust-hero__title" aria-label="Chat with Me">
          <span class="trust-hero__title-line">
            <span class="trust-hero__title-part trust-hero__title-part--left">chat</span>
            <span class="trust-hero__title-part trust-hero__title-part--right">with me</span>
          </span>
          <span class="trust-hero__title-copy">Create your own digital human.</span>
        </h1>

        <p class="trust-hero__subtitle">
          {{ props.subtitle }}
        </p>

        <div class="trust-hero__actions">
          <button class="aurora-button" type="button" @click="emit('start')">
            <span class="aurora-button__inner">
              <span class="aurora-button__label">
                <span class="aurora-button__label-text">{{ props.primaryLabel }}</span>
                <span class="aurora-button__label-background"></span>
              </span>
            </span>
            <span class="aurora-button__background"></span>
          </button>
        </div>
        <div class="trust-hero__marquee">
          <div class="trust-hero__marquee-track">
            <span v-for="(brand, index) in [...brands, ...brands]" :key="`${brand}-${index}`" class="trust-hero__brand">
              {{ brand }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.trust-hero {
  position: relative;
  overflow: hidden;
  min-height: 100vh;
  color: #fff;
  background:
    linear-gradient(135deg, rgba(8, 17, 30, 0.92), rgba(11, 26, 43, 0.78)),
    #09111d;
}

.trust-hero__backdrop {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(180deg, rgba(7, 11, 20, 0.2), rgba(7, 11, 20, 0.86)),
    url('https://hoirqrkdgbmvpwutwuwj.supabase.co/storage/v1/object/public/assets/assets/a72ca2f3-9dd1-4fe4-84ba-fe86468a5237_3840w.webp?w=800&q=80')
      center 22%/118% auto no-repeat;
  opacity: 0.5;
  mask-image: linear-gradient(180deg, transparent, black 8%, black 78%, transparent);
  -webkit-mask-image: linear-gradient(180deg, transparent, black 8%, black 78%, transparent);
  transform: scale(1.06);
}

.trust-hero__glow {
  position: absolute;
  width: 420px;
  height: 420px;
  border-radius: 999px;
  filter: blur(70px);
  opacity: 0.3;
  pointer-events: none;
}

.trust-hero__glow--left {
  top: -80px;
  left: -120px;
  background: rgba(100, 204, 255, 0.34);
}

.trust-hero__glow--right {
  right: -120px;
  bottom: -120px;
  background: rgba(255, 206, 128, 0.24);
}

.trust-hero__content {
  position: relative;
  z-index: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  max-width: 1180px;
  min-height: 100vh;
  margin: 0 auto;
  padding: 72px 28px 48px;
}

.trust-hero__main {
  animation: fade-up 760ms ease both;
  max-width: 860px;
  text-align: center;
}

.trust-hero__badge {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.06);
  backdrop-filter: blur(14px);
  color: rgba(255, 255, 255, 0.76);
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.trust-hero__badge-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: #73d5a7;
  box-shadow: 0 0 0 6px rgba(115, 213, 167, 0.14);
}

.trust-hero__title {
  margin: 28px 0 0;
}

.trust-hero__title-line {
  display: inline-flex;
  align-items: baseline;
  justify-content: center;
  gap: clamp(18px, 3vw, 34px);
  font-size: clamp(56px, 9vw, 104px);
  line-height: 0.94;
  letter-spacing: 0.18em;
  font-weight: 300;
  text-transform: lowercase;
}

.trust-hero__title-part {
  display: inline-block;
}

.trust-hero__title-copy {
  display: block;
  margin-top: 18px;
  font-size: clamp(20px, 2.3vw, 30px);
  line-height: 1.25;
  letter-spacing: 0.08em;
  font-weight: 500;
  text-transform: none;
  background: linear-gradient(120deg, rgba(255, 255, 255, 0.96), rgba(255, 206, 128, 0.9));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.trust-hero__subtitle {
  max-width: 760px;
  margin: 26px 0 0;
  color: rgba(229, 234, 241, 0.7);
  font-size: 18px;
  line-height: 1.8;
}

.trust-hero__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 14px;
  margin-top: 34px;
}

.trust-hero__marquee {
  border-radius: 30px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.07);
  backdrop-filter: blur(24px);
  box-shadow: 0 24px 64px rgba(3, 7, 18, 0.34);
}

.trust-hero__marquee {
  max-width: 760px;
  margin-top: 34px;
  margin-left: auto;
  margin-right: auto;
  padding: 18px 0;
  overflow: hidden;
}

.trust-hero__marquee-track {
  display: flex;
  width: max-content;
  gap: 14px;
  padding: 0 18px;
  animation: marquee 24s linear infinite;
}

.trust-hero__brand {
  display: inline-flex;
  align-items: center;
  padding: 10px 16px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  color: rgba(255, 255, 255, 0.78);
  white-space: nowrap;
  font-size: 13px;
}

.trust-hero--exiting .trust-hero__title-line {
  animation: trust-title-exit 0.86s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

.trust-hero--exiting .trust-hero__title-copy {
  animation: trust-copy-exit 0.64s ease forwards;
}

.trust-hero--exiting .trust-hero__badge,
.trust-hero--exiting .trust-hero__subtitle,
.trust-hero--exiting .trust-hero__actions,
.trust-hero--exiting .trust-hero__marquee {
  animation: trust-surface-exit 0.48s ease forwards;
}

.aurora-button {
  position: relative;
  display: inline-block;
  border: 0;
  padding: 0;
  border-radius: 999px;
  background: transparent;
  color: #ffffff;
  font:
    600 15px/1.1 'JetBrains Mono',
    'Cascadia Code',
    Consolas,
    monospace;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.aurora-button__inner {
  position: relative;
  z-index: 2;
  display: block;
  overflow: hidden;
  padding: 1px;
  border-radius: inherit;
}

.aurora-button__inner::before {
  content: '';
  position: absolute;
  inset: 4px;
  z-index: 1;
  display: block;
  border-radius: inherit;
  filter: blur(5px);
  mix-blend-mode: overlay;
  opacity: 0.28;
  background: linear-gradient(20deg, #71c1ff, rgba(227, 190, 116, 0.14) 16.5%, #84e0d0 33%, rgba(132, 224, 208, 0.18) 49.5%, #71c1ff 66%, rgba(113, 193, 255, 0.36) 85.5%, #e3be74 100%) 0 100% / 100% 200%;
}

.aurora-button__label {
  position: relative;
  display: block;
  overflow: hidden;
  padding: 1em 2.3em 0.95em;
  border-radius: inherit;
  white-space: nowrap;
  z-index: 2;
}

.aurora-button__label-text {
  position: relative;
  z-index: 2;
  display: inline-block;
  color: #f6f9fc;
}

.aurora-button__label-background {
  position: absolute;
  inset: -100px;
  z-index: 1;
  display: block;
  background:
    #102838 url('https://assets.codepen.io/5817405/noise_2.png');
  background-blend-mode: overlay;
}

.aurora-button__background {
  position: absolute;
  top: 0;
  left: 0;
  z-index: 1;
  display: block;
  width: 100%;
  height: 100%;
  border-radius: inherit;
}

.aurora-button__background::before,
.aurora-button__background::after {
  content: '';
  position: absolute;
  inset: 0;
  display: block;
  border-radius: inherit;
}

.aurora-button__background::before {
  background: rgba(233, 240, 248, 0.92);
}

.aurora-button__background::after {
  opacity: 0.48;
  filter: blur(5px);
  background: linear-gradient(-20deg, #71c1ff, rgba(113, 193, 255, 0.12) 16.5%, #84e0d0 33%, rgba(132, 224, 208, 0.1) 49.5%, #71c1ff 66%, rgba(113, 193, 255, 0.04) 85.5%, #e3be74 100%) 0 100% / 100% 200%;
}

@keyframes fade-up {
  from {
    opacity: 0;
    transform: translateY(18px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes trust-title-exit {
  0%,
  38% {
    opacity: 1;
    transform: scale(1);
    filter: blur(0);
  }

  100% {
    opacity: 0;
    transform: translateY(-68px) scale(0.98);
    filter: blur(8px);
  }
}

@keyframes trust-copy-exit {
  to {
    opacity: 0;
    transform: translateY(12px);
    filter: blur(8px);
  }
}

@keyframes trust-surface-exit {
  to {
    opacity: 0;
    transform: translateY(22px);
    filter: blur(10px);
  }
}

@keyframes marquee {
  from {
    transform: translateX(0);
  }

  to {
    transform: translateX(-50%);
  }
}

@media (max-width: 1080px) {
  .trust-hero__content {
    display: block;
  }
}

@media (max-width: 640px) {
  .trust-hero__content {
    padding: 40px 18px 24px;
  }

  .trust-hero__title {
    font-size: inherit;
  }

  .trust-hero__title-line {
    flex-direction: column;
    gap: 6px;
    font-size: clamp(42px, 15vw, 72px);
    letter-spacing: 0.12em;
  }

  .trust-hero__subtitle {
    font-size: 15px;
  }
}
</style>

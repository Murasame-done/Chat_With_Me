<script setup lang="ts">
import { navigate } from '@/prototype/router'

const labPages = [
  {
    title: '启动页',
    summary: '用来放开场视觉、品牌语气和首屏 CTA。点击后只跳转到本组假数据页面。',
    path: '/design/start',
    action: '打开启动页',
  },
  {
    title: '主页面预览',
    summary: '用于预演列表、工作台和卡片布局，不接任何真实接口。',
    path: '/design/workspace',
    action: '打开主页面',
  },
  {
    title: '真实系统入口',
    summary: '保留现在的真实功能页，后续样式稳定后再选择性回灌。',
    path: '/avatars',
    action: '进入真实页面',
  },
]
</script>

<template>
  <div class="design-lab-hub">
    <section class="design-lab-hub__hero">
      <div>
        <p class="design-lab-hub__eyebrow">Design Lab</p>
        <h1>页面试验区</h1>
        <p class="design-lab-hub__summary">
          这里单独放只看视觉和跳转的页面，不调用接口，不影响当前数字人主链路。
        </p>
      </div>
      <button class="primary-button" type="button" @click="navigate('/design/start')">从启动页开始</button>
    </section>

    <section class="design-lab-hub__grid">
      <article v-for="page in labPages" :key="page.path" class="design-lab-hub__card">
        <h2>{{ page.title }}</h2>
        <p>{{ page.summary }}</p>
        <button class="ghost-button" type="button" @click="navigate(page.path)">{{ page.action }}</button>
      </article>
    </section>
  </div>
</template>

<style scoped>
.design-lab-hub {
  position: relative;
  display: grid;
  gap: 24px;
  width: min(1180px, calc(100vw - 40px));
  margin: 0 auto;
  padding: 42px 0;
  color: rgba(245, 247, 251, 0.94);
}

.design-lab-hub::before {
  content: '';
  position: fixed;
  inset: 0;
  z-index: -1;
  background:
    linear-gradient(180deg, rgba(5, 10, 18, 0.84), rgba(5, 10, 18, 0.94)),
    radial-gradient(circle at top left, rgba(95, 137, 177, 0.18), transparent 26%),
    radial-gradient(circle at bottom right, rgba(174, 147, 100, 0.16), transparent 24%),
    #09111d;
}

.design-lab-hub__hero,
.design-lab-hub__card {
  position: relative;
  overflow: hidden;
  border-radius: 32px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background:
    linear-gradient(160deg, rgba(16, 28, 43, 0.84), rgba(11, 19, 30, 0.72)),
    rgba(11, 18, 28, 0.72);
  backdrop-filter: blur(24px);
  box-shadow: 0 28px 64px rgba(3, 7, 18, 0.34);
}

.design-lab-hub__hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 24px;
  padding: 34px;
}

.design-lab-hub__eyebrow {
  margin: 0 0 10px;
  color: rgba(196, 213, 228, 0.74);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.design-lab-hub__hero h1 {
  margin: 0;
  font-size: clamp(32px, 5vw, 58px);
  letter-spacing: -0.04em;
}

.design-lab-hub__summary {
  max-width: 720px;
  margin: 12px 0 0;
  color: rgba(229, 234, 241, 0.66);
  font-size: 16px;
  line-height: 1.8;
}

.design-lab-hub__grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}

.design-lab-hub__card {
  display: grid;
  gap: 14px;
  padding: 28px;
}

.design-lab-hub__card h2 {
  margin: 0;
  font-size: 26px;
}

.design-lab-hub__card p {
  margin: 0;
  color: rgba(229, 234, 241, 0.66);
  line-height: 1.8;
}

.design-lab-hub__card button {
  justify-self: flex-start;
}

.design-lab-hub :deep(.primary-button) {
  color: rgba(245, 247, 251, 0.94);
  background: linear-gradient(135deg, rgba(103, 128, 153, 0.92), rgba(112, 102, 86, 0.9));
  box-shadow: 0 16px 34px rgba(7, 11, 20, 0.22);
}

.design-lab-hub :deep(.ghost-button) {
  color: rgba(245, 247, 251, 0.9);
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.12);
}

@media (max-width: 960px) {
  .design-lab-hub__hero {
    flex-direction: column;
    align-items: flex-start;
  }

  .design-lab-hub__grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

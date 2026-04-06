<script setup lang="ts">
import { computed, ref } from 'vue'

type SidebarItem = {
  key: string
  label: string
  shortLabel: string
  caption: string
}

type MockAvatar = {
  id: string
  name: string
  persona: string
  status: '就绪' | '构筑中' | '草稿'
  mode: string
  summary: string
  accent: string
}

const sidebarCollapsed = ref(false)
const activeSection = ref('avatars')
const filterText = ref('')

const sidebarItems: SidebarItem[] = [
  {
    key: 'overview',
    label: '概览',
    shortLabel: 'OV',
    caption: '总览面板',
  },
  {
    key: 'avatars',
    label: '数字人',
    shortLabel: 'AV',
    caption: '角色矩阵',
  },
  {
    key: 'sessions',
    label: '会话',
    shortLabel: 'SE',
    caption: '实时交互',
  },
  {
    key: 'knowledge',
    label: '知识库',
    shortLabel: 'KB',
    caption: '记忆与配置',
  },
  {
    key: 'assets',
    label: '资产',
    shortLabel: 'AS',
    caption: '音色与 LAM',
  },
]

const mockAvatars: MockAvatar[] = [
  {
    id: 'astra',
    name: 'Astra',
    persona: '品牌陪伴者',
    status: '就绪',
    mode: '自定义 LAM',
    summary: '面向高质感品牌展示与产品讲解的数字人形象，适合做首屏主卡和高级演示位。',
    accent: 'design-avatar-card--sky',
  },
  {
    id: 'mira',
    name: 'Mira',
    persona: '实时主持人',
    status: '就绪',
    mode: '自定义 LAM',
    summary: '偏对话驱动的主持型数字人，用于实时演示、导览与用户引导场景。',
    accent: 'design-avatar-card--gold',
  },
  {
    id: 'lumen',
    name: 'Lumen',
    persona: '知识引导员',
    status: '构筑中',
    mode: '预设形象',
    summary: '偏知识问答型的数字人，用来测试初始化状态、禁用状态和等待过程的展示方式。',
    accent: 'design-avatar-card--teal',
  },
  {
    id: 'nova',
    name: 'Nova',
    persona: '销售助手',
    status: '草稿',
    mode: '预设形象',
    summary: '偏业务转化场景的数字人候选版本，适合测试更高密度的工作台卡片布局。',
    accent: 'design-avatar-card--violet',
  },
]

const filteredAvatars = computed(() => {
  const keyword = filterText.value.trim().toLowerCase()
  if (!keyword) {
    return mockAvatars
  }

  return mockAvatars.filter((avatar) =>
    [avatar.name, avatar.persona, avatar.status, avatar.mode, avatar.summary].some((value) =>
      value.toLowerCase().includes(keyword),
    ),
  )
})

function initialsOf(name: string) {
  return name
    .split(/\s+/)
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
}

function statusToneOf(status: MockAvatar['status']) {
  switch (status) {
    case '就绪':
      return 'design-avatar-card__status--ready'
    case '构筑中':
      return 'design-avatar-card__status--building'
    default:
      return 'design-avatar-card__status--draft'
  }
}
</script>

<template>
  <div class="design-dashboard-shell">
    <aside class="design-dashboard-sidebar" :class="{ 'design-dashboard-sidebar--collapsed': sidebarCollapsed }">
      <div class="design-dashboard-sidebar__top">
        <button class="design-dashboard-sidebar__brand" type="button">
          <span class="design-dashboard-sidebar__brand-mark">CM</span>
          <div v-if="!sidebarCollapsed" class="design-dashboard-sidebar__brand-copy">
            <strong>Chat with Me</strong>
            <span>设计工作台</span>
          </div>
        </button>

        <button
          class="design-dashboard-sidebar__collapse"
          type="button"
          :aria-label="sidebarCollapsed ? '展开侧栏' : '收起侧栏'"
          @click="sidebarCollapsed = !sidebarCollapsed"
        >
          <span></span>
          <span></span>
        </button>
      </div>

      <nav class="design-dashboard-sidebar__nav">
        <button
          v-for="item in sidebarItems"
          :key="item.key"
          class="design-dashboard-sidebar__nav-button"
          :class="{ 'design-dashboard-sidebar__nav-button--active': activeSection === item.key }"
          type="button"
          @click="activeSection = item.key"
        >
          <span class="design-dashboard-sidebar__marker">{{ item.shortLabel }}</span>
          <span v-if="!sidebarCollapsed" class="design-dashboard-sidebar__nav-copy">
            <strong>{{ item.label }}</strong>
            <small>{{ item.caption }}</small>
          </span>
        </button>
      </nav>

      <div v-if="!sidebarCollapsed" class="design-dashboard-sidebar__footer">
        <div class="design-dashboard-sidebar__footer-label">当前模式</div>
        <div class="design-dashboard-sidebar__footer-title">设计原型页</div>
        <p>这是一张纯静态设计页，只看布局、层级和风格，不接实时路由与后端接口。</p>
      </div>
    </aside>

    <main class="design-dashboard-main">
      <header class="design-dashboard-toolbar">
        <div class="design-dashboard-toolbar__search">
          <span class="design-dashboard-toolbar__search-label">搜索</span>
          <input
            v-model="filterText"
            class="design-dashboard-toolbar__search-input"
            type="text"
            placeholder="按数字人名称、人设、状态或模式搜索"
          />
        </div>
      </header>

      <section class="design-dashboard-content">
        <div class="design-dashboard-content__intro">
          <div>
            <p class="design-dashboard-content__eyebrow">数字人工作台</p>
            <h1>你的数字人矩阵</h1>
          </div>
          <div class="design-dashboard-content__count">
            <span>{{ filteredAvatars.length }}</span>
            <small>当前可见数字人</small>
          </div>
        </div>

        <div v-if="!filteredAvatars.length" class="design-dashboard-empty">
          没有匹配到符合条件的数字人，请尝试其他关键词。
        </div>

        <div v-else class="design-dashboard-grid">
          <article
            v-for="avatar in filteredAvatars"
            :key="avatar.id"
            class="design-avatar-card"
            :class="avatar.accent"
          >
            <div class="design-avatar-card__visual">
              <div class="design-avatar-card__halo"></div>
              <div class="design-avatar-card__frame">
                <div class="design-avatar-card__portrait">{{ initialsOf(avatar.name) }}</div>
              </div>
            </div>

            <div class="design-avatar-card__body">
              <div class="design-avatar-card__topline">
                <span class="design-avatar-card__status" :class="statusToneOf(avatar.status)">
                  {{ avatar.status }}
                </span>
                <span class="design-avatar-card__mode">{{ avatar.mode }}</span>
              </div>

              <div class="design-avatar-card__identity">
                <h2>{{ avatar.name }}</h2>
                <p>{{ avatar.persona }}</p>
              </div>

              <p class="design-avatar-card__summary">{{ avatar.summary }}</p>
            </div>
          </article>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.design-dashboard-shell {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 24px;
  width: min(1500px, calc(100vw - 44px));
  min-height: 100vh;
  margin: 0 auto;
  padding: 22px 0;
  color: rgba(245, 247, 251, 0.94);
}

.design-dashboard-shell::before {
  content: '';
  position: fixed;
  inset: 0;
  z-index: -1;
  background:
    linear-gradient(180deg, rgba(6, 12, 20, 0.82), rgba(6, 12, 20, 0.96)),
    radial-gradient(circle at top left, rgba(115, 193, 255, 0.12), transparent 24%),
    radial-gradient(circle at bottom right, rgba(227, 190, 116, 0.12), transparent 22%),
    #09111d;
}

.design-dashboard-sidebar {
  position: sticky;
  top: 22px;
  height: calc(100vh - 44px);
  width: 268px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 16px 14px;
  border-radius: 28px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background:
    linear-gradient(180deg, rgba(17, 29, 44, 0.82), rgba(8, 14, 22, 0.94)),
    rgba(8, 14, 22, 0.82);
  backdrop-filter: blur(22px);
  box-shadow: 0 28px 68px rgba(3, 7, 18, 0.34);
  transition:
    width 260ms ease,
    padding 260ms ease;
}

.design-dashboard-sidebar--collapsed {
  width: 92px;
  padding-inline: 10px;
}

.design-dashboard-sidebar__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding-bottom: 14px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.design-dashboard-sidebar__brand {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
  padding: 0;
  border: 0;
  background: transparent;
  color: rgba(245, 247, 251, 0.96);
}

.design-dashboard-sidebar__brand-mark,
.design-dashboard-sidebar__marker {
  display: inline-grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.08);
  color: rgba(245, 247, 251, 0.92);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
  flex-shrink: 0;
}

.design-dashboard-sidebar__brand-mark {
  width: 52px;
  height: 52px;
  border-radius: 18px;
  background: linear-gradient(145deg, rgba(117, 165, 206, 0.92), rgba(216, 181, 111, 0.76));
  color: #08111d;
  box-shadow: 0 14px 34px rgba(117, 165, 206, 0.24);
}

.design-dashboard-sidebar__brand-copy {
  display: grid;
  gap: 2px;
  min-width: 0;
  text-align: left;
}

.design-dashboard-sidebar__brand-copy strong {
  font-size: 14px;
  color: rgba(245, 247, 251, 0.96);
}

.design-dashboard-sidebar__brand-copy span {
  color: rgba(226, 232, 241, 0.54);
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.design-dashboard-sidebar__collapse {
  display: inline-flex;
  flex-direction: column;
  justify-content: center;
  gap: 5px;
  width: 38px;
  height: 38px;
  padding: 0;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.04);
}

.design-dashboard-sidebar__collapse span {
  width: 16px;
  height: 1.5px;
  margin: 0 auto;
  border-radius: 999px;
  background: rgba(245, 247, 251, 0.78);
}

.design-dashboard-sidebar__nav {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.design-dashboard-sidebar__nav-button {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 10px;
  border: 0;
  border-radius: 18px;
  background: transparent;
  color: rgba(232, 238, 245, 0.72);
  transition:
    transform 180ms ease,
    background-color 180ms ease,
    color 180ms ease,
    box-shadow 180ms ease;
}

.design-dashboard-sidebar__nav-button:hover,
.design-dashboard-sidebar__nav-button--active {
  background: rgba(255, 255, 255, 0.08);
  color: rgba(245, 247, 251, 0.96);
  transform: translateY(-1px);
  box-shadow: 0 16px 32px rgba(3, 7, 18, 0.18);
}

.design-dashboard-sidebar__nav-button--active .design-dashboard-sidebar__marker {
  background: linear-gradient(145deg, rgba(117, 165, 206, 0.92), rgba(216, 181, 111, 0.76));
  color: #08111d;
  box-shadow: 0 14px 34px rgba(117, 165, 206, 0.18);
}

.design-dashboard-sidebar__nav-copy {
  display: grid;
  gap: 2px;
  min-width: 0;
  text-align: left;
}

.design-dashboard-sidebar__nav-copy strong {
  color: inherit;
  font-size: 14px;
}

.design-dashboard-sidebar__nav-copy small {
  color: rgba(226, 232, 241, 0.54);
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.design-dashboard-sidebar__footer {
  margin-top: auto;
  padding: 14px 14px 16px;
  border-radius: 22px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background: rgba(255, 255, 255, 0.04);
}

.design-dashboard-sidebar__footer-label {
  color: rgba(226, 232, 241, 0.5);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.design-dashboard-sidebar__footer-title {
  margin-top: 8px;
  color: rgba(245, 247, 251, 0.94);
  font-size: 16px;
  font-weight: 700;
}

.design-dashboard-sidebar__footer p {
  margin: 10px 0 0;
  color: rgba(226, 232, 241, 0.62);
  font-size: 13px;
  line-height: 1.7;
}

.design-dashboard-main {
  min-width: 0;
  display: grid;
  gap: 18px;
}

.design-dashboard-toolbar {
  display: flex;
  align-items: center;
  min-height: 60px;
  padding: 0 2px;
}

.design-dashboard-toolbar__search {
  display: flex;
  align-items: center;
  gap: 12px;
  width: min(720px, 100%);
  min-height: 56px;
  padding: 10px 18px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background:
    linear-gradient(160deg, rgba(16, 28, 43, 0.84), rgba(11, 19, 30, 0.72)),
    rgba(11, 18, 28, 0.72);
  backdrop-filter: blur(24px);
  box-shadow: 0 24px 56px rgba(3, 7, 18, 0.24);
}

.design-dashboard-toolbar__search-label {
  color: rgba(226, 232, 241, 0.66);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  white-space: nowrap;
}

.design-dashboard-toolbar__search-input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: none;
  background: transparent;
  color: rgba(245, 247, 251, 0.94);
  font-size: 15px;
}

.design-dashboard-toolbar__search-input::placeholder {
  color: rgba(226, 232, 241, 0.4);
}

.design-dashboard-content {
  display: grid;
  gap: 20px;
}

.design-dashboard-content__intro {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
}

.design-dashboard-content__eyebrow {
  margin: 0 0 10px;
  color: rgba(227, 190, 116, 0.84);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.design-dashboard-content__intro h1 {
  margin: 0;
  font-size: clamp(28px, 4vw, 42px);
  line-height: 1.02;
  letter-spacing: -0.04em;
}

.design-dashboard-content__count {
  min-width: 150px;
  padding: 14px 18px;
  border-radius: 22px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: rgba(255, 255, 255, 0.05);
  text-align: right;
}

.design-dashboard-content__count span {
  display: block;
  color: rgba(245, 247, 251, 0.96);
  font-size: 28px;
  font-weight: 700;
  line-height: 1;
}

.design-dashboard-content__count small {
  display: block;
  margin-top: 8px;
  color: rgba(226, 232, 241, 0.54);
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.design-dashboard-empty {
  padding: 32px;
  border-radius: 28px;
  border: 1px dashed rgba(255, 255, 255, 0.16);
  background: rgba(255, 255, 255, 0.04);
  color: rgba(226, 232, 241, 0.7);
}

.design-dashboard-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 22px;
}

.design-avatar-card {
  position: relative;
  display: grid;
  grid-template-columns: minmax(180px, 30%) minmax(0, 1fr);
  overflow: hidden;
  min-height: 210px;
  border-radius: 30px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background:
    linear-gradient(160deg, rgba(16, 28, 43, 0.84), rgba(11, 19, 30, 0.72)),
    rgba(11, 18, 28, 0.72);
  backdrop-filter: blur(24px);
  box-shadow: 0 28px 64px rgba(3, 7, 18, 0.34);
}

.design-avatar-card__visual {
  position: relative;
  display: grid;
  place-items: center;
  min-height: 100%;
  padding: 22px;
  background:
    radial-gradient(circle at top left, rgba(255, 255, 255, 0.08), transparent 28%),
    linear-gradient(180deg, rgba(15, 27, 42, 0.88), rgba(10, 18, 30, 0.94));
}

.design-avatar-card__halo {
  position: absolute;
  width: 140px;
  height: 140px;
  border-radius: 999px;
  filter: blur(16px);
  opacity: 0.8;
}

.design-avatar-card--sky .design-avatar-card__halo {
  background: radial-gradient(circle, rgba(115, 193, 255, 0.44), rgba(115, 193, 255, 0));
}

.design-avatar-card--gold .design-avatar-card__halo {
  background: radial-gradient(circle, rgba(227, 190, 116, 0.44), rgba(227, 190, 116, 0));
}

.design-avatar-card--teal .design-avatar-card__halo {
  background: radial-gradient(circle, rgba(114, 214, 198, 0.42), rgba(114, 214, 198, 0));
}

.design-avatar-card--violet .design-avatar-card__halo {
  background: radial-gradient(circle, rgba(154, 146, 255, 0.4), rgba(154, 146, 255, 0));
}

.design-avatar-card__frame {
  position: relative;
  z-index: 1;
  display: grid;
  place-items: center;
  width: 116px;
  height: 146px;
  border-radius: 34px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.06);
}

.design-avatar-card__portrait {
  display: grid;
  place-items: center;
  width: 88px;
  height: 112px;
  border-radius: 26px;
  background: rgba(255, 255, 255, 0.08);
  color: rgba(245, 247, 251, 0.96);
  font-size: 34px;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.design-avatar-card__body {
  display: grid;
  gap: 14px;
  padding: 22px 24px;
}

.design-avatar-card__topline {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.design-avatar-card__status,
.design-avatar-card__mode {
  display: inline-flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.design-avatar-card__status--ready {
  color: #0f1d2b;
  background: #84e0d0;
}

.design-avatar-card__status--building {
  color: #0f1d2b;
  background: #e3be74;
}

.design-avatar-card__status--draft {
  color: rgba(240, 243, 248, 0.92);
  background: rgba(255, 255, 255, 0.12);
}

.design-avatar-card__mode {
  color: rgba(235, 240, 246, 0.88);
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.design-avatar-card__identity h2 {
  margin: 0;
  font-size: 30px;
  line-height: 1;
  letter-spacing: -0.04em;
}

.design-avatar-card__identity p {
  margin: 8px 0 0;
  color: rgba(226, 232, 241, 0.74);
  font-size: 15px;
}

.design-avatar-card__summary {
  margin: 0;
  color: rgba(226, 232, 241, 0.62);
  line-height: 1.8;
}

@media (max-width: 1180px) {
  .design-dashboard-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 900px) {
  .design-dashboard-shell {
    grid-template-columns: minmax(0, 1fr);
    width: min(100vw - 24px, 1500px);
    padding: 12px 0 24px;
  }

  .design-dashboard-sidebar {
    position: static;
    width: 100%;
    height: auto;
  }

  .design-dashboard-content__intro {
    flex-direction: column;
    align-items: flex-start;
  }

  .design-dashboard-content__count {
    text-align: left;
  }
}

@media (max-width: 760px) {
  .design-dashboard-sidebar {
    width: 100%;
    padding-inline: 10px;
  }

  .design-dashboard-sidebar__brand-copy,
  .design-dashboard-sidebar__nav-copy,
  .design-dashboard-sidebar__footer {
    display: none;
  }

  .design-dashboard-toolbar__search {
    width: 100%;
  }

  .design-avatar-card {
    grid-template-columns: minmax(0, 1fr);
  }

  .design-avatar-card__visual {
    min-height: 190px;
  }
}
</style>

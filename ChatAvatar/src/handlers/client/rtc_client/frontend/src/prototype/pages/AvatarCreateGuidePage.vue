<script setup lang="ts">
import { navigate } from '../router'

const steps = [
  {
    index: '01',
    title: '填写基础身份',
    description: '先确定数字人的名称、角色定位和主要说话风格。这一步决定后续详情页和调试页里的基础人设。',
  },
  {
    index: '02',
    title: '选择运行配置',
    description: '选择基础配置、渲染模式和默认知识模板。若配置是 LAM 模式，后面会进入形象资产选择或生成流程。',
  },
  {
    index: '03',
    title: '设置声音与形象',
    description: '可以直接用现有音色和形象，也可以上传参考音色或自定义头像。自定义 LAM 形象需要等待初始化完成。',
  },
  {
    index: '04',
    title: '保存后进入验证',
    description: '保存成功后，先看卡片是否 ready，再决定进入详情、文本调试或实时会话。生成中状态下不要直接进实时页。',
  },
]

const quickChecks = [
  '如果要做实时对话，优先确认数字人卡片显示“可实时对话”。',
  '使用自定义形象时，保存后会先进入初始化阶段，卡片会暂时不可用。',
  '如果先做知识验证，建议从详情页进入“文本调试”而不是直接进实时页。',
  '创建完成后如需联调，先看“系统健康”里管理后端、RAG、RTC 三条链路是否正常。',
]
</script>

<template>
  <section class="page-grid create-guide-page">
    <article class="surface-card create-guide-hero">
      <div>
        <p class="create-guide-hero__eyebrow">Create Guide</p>
        <h2 class="surface-card__title">数字人创建引导</h2>
        <p class="surface-card__subtitle">
          这个页面只做简单教学，帮助你快速理解创建顺序、保存后的状态变化，以及下一步该去哪里验证。
        </p>
      </div>

      <div class="create-guide-hero__actions">
        <button class="ghost-button" type="button" @click="navigate('/avatars')">返回工作台</button>
        <button class="primary-button" type="button" @click="navigate('/avatars/new')">开始创建数字人</button>
      </div>
    </article>

    <section class="create-guide-layout">
      <div class="create-guide-main">
        <article class="surface-card guide-section">
          <div class="guide-section__header">
            <div>
              <p class="guide-section__kicker">流程概览</p>
              <h3 class="surface-card__title">创建数字人的基本顺序</h3>
            </div>
          </div>

          <div class="guide-step-list">
            <article v-for="step in steps" :key="step.index" class="guide-step-card">
              <span class="guide-step-card__index">{{ step.index }}</span>
              <div class="guide-step-card__body">
                <strong>{{ step.title }}</strong>
                <p>{{ step.description }}</p>
              </div>
            </article>
          </div>
        </article>

        <article class="surface-card guide-section">
          <div class="guide-section__header">
            <div>
              <p class="guide-section__kicker">操作建议</p>
              <h3 class="surface-card__title">推荐你这样走</h3>
            </div>
          </div>

          <div class="guide-path">
            <div class="guide-path__item">
              <span>1</span>
              <div>
                <strong>先完成基础创建</strong>
                <p>先把名称、人设、基础配置填完整，保证数字人能先被正常创建出来。</p>
              </div>
            </div>
            <div class="guide-path__item">
              <span>2</span>
              <div>
                <strong>再看形象和音色状态</strong>
                <p>如果用了自定义形象或上传音色，不要急着进实时页，先看状态是否 ready。</p>
              </div>
            </div>
            <div class="guide-path__item">
              <span>3</span>
              <div>
                <strong>优先做文本验证</strong>
                <p>新建完成后，先通过详情页或文本调试页确认知识链路和回复风格是否正常。</p>
              </div>
            </div>
            <div class="guide-path__item">
              <span>4</span>
              <div>
                <strong>最后进入实时会话</strong>
                <p>确认可实时对话后，再进入 RTC 页面看数字人渲染和真实交互效果。</p>
              </div>
            </div>
          </div>
        </article>
      </div>

      <aside class="create-guide-side">
        <article class="surface-card guide-side-card">
          <h3 class="surface-card__title">创建前准备</h3>
          <div class="guide-side-card__stack">
            <div class="guide-side-card__item">
              <span>角色信息</span>
              <strong>名称、人设、说话风格</strong>
            </div>
            <div class="guide-side-card__item">
              <span>知识内容</span>
              <strong>知识模板或初始知识文本</strong>
            </div>
            <div class="guide-side-card__item">
              <span>形象素材</span>
              <strong>现有 LAM 或自定义头像图片</strong>
            </div>
            <div class="guide-side-card__item">
              <span>声音素材</span>
              <strong>现有音色或参考音频</strong>
            </div>
          </div>
        </article>

        <article class="surface-card guide-side-card">
          <h3 class="surface-card__title">注意事项</h3>
          <div class="guide-tip-list">
            <div v-for="item in quickChecks" :key="item" class="guide-tip">
              <span class="guide-tip__dot"></span>
              <p>{{ item }}</p>
            </div>
          </div>
        </article>
      </aside>
    </section>
  </section>
</template>

<style scoped>
.create-guide-page,
.create-guide-main,
.create-guide-side,
.guide-side-card__stack,
.guide-tip-list {
  display: grid;
  gap: 18px;
}

.create-guide-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 18px;
  flex-wrap: wrap;
}

.create-guide-hero__eyebrow,
.guide-section__kicker {
  margin: 0 0 10px;
  color: rgba(227, 190, 116, 0.84);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.create-guide-hero__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.create-guide-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) 360px;
  gap: 18px;
}

.guide-section,
.guide-step-list {
  display: grid;
  gap: 16px;
}

.guide-step-card,
.guide-path__item,
.guide-side-card__item,
.guide-tip {
  display: grid;
  gap: 12px;
  padding: 16px 18px;
  border-radius: 22px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background:
    linear-gradient(180deg, rgba(17, 28, 41, 0.72), rgba(9, 15, 24, 0.86)),
    rgba(8, 14, 22, 0.8);
  box-shadow: 0 20px 40px rgba(3, 7, 18, 0.14);
}

.guide-step-card {
  grid-template-columns: 64px minmax(0, 1fr);
  align-items: start;
}

.guide-step-card__index,
.guide-path__item span:first-child {
  display: inline-grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border-radius: 18px;
  color: #08111d;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.08em;
  background: linear-gradient(145deg, rgba(122, 182, 223, 0.94), rgba(217, 184, 125, 0.76));
  box-shadow: 0 12px 28px rgba(117, 165, 206, 0.22);
}

.guide-step-card__body strong,
.guide-path__item strong,
.guide-side-card__item strong {
  display: block;
  color: rgba(245, 247, 251, 0.96);
  font-size: 15px;
}

.guide-step-card__body p,
.guide-path__item p,
.guide-side-card__item span,
.guide-tip p {
  margin: 8px 0 0;
  color: rgba(226, 232, 241, 0.78);
  line-height: 1.6;
}

.guide-path {
  display: grid;
  gap: 14px;
}

.guide-path__item {
  grid-template-columns: 52px minmax(0, 1fr);
  align-items: start;
}

.guide-tip {
  grid-template-columns: 12px minmax(0, 1fr);
  align-items: start;
}

.guide-tip__dot {
  width: 10px;
  height: 10px;
  margin-top: 7px;
  border-radius: 999px;
  background: rgba(217, 184, 125, 0.88);
  box-shadow: 0 0 0 6px rgba(217, 184, 125, 0.12);
}

@media (max-width: 1200px) {
  .create-guide-layout {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 640px) {
  .create-guide-hero {
    grid-template-columns: minmax(0, 1fr);
  }

  .create-guide-hero__actions {
    width: 100%;
  }

  .create-guide-hero__actions button {
    flex: 1 1 100%;
  }

  .guide-step-card,
  .guide-path__item,
  .guide-tip {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

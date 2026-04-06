<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import JsonPanel from '../components/JsonPanel.vue'
import StatusBadge from '../components/StatusBadge.vue'
import {
  createKnowledgeImportJob,
  getAvatar,
  getKnowledgeBase,
  getKnowledgeImportJob,
  getKnowledgeStatus,
  ingestKnowledgeDocument,
  queryKnowledge,
} from '../api'
import { navigate } from '../router'
import type {
  AvatarResponse,
  KnowledgeBasePayload,
  KnowledgeBaseStatusPayload,
  KnowledgeImportJobPayload,
  KnowledgeQueryPayload,
} from '../types'
import { formatError } from '../utils'

const props = defineProps<{ avatarId: string }>()

const loading = ref(false)
const avatar = ref<AvatarResponse | null>(null)
const base = ref<KnowledgeBasePayload | null>(null)
const status = ref<KnowledgeBaseStatusPayload | null>(null)
const lastJob = ref<KnowledgeImportJobPayload | null>(null)
const lastQuery = ref<KnowledgeQueryPayload | null>(null)
const userId = ref(`knowledge_${Date.now()}`)

const docTitle = ref('')
const docContent = ref('')
const docSourcePath = ref('')
const queryText = ref('')
const importSourceDir = ref('')
const importFiles = ref('')
const importInline = ref(false)

const activeBaseId = computed(() => avatar.value?.knowledge_base_id || avatar.value?.template_base_id || '')
const usingTemplateBase = computed(() => {
  if (!avatar.value?.template_base_id) return false
  return !avatar.value.knowledge_base_id && avatar.value.template_base_id === activeBaseId.value
})
const baseFacts = computed(() => [
  { label: '当前数字人', value: avatar.value?.name || '--' },
  { label: 'active_base', value: activeBaseId.value || '未绑定' },
  { label: 'route', value: base.value?.route || '--' },
  { label: 'namespace', value: base.value?.namespace || '--' },
])
const statusFacts = computed(() => [
  { label: 'document_count', value: String(status.value?.document_count ?? '--') },
  { label: 'pageindex_cache_count', value: String(status.value?.pageindex_cache_count ?? '--') },
  { label: 'knowledge_type', value: base.value?.knowledge_type || '--' },
  { label: 'user_id', value: userId.value },
])

async function load() {
  loading.value = true
  try {
    const avatarResult = await getAvatar(props.avatarId)
    avatar.value = avatarResult
    if (!activeBaseId.value) {
      base.value = null
      status.value = null
      return
    }
    const [baseResult, statusResult] = await Promise.all([
      getKnowledgeBase(activeBaseId.value),
      getKnowledgeStatus(activeBaseId.value),
    ])
    base.value = baseResult.payload
    status.value = statusResult.payload
  } catch (error) {
    message.error(formatError(error))
  } finally {
    loading.value = false
  }
}

async function submitDocument() {
  if (!activeBaseId.value) return
  try {
    const result = await ingestKnowledgeDocument(activeBaseId.value, userId.value, {
      title: docTitle.value,
      content: docContent.value,
      source_path: docSourcePath.value,
      metadata: {
        avatar_id: avatar.value?.id,
        source: usingTemplateBase.value ? 'template_base' : 'avatar_base',
      },
    })
    message.success(`文档已写入，当前导入 ${result.payload.ingested_count} 条`)
    await load()
  } catch (error) {
    message.error(formatError(error))
  }
}

async function submitImportJob() {
  if (!activeBaseId.value) return
  try {
    const files = importFiles.value
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean)
    const result = await createKnowledgeImportJob(activeBaseId.value, userId.value, importSourceDir.value, files, importInline.value)
    lastJob.value = result.payload
    message.success(`导入任务已创建：${result.payload.job_id}`)
  } catch (error) {
    message.error(formatError(error))
  }
}

async function refreshJob() {
  if (!lastJob.value?.job_id) return
  try {
    const result = await getKnowledgeImportJob(lastJob.value.job_id)
    lastJob.value = result.payload
  } catch (error) {
    message.error(formatError(error))
  }
}

async function searchKnowledge() {
  if (!activeBaseId.value || !queryText.value.trim()) return
  try {
    const result = await queryKnowledge(activeBaseId.value, userId.value, queryText.value, true)
    lastQuery.value = result.payload
  } catch (error) {
    message.error(formatError(error))
  }
}

onMounted(load)
</script>

<template>
  <section v-if="loading" class="empty-state">正在加载知识库信息...</section>

  <section v-else-if="avatar && activeBaseId" class="page-grid">
    <article class="surface-card knowledge-hero">
      <div>
        <p class="knowledge-hero__eyebrow">Debug Workspace</p>
        <h2 class="surface-card__title">知识库调试</h2>
        <p class="surface-card__subtitle">优先使用数字人专属知识库；如果还没创建出来，就先回退到模板知识库。</p>
      </div>
      <div class="inline-meta">
        <StatusBadge :status="status?.status" :label="status ? `知识库 ${status.status}` : '知识库未知'" />
        <button class="ghost-button" type="button" @click="load">刷新</button>
      </div>
    </article>

    <div v-if="usingTemplateBase" class="empty-state">
      当前还没有数字人自己的 `knowledge_base_id`，所以这页暂时在调试模板知识库 `{{ avatar.template_base_id }}`。
      等保存或重新创建数字人后，页面会自动切到新的专属知识库。
    </div>

    <section class="knowledge-layout">
      <div class="knowledge-main">
        <article class="surface-card knowledge-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">知识库概览</h3>
              <p class="surface-card__subtitle">当前页面会把 `active_base` 自动带入导入和检索调用。</p>
            </div>
          </div>
          <div class="knowledge-facts">
            <div v-for="item in baseFacts" :key="item.label" class="knowledge-fact">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>
          <div class="knowledge-facts">
            <div v-for="item in statusFacts" :key="item.label" class="knowledge-fact">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>
        </article>

        <article class="surface-card knowledge-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">新增文档</h3>
              <p class="surface-card__subtitle">直接写入当前知识库，用来验证文档入库和状态变化。</p>
            </div>
          </div>
          <div class="field-grid field-grid--single">
            <div class="field">
              <label for="doc-title">标题</label>
              <input id="doc-title" v-model="docTitle" class="text-input" />
            </div>
            <div class="field">
              <label for="doc-source-path">source_path</label>
              <input id="doc-source-path" v-model="docSourcePath" class="text-input" />
            </div>
            <div class="field">
              <label for="doc-content">内容</label>
              <textarea id="doc-content" v-model="docContent" class="text-area" />
            </div>
          </div>
          <div class="section-toolbar" style="margin-top: 16px">
            <span class="meta-chip">POST /api/v1/knowledge/bases/{base_id}/documents</span>
            <button class="primary-button" type="button" @click="submitDocument">写入文档</button>
          </div>
        </article>

        <article class="surface-card knowledge-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">批量导入任务</h3>
              <p class="surface-card__subtitle">用于验证 source_dir、files 和 inline 导入链路。</p>
            </div>
          </div>
          <div class="field-grid field-grid--single">
            <div class="field">
              <label for="import-source-dir">source_dir</label>
              <input id="import-source-dir" v-model="importSourceDir" class="text-input" placeholder="例如：/root/autodl-tmp/chat/knowledge" />
            </div>
            <div class="field">
              <label for="import-files">files（逗号分隔）</label>
              <input id="import-files" v-model="importFiles" class="text-input" placeholder="a.md,b.md" />
            </div>
            <label class="checkbox-row">
              <input v-model="importInline" type="checkbox" />
              inline 执行
            </label>
          </div>
          <div class="section-toolbar" style="margin-top: 16px">
            <button class="ghost-button" type="button" @click="refreshJob">刷新任务状态</button>
            <button class="primary-button" type="button" @click="submitImportJob">创建任务</button>
          </div>
        </article>

        <article class="surface-card knowledge-card">
          <div class="section-toolbar">
            <div>
              <h3 class="surface-card__title">检索测试</h3>
              <p class="surface-card__subtitle">这里会自动带 `filters.base_id = active_base`，用于验证当前知识链路。</p>
            </div>
          </div>
          <div class="field-grid field-grid--single">
            <div class="field">
              <label for="query-text">query</label>
              <textarea id="query-text" v-model="queryText" class="text-area" placeholder="输入一段检索词，走 /api/v1/knowledge/query" />
            </div>
          </div>
          <div class="section-toolbar" style="margin-top: 16px">
            <span class="meta-chip">filters.base_id 会自动带上当前 active_base</span>
            <button class="primary-button" type="button" @click="searchKnowledge">执行检索</button>
          </div>
        </article>
      </div>

      <aside class="knowledge-side">
        <article class="surface-card knowledge-card">
          <h3 class="surface-card__title">最近导入任务</h3>
          <JsonPanel :value="lastJob" />
        </article>
        <article class="surface-card knowledge-card">
          <h3 class="surface-card__title">最近检索结果</h3>
          <JsonPanel :value="lastQuery" />
        </article>
      </aside>
    </section>
  </section>

  <section v-else-if="avatar" class="empty-state">
    当前数字人还没有 `knowledge_base_id` 或 `template_base_id`。
    <button class="ghost-button" type="button" @click="navigate(`/avatars/${avatar.id}/edit`)">去编辑页补模板知识库</button>
  </section>

  <section v-else class="empty-state">未找到该数字人。</section>
</template>

<style scoped>
.knowledge-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}

.knowledge-hero__eyebrow {
  margin: 0 0 10px;
  color: var(--brand-primary-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.knowledge-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) 420px;
  gap: 18px;
}

.knowledge-main,
.knowledge-side,
.knowledge-card {
  display: grid;
  gap: 18px;
}

.knowledge-facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.knowledge-fact {
  padding: 16px;
  border-radius: 20px;
  background:
    linear-gradient(180deg, rgba(17, 28, 41, 0.72), rgba(9, 15, 24, 0.86)),
    rgba(8, 14, 22, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 20px 40px rgba(3, 7, 18, 0.14);
}

.knowledge-fact span {
  display: block;
  color: var(--text-tertiary);
  font-size: 12px;
}

.knowledge-fact strong {
  display: block;
  margin-top: 8px;
  font-size: 14px;
  word-break: break-word;
}

.checkbox-row {
  display: inline-flex;
  gap: 8px;
  align-items: center;
  color: var(--text-secondary);
}

@media (max-width: 1200px) {
  .knowledge-layout {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 900px) {
  .knowledge-facts {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

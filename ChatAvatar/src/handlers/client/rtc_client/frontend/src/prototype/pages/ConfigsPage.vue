<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import JsonPanel from '../components/JsonPanel.vue'
import { createConfig, deleteConfig, listConfigs, updateConfig } from '../api'
import type { ConfigResponse } from '../types'
import { formatDate, formatError, safeJson } from '../utils'

const loading = ref(false)
const saving = ref(false)
const configs = ref<ConfigResponse[]>([])
const selectedConfig = ref<ConfigResponse | null>(null)

const form = reactive({
  id: '',
  name: '',
  description: '',
  configJson: '{\n  "voice": "longxiaochun"\n}',
})

const metrics = computed(() => ({
  total: configs.value.length,
  editing: selectedConfig.value ? 1 : 0,
}))

async function load() {
  loading.value = true
  try {
    configs.value = await listConfigs()
  } catch (error) {
    message.error(formatError(error))
  } finally {
    loading.value = false
  }
}

function editConfig(config: ConfigResponse) {
  selectedConfig.value = config
  form.id = config.id
  form.name = config.name
  form.description = config.description || ''
  form.configJson = safeJson(config.config_data)
}

function resetForm() {
  selectedConfig.value = null
  form.id = ''
  form.name = ''
  form.description = ''
  form.configJson = '{\n  "voice": "longxiaochun"\n}'
}

async function submit() {
  saving.value = true
  try {
    const parsed = JSON.parse(form.configJson)
    if (selectedConfig.value) {
      await updateConfig(selectedConfig.value.id, form.name, form.description, parsed)
      message.success('配置已更新')
    } else {
      await createConfig(form.name, form.description, parsed)
      message.success('配置已创建')
    }
    resetForm()
    await load()
  } catch (error) {
    message.error(formatError(error))
  } finally {
    saving.value = false
  }
}

async function removeConfig(config: ConfigResponse) {
  if (!window.confirm(`确认删除配置“${config.name}”？`)) return
  try {
    await deleteConfig(config.id)
    message.success('配置已删除')
    if (selectedConfig.value?.id === config.id) {
      resetForm()
    }
    await load()
  } catch (error) {
    message.error(formatError(error))
  }
}

onMounted(load)
</script>

<template>
  <section class="page-grid">
    <article class="surface-card system-hero">
      <div>
        <p class="system-hero__eyebrow">System Console</p>
        <h2 class="surface-card__title">配置中心</h2>
        <p class="surface-card__subtitle">配置模板直接对应 `/api/configs/`，这里保留 JSON 原文编辑能力，方便运营和开发一起调。</p>
      </div>
      <button class="ghost-button" type="button" @click="load">刷新</button>
    </article>

    <div class="system-metrics">
      <article class="metric-card">
        <span class="metric-card__label">配置总数</span>
        <strong class="metric-card__value">{{ metrics.total }}</strong>
      </article>
      <article class="metric-card">
        <span class="metric-card__label">当前编辑</span>
        <strong class="metric-card__value">{{ metrics.editing }}</strong>
      </article>
    </div>

    <section class="config-layout">
      <article class="surface-card config-card">
        <div class="section-toolbar">
          <div>
            <h3 class="surface-card__title">{{ selectedConfig ? '编辑配置' : '新建配置' }}</h3>
            <p class="surface-card__subtitle">保留 JSON 原文编辑，不把配置层做成黑盒。</p>
          </div>
          <div class="inline-meta">
            <button class="ghost-button" type="button" @click="resetForm">重置</button>
            <button class="primary-button" type="button" :disabled="saving" @click="submit">{{ saving ? '保存中...' : '保存配置' }}</button>
          </div>
        </div>
        <div class="field-grid field-grid--single">
          <div class="field">
            <label for="config-name">名称</label>
            <input id="config-name" v-model="form.name" class="text-input" />
          </div>
          <div class="field">
            <label for="config-desc">描述</label>
            <input id="config-desc" v-model="form.description" class="text-input" />
          </div>
          <div class="field">
            <label for="config-json">config_data JSON</label>
            <textarea id="config-json" v-model="form.configJson" class="text-area config-card__json-input" />
          </div>
        </div>
      </article>

      <aside class="config-side">
        <article class="surface-card config-card">
          <h3 class="surface-card__title">配置列表</h3>
          <div v-if="loading" class="empty-state">正在加载配置...</div>
          <div v-else-if="!configs.length" class="empty-state">当前没有配置模板。</div>
          <div v-else class="config-list">
            <article v-for="config in configs" :key="config.id" class="config-item">
              <div>
                <strong>{{ config.name }}</strong>
                <p>{{ config.description || '无描述' }}</p>
                <span class="meta-chip">更新于 {{ formatDate(config.updated_at || config.created_at) }}</span>
              </div>
              <div class="inline-meta">
                <button class="tonal-button" type="button" @click="editConfig(config)">编辑</button>
                <button class="danger-button" type="button" @click="removeConfig(config)">删除</button>
              </div>
            </article>
          </div>
        </article>

        <article class="surface-card config-card">
          <h3 class="surface-card__title">当前编辑对象预览</h3>
          <JsonPanel :value="selectedConfig" />
        </article>
      </aside>
    </section>
  </section>
</template>

<style scoped>
.system-hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}

.system-hero__eyebrow {
  margin: 0 0 10px;
  color: var(--brand-primary-strong);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.system-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.metric-card {
  padding: 18px;
  border-radius: 24px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  background:
    linear-gradient(180deg, rgba(17, 28, 41, 0.72), rgba(9, 15, 24, 0.86)),
    rgba(8, 14, 22, 0.8);
  box-shadow: 0 20px 40px rgba(3, 7, 18, 0.18);
}

.metric-card__label {
  display: inline-block;
  color: var(--text-secondary);
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.metric-card__value {
  display: block;
  margin-top: 12px;
  font-size: clamp(28px, 3vw, 42px);
  line-height: 1;
}

.config-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) 420px;
  gap: 18px;
}

.config-side,
.config-card,
.config-list {
  display: grid;
  gap: 18px;
}

.config-card__json-input {
  min-height: 320px;
}

.config-item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  padding: 14px 16px;
  border-radius: 20px;
  background:
    linear-gradient(180deg, rgba(17, 28, 41, 0.72), rgba(9, 15, 24, 0.86)),
    rgba(8, 14, 22, 0.8);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 20px 40px rgba(3, 7, 18, 0.14);
}

.config-item p {
  margin: 6px 0 10px;
  color: var(--text-secondary);
}

@media (max-width: 1200px) {
  .config-layout {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 640px) {
  .system-metrics {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { message } from 'ant-design-vue'
import StatusBadge from '../components/StatusBadge.vue'
import {
  createAvatar,
  getAvatar,
  listBaseConfigs,
  listKnowledgeBases,
  listLamAssets,
  listVoices,
  updateAvatar,
  uploadVoice,
} from '../api'
import { navigate } from '../router'
import type {
  AvatarPayload,
  AvatarResponse,
  BaseConfigResponse,
  KnowledgeBaseSummary,
  LamAssetResponse,
  VoiceCatalogResponse,
} from '../types'
import { formatDate, formatError, resolveImage } from '../utils'

const props = defineProps<{ mode: 'create' | 'edit'; avatarId?: string }>()

const loading = ref(false)
const saving = ref(false)
const voiceLoading = ref(false)
const voiceUploading = ref(false)
const lamAssetLoading = ref(false)
const avatar = ref<AvatarResponse | null>(null)
const baseConfigs = ref<BaseConfigResponse[]>([])
const knowledgeBases = ref<KnowledgeBaseSummary[]>([])
const lamAssets = ref<LamAssetResponse[]>([])
const voiceCatalog = ref<VoiceCatalogResponse>({
  tts_model: null,
  builtin_voices: [],
  uploaded_voices: [],
  supports_upload: false,
})
const avatarFile = ref<File | null>(null)
const voiceFile = ref<File | null>(null)
const voiceDisplayName = ref('')

const form = reactive<AvatarPayload & { rag_api_key?: string }>({
  name: '',
  persona: '',
  session_type: 'persistent',
  base_config: '',
  tts_voice: '',
  voice_reference_text: '',
  llm_type: 'Digital Human RAG',
  rag_api_url: 'http://127.0.0.1:9000',
  rag_api_key: '',
  initial_knowledge: '',
  avatar_image_url: '',
  template_base_id: '',
  avatar_source_mode: 'existing',
  selected_lam_asset_id: '',
  lam_asset_name: '',
})

const pageTitle = computed(() => (props.mode === 'create' ? '创建数字人' : '编辑数字人'))
const pageTag = computed(() => (props.mode === 'create' ? 'Avatar Composer' : 'Avatar Revision'))
const actionLabel = computed(() => (props.mode === 'create' ? '创建数字人' : '保存修改'))
const selectedBaseConfig = computed(() => baseConfigs.value.find((item) => item.id === form.base_config) || null)
const selectedRenderModel = computed(() => selectedBaseConfig.value?.render_model || '')
const isLamMode = computed(() => selectedRenderModel.value === 'LAM')
const allVoices = computed(() => [...voiceCatalog.value.builtin_voices, ...voiceCatalog.value.uploaded_voices])
const selectedVoice = computed(() => allVoices.value.find((item) => item.id === form.tts_voice) || null)
const selectedLamAsset = computed(() => lamAssets.value.find((item) => item.id === form.selected_lam_asset_id) || null)
const existingLamAssets = computed(() => lamAssets.value.filter((item) => item.source_type === 'builtin' || item.status === 'ready'))
const recommendedTemplateBaseId = computed(() => pickTemplateKnowledgeBaseId(knowledgeBases.value))
const imagePreview = computed(() => {
  if (form.avatar_source_mode === 'existing' && selectedLamAsset.value?.preview_image_url) {
    return resolveImage(selectedLamAsset.value.preview_image_url)
  }
  return resolveImage(
    form.avatar_image_url || avatar.value?.avatar_image_url || avatar.value?.selected_lam_asset_preview_url || null,
  )
})
const selectedLamStatusText = computed(() => {
  if (!isLamMode.value) {
    return '--'
  }
  if (form.avatar_source_mode === 'custom') {
    return avatar.value?.selected_lam_asset_status || '保存后初始化'
  }
  return selectedLamAsset.value?.status || '--'
})
const summaryFacts = computed(() => [
  { label: '基础配置', value: selectedBaseConfig.value?.name || form.base_config || '未选择' },
  { label: '渲染模式', value: selectedBaseConfig.value?.render_model || '--' },
  { label: 'TTS', value: selectedBaseConfig.value?.tts_model || voiceCatalog.value.tts_model || '--' },
  { label: '音色', value: selectedVoice.value?.label || form.tts_voice || '未选择' },
  { label: '知识模板', value: form.template_base_id || recommendedTemplateBaseId.value || '未选择' },
  { label: '形象模式', value: isLamMode.value ? (form.avatar_source_mode === 'custom' ? '自定义形象' : '现有形象') : '普通头像' },
])

function pickTemplateKnowledgeBaseId(bases: KnowledgeBaseSummary[]) {
  if (!bases.length) return ''
  if (bases.length === 1) return bases[0].base_id
  const primaryKeywords = ['心理', 'mental', 'psych', 'counsel', '咨询', '陪伴']
  const secondaryKeywords = ['manual', 'guide', 'support', 'handbook', '知识']
  const scored = bases
    .map((base) => {
      const haystack = [base.name, base.knowledge_type, base.namespace, base.route, ...(base.tags || [])].join(' ').toLowerCase()
      let score = 0
      if (primaryKeywords.some((keyword) => haystack.includes(keyword.toLowerCase()))) score += 10
      if (secondaryKeywords.some((keyword) => haystack.includes(keyword.toLowerCase()))) score += 4
      return { base, score }
    })
    .sort((left, right) => right.score - left.score)
  return scored[0]?.score ? scored[0].base.base_id : ''
}

function patchForm(data: AvatarResponse, preserveTemplateSelection = true) {
  form.name = data.name || ''
  form.persona = data.persona || ''
  form.session_type = data.session_type || 'persistent'
  form.base_config = data.base_config || ''
  form.tts_voice = data.tts_voice || ''
  form.llm_type = data.llm_type || 'Digital Human RAG'
  form.rag_api_url = data.rag_api_url || 'http://127.0.0.1:9000'
  form.initial_knowledge = ''
  form.avatar_image_url = data.avatar_image_url || ''
  form.voice_reference_text = data.voice_reference_text || ''
  form.avatar_source_mode = data.avatar_source_mode || 'existing'
  form.selected_lam_asset_id = data.selected_lam_asset_id || ''
  form.lam_asset_name = data.selected_lam_asset_name || data.name || ''
  if (preserveTemplateSelection) {
    form.template_base_id = data.template_base_id || form.template_base_id || recommendedTemplateBaseId.value || ''
  }
}

async function refreshVoiceCatalog(preserveSelection = true) {
  if (!form.base_config) {
    voiceCatalog.value = { tts_model: null, builtin_voices: [], uploaded_voices: [], supports_upload: false }
    return
  }
  voiceLoading.value = true
  try {
    const catalog = await listVoices({ baseConfig: form.base_config })
    voiceCatalog.value = catalog
    const voiceIds = new Set([...catalog.builtin_voices, ...catalog.uploaded_voices].map((item) => item.id))
    if (!preserveSelection || !form.tts_voice || !voiceIds.has(form.tts_voice)) {
      form.tts_voice = selectedBaseConfig.value?.default_voice || catalog.builtin_voices[0]?.id || form.tts_voice || ''
    }
  } catch (error) {
    message.error(formatError(error))
  } finally {
    voiceLoading.value = false
  }
}

async function refreshLamAssetCatalog(preserveSelection = true) {
  if (!isLamMode.value) {
    lamAssets.value = []
    return
  }
  lamAssetLoading.value = true
  try {
    const result = await listLamAssets()
    lamAssets.value = result
    const nextSelected = form.selected_lam_asset_id || avatar.value?.selected_lam_asset_id || ''
    const exists = result.some((item) => item.id === nextSelected)
    if (!preserveSelection || !nextSelected || !exists) {
      form.selected_lam_asset_id = result[0]?.id || ''
    }
  } catch (error) {
    message.error(formatError(error))
  } finally {
    lamAssetLoading.value = false
  }
}

watch(
  () => form.base_config,
  async (value, previous) => {
    if (!value || value === previous) return
    await Promise.all([refreshVoiceCatalog(Boolean(form.tts_voice)), refreshLamAssetCatalog(true)])
    if (!isLamMode.value) {
      form.avatar_source_mode = 'existing'
      form.selected_lam_asset_id = ''
    } else if (!form.avatar_source_mode) {
      form.avatar_source_mode = 'existing'
    }
  },
)

watch(
  () => form.avatar_source_mode,
  (value) => {
    if (value === 'existing' && !form.selected_lam_asset_id) {
      form.selected_lam_asset_id = existingLamAssets.value[0]?.id || lamAssets.value[0]?.id || ''
    }
  },
)

function onAvatarFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  avatarFile.value = target.files?.[0] || null
}

function onVoiceFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  voiceFile.value = target.files?.[0] || null
}

async function uploadVoiceAsset() {
  if (!voiceFile.value) {
    message.error('请先选择 mp3/wav/m4a/flac 文件')
    return
  }
  voiceUploading.value = true
  try {
    const result = await uploadVoice(voiceFile.value, {
      displayName: voiceDisplayName.value || undefined,
      referenceText: form.voice_reference_text || undefined,
      baseConfig: form.base_config || undefined,
    })
    message.success(`音色素材已保存：${result.label}`)
    voiceDisplayName.value = ''
    voiceFile.value = null
    await refreshVoiceCatalog(true)
    form.tts_voice = result.id
    if (!form.voice_reference_text && result.reference_text) {
      form.voice_reference_text = result.reference_text
    }
  } catch (error) {
    message.error(formatError(error))
  } finally {
    voiceUploading.value = false
  }
}

function buildPayload(): AvatarPayload {
  const payload: AvatarPayload = {
    name: form.name,
    persona: form.persona,
    session_type: form.session_type,
    base_config: form.base_config,
    tts_voice: form.tts_voice,
    voice_reference_text: form.voice_reference_text,
    llm_type: form.llm_type,
    rag_api_url: form.rag_api_url,
    rag_api_key: form.rag_api_key,
    initial_knowledge: form.initial_knowledge,
    template_base_id: form.template_base_id,
  }
  if (isLamMode.value) {
    payload.avatar_source_mode = form.avatar_source_mode || 'existing'
    payload.lam_asset_name = form.lam_asset_name || form.name
    if (form.avatar_source_mode === 'existing') {
      payload.selected_lam_asset_id = form.selected_lam_asset_id
    } else {
      payload.avatar_image_url = form.avatar_image_url
    }
    return payload
  }
  payload.avatar_image_url = form.avatar_image_url
  return payload
}

async function load() {
  loading.value = true
  try {
    const [baseConfigResult, knowledgeResult, avatarResult] = await Promise.all([
      listBaseConfigs(),
      listKnowledgeBases().catch(() => ({ payload: [] as KnowledgeBaseSummary[] })),
      props.mode === 'edit' && props.avatarId ? getAvatar(props.avatarId) : Promise.resolve(null),
    ])
    baseConfigs.value = baseConfigResult
    knowledgeBases.value = knowledgeResult.payload || []
    if (avatarResult) {
      avatar.value = avatarResult
      patchForm(avatarResult)
    } else if (baseConfigs.value[0] && !form.base_config) {
      form.base_config = baseConfigs.value[0].id
    }
    if (!form.template_base_id && recommendedTemplateBaseId.value) {
      form.template_base_id = recommendedTemplateBaseId.value
    }
    await Promise.all([refreshVoiceCatalog(Boolean(form.tts_voice)), refreshLamAssetCatalog(Boolean(form.selected_lam_asset_id))])
  } catch (error) {
    message.error(formatError(error))
  } finally {
    loading.value = false
  }
}

async function submit(redirectAfterSave = false) {
  saving.value = true
  try {
    const payload = buildPayload()
    const imageFile = !isLamMode.value || form.avatar_source_mode === 'custom' ? avatarFile.value : null
    let savedAvatar: AvatarResponse
    if (props.mode === 'create') {
      savedAvatar = await createAvatar(payload, imageFile)
      message.success('数字人创建成功')
      navigate(`/avatars/${savedAvatar.id}`)
      return
    }
    if (!props.avatarId) throw new Error('缺少 avatarId')
    savedAvatar = await updateAvatar(props.avatarId, payload, imageFile)
    avatar.value = savedAvatar
    patchForm(savedAvatar)
    await refreshLamAssetCatalog(true)
    message.success('数字人已保存')
    if (redirectAfterSave) navigate(`/avatars/${savedAvatar.id}`)
  } catch (error) {
    message.error(formatError(error))
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <section class="page-grid">
    <article class="surface-card composer-hero">
      <div>
        <p class="composer-hero__eyebrow">{{ pageTag }}</p>
        <h2 class="surface-card__title">{{ pageTitle }}</h2>
        <p class="surface-card__subtitle">保留当前字段和接口，只把表单整理成更清晰的创建与编辑工作台。</p>
      </div>
      <div class="composer-hero__actions">
        <button class="ghost-button" type="button" @click="navigate('/avatars')">取消</button>
        <button class="tonal-button" type="button" :disabled="saving || loading" @click="submit(false)">保存</button>
        <button v-if="props.mode === 'edit'" class="primary-button" type="button" :disabled="saving || loading" @click="submit(true)">保存并返回详情</button>
      </div>
    </article>

    <div v-if="loading" class="empty-state">正在加载表单数据...</div>

    <form v-else class="composer-layout" @submit.prevent="submit(props.mode === 'create')">
      <div class="composer-main">
        <article class="surface-card section-card">
          <div class="section-card__header">
            <div>
              <p class="section-card__kicker">Step 1</p>
              <h3 class="surface-card__title">基础身份</h3>
            </div>
            <span class="meta-chip">{{ props.mode === 'create' ? '新建模式' : '编辑模式' }}</span>
          </div>
          <div class="field-grid">
            <div class="field">
              <label for="avatar-name">名称</label>
              <input id="avatar-name" v-model="form.name" class="text-input" required placeholder="例如：心理陪伴阿姨" />
            </div>
            <div class="field">
              <label for="avatar-session-type">会话模式</label>
              <select id="avatar-session-type" v-model="form.session_type" class="select-input">
                <option value="persistent">persistent</option>
                <option value="temporary">temporary</option>
              </select>
            </div>
            <div class="field field-span-all">
              <label for="avatar-persona">人设</label>
              <textarea id="avatar-persona" v-model="form.persona" class="text-area" required placeholder="描述数字人的语气、角色和回答边界。" />
            </div>
          </div>
        </article>

        <article class="surface-card section-card">
          <div class="section-card__header">
            <div>
              <p class="section-card__kicker">Step 2</p>
              <h3 class="surface-card__title">运行配置</h3>
            </div>
            <div class="inline-meta">
              <span class="meta-chip">render {{ selectedBaseConfig?.render_model || '--' }}</span>
              <span class="meta-chip">tts {{ selectedBaseConfig?.tts_model || '--' }}</span>
            </div>
          </div>
          <div class="field-grid">
            <div class="field">
              <label for="avatar-base-config">基础配置</label>
              <select id="avatar-base-config" v-model="form.base_config" class="select-input" required>
                <option value="" disabled>请选择基础配置</option>
                <option v-for="config in baseConfigs" :key="config.id" :value="config.id">{{ config.name }}</option>
              </select>
            </div>
            <div class="field">
              <label for="avatar-llm">LLM 类型</label>
              <select id="avatar-llm" v-model="form.llm_type" class="select-input">
                <option value="Digital Human RAG">Digital Human RAG</option>
                <option value="RAG Avatar">RAG Avatar</option>
              </select>
            </div>
            <div class="field">
              <label for="avatar-rag-url">RAG API URL</label>
              <input id="avatar-rag-url" v-model="form.rag_api_url" class="text-input" placeholder="默认联调地址 http://127.0.0.1:9000" />
            </div>
            <div class="field">
              <label for="avatar-template-base">默认知识模板</label>
              <select id="avatar-template-base" v-model="form.template_base_id" class="select-input">
                <option value="">不预选模板知识库</option>
                <option v-for="base in knowledgeBases" :key="base.base_id" :value="base.base_id">{{ base.name }} ({{ base.base_id }})</option>
              </select>
            </div>
          </div>
        </article>

        <article class="surface-card section-card">
          <div class="section-card__header">
            <div>
              <p class="section-card__kicker">Step 3</p>
              <h3 class="surface-card__title">声音资产</h3>
            </div>
            <StatusBadge :status="voiceLoading ? 'loading' : selectedVoice ? 'ready' : 'warning'" :label="voiceLoading ? '音色加载中' : selectedVoice ? '音色已选择' : '待选择音色'" />
          </div>
          <div class="field-grid">
            <div class="field">
              <label for="avatar-voice">音色 / 参考音色</label>
              <select id="avatar-voice" v-model="form.tts_voice" class="select-input" :disabled="voiceLoading" required>
                <option value="" disabled>{{ voiceLoading ? '正在加载音色...' : '请选择音色' }}</option>
                <optgroup v-if="voiceCatalog.builtin_voices.length" label="内置音色">
                  <option v-for="voice in voiceCatalog.builtin_voices" :key="voice.id" :value="voice.id">{{ voice.label }} / {{ voice.id }}</option>
                </optgroup>
                <optgroup v-if="voiceCatalog.uploaded_voices.length" label="上传的参考音色">
                  <option v-for="voice in voiceCatalog.uploaded_voices" :key="voice.id" :value="voice.id">{{ voice.label }} / {{ voice.status || voice.id }}</option>
                </optgroup>
              </select>
            </div>
            <div class="field">
              <label>当前音色</label>
              <div class="info-card">
                <strong>{{ selectedVoice?.label || form.tts_voice || '未选择音色' }}</strong>
                <p>{{ selectedVoice?.note || selectedVoice?.provider || 'provider --' }}</p>
              </div>
            </div>
            <div class="field field-span-all">
              <label for="voice-reference-text">参考音色文本</label>
              <textarea id="voice-reference-text" v-model="form.voice_reference_text" class="text-area" placeholder="建议填写参考音频对应文本。" />
            </div>
          </div>
          <div class="section-card__split">
            <div class="subpanel">
              <h4 class="subpanel__title">上传参考音色</h4>
              <div class="field-grid field-grid--single">
                <div class="field">
                  <label for="voice-display-name">素材名称</label>
                  <input id="voice-display-name" v-model="voiceDisplayName" class="text-input" placeholder="例如：心理阿姨参考音色" />
                </div>
                <div class="field">
                  <label for="voice-file">音频文件</label>
                  <input id="voice-file" type="file" accept=".mp3,.wav,.m4a,.flac,audio/*" class="text-input" @change="onVoiceFileChange" />
                </div>
              </div>
              <div class="subpanel__actions">
                <span class="meta-chip">{{ voiceCatalog.supports_upload ? '支持上传' : '允许上传，运行侧能力待接入' }}</span>
                <button class="primary-button" type="button" :disabled="voiceUploading || !voiceFile" @click="uploadVoiceAsset">{{ voiceUploading ? '上传中...' : '上传音色素材' }}</button>
              </div>
            </div>
            <div class="subpanel">
              <h4 class="subpanel__title">已上传参考音色</h4>
              <div v-if="voiceCatalog.uploaded_voices.length" class="subpanel__stack">
                <div v-for="voice in voiceCatalog.uploaded_voices" :key="voice.id" class="upload-item">
                  <strong>{{ voice.label }}</strong>
                  <p>{{ voice.note || voice.id }}</p>
                </div>
              </div>
              <div v-else class="empty-state">当前还没有上传的音色素材。</div>
            </div>
          </div>
        </article>

        <article class="surface-card section-card">
          <div class="section-card__header">
            <div>
              <p class="section-card__kicker">Step 4</p>
              <h3 class="surface-card__title">知识与形象</h3>
            </div>
            <StatusBadge :status="isLamMode ? selectedLamStatusText : 'ready'" :label="isLamMode ? `LAM ${selectedLamStatusText}` : '非 LAM 配置'" />
          </div>
          <div class="field field-span-all">
            <label for="avatar-knowledge">初始知识</label>
            <textarea id="avatar-knowledge" v-model="form.initial_knowledge" class="text-area" placeholder="创建后会写入数字人自己的知识库。" />
          </div>

          <div v-if="isLamMode" class="section-card__split section-card__split--top">
            <div class="subpanel">
              <h4 class="subpanel__title">LAM 形象来源</h4>
              <div class="mode-switch">
                <label class="mode-switch__option">
                  <input v-model="form.avatar_source_mode" type="radio" value="existing" />
                  <div><strong>1，使用现有形象</strong><p>直接选择已就绪的 LAM 资产。</p></div>
                </label>
                <label class="mode-switch__option">
                  <input v-model="form.avatar_source_mode" type="radio" value="custom" />
                  <div><strong>2，自定义形象</strong><p>上传图片后进入初始化链路。</p></div>
                </label>
              </div>

              <div v-if="form.avatar_source_mode === 'existing'" class="field-grid field-grid--single">
                <div class="field">
                  <label for="lam-asset-existing">现有 LAM 形象列表</label>
                  <select id="lam-asset-existing" v-model="form.selected_lam_asset_id" class="select-input" :disabled="lamAssetLoading">
                    <option value="" disabled>{{ lamAssetLoading ? '正在加载形象...' : '请选择现有形象' }}</option>
                    <option v-for="asset in existingLamAssets" :key="asset.id" :value="asset.id">{{ asset.name }} / {{ asset.status }} / {{ asset.source_type }}</option>
                  </select>
                </div>
                <div class="info-card">
                  <strong>{{ selectedLamAsset?.name || '未选择现有形象' }}</strong>
                  <p>状态：{{ selectedLamAsset?.status || '--' }}，来源：{{ selectedLamAsset?.source_type || '--' }}</p>
                </div>
              </div>

              <div v-else class="field-grid field-grid--single">
                <div class="field">
                  <label for="lam-asset-name">生成形象名称</label>
                  <input id="lam-asset-name" v-model="form.lam_asset_name" class="text-input" placeholder="默认使用数字人名称" />
                </div>
                <div class="field">
                  <label for="avatar-file">上传自定义图片</label>
                  <input id="avatar-file" type="file" accept="image/*" class="text-input" @change="onAvatarFileChange" />
                </div>
                <div class="field">
                  <label for="avatar-image-url">或填写图片 URL / 静态路径</label>
                  <input id="avatar-image-url" v-model="form.avatar_image_url" class="text-input" placeholder="优先建议直接上传图片文件" />
                </div>
                <div class="info-card">
                  <strong>生成说明</strong>
                  <p>保存后会创建或更新专用 LAM 资产目录，初始化完成前卡片保持不可用。</p>
                  <p v-if="avatar?.selected_lam_asset_status">当前状态：{{ avatar.selected_lam_asset_status }}，更新时间：{{ formatDate(avatar.updated_at || avatar.created_at) }}</p>
                </div>
              </div>
            </div>

            <div class="subpanel">
              <h4 class="subpanel__title">形象预览</h4>
              <div v-if="imagePreview || avatarFile" class="preview-card">
                <img v-if="imagePreview" class="preview-card__image" :src="imagePreview" alt="avatar preview" />
                <p v-else class="preview-card__file">已选择文件：{{ avatarFile?.name }}</p>
              </div>
              <div v-else class="empty-state">当前还没有可预览的形象。</div>
              <div class="subpanel__stack">
                <div class="info-card">
                  <strong>当前资产</strong>
                  <p>{{ avatar?.selected_lam_asset_name || selectedLamAsset?.name || '待创建或待选择' }}</p>
                </div>
                <div class="info-card">
                  <strong>实时可用性</strong>
                  <p>{{ avatar?.realtime_available ? '当前可直接进入实时会话' : '保存后根据初始化状态决定是否可用' }}</p>
                </div>
              </div>
            </div>
          </div>

          <div v-else class="section-card__split">
            <div class="subpanel">
              <h4 class="subpanel__title">普通头像素材</h4>
              <div class="field-grid field-grid--single">
                <div class="field">
                  <label for="avatar-image-url-default">头像 URL</label>
                  <input id="avatar-image-url-default" v-model="form.avatar_image_url" class="text-input" placeholder="可直接填静态 URL" />
                </div>
                <div class="field">
                  <label for="avatar-file-default">头像文件</label>
                  <input id="avatar-file-default" type="file" accept="image/*" class="text-input" @change="onAvatarFileChange" />
                </div>
              </div>
            </div>
            <div class="subpanel">
              <h4 class="subpanel__title">说明</h4>
              <div class="info-card">
                <strong>当前不是 LAM 模式</strong>
                <p>该基础配置下仍然沿用现有头像素材逻辑，不会触发 LAM 初始化。</p>
              </div>
            </div>
          </div>
        </article>

        <div class="section-actions">
          <button class="ghost-button" type="button" @click="navigate('/avatars')">取消</button>
          <button class="primary-button" type="submit" :disabled="saving">{{ saving ? '保存中...' : actionLabel }}</button>
        </div>
      </div>

      <aside class="composer-aside">
        <article class="surface-card aside-card">
          <h3 class="surface-card__title">当前预览</h3>
          <div v-if="imagePreview" class="aside-preview">
            <img class="aside-preview__image" :src="imagePreview" alt="preview" />
          </div>
          <div v-else class="aside-preview aside-preview--empty">{{ form.name ? form.name.slice(0, 2) : 'AV' }}</div>
          <div class="aside-card__summary">
            <strong>{{ form.name || '未命名数字人' }}</strong>
            <p>{{ form.persona || '这里会展示你填写的人设摘要。' }}</p>
          </div>
        </article>

        <article class="surface-card aside-card">
          <h3 class="surface-card__title">配置摘要</h3>
          <div class="aside-facts">
            <div v-for="item in summaryFacts" :key="item.label" class="aside-fact">
              <span>{{ item.label }}</span>
              <strong>{{ item.value }}</strong>
            </div>
          </div>
        </article>

        <article class="surface-card aside-card">
          <h3 class="surface-card__title">初始化说明</h3>
          <div class="aside-notes">
            <div class="aside-note"><strong>知识链路</strong><p>创建成功后会注册专属知识库，文本调试和知识调试都会切到该上下文。</p></div>
            <div class="aside-note"><strong>LAM 资产</strong><p>自定义形象保存后不会立即可用，必须等状态变为 ready 才能进实时会话。</p></div>
            <div class="aside-note"><strong>音色素材</strong><p>上传参考音色后会保存到资产目录，后续可继续接更完整的克隆流程。</p></div>
          </div>
        </article>
      </aside>
    </form>
  </section>
</template>

<style scoped>
.composer-hero,.section-card,.composer-main,.composer-aside,.subpanel__stack,.aside-notes{display:grid;gap:18px}
.composer-hero{grid-template-columns:minmax(0,1fr) auto;align-items:start}
.composer-hero__eyebrow,.section-card__kicker{margin:0 0 10px;color:var(--brand-primary-strong);font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase}
.composer-hero__actions,.section-actions,.subpanel__actions{display:flex;flex-wrap:wrap;gap:10px}
.composer-layout{display:grid;grid-template-columns:minmax(0,1.5fr) 340px;gap:18px;align-items:start}
.composer-aside{position:sticky;top:18px}
.section-card__header{display:flex;justify-content:space-between;align-items:flex-start;gap:14px;flex-wrap:wrap}
.field-span-all{grid-column:1/-1}
.section-card__split{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.section-card__split--top{align-items:start}
.subpanel,.info-card,.upload-item,.aside-fact,.aside-note{padding:16px 18px;border-radius:20px;border:1px solid rgba(255,255,255,.08);background:linear-gradient(180deg,rgba(17,28,41,.72),rgba(9,15,24,.86)),rgba(8,14,22,.8);box-shadow:0 20px 40px rgba(3,7,18,.18)}
.subpanel{display:grid;gap:14px}
.subpanel__title{margin:0;font-size:17px}
.info-card p,.upload-item p,.aside-card__summary p,.aside-note p{margin:8px 0 0;color:var(--text-secondary)}
.mode-switch{display:grid;gap:10px}
.mode-switch__option{display:grid;grid-template-columns:auto minmax(0,1fr);gap:12px;align-items:start;padding:14px 16px;border-radius:20px;border:1px solid rgba(255,255,255,.08);background:linear-gradient(180deg,rgba(17,28,41,.7),rgba(9,15,24,.84)),rgba(8,14,22,.76)}
.mode-switch__option p{margin:6px 0 0;color:var(--text-secondary)}
.preview-card,.aside-preview{display:grid;place-items:center;min-height:250px;padding:14px;border-radius:24px;border:1px solid rgba(255,255,255,.08);background:radial-gradient(circle at top left,rgba(122,182,223,.16),transparent 30%),linear-gradient(180deg,rgba(15,25,38,.84),rgba(8,14,22,.92))}
.preview-card__image,.aside-preview__image{width:100%;max-height:340px;object-fit:cover;border-radius:20px}
.preview-card__file{color:var(--text-secondary)}
.aside-preview--empty{color:var(--brand-primary-strong);font-size:56px;font-weight:700;background:radial-gradient(circle at 30% 30%,rgba(255,255,255,.14),transparent 28%),linear-gradient(160deg,rgba(20,34,50,.96),rgba(12,21,33,.96))}
.aside-card{display:grid;gap:16px}
.aside-facts{display:grid;gap:12px}
.aside-fact span{display:block;color:var(--text-tertiary);font-size:12px}
.aside-fact strong{display:block;margin-top:8px;font-size:14px;word-break:break-word}
@media (max-width:1200px){.composer-layout{grid-template-columns:minmax(0,1fr)}.composer-aside{position:static}}
@media (max-width:900px){.composer-hero{grid-template-columns:minmax(0,1fr)}.section-card__split{grid-template-columns:minmax(0,1fr)}}
@media (max-width:640px){.composer-hero__actions,.section-actions,.subpanel__actions{justify-content:stretch}.composer-hero__actions button,.section-actions button{width:100%}}
</style>

import type {
  AvatarPayload,
  AvatarResponse,
  BaseConfigResponse,
  ChatEndPayload,
  ChatSessionCreatePayload,
  ChatTurnPayload,
  ConfigResponse,
  KnowledgeBasePayload,
  KnowledgeBaseStatusPayload,
  KnowledgeBaseSummary,
  KnowledgeImportJobPayload,
  KnowledgeIngestPayload,
  KnowledgeQueryPayload,
  LamAssetResponse,
  ManagementHealthResponse,
  RagEnvelope,
  RagReadyPayload,
  RtcInitConfigResponse,
  RtcPrepareResponse,
  RunSessionResponse,
  VoiceCatalogResponse,
  VoiceOption,
} from './types'
import { makeRequestId } from './utils'

async function requestJson<T>(input: string, init: RequestInit = {}, timeoutMs = 45000): Promise<T> {
  const headers = new Headers(init.headers ?? {})
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const controller = new AbortController()
  const timer = timeoutMs > 0 ? window.setTimeout(() => controller.abort(), timeoutMs) : null

  try {
    const response = await fetch(input, {
      ...init,
      headers,
      signal: init.signal ?? controller.signal,
    })

    const text = await response.text()
    let data: unknown = null
    if (text) {
      try {
        data = JSON.parse(text)
      } catch {
        if (response.ok) {
          throw new Error('服务返回了非 JSON 响应')
        }
        data = { raw: text }
      }
    }

    if (!response.ok) {
      const detail = (data as any)?.detail
      const payloadMessage = (data as any)?.payload?.message
      const raw = (data as any)?.raw
      throw new Error(detail || payloadMessage || raw || `Request failed: ${response.status}`)
    }

    return data as T
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new Error('请求超时，请检查后端服务状态')
    }
    throw error
  } finally {
    if (timer) {
      window.clearTimeout(timer)
    }
  }
}

function makeEnvelope<TPayload>(
  payload: TPayload,
  options: {
    userId?: string
    sessionId?: string | null
    turnId?: string | null
    source?: string
    extensions?: Record<string, unknown>
  } = {},
) {
  return {
    schema_version: '2.0',
    meta: {
      request_id: makeRequestId(),
      user_id: options.userId ?? 'web-user',
      session_id: options.sessionId ?? null,
      turn_id: options.turnId ?? null,
      timestamp: new Date().toISOString(),
      source: options.source ?? 'web',
    },
    payload,
    extensions: options.extensions ?? {},
  }
}

function buildAvatarFormData(payload: Partial<AvatarPayload>, file?: File | null) {
  const formData = new FormData()
  Object.entries(payload).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      formData.append(key, value)
    }
  })
  if (file) {
    formData.append('avatar_image', file)
  }
  return formData
}

export function getManagementHealth() {
  return requestJson<ManagementHealthResponse>('/health')
}

export function getRagReadyHealth() {
  return requestJson<RagEnvelope<RagReadyPayload>>('/api/v1/health/ready')
}

export function getRtcInitConfig() {
  return requestJson<RtcInitConfigResponse>('/openavatarchat/initconfig', { cache: 'no-store' }, 12000)
}

export function listAvatars() {
  return requestJson<AvatarResponse[]>('/api/avatars/')
}

export function getAvatar(avatarId: string) {
  return requestJson<AvatarResponse>(`/api/avatars/${encodeURIComponent(avatarId)}`)
}

export function listBaseConfigs() {
  return requestJson<BaseConfigResponse[]>('/api/avatars/configs/base')
}

export function listLamAssets() {
  return requestJson<LamAssetResponse[]>('/api/lam/assets')
}

export async function createAvatar(payload: AvatarPayload, file?: File | null) {
  return requestJson<AvatarResponse>('/api/avatars/', {
    method: 'POST',
    body: buildAvatarFormData(payload, file),
  })
}

export function updateAvatar(avatarId: string, payload: Partial<AvatarPayload>, file?: File | null) {
  return requestJson<AvatarResponse>(`/api/avatars/${encodeURIComponent(avatarId)}`, {
    method: 'PUT',
    body: buildAvatarFormData(payload, file),
  })
}

export function prepareAvatarRtc(avatarId: string) {
  return requestJson<RtcPrepareResponse>(`/api/avatars/${encodeURIComponent(avatarId)}/rtc/prepare`, {
    method: 'POST',
  })
}

export function deleteAvatar(avatarId: string) {
  return requestJson<{ message: string }>(`/api/avatars/${encodeURIComponent(avatarId)}`, {
    method: 'DELETE',
  })
}

export function listVoices(options: { baseConfig?: string; ttsModel?: string } = {}) {
  const search = new URLSearchParams()
  if (options.baseConfig) {
    search.set('base_config', options.baseConfig)
  }
  if (options.ttsModel) {
    search.set('tts_model', options.ttsModel)
  }
  const suffix = search.toString() ? `?${search.toString()}` : ''
  return requestJson<VoiceCatalogResponse>(`/api/voices/${suffix}`)
}

export async function uploadVoice(
  file: File,
  options: { displayName?: string; referenceText?: string; baseConfig?: string; ttsModel?: string } = {},
) {
  const formData = new FormData()
  formData.append('voice_file', file)
  if (options.displayName) {
    formData.append('display_name', options.displayName)
  }
  if (options.referenceText) {
    formData.append('reference_text', options.referenceText)
  }
  if (options.baseConfig) {
    formData.append('base_config', options.baseConfig)
  }
  if (options.ttsModel) {
    formData.append('tts_model', options.ttsModel)
  }
  return requestJson<VoiceOption>('/api/voices/upload', {
    method: 'POST',
    body: formData,
  })
}

export function listRunSessions() {
  return requestJson<RunSessionResponse[]>('/api/sessions/')
}

export function createRunSession(avatarId: string, sessionName?: string) {
  return requestJson<RunSessionResponse>('/api/sessions/', {
    method: 'POST',
    body: JSON.stringify({
      avatar_id: avatarId,
      session_name: sessionName,
    }),
  })
}

export function updateRunSessionStatus(sessionId: string, status: 'active' | 'paused' | 'ended') {
  return requestJson<{ message: string }>(
    `/api/sessions/${encodeURIComponent(sessionId)}/status?status=${status}`,
    {
      method: 'PUT',
    },
  )
}

export function deleteRunSession(sessionId: string) {
  return requestJson<{ message: string }>(`/api/sessions/${encodeURIComponent(sessionId)}`, {
    method: 'DELETE',
  })
}

export function listConfigs() {
  return requestJson<ConfigResponse[]>('/api/configs/')
}

export function createConfig(name: string, description: string, configData: Record<string, unknown>) {
  return requestJson<ConfigResponse>('/api/configs/', {
    method: 'POST',
    body: JSON.stringify({
      name,
      description,
      config_data: configData,
    }),
  })
}

export function updateConfig(
  configId: string,
  name: string,
  description: string,
  configData: Record<string, unknown>,
) {
  return requestJson<ConfigResponse>(`/api/configs/${encodeURIComponent(configId)}`, {
    method: 'PUT',
    body: JSON.stringify({
      name,
      description,
      config_data: configData,
    }),
  })
}

export function deleteConfig(configId: string) {
  return requestJson<{ message: string }>(`/api/configs/${encodeURIComponent(configId)}`, {
    method: 'DELETE',
  })
}

export function createChatSession(userId: string, avatarId: string, profileSeed: Record<string, unknown> = {}) {
  return requestJson<RagEnvelope<ChatSessionCreatePayload>>('/api/v1/sessions', {
    method: 'POST',
    body: JSON.stringify(
      makeEnvelope(
        {
          user_id: userId,
          avatar_id: avatarId,
          profile_seed: profileSeed,
        },
        { userId },
      ),
    ),
  })
}

export function createChatTurn(
  sessionId: string,
  userId: string,
  textInput: string,
  clientState: Record<string, unknown> = {},
  options: {
    realtimeFastPath?: boolean
    deferOutputB?: boolean
    source?: string
  } = {},
) {
  const extensions: Record<string, unknown> = {}
  if (options.realtimeFastPath) {
    extensions.realtime_fast_path = true
  }
  if (options.deferOutputB) {
    extensions.defer_output_b = true
  }
  return requestJson<RagEnvelope<ChatTurnPayload>>(
    `/api/v1/sessions/${encodeURIComponent(sessionId)}/turns`,
    {
      method: 'POST',
      body: JSON.stringify(
        makeEnvelope(
          {
            input_type: 'text',
            text_input: textInput,
            is_final_chunk: true,
            client_state: clientState,
          },
          {
            userId,
            sessionId,
            source: options.source ?? 'web',
            extensions,
          },
        ),
      ),
    },
    120000,
  )
}

export function endChatSession(sessionId: string, userId: string) {
  return requestJson<RagEnvelope<ChatEndPayload>>(
    `/api/v1/sessions/${encodeURIComponent(sessionId)}/end`,
    {
      method: 'POST',
      body: JSON.stringify(
        makeEnvelope(
          {
            save_history: true,
          },
          { userId, sessionId },
        ),
      ),
    },
  )
}

export function listKnowledgeBases() {
  return requestJson<RagEnvelope<KnowledgeBaseSummary[]>>('/api/v1/knowledge/bases')
}

export function getKnowledgeBase(baseId: string) {
  return requestJson<RagEnvelope<KnowledgeBasePayload>>(
    `/api/v1/knowledge/bases/${encodeURIComponent(baseId)}`,
  )
}

export function getKnowledgeStatus(baseId: string) {
  return requestJson<RagEnvelope<KnowledgeBaseStatusPayload>>(
    `/api/v1/knowledge/bases/${encodeURIComponent(baseId)}/status`,
  )
}

export function ingestKnowledgeDocument(
  baseId: string,
  userId: string,
  document: {
    title: string
    content?: string
    source_path?: string
    metadata?: Record<string, unknown>
  },
) {
  return requestJson<RagEnvelope<KnowledgeIngestPayload>>(
    `/api/v1/knowledge/bases/${encodeURIComponent(baseId)}/documents`,
    {
      method: 'POST',
      body: JSON.stringify(
        makeEnvelope(
          {
            documents: [document],
          },
          { userId },
        ),
      ),
    },
  )
}

export function createKnowledgeImportJob(
  baseId: string,
  userId: string,
  sourceDir?: string,
  files: string[] = [],
  inline = false,
) {
  return requestJson<RagEnvelope<KnowledgeImportJobPayload>>('/api/v1/knowledge/import-jobs', {
    method: 'POST',
    body: JSON.stringify(
      makeEnvelope(
        {
          base_id: baseId,
          source_dir: sourceDir || null,
          files,
          inline,
        },
        { userId },
      ),
    ),
  })
}

export function getKnowledgeImportJob(jobId: string) {
  return requestJson<RagEnvelope<KnowledgeImportJobPayload>>(
    `/api/v1/knowledge/import-jobs/${encodeURIComponent(jobId)}`,
  )
}

export function queryKnowledge(baseId: string, userId: string, query: string, trace = true) {
  return requestJson<RagEnvelope<KnowledgeQueryPayload>>('/api/v1/knowledge/query', {
    method: 'POST',
    body: JSON.stringify(
      makeEnvelope(
        {
          query,
          options: {
            mode: 'auto',
            top_k: 5,
            pageindex_top_k: 3,
            filters: {
              base_id: baseId,
            },
          },
          debug: {
            trace,
          },
        },
        { userId },
      ),
    ),
  })
}

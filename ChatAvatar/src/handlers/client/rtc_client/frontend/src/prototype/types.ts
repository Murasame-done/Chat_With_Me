export interface ManagementHealthResponse {
  status: string
  service: string
}

export interface AvatarResponse {
  id: string
  name: string
  persona: string
  session_type: string
  base_config: string
  tts_voice: string
  voice_reference_text?: string | null
  created_at: string
  updated_at?: string | null
  config_file?: string | null
  rag_api_url?: string | null
  llm_type?: string | null
  knowledge_base_id?: string | null
  template_base_id?: string | null
  avatar_image_url?: string | null
  render_model?: string | null
  tts_model?: string | null
  avatar_source_mode?: string | null
  selected_lam_asset_id?: string | null
  selected_lam_asset_name?: string | null
  selected_lam_asset_status?: string | null
  selected_lam_asset_source_type?: string | null
  selected_lam_asset_preview_url?: string | null
  selected_lam_asset_error?: string | null
  realtime_status?: string | null
  realtime_available: boolean
}

export interface AvatarPayload {
  name: string
  persona: string
  session_type: string
  base_config: string
  tts_voice: string
  voice_reference_text?: string
  rag_api_url?: string
  rag_api_key?: string
  llm_type?: string
  initial_knowledge?: string
  avatar_image_url?: string
  template_base_id?: string
  avatar_source_mode?: string
  selected_lam_asset_id?: string
  lam_asset_name?: string
}

export interface BaseConfigResponse {
  id: string
  name: string
  render_model: string
  tts_model: string
  default_voice: string
  description: string
}

export interface LamAssetResponse {
  id: string
  name: string
  source_type: string
  status: string
  asset_path?: string | null
  preview_image_url?: string | null
  source_image_url?: string | null
  created_at?: string | null
  updated_at?: string | null
  error_message?: string | null
}

export interface RtcPrepareResponse {
  avatar_id: string
  status: string
  message: string
  realtime_available: boolean
  render_model?: string | null
  config_file?: string | null
  selected_lam_asset_id?: string | null
  selected_lam_asset_status?: string | null
}

export interface RunSessionResponse {
  id: string
  avatar_id: string
  session_name: string
  status: string
  created_at: string
  updated_at?: string | null
  config_file?: string | null
}

export interface ConfigResponse {
  id: string
  name: string
  description?: string | null
  config_data: Record<string, unknown>
  created_at: string
  updated_at?: string | null
}

export interface RagEnvelope<TPayload> {
  schema_version: string
  meta?: Record<string, unknown>
  payload: TPayload
  extensions?: Record<string, unknown>
}

export interface RagDependencyStatus {
  configured: boolean
  status: string
  reachable: boolean
  last_success_at?: string | null
  error_code?: string | null
  details: Record<string, unknown>
}

export interface RagReadyPayload {
  name: string
  env: string
  status: string
  services: Record<string, RagDependencyStatus>
}

export interface ChatSessionCreatePayload {
  session_id: string
  thread_id: string
  created: boolean
}

export interface ChatTurnPayload {
  dialog_state: Record<string, unknown>
  current_psych_state: Record<string, unknown>
  retrieval_context: Record<string, unknown>
  output_a: Record<string, any>
  output_b: Record<string, any>
}

export interface ChatEndPayload {
  session_id: string
  ended: boolean
}

export interface KnowledgeBaseSummary {
  base_id: string
  name: string
  route: string
  knowledge_type: string
  namespace: string
  tags: string[]
}

export interface KnowledgeBasePayload extends KnowledgeBaseSummary {}

export interface KnowledgeBaseStatusPayload {
  base_id: string
  status: string
  route: string
  document_count: number
  pageindex_cache_count: number
}

export interface KnowledgeIngestPayload {
  base_id: string
  route: string
  ingested_count: number
  pageindex_cache_count: number
}

export interface KnowledgeImportJobPayload {
  job_id: string
  base_id: string
  status: string
  source_dir?: string | null
  files: string[]
  ingested_documents: string[]
  error_code?: string | null
  details: Record<string, unknown>
}

export interface KnowledgeQueryPayload {
  query: string
  route_used: string
  retrieval_context: Record<string, unknown>
}

export interface VoiceOption {
  id: string
  label: string
  provider: string
  kind: string
  usable: boolean
  status?: string
  note?: string
  file_url?: string
  public_file_url?: string
  reference_text?: string | null
  runtime_voice_id?: string | null
  clone_target_model?: string | null
  created_at?: string
  tts_model?: string | null
}

export interface VoiceCatalogResponse {
  tts_model?: string | null
  builtin_voices: VoiceOption[]
  uploaded_voices: VoiceOption[]
  supports_upload: boolean
}

export interface RtcAvatarConfig {
  avatar_type?: string | null
  avatar_ws_route?: string | null
  avatar_assets_path?: string | null
}

export interface RtcInitConfigResponse {
  avatar_config?: RtcAvatarConfig | null
  rtc_configuration?: RTCConfiguration | null
  track_constraints?: {
    video?: MediaTrackConstraints | boolean
    audio?: MediaTrackConstraints | boolean
  } | null
}

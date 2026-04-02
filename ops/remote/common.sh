#!/usr/bin/env bash
set -euo pipefail

OPENAVATAR_CHAT_ROOT="${OPENAVATAR_CHAT_ROOT:-/root/autodl-tmp/chat}"
OPENAVATAR_OAC_ROOT="${OPENAVATAR_OAC_ROOT:-${OPENAVATAR_CHAT_ROOT}/OpenAvatarChat}"
OPENAVATAR_RAG_ROOT="${OPENAVATAR_RAG_ROOT:-${OPENAVATAR_OAC_ROOT}/Digital_human_RAG}"
OPENAVATAR_CHAT_PYTHON="${OPENAVATAR_CHAT_PYTHON:-/root/miniconda3/envs/chat/bin/python}"
OPENAVATAR_LOG_DIR="${OPENAVATAR_LOG_DIR:-${OPENAVATAR_CHAT_ROOT}/logs}"
OPENAVATAR_REMOTE_OPS_ROOT="${OPENAVATAR_REMOTE_OPS_ROOT:-${OPENAVATAR_CHAT_ROOT}/ops/remote}"
OPENAVATAR_DEFAULT_RTC_CONFIG="${OPENAVATAR_DEFAULT_RTC_CONFIG:-${OPENAVATAR_OAC_ROOT}/config/chat_with_lam.yaml}"
OPENAVATAR_STATUS_TAIL_LINES="${OPENAVATAR_STATUS_TAIL_LINES:-20}"
OPENAVATAR_BACKEND_PORT="${OPENAVATAR_BACKEND_PORT:-8000}"
OPENAVATAR_RAG_PORT="${OPENAVATAR_RAG_PORT:-9000}"
OPENAVATAR_RTC_PORT="${OPENAVATAR_RTC_PORT:-8282}"
OPENAVATAR_TURN_PORT="${OPENAVATAR_TURN_PORT:-3478}"
OPENAVATAR_REDIS_HOST="${OPENAVATAR_REDIS_HOST:-127.0.0.1}"
OPENAVATAR_REDIS_PORT="${OPENAVATAR_REDIS_PORT:-6379}"
OPENAVATAR_TURN_REALM="${OPENAVATAR_TURN_REALM:-turn.open-avatar-chat.turnserver}"
OPENAVATAR_TURN_USER="${OPENAVATAR_TURN_USER:-username:password}"
OPENAVATAR_LAM_EXPORT_SCRIPT="${OPENAVATAR_LAM_EXPORT_SCRIPT:-${OPENAVATAR_OAC_ROOT}/scripts/run_lam_export.sh}"
OPENAVATAR_BACKEND_LOG="${OPENAVATAR_BACKEND_LOG:-${OPENAVATAR_LOG_DIR}/backend_8000.log}"
OPENAVATAR_RAG_LOG="${OPENAVATAR_RAG_LOG:-${OPENAVATAR_LOG_DIR}/rag_9000.log}"
OPENAVATAR_RTC_LOG="${OPENAVATAR_RTC_LOG:-${OPENAVATAR_LOG_DIR}/rtc_8282.log}"
OPENAVATAR_TURN_LOG="${OPENAVATAR_TURN_LOG:-${OPENAVATAR_LOG_DIR}/turn_3478.log}"

mkdir -p "${OPENAVATAR_LOG_DIR}"

log_info() {
  printf '[%s] %s\n' "$(date '+%F %T')" "$*"
}

resolve_rtc_config() {
  local input_config="${1:-${OPENAVATAR_DEFAULT_RTC_CONFIG}}"
  if [[ "${input_config}" = /* ]]; then
    printf '%s\n' "${input_config}"
  else
    printf '%s\n' "${OPENAVATAR_OAC_ROOT}/${input_config}"
  fi
}

get_private_ip() {
  local private_ip
  private_ip="$(hostname -I | awk '{print $1}')"
  if [[ -z "${private_ip}" ]]; then
    private_ip="127.0.0.1"
  fi
  printf '%s\n' "${private_ip}"
}

get_public_ip() {
  curl -fsS --max-time 3 ifconfig.me 2>/dev/null ||
  curl -fsS --max-time 3 https://ifconfig.me 2>/dev/null ||
  true
}

configure_lam_export() {
  export LAM_EXPORT_TIMEOUT_SECONDS="${LAM_EXPORT_TIMEOUT_SECONDS:-7200}"

  if [[ -z "${LAM_EXPORT_COMMAND_TEMPLATE:-}" && -f "${OPENAVATAR_LAM_EXPORT_SCRIPT}" ]]; then
    export LAM_EXPORT_COMMAND_TEMPLATE="bash ${OPENAVATAR_LAM_EXPORT_SCRIPT} --asset-id \"{asset_id}\" --source-image \"{source_image}\" --output-dir \"{output_dir}\" --asset-zip \"{asset_zip}\""
  fi
}

ensure_redis() {
  if ! redis-cli -h "${OPENAVATAR_REDIS_HOST}" -p "${OPENAVATAR_REDIS_PORT}" ping >/dev/null 2>&1; then
    redis-server --bind "${OPENAVATAR_REDIS_HOST}" --port "${OPENAVATAR_REDIS_PORT}" --daemonize yes
    sleep 2
  fi
}

stop_turn_server() {
  pkill -f "/usr/bin/turnserver" || true
}

ensure_turn_server() {
  local private_ip
  local public_ip
  local -a turn_args

  private_ip="$(get_private_ip)"
  public_ip="$(get_public_ip)"

  stop_turn_server

  turn_args=(
    /usr/bin/turnserver
    --no-cli
    --no-tls
    --no-dtls
    --fingerprint
    --lt-cred-mech
    --realm
    "${OPENAVATAR_TURN_REALM}"
    --listening-port
    "${OPENAVATAR_TURN_PORT}"
    --listening-ip
    0.0.0.0
    --relay-ip
    "${private_ip}"
    --user
    "${OPENAVATAR_TURN_USER}"
    --min-port
    49152
    --max-port
    65535
  )

  if [[ -n "${public_ip}" && "${public_ip}" != "${private_ip}" ]]; then
    turn_args+=(--external-ip "${public_ip}/${private_ip}")
  fi

  nohup "${turn_args[@]}" >"${OPENAVATAR_TURN_LOG}" 2>&1 </dev/null &
  sleep 2
}

stop_backend_services() {
  pkill -f "backend.main:app" || true
  pkill -f "backend.app.main:app" || true
}

stop_rtc_service() {
  pkill -f "src/demo.py --config" || true
}

stop_all_services() {
  stop_rtc_service
  stop_backend_services
  stop_turn_server
}

wait_for_port() {
  local port="$1"
  local attempts="${2:-30}"
  local sleep_seconds="${3:-1}"

  for _ in $(seq 1 "${attempts}"); do
    if ss -ltnp | grep -q ":${port} "; then
      return 0
    fi
    sleep "${sleep_seconds}"
  done

  return 1
}

wait_for_port_gone() {
  local port="$1"
  local attempts="${2:-20}"
  local sleep_seconds="${3:-1}"

  for _ in $(seq 1 "${attempts}"); do
    if ! ss -lntp | grep -q ":${port}\b" && ! ss -lunp | grep -q ":${port}\b"; then
      return 0
    fi
    sleep "${sleep_seconds}"
  done

  return 1
}

start_backend_service() {
  nohup bash -lc "cd '${OPENAVATAR_OAC_ROOT}' && exec '${OPENAVATAR_CHAT_PYTHON}' -m uvicorn backend.main:app --host 127.0.0.1 --port ${OPENAVATAR_BACKEND_PORT}" >"${OPENAVATAR_BACKEND_LOG}" 2>&1 &
}

start_rag_service() {
  nohup bash -lc "cd '${OPENAVATAR_RAG_ROOT}' && exec '${OPENAVATAR_CHAT_PYTHON}' -m uvicorn backend.app.main:app --host 127.0.0.1 --port ${OPENAVATAR_RAG_PORT}" >"${OPENAVATAR_RAG_LOG}" 2>&1 &
}

start_rtc_service() {
  local config_path="$1"
  nohup bash -lc "cd '${OPENAVATAR_OAC_ROOT}' && exec '${OPENAVATAR_CHAT_PYTHON}' src/demo.py --config '${config_path}'" >"${OPENAVATAR_RTC_LOG}" 2>&1 </dev/null &
}

get_service_rows() {
  {
    ss -lntp | grep -E ":(6379|3478|8000|9000|8282)\b" || true
    ss -lunp | grep -m 1 -E ":3478\b" || true
  } | awk '!seen[$1 FS $4 FS $5]++'
}

print_service_summary() {
  local rows
  rows="$(get_service_rows)"

  echo "--- services ---"
  if [[ -n "${rows}" ]]; then
    printf '%s\n' "${rows}"
  else
    echo "(none)"
  fi
}

print_recent_logs() {
  local tail_lines="${1:-${OPENAVATAR_STATUS_TAIL_LINES}}"
  local file

  echo "--- recent logs ---"
  for file in "${OPENAVATAR_BACKEND_LOG}" "${OPENAVATAR_RAG_LOG}" "${OPENAVATAR_RTC_LOG}" "${OPENAVATAR_TURN_LOG}"; do
    if [[ -f "${file}" ]]; then
      echo "### ${file}"
      tail -n "${tail_lines}" "${file}" | tr -d '\000' || true
    fi
  done
}

#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/common.sh"

RTC_CONFIG="$(resolve_rtc_config "${1:-${OPENAVATAR_DEFAULT_RTC_CONFIG}}")"

if [[ ! -f "${RTC_CONFIG}" ]]; then
  echo "RTC config file not found: ${RTC_CONFIG}" >&2
  exit 1
fi

log_info "stopping existing services"
stop_all_services

log_info "ensuring redis"
ensure_redis

log_info "configuring lam export"
configure_lam_export

log_info "starting backend"
start_backend_service
if ! wait_for_port "${OPENAVATAR_BACKEND_PORT}" 30 1; then
  echo "backend failed to start on port ${OPENAVATAR_BACKEND_PORT}" >&2
  print_recent_logs 60
  exit 1
fi

log_info "starting rag backend"
start_rag_service
if ! wait_for_port "${OPENAVATAR_RAG_PORT}" 30 1; then
  echo "rag backend failed to start on port ${OPENAVATAR_RAG_PORT}" >&2
  print_recent_logs 60
  exit 1
fi

log_info "starting rtc with ${RTC_CONFIG}"
OPENAVATAR_SKIP_SUMMARY=1 bash "${SCRIPT_DIR}/start-rtc.sh" "${RTC_CONFIG}"

print_service_summary

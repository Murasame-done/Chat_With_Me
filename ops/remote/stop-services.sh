#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/common.sh"

WITH_REDIS="${1:-}"

log_info "stopping rtc/backend/turn"
stop_all_services

wait_for_port_gone "${OPENAVATAR_RTC_PORT}" 20 1 || true
wait_for_port_gone "${OPENAVATAR_BACKEND_PORT}" 20 1 || true
wait_for_port_gone "${OPENAVATAR_RAG_PORT}" 20 1 || true
wait_for_port_gone "${OPENAVATAR_TURN_PORT}" 20 1 || true

if [[ "${WITH_REDIS}" == "--with-redis" ]]; then
  log_info "stopping redis"
  redis-cli -h "${OPENAVATAR_REDIS_HOST}" -p "${OPENAVATAR_REDIS_PORT}" shutdown nosave >/dev/null 2>&1 || true
  pkill -f "redis-server.*${OPENAVATAR_REDIS_PORT}" || true
fi

print_service_summary

#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/common.sh"

RTC_CONFIG="$(resolve_rtc_config "${1:-${OPENAVATAR_DEFAULT_RTC_CONFIG}}")"

if [[ ! -f "${RTC_CONFIG}" ]]; then
  echo "Config file not found: ${RTC_CONFIG}" >&2
  exit 1
fi

log_info "ensuring turn server"
ensure_turn_server

log_info "restarting rtc with ${RTC_CONFIG}"
stop_rtc_service
start_rtc_service "${RTC_CONFIG}"

if ! wait_for_port "${OPENAVATAR_RTC_PORT}" 20 1; then
  echo "RTC service failed to start with config: ${RTC_CONFIG}" >&2
  tail -n 80 "${OPENAVATAR_RTC_LOG}" | tr -d '\000' || true
  exit 1
fi

if [[ "${OPENAVATAR_SKIP_SUMMARY:-0}" != "1" ]]; then
  print_service_summary
fi

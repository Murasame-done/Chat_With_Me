#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/common.sh"

echo "chat_root=${OPENAVATAR_CHAT_ROOT}"
echo "oac_root=${OPENAVATAR_OAC_ROOT}"
echo "rag_root=${OPENAVATAR_RAG_ROOT}"
echo "ops_root=${OPENAVATAR_REMOTE_OPS_ROOT}"
echo "default_rtc_config=${OPENAVATAR_DEFAULT_RTC_CONFIG}"
echo "chat_python=${OPENAVATAR_CHAT_PYTHON}"

print_service_summary

echo "--- processes ---"
process_rows="$(pgrep -af 'uvicorn backend.main:app|uvicorn backend.app.main:app|src/demo.py --config|turnserver' || true)"
if [[ -n "${process_rows}" ]]; then
  printf '%s\n' "${process_rows}"
else
  echo "(none)"
fi

echo "--- root scripts ---"
for file in \
  "${OPENAVATAR_CHAT_ROOT}/restart_openavatar_services.sh" \
  "${OPENAVATAR_CHAT_ROOT}/start_openavatar_rtc_8282.sh" \
  "${OPENAVATAR_CHAT_ROOT}/setup_lam_export_remote.sh" \
  "${OPENAVATAR_CHAT_ROOT}/stop_openavatar_services.sh" \
  "${OPENAVATAR_CHAT_ROOT}/status_openavatar_services.sh" \
  "${OPENAVATAR_CHAT_ROOT}/tail_openavatar_logs.sh"; do
  if [[ -f "${file}" ]]; then
    ls -l "${file}"
  fi
done

echo "--- ops scripts ---"
if [[ -d "${OPENAVATAR_REMOTE_OPS_ROOT}" ]]; then
  find "${OPENAVATAR_REMOTE_OPS_ROOT}" -maxdepth 2 -type f | sort
fi

print_recent_logs "${OPENAVATAR_STATUS_TAIL_LINES}"

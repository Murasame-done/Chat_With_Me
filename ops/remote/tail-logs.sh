#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/common.sh"

TAIL_LINES="${1:-${OPENAVATAR_STATUS_TAIL_LINES}}"
FOLLOW_MODE="${2:-}"
LOG_FILES=()

for file in "${OPENAVATAR_BACKEND_LOG}" "${OPENAVATAR_RAG_LOG}" "${OPENAVATAR_RTC_LOG}" "${OPENAVATAR_TURN_LOG}"; do
  if [[ -f "${file}" ]]; then
    LOG_FILES+=("${file}")
  fi
done

if [[ "${#LOG_FILES[@]}" -eq 0 ]]; then
  echo "No log files found under ${OPENAVATAR_LOG_DIR}" >&2
  exit 0
fi

if [[ "${FOLLOW_MODE}" == "--follow" ]]; then
  exec tail -n "${TAIL_LINES}" -F "${LOG_FILES[@]}"
fi

for file in "${LOG_FILES[@]}"; do
  echo "### ${file}"
  tail -n "${TAIL_LINES}" "${file}" | tr -d '\000' || true
done

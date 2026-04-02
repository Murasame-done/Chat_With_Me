#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/common.sh"

ARCHIVE_ROOT="${OPENAVATAR_CHAT_ROOT}/archive"
ARCHIVE_PACKAGES_ROOT="${ARCHIVE_ROOT}/packages"
ARCHIVE_LOGS_ROOT="${ARCHIVE_ROOT}/logs"
TOOLS_ROOT="${OPENAVATAR_CHAT_ROOT}/tools"
DIAGNOSTICS_ROOT="${TOOLS_ROOT}/diagnostics"

mkdir -p \
  "${ARCHIVE_PACKAGES_ROOT}" \
  "${ARCHIVE_LOGS_ROOT}" \
  "${DIAGNOSTICS_ROOT}"

move_if_exists() {
  local source_path="$1"
  local target_dir="$2"
  local target_path

  if [[ ! -e "${source_path}" ]]; then
    return 0
  fi

  target_path="${target_dir}/$(basename "${source_path}")"
  if [[ "${source_path}" == "${target_path}" ]]; then
    return 0
  fi

  if [[ -e "${target_path}" ]]; then
    log_info "skip existing target ${target_path}"
    return 0
  fi

  mv "${source_path}" "${target_path}"
  log_info "moved $(basename "${source_path}") -> ${target_dir}"
}

log_info "organizing remote chat root: ${OPENAVATAR_CHAT_ROOT}"

# Keep current runtime entrypoints and large dependency directories in place.
# Only move legacy root-level diagnostics, old packages, and stale one-off logs.
move_if_exists "${OPENAVATAR_CHAT_ROOT}/check_codeload_remote.sh" "${DIAGNOSTICS_ROOT}"
move_if_exists "${OPENAVATAR_CHAT_ROOT}/check_lam_imports_remote.py" "${DIAGNOSTICS_ROOT}"
move_if_exists "${OPENAVATAR_CHAT_ROOT}/check_source_urls_remote.sh" "${DIAGNOSTICS_ROOT}"
move_if_exists "${OPENAVATAR_CHAT_ROOT}/patch_remote_turn_config.py" "${DIAGNOSTICS_ROOT}"
move_if_exists "${OPENAVATAR_CHAT_ROOT}/digital_human_rag_sync_20260328.tar" "${ARCHIVE_PACKAGES_ROOT}"
move_if_exists "${OPENAVATAR_CHAT_ROOT}/openavatar-demo.log" "${ARCHIVE_LOGS_ROOT}"

echo "--- remaining root entries ---"
find "${OPENAVATAR_CHAT_ROOT}" -maxdepth 1 -mindepth 1 | sort

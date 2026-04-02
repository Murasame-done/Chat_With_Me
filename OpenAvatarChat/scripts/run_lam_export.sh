#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAM_ROOT="${LAM_EXPORT_LAM_ROOT:-/root/autodl-tmp/chat/LAM_ref}"
if [[ -n "${LAM_EXPORT_PYTHON:-}" ]]; then
  PYTHON_BIN="${LAM_EXPORT_PYTHON}"
elif [[ -x "/root/miniconda3/envs/lam-export/bin/python" ]]; then
  PYTHON_BIN="/root/miniconda3/envs/lam-export/bin/python"
else
  PYTHON_BIN="/root/miniconda3/envs/chat/bin/python"
fi
PYTHON_BIN_DIR="$(cd "$(dirname "${PYTHON_BIN}")" && pwd)"
PYTHON_VERSION="$("${PYTHON_BIN}" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
BLENDER_PATH="${LAM_EXPORT_BLENDER_PATH:-/root/autodl-tmp/chat/software/blender-4.0.2-linux-x64/blender}"
INFER_CONFIG="${LAM_EXPORT_INFER_CONFIG:-${LAM_ROOT}/configs/inference/lam-20k-8gpu.yaml}"
MODEL_NAME="${LAM_EXPORT_MODEL_NAME:-${LAM_ROOT}/model_zoo/lam_models/releases/lam/lam-20k/step_045500}"
MOTION_DIR="${LAM_EXPORT_MOTION_DIR:-${LAM_ROOT}/assets/sample_motion/export/Taylor_Swift/flame_param}"
TEMPLATE_FBX="${LAM_EXPORT_TEMPLATE_FBX:-${LAM_ROOT}/assets/sample_oac/template_file.fbx}"
ANIMATION_GLB="${LAM_EXPORT_ANIMATION_GLB:-${LAM_ROOT}/assets/sample_oac/animation.glb}"
MOTION_VIDEO_READ_FPS="${LAM_EXPORT_MOTION_VIDEO_READ_FPS:-30}"
PYTHON_LIB_DIR="$(cd "$(dirname "${PYTHON_BIN}")/../lib" && pwd)"
TORCH_LIB_DIR="$(cd "$(dirname "${PYTHON_BIN}")/../lib/python${PYTHON_VERSION}/site-packages/torch/lib" && pwd)"
ITT_SO_PATH="${LAM_EXPORT_ITT_SO_PATH:-${PYTHON_LIB_DIR}/libittnotify.so}"

export PATH="${PYTHON_BIN_DIR}:${PATH}"

if [[ -f "${ITT_SO_PATH}" ]]; then
  export LD_PRELOAD="${ITT_SO_PATH}${LD_PRELOAD:+:${LD_PRELOAD}}"
  export LD_LIBRARY_PATH="${TORCH_LIB_DIR}:${PYTHON_LIB_DIR}${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"
fi

if [[ -d "${MOTION_DIR}/flame_param" && -f "${MOTION_DIR}/transforms.json" ]]; then
  MOTION_DIR="${MOTION_DIR}/flame_param"
fi

exec "${PYTHON_BIN}" "${SCRIPT_DIR}/lam_export_from_image.py" \
  --lam-root "${LAM_ROOT}" \
  --blender-path "${BLENDER_PATH}" \
  --infer-config "${INFER_CONFIG}" \
  --model-name "${MODEL_NAME}" \
  --motion-dir "${MOTION_DIR}" \
  --template-fbx "${TEMPLATE_FBX}" \
  --animation-glb "${ANIMATION_GLB}" \
  --motion-video-read-fps "${MOTION_VIDEO_READ_FPS}" \
  "$@"

#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/common.sh"
LAM_ROOT="${OPENAVATAR_CHAT_ROOT}/LAM_ref"
CONDA_BIN="/root/miniconda3/bin/conda"
LAM_ENV="${LAM_EXPORT_ENV:-lam-export}"
LAM_PY="/root/miniconda3/envs/${LAM_ENV}/bin/python"
LAM_PIP="/root/miniconda3/envs/${LAM_ENV}/bin/pip"
MODELSCOPE_BIN="/root/miniconda3/envs/${LAM_ENV}/bin/modelscope"
LAM_LIB_DIR="/root/miniconda3/envs/${LAM_ENV}/lib"
SOFTWARE_ROOT="${OPENAVATAR_CHAT_ROOT}/software"
BLENDER_DIR="${SOFTWARE_ROOT}/blender-4.0.2-linux-x64"
BLENDER_BIN="${BLENDER_DIR}/blender"
WHEEL_DIR="${OPENAVATAR_CHAT_ROOT}/lam_wheels"
FBX_WHEEL_URL="${LAM_EXPORT_FBX_WHEEL_URL:-https://virutalbuy-public.oss-cn-hangzhou.aliyuncs.com/share/aigc3d/data/LAM/fbx-2020.3.4-cp310-cp310-manylinux1_x86_64.whl}"
FBX_WHEEL_PATH="${WHEEL_DIR}/$(basename "${FBX_WHEEL_URL}")"
DEFAULT_MOTION_NAME="${LAM_EXPORT_DEFAULT_MOTION_NAME:-Taylor_Swift}"
DEFAULT_MOTION_DIR="${LAM_ROOT}/assets/sample_motion/export/${DEFAULT_MOTION_NAME}/flame_param"

TORCH_VERSION="${LAM_EXPORT_TORCH_VERSION:-2.4.0}"
TORCHVISION_VERSION="${LAM_EXPORT_TORCHVISION_VERSION:-0.19.0}"
TORCHAUDIO_VERSION="${LAM_EXPORT_TORCHAUDIO_VERSION:-2.4.0}"
PYTORCH_CUDA_VERSION="${LAM_EXPORT_PYTORCH_CUDA_VERSION:-12.1}"
PYTHON_VERSION="${LAM_EXPORT_PYTHON_VERSION:-3.10}"

mkdir -p "${OPENAVATAR_LOG_DIR}" "${SOFTWARE_ROOT}" "${WHEEL_DIR}"

export DEBIAN_FRONTEND=noninteractive
apt-get update -y || true
apt-get install -y assimp-utils libice6 libsm6 libglib2.0-0 || true

require_file() {
  local path="$1"
  if [[ ! -f "${path}" ]]; then
    echo "Required file missing: ${path}" >&2
    exit 1
  fi
}

ensure_ittnotify_so() {
  local static_lib="${LAM_LIB_DIR}/libittnotify.a"
  local shared_lib="${LAM_LIB_DIR}/libittnotify.so"
  if [[ -f "${shared_lib}" ]]; then
    return
  fi
  if [[ -f "${static_lib}" ]]; then
    gcc -shared -o "${shared_lib}" \
      -Wl,--whole-archive "${static_lib}" -Wl,--no-whole-archive \
      -ldl -lpthread
  fi
}

resolve_motion_dir() {
  if [[ -d "${DEFAULT_MOTION_DIR}" ]]; then
    printf '%s\n' "${DEFAULT_MOTION_DIR}"
    return
  fi

  local first_dir
  first_dir="$(find "${LAM_ROOT}/assets/sample_motion/export" -mindepth 1 -maxdepth 1 -type d | sort | head -n 1 || true)"
  if [[ -n "${first_dir}" && -d "${first_dir}/flame_param" ]]; then
    printf '%s\n' "${first_dir}/flame_param"
    return
  fi

  return 1
}

if [[ ! -d "${LAM_ROOT}" ]]; then
  git clone --depth 1 https://github.com/aigc3d/LAM.git "${LAM_ROOT}"
fi

if "${CONDA_BIN}" env list | awk 'NR > 2 {print $1}' | grep -qx "${LAM_ENV}"; then
  "${CONDA_BIN}" remove -y -n "${LAM_ENV}" --all
fi
"${CONDA_BIN}" create -y -n "${LAM_ENV}" python="${PYTHON_VERSION}"

require_file "${WHEEL_DIR}/diff_gaussian_rasterization-0.0.0-cp310-cp310-linux_x86_64.whl"
require_file "${WHEEL_DIR}/simple_knn-0.0.0-cp310-cp310-linux_x86_64.whl"
require_file "${WHEEL_DIR}/nvdiffrast-0.3.3-cp310-cp310-linux_x86_64.whl"
require_file "${WHEEL_DIR}/pytorch3d-0.7.8-cp310-cp310-linux_x86_64.whl"
if [[ ! -f "${FBX_WHEEL_PATH}" ]]; then
  wget -nv "${FBX_WHEEL_URL}" -O "${FBX_WHEEL_PATH}"
fi
require_file "${FBX_WHEEL_PATH}"

"${LAM_PIP}" install --upgrade pip "setuptools<82" wheel
"${LAM_PIP}" install --no-cache-dir "${FBX_WHEEL_PATH}"
"${CONDA_BIN}" install -y -n "${LAM_ENV}" \
  "pytorch==${TORCH_VERSION}" \
  "torchvision==${TORCHVISION_VERSION}" \
  "torchaudio==${TORCHAUDIO_VERSION}" \
  "pytorch-cuda=${PYTORCH_CUDA_VERSION}" \
  -c pytorch \
  -c nvidia
"${CONDA_BIN}" install -y -n "${LAM_ENV}" -c conda-forge ittapi
"${CONDA_BIN}" clean -a -y || true

"${LAM_PIP}" install --no-cache-dir \
  accelerate \
  Cython \
  einops \
  face-detection-tflite==0.6.0 \
  huggingface_hub==0.23.2 \
  imageio \
  jaxtyping \
  jax==0.4.30 \
  jaxlib==0.4.30 \
  loguru \
  modelscope \
  ninja \
  numpy==1.23.0 \
  omegaconf==2.3.0 \
  opencv_python_headless==4.11.0.86 \
  pillow \
  plyfile \
  pymcubes==0.1.6 \
  safetensors \
  scikit-image==0.20.0 \
  scipy==1.10.1 \
  tensorflow==2.12.0 \
  trimesh==4.4.9 \
  transformers==4.41.2 \
  tyro \
  typeguard
rm -rf /root/.cache/pip || true

"${LAM_PIP}" install --no-cache-dir \
  "${WHEEL_DIR}/diff_gaussian_rasterization-0.0.0-cp310-cp310-linux_x86_64.whl" \
  "${WHEEL_DIR}/simple_knn-0.0.0-cp310-cp310-linux_x86_64.whl" \
  "${WHEEL_DIR}/nvdiffrast-0.3.3-cp310-cp310-linux_x86_64.whl" \
  "${WHEEL_DIR}/pytorch3d-0.7.8-cp310-cp310-linux_x86_64.whl"
rm -rf /root/.cache/pip || true

ensure_ittnotify_so
if [[ -f "${LAM_LIB_DIR}/libittnotify.so" ]]; then
  export LD_PRELOAD="${LAM_LIB_DIR}/libittnotify.so${LD_PRELOAD:+:${LD_PRELOAD}}"
  export LD_LIBRARY_PATH="${LAM_LIB_DIR}${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"
fi

cd "${LAM_ROOT}/external/landmark_detection/FaceBoxesV2/utils"
"${LAM_PY}" build.py build_ext --inplace
cd "${LAM_ROOT}"

if ! resolve_motion_dir >/dev/null 2>&1; then
  rm -rf "${LAM_ROOT}/tmp"
  mkdir -p "${LAM_ROOT}/tmp"
  "${MODELSCOPE_BIN}" download --model "Damo_XR_Lab/LAM-assets" --local_dir "${LAM_ROOT}/tmp/"
  tar -xf "${LAM_ROOT}/tmp/LAM_assets.tar" -C "${LAM_ROOT}"
  tar -xf "${LAM_ROOT}/tmp/thirdparty_models.tar" -C "${LAM_ROOT}"
  rm -rf "${LAM_ROOT}/tmp"
fi

if [[ ! -f "${LAM_ROOT}/model_zoo/lam_models/releases/lam/lam-20k/step_045500/model.safetensors" ]]; then
  rm -rf "${LAM_ROOT}/tmp_model"
  mkdir -p "${LAM_ROOT}/model_zoo/lam_models/releases/lam/lam-20k/step_045500"
  "${MODELSCOPE_BIN}" download \
    --model "Damo_XR_Lab/LAM-20K" \
    --local_dir "${LAM_ROOT}/model_zoo/lam_models/releases/lam/lam-20k/step_045500/"
fi

if [[ ! -f "${LAM_ROOT}/assets/sample_oac/template_file.fbx" ]]; then
  wget -nv -nc \
    https://virutalbuy-public.oss-cn-hangzhou.aliyuncs.com/share/aigc3d/data/LAM/sample_oac.tar \
    -O "${LAM_ROOT}/sample_oac.tar"
  mkdir -p "${LAM_ROOT}/assets"
  tar -xf "${LAM_ROOT}/sample_oac.tar" -C "${LAM_ROOT}/assets/"
  rm -f "${LAM_ROOT}/sample_oac.tar"
fi

if [[ ! -x "${BLENDER_BIN}" ]]; then
  wget -nv -nc \
    https://download.blender.org/release/Blender4.0/blender-4.0.2-linux-x64.tar.xz \
    -O "${SOFTWARE_ROOT}/blender-4.0.2-linux-x64.tar.xz"
  tar -xf "${SOFTWARE_ROOT}/blender-4.0.2-linux-x64.tar.xz" -C "${SOFTWARE_ROOT}"
fi

cd "${LAM_ROOT}"
"${LAM_PY}" - <<'PY'
import torch
print("torch", torch.__version__)
print("cuda", torch.version.cuda)
from tools.flame_tracking_single_image import FlameTrackingSingleImage
from lam.runners.infer.head_utils import prepare_motion_seqs, preprocess_image
print("lam_imports_ok")
PY

cd "${OPENAVATAR_OAC_ROOT}"
"${LAM_PY}" scripts/lam_export_from_image.py --help >/dev/null

echo "LAM export environment is ready."

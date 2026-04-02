import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from funasr import AutoModel


MODEL_ID = "FunAudioLLM/Fun-ASR-Nano-2512"
DEFAULT_FUNASR_REPO = "https://github.com/FunAudioLLM/Fun-ASR.git"


def find_existing_path(candidates):
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser().resolve()
        if path.exists():
            return path
    return None


def resolve_model_path(user_value: str | None) -> Path | str:
    repo_root = Path(__file__).resolve().parents[1]
    candidates = [
        user_value,
        os.environ.get("FUNASR_MODEL_DIR"),
        repo_root / "models" / "Fun-ASR-Nano-2512",
        Path.home()
        / ".cache"
        / "modelscope"
        / "hub"
        / "models"
        / "FunAudioLLM"
        / "Fun-ASR-Nano-2512",
    ]
    path = find_existing_path(candidates)
    return path if path else MODEL_ID


def ensure_funasr_repo(user_value: str | None, auto_clone: bool) -> Path:
    repo_root = Path(__file__).resolve().parents[1]
    target = find_existing_path(
        [
            user_value,
            os.environ.get("FUNASR_REPO_DIR"),
            repo_root / "models" / "Fun-ASR",
            repo_root / "non_pytest_tests" / ".funasr_remote" / "Fun-ASR",
        ]
    )

    if target is not None and (target / "model.py").exists():
        return target

    target = repo_root / "models" / "Fun-ASR"
    model_py = target / "model.py"
    if model_py.exists():
        return target

    if not auto_clone:
        raise FileNotFoundError(
            "找不到 Fun-ASR 官方代码仓库。请用 --funasr-repo 指定一个包含 model.py 的 Fun-ASR 目录，"
            "或者去掉 --no-auto-clone 让脚本自动拉取。"
        )

    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"📦 未找到本地 Fun-ASR 代码，正在拉取到: {target}")
    git_exe = shutil.which("git") or next(
        (
            str(path)
            for path in [
                Path("C:/Program Files/Git/cmd/git.exe"),
                Path("C:/Program Files/Git/bin/git.exe"),
                Path.home() / "AppData/Local/Programs/Git/cmd/git.exe",
            ]
            if path.exists()
        ),
        None,
    )
    if git_exe is None:
        raise FileNotFoundError("找不到 git，可手动安装 Git 或先执行 git clone 后再传 --funasr-repo。")
    subprocess.run(
        [git_exe, "clone", "--depth", "1", DEFAULT_FUNASR_REPO, str(target)],
        check=True,
    )

    if not model_py.exists():
        raise FileNotFoundError(f"已拉取仓库，但仍未找到 remote code: {model_py}")

    return target


def build_model(args):
    model_source = resolve_model_path(args.model_dir)
    repo_dir = ensure_funasr_repo(args.funasr_repo, auto_clone=not args.no_auto_clone)
    remote_code = repo_dir / "model.py"
    remote_code_arg = remote_code.as_posix()

    print("🚀 正在启动模型...")
    print(f"   - 模型来源: {model_source}")
    print(f"   - remote_code: {remote_code}")
    print(f"   - 设备: {args.device}")

    model_kwargs = dict(
        model=str(model_source),
        trust_remote_code=True,
        remote_code=remote_code_arg,
        device=args.device,
        disable_update=True,
        hub="ms",
    )
    if args.use_vad:
        model_kwargs["vad_model"] = "fsmn-vad"
        model_kwargs["vad_kwargs"] = {"max_single_segment_time": 30000}

    return AutoModel(**model_kwargs)


def load_audio_tensor(wav_path: Path, target_sr: int = 16000) -> torch.Tensor:
    audio, sample_rate = sf.read(str(wav_path), dtype="float32", always_2d=False)
    if isinstance(audio, np.ndarray) and audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sample_rate != target_sr:
        audio = librosa.resample(np.asarray(audio), orig_sr=sample_rate, target_sr=target_sr)
    audio = np.asarray(audio, dtype=np.float32)
    return torch.from_numpy(audio)


def main():
    parser = argparse.ArgumentParser(description="FunASR Nano 快速测试")
    parser.add_argument("wav_path", type=str, help="音频文件路径")
    parser.add_argument("--device", type=str, default="cuda:0", help="cuda:0 或 cpu")
    parser.add_argument(
        "--model-dir",
        type=str,
        default=None,
        help="本地模型目录；不传时会优先检查项目 models/ 和 ModelScope 默认缓存。",
    )
    parser.add_argument(
        "--funasr-repo",
        type=str,
        default=None,
        help="Fun-ASR 官方仓库目录，目录里需要包含 model.py / ctc.py / tools/。",
    )
    parser.add_argument(
        "--no-auto-clone",
        action="store_true",
        help="不自动 git clone Fun-ASR 官方仓库。",
    )
    parser.add_argument(
        "--use-vad",
        action="store_true",
        help="启用 fsmn-vad 分段。当前 funasr 1.3.1 搭配 Fun-ASR-Nano 可能触发库内部 KeyError。",
    )
    args = parser.parse_args()

    wav_path = Path(args.wav_path).expanduser().resolve()
    if not wav_path.exists():
        print(f"❌ 找不到文件: {wav_path}")
        return 1

    try:
        model = build_model(args)
        audio_tensor = load_audio_tensor(wav_path)

        print(f"🎙️ 正在识别: {wav_path}")
        res = model.generate(
            input=[audio_tensor],
            cache={},
            batch_size=1,
            itn=True,
            language="中文",
        )

        if res:
            print("\n" + "=" * 10 + " 识别结果 " + "=" * 10)
            print(res[0]["text"])
            print("=" * 30)
        else:
            print("⚠️ 未识别到有效文字。")
        return 0

    except subprocess.CalledProcessError as exc:
        print(f"💥 拉取 Fun-ASR 官方仓库失败: {exc}")
        print("💡 提示：可以先手动执行 git clone，再用 --funasr-repo 指向那个目录。")
        return 1
    except Exception as exc:
        print(f"💥 运行出错: {exc}")
        print(
            "\n💡 提示：如果依然失败，优先检查 1) 当前环境里 funasr/torch/transformers 是否完整，"
            "2) --funasr-repo 指向的目录是否真的是 Fun-ASR 官方仓库根目录。"
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

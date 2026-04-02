#!/usr/bin/env python3
from __future__ import annotations

import argparse
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


LOGGER = logging.getLogger("lam_export")


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def require_file(path: Path, label: str) -> Path:
    if not path.is_file():
        raise FileNotFoundError(f"{label} not found: {path}")
    return path.resolve()


def prepend_sys_path(path: Path) -> None:
    path_str = str(path.resolve())
    if path_str in sys.path:
        sys.path.remove(path_str)
    sys.path.insert(0, path_str)


def prepare_torch_extension_imports() -> None:
    import torch.utils.cpp_extension

    for plugin_name in ("nvdiffrast_plugin", "nvdiffrast_plugin_gl"):
        build_dir = Path(torch.utils.cpp_extension._get_build_directory(plugin_name, verbose=False)).resolve()
        build_dir.mkdir(parents=True, exist_ok=True)
        prepend_sys_path(build_dir)
        LOGGER.info("Prepared torch extension import path for %s: %s", plugin_name, build_dir)


def resolve_motion_dir(path: Path) -> tuple[Path, str]:
    motion_root = path.resolve()
    if not motion_root.is_dir():
        raise FileNotFoundError(f"LAM motion directory not found: {motion_root}")

    flame_param_dir = motion_root / "flame_param"
    transforms_json = motion_root / "transforms.json"
    if flame_param_dir.is_dir() and transforms_json.is_file():
        return flame_param_dir.resolve(), motion_root.name

    if motion_root.name == "flame_param" and (motion_root.parent / "transforms.json").is_file():
        return motion_root, motion_root.parent.name

    raise FileNotFoundError(
        "LAM motion directory must be a flame_param directory or a motion export directory containing "
        f"transforms.json and flame_param/: {motion_root}"
    )


def load_cfg(infer_config: Path, model_name: Path, motion_video_read_fps: int):
    from omegaconf import OmegaConf

    cfg = OmegaConf.load(str(infer_config))
    cfg.model_name = str(model_name.resolve())
    cfg.source_size = int(cfg.dataset.source_image_res)
    cfg.render_size = int(cfg.dataset.render_image.high)
    cfg.motion_video_read_fps = int(motion_video_read_fps)
    cfg.render_fps = int(getattr(cfg, "render_fps", 30))
    cfg.logger = str(getattr(cfg, "logger", "INFO"))
    return cfg


def build_model(cfg):
    import torch
    from lam.models import ModelLAM
    from safetensors.torch import load_file

    model = ModelLAM(**cfg.model)
    resume = require_file(Path(cfg.model_name) / "model.safetensors", "LAM model")
    LOGGER.info("Loading LAM weights from %s", resume)

    if resume.suffix == ".safetensors":
        ckpt = load_file(str(resume), device="cpu")
    else:
        ckpt = torch.load(str(resume), map_location="cpu")

    state_dict = model.state_dict()
    for key, value in ckpt.items():
        if key in state_dict and state_dict[key].shape == value.shape:
            state_dict[key].copy_(value)

    model.eval()
    return model


def update_flame_shape(input_mesh: Path, output_ascii_fbx: Path, template_fbx: Path) -> None:
    import numpy as np
    import trimesh

    mesh = trimesh.load(str(input_mesh))
    bs_verts = np.array(mesh.vertices).flatten()
    vertex_values = [f"{value:.6f}" for value in bs_verts]
    vertex_value_count = len(vertex_values)

    template_lines = template_fbx.read_text(encoding="utf-8").splitlines(keepends=True)
    output_lines = []
    vertex_section = False
    vertex_header = "Vertices: *60054 {"

    for line in template_lines:
        if vertex_header in line:
            vertex_section = True
            output_lines.append(line.replace("*60054", f"*{vertex_value_count}", 1))
            chunk_size = 96
            for start in range(0, vertex_value_count, chunk_size):
                chunk = ",".join(vertex_values[start:start + chunk_size])
                if start + chunk_size < vertex_value_count:
                    chunk += ","
                prefix = "\t\t\ta: " if start == 0 else "\t\t\t"
                output_lines.append(f"{prefix}{chunk}\n")
            continue

        if vertex_section:
            if "}" in line:
                vertex_section = False
                output_lines.append(line)
            continue

        output_lines.append(line)

    output_ascii_fbx.write_text("".join(output_lines), encoding="utf-8")


def run_blender(blender_exec: Path, python_script: Path, script_args: list[Path], cwd: Path) -> None:
    command = [
        str(blender_exec),
        "--background",
        "--python",
        str(python_script),
        "--",
        *[str(item) for item in script_args],
    ]
    result = subprocess.run(command, cwd=str(cwd), capture_output=True, text=True)
    if result.returncode != 0:
        error_text = (result.stderr or result.stdout or "blender failed").strip()
        raise RuntimeError(error_text[-2000:])


def convert_ascii_to_binary_fbx(input_ascii_fbx: Path, output_binary_fbx: Path) -> None:
    try:
        import fbx
    except ImportError as exc:
        raise RuntimeError("Python FBX SDK is required for LAM skin export; install package 'fbx' in the export environment") from exc

    manager = fbx.FbxManager.Create()
    ios = fbx.FbxIOSettings.Create(manager, fbx.IOSROOT)
    manager.SetIOSettings(ios)

    scene = importer = exporter = None
    try:
        scene = fbx.FbxScene.Create(manager, "LamExportScene")
        importer = fbx.FbxImporter.Create(manager, "")
        if not importer.Initialize(str(input_ascii_fbx), -1, manager.GetIOSettings()):
            raise RuntimeError(f"FBX import failed: {importer.GetStatus().GetErrorString()}")
        importer.Import(scene)

        exporter = fbx.FbxExporter.Create(manager, "")
        if not exporter.Initialize(str(output_binary_fbx), 0, manager.GetIOSettings()):
            raise RuntimeError(f"FBX export failed: {exporter.GetStatus().GetErrorString()}")
        exporter.Export(scene)
    finally:
        if scene is not None:
            scene.Destroy()
        if importer is not None:
            importer.Destroy()
        if exporter is not None:
            exporter.Destroy()
        manager.Destroy()

    if not output_binary_fbx.is_file():
        raise RuntimeError("FBX binary conversion did not produce an output file")


def run_blender_fbx_to_glb(input_fbx: Path, output_glb: Path, blender_exec: Path, lam_root: Path, cwd: Path) -> None:
    converter_script = require_file(lam_root / "tools" / "convertFBX2GLB.py", "Blender FBX-to-GLB converter")
    run_blender(blender_exec, converter_script, [input_fbx, output_glb], cwd)


def generate_glb(input_mesh: Path, template_fbx: Path, output_glb: Path, blender_exec: Path, lam_root: Path, work_dir: Path) -> None:
    ascii_fbx = work_dir / "temp_ascii.fbx"
    binary_fbx = work_dir / "temp_binary.fbx"
    vertex_order_script = require_file(lam_root / "tools" / "generateVertexIndices.py", "Blender vertex-order script")

    update_flame_shape(input_mesh, ascii_fbx, template_fbx)
    convert_ascii_to_binary_fbx(ascii_fbx, binary_fbx)
    run_blender_fbx_to_glb(binary_fbx, output_glb, blender_exec, lam_root, work_dir)
    run_blender(blender_exec, vertex_order_script, [input_mesh, output_glb.parent / "vertex_order.json"], work_dir)


def package_directory(source_dir: Path, asset_zip: Path) -> None:
    temp_zip = asset_zip.with_suffix(f"{asset_zip.suffix}.tmp")
    if asset_zip.exists():
        asset_zip.unlink()
    if temp_zip.exists():
        temp_zip.unlink()
    asset_zip.parent.mkdir(parents=True, exist_ok=True)
    root_name = source_dir.name
    try:
        with zipfile.ZipFile(temp_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(f"{root_name}/", "")
            for file_path in sorted(source_dir.rglob("*")):
                if not file_path.is_file() or file_path.name in {asset_zip.name, temp_zip.name}:
                    continue
                arcname = Path(root_name) / file_path.relative_to(source_dir)
                archive.write(file_path, arcname=str(arcname).replace("\\", "/"))
        os.replace(temp_zip, asset_zip)
    except Exception:
        if temp_zip.exists():
            temp_zip.unlink()
        raise


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export a single-image LAM avatar as an OpenAvatarChat asset zip.")
    parser.add_argument("--lam-root", required=True)
    parser.add_argument("--source-image", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--asset-zip", required=True)
    parser.add_argument("--asset-id", required=True)
    parser.add_argument("--blender-path", required=True)
    parser.add_argument("--infer-config", required=True)
    parser.add_argument("--model-name", required=True)
    parser.add_argument("--motion-dir", required=True)
    parser.add_argument("--template-fbx", required=True)
    parser.add_argument("--animation-glb", required=True)
    parser.add_argument("--motion-video-read-fps", type=int, default=30)
    return parser.parse_args()


def main() -> int:
    configure_logging()
    args = parse_args()
    asset_id = args.asset_id.strip()

    lam_root = Path(args.lam_root.strip()).resolve()
    source_image = require_file(Path(args.source_image.strip()), "Source image")
    output_dir = Path(args.output_dir.strip()).resolve()
    asset_zip = Path(args.asset_zip.strip()).resolve()
    blender_path = require_file(Path(args.blender_path.strip()), "Blender executable")
    infer_config = require_file(Path(args.infer_config.strip()), "LAM infer config")
    model_name = Path(args.model_name.strip()).resolve()
    motion_dir, motion_name = resolve_motion_dir(Path(args.motion_dir.strip()))
    template_fbx = require_file(Path(args.template_fbx.strip()), "LAM template FBX")
    animation_glb = require_file(Path(args.animation_glb.strip()), "LAM animation GLB")

    if not model_name.exists():
        raise FileNotFoundError(f"LAM model directory not found: {model_name}")

    os.environ.setdefault("NUMBA_THREADING_LAYER", "omp")
    prepend_sys_path(lam_root)

    original_cwd = Path.cwd()
    work_root = Path(tempfile.mkdtemp(prefix=f"lam_export_{asset_id}_"))
    generated_dir = output_dir / asset_id

    try:
        os.chdir(lam_root)

        import torch
        from PIL import Image

        prepare_torch_extension_imports()

        from lam.runners.infer.head_utils import prepare_motion_seqs, preprocess_image
        from tools.flame_tracking_single_image import FlameTrackingSingleImage

        original_torch_load = torch.load

        def compatible_torch_load(*load_args, **load_kwargs):
            load_kwargs.setdefault("weights_only", False)
            return original_torch_load(*load_args, **load_kwargs)

        torch.load = compatible_torch_load

        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is required for LAM export")

        cfg = load_cfg(infer_config, model_name, args.motion_video_read_fps)
        model = build_model(cfg)
        model.to(device="cuda", dtype=torch.float32)
        model.eval()

        raw_image_path = work_root / "raw.png"
        with Image.open(source_image).convert("RGB") as image:
            image.save(raw_image_path)

        tracking_root = work_root / "tracking_output"
        tracking_args = argparse.Namespace(
            output_dir=str(tracking_root),
            config_name="alignment",
            blender_path=str(blender_path),
        )
        tracker = FlameTrackingSingleImage(
            output_dir=str(tracking_root),
            alignment_model_path=str(require_file(lam_root / "model_zoo" / "flame_tracking_models" / "68_keypoints_model.pkl", "68-keypoint model")),
            vgghead_model_path=str(require_file(lam_root / "model_zoo" / "flame_tracking_models" / "vgghead" / "vgg_heads_l.trcd", "VGG head model")),
            human_matting_path=str(require_file(lam_root / "model_zoo" / "flame_tracking_models" / "matting" / "stylematte_synth.pt", "Matting model")),
            facebox_model_path=str(require_file(lam_root / "model_zoo" / "flame_tracking_models" / "FaceBoxesV2.pth", "FaceBoxes model")),
            detect_iris_landmarks=False,
            args=tracking_args,
        )

        preprocess_code = tracker.preprocess(str(raw_image_path))
        if preprocess_code != 0:
            raise RuntimeError(f"LAM flame tracking preprocess failed with code {preprocess_code}")
        optimize_code = tracker.optimize()
        if optimize_code != 0:
            raise RuntimeError(f"LAM flame tracking optimize failed with code {optimize_code}")
        export_code, tracked_export_dir_raw = tracker.export()
        if export_code != 0:
            raise RuntimeError(f"LAM flame tracking export failed with code {export_code}")

        tracked_export_dir = Path(tracked_export_dir_raw).resolve()
        tracked_image_path = require_file(tracked_export_dir / "images" / "00000_00.png", "Tracked source image")
        tracked_mask_path = tracked_export_dir / "fg_masks" / "00000_00.png"
        mask_path = str(tracked_mask_path) if tracked_mask_path.is_file() else None

        image_tensor, _, _, shape_param = preprocess_image(
            str(tracked_image_path),
            mask_path=mask_path,
            intr=None,
            pad_ratio=0,
            bg_color=1.0,
            max_tgt_size=None,
            aspect_standard=1.0,
            enlarge_ratio=[1.0, 1.0],
            render_tgt_size=int(cfg.source_size),
            multiply=14,
            need_mask=True,
            get_shape_param=True,
        )

        motion_seq = prepare_motion_seqs(
            str(motion_dir),
            None,
            save_root=str(work_root),
            fps=int(cfg.motion_video_read_fps),
            bg_color=1.0,
            aspect_standard=1.0,
            enlarge_ratio=[1.0, 1.0],
            render_image_res=int(cfg.render_size),
            multiply=16,
            need_mask=False,
            vis_motion=False,
            shape_param=shape_param,
            test_sample=False,
            cross_id=False,
            src_driven=[asset_id, motion_name],
        )
        motion_seq["flame_params"]["betas"] = shape_param.unsqueeze(0)

        LOGGER.info("Running LAM inference for %s", asset_id)
        with torch.no_grad():
            result = model.infer_single_view(
                image_tensor.unsqueeze(0).to("cuda", torch.float32),
                None,
                None,
                render_c2ws=motion_seq["render_c2ws"].to("cuda"),
                render_intrs=motion_seq["render_intrs"].to("cuda"),
                render_bg_colors=motion_seq["render_bg_colors"].to("cuda"),
                flame_params={key: value.to("cuda") for key, value in motion_seq["flame_params"].items()},
            )

        if generated_dir.exists():
            shutil.rmtree(generated_dir)
        generated_dir.mkdir(parents=True, exist_ok=True)

        shaped_mesh_path = Path(
            model.renderer.flame_model.save_shaped_mesh(shape_param.unsqueeze(0).to("cuda"), fd=str(generated_dir))
        )
        result["cano_gs_lst"][0].save_ply(str(generated_dir / "offset.ply"), rgb2sh=False, offset2xyz=True)

        generate_glb(
            input_mesh=shaped_mesh_path,
            template_fbx=template_fbx,
            output_glb=generated_dir / "skin.glb",
            blender_exec=blender_path,
            lam_root=lam_root,
            work_dir=work_root,
        )
        shutil.copy2(animation_glb, generated_dir / "animation.glb")
        if shaped_mesh_path.exists():
            shaped_mesh_path.unlink()

        package_directory(generated_dir, asset_zip)
        LOGGER.info("LAM export finished: %s", asset_zip)
        return 0
    finally:
        os.chdir(original_cwd)
        shutil.rmtree(work_root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())

import json
import os
import shutil
import subprocess
import threading
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from loguru import logger

try:
    from ..models.avatar import LamAssetResponse
except ImportError:
    from models.avatar import LamAssetResponse


class LamAssetLibrary:
    READY_STATUSES = {"ready"}
    INITIALIZING_STATUSES = {"queued", "initializing", "running"}
    FAILED_STATUSES = {"failed", "error"}
    SUPPORTED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

    def __init__(self):
        self.project_root = Path(__file__).resolve().parents[2]
        self.asset_root = Path(os.getenv("LAM_ASSET_ROOT") or (self.project_root / "lam_assets"))
        self.generated_dir = self.asset_root / "generated"
        self.source_images_dir = self.asset_root / "source_images"
        self.sample_dir = Path(
            os.getenv("LAM_SAMPLE_ASSET_DIR")
            or (self.project_root / "src/handlers/client/h5_rendering_client/lam_samples")
        )
        self.generated_dir.mkdir(parents=True, exist_ok=True)
        self.source_images_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def list_assets(self) -> List[LamAssetResponse]:
        assets: List[LamAssetResponse] = []
        assets.extend(self._list_generated_assets())
        assets.extend(self._list_builtin_assets())
        assets.sort(key=self._sort_key, reverse=True)
        return assets

    def get_asset(self, asset_id: Optional[str]) -> Optional[LamAssetResponse]:
        if not asset_id:
            return None
        generated = self._load_generated_asset(asset_id)
        if generated:
            return generated
        builtin_path = self.sample_dir / f"{asset_id}.zip"
        if builtin_path.exists():
            return self._build_builtin_asset(builtin_path)
        return None

    def get_default_asset_id(self) -> Optional[str]:
        assets = self._list_builtin_assets()
        if not assets:
            return None
        return assets[0].id

    def is_ready(self, status: Optional[str]) -> bool:
        return (status or "").lower() in self.READY_STATUSES

    def is_initializing(self, status: Optional[str]) -> bool:
        return (status or "").lower() in self.INITIALIZING_STATUSES

    def upsert_generated_asset(self, asset_id: str, source_image_path: str, display_name: Optional[str] = None) -> LamAssetResponse:
        source_path = Path(source_image_path)
        if not source_path.exists() or not source_path.is_file():
            raise ValueError("LAM 自定义形象源图片不存在")
        suffix = source_path.suffix.lower()
        if suffix not in self.SUPPORTED_IMAGE_EXTS:
            raise ValueError("LAM 自定义形象仅支持 jpg/png/webp/bmp 图片")

        copied_image_path = self.source_images_dir / f"{asset_id}{suffix}"
        if source_path.resolve() != copied_image_path.resolve():
            shutil.copy2(source_path, copied_image_path)

        existing = self._load_generated_metadata(asset_id) or {}
        now = datetime.now().isoformat()
        asset_dir = self._asset_dir(asset_id)
        asset_dir.mkdir(parents=True, exist_ok=True)
        asset_zip = asset_dir / f"{asset_id}.zip"

        metadata = {
            "id": asset_id,
            "name": display_name or existing.get("name") or asset_id,
            "source_type": "generated",
            "status": "initializing",
            "asset_path": str(asset_zip.resolve()),
            "preview_image_url": self._build_source_image_url(copied_image_path),
            "source_image_url": self._build_source_image_url(copied_image_path),
            "source_image_path": str(copied_image_path.resolve()),
            "created_at": existing.get("created_at") or now,
            "updated_at": now,
            "error_message": None,
        }
        self._save_generated_metadata(asset_id, metadata)
        self._start_generation(asset_id)
        asset = self._load_generated_asset(asset_id)
        if not asset:
            raise ValueError("LAM 资产初始化失败")
        return asset

    def _sort_key(self, asset: LamAssetResponse):
        priority = 1 if asset.source_type == "generated" else 0
        timestamp = asset.updated_at or asset.created_at or ""
        return (priority, timestamp, asset.name)

    def _asset_dir(self, asset_id: str) -> Path:
        return self.generated_dir / asset_id

    def _metadata_path(self, asset_id: str) -> Path:
        return self._asset_dir(asset_id) / "metadata.json"

    def _build_source_image_url(self, image_path: Path) -> str:
        return f"/static/lam_source_images/{image_path.name}"

    def _load_generated_metadata(self, asset_id: str) -> Optional[Dict[str, Any]]:
        meta_path = self._metadata_path(asset_id)
        if not meta_path.exists():
            return None
        with meta_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _save_generated_metadata(self, asset_id: str, metadata: Dict[str, Any]) -> None:
        with self._lock:
            asset_dir = self._asset_dir(asset_id)
            asset_dir.mkdir(parents=True, exist_ok=True)
            with self._metadata_path(asset_id).open("w", encoding="utf-8") as file:
                json.dump(metadata, file, ensure_ascii=False, indent=2)

    def _list_generated_assets(self) -> List[LamAssetResponse]:
        assets: List[LamAssetResponse] = []
        for meta_file in self.generated_dir.glob("*/metadata.json"):
            try:
                with meta_file.open("r", encoding="utf-8") as file:
                    payload = json.load(file)
                assets.append(LamAssetResponse(**payload))
            except Exception as exc:
                logger.error(f"Failed to load LAM asset metadata {meta_file}: {exc}")
        return assets

    def _list_builtin_assets(self) -> List[LamAssetResponse]:
        assets: List[LamAssetResponse] = []
        if not self.sample_dir.exists():
            return assets
        for asset_path in sorted(self.sample_dir.glob("*.zip")):
            assets.append(self._build_builtin_asset(asset_path))
        return assets

    def _build_builtin_asset(self, asset_path: Path) -> LamAssetResponse:
        label = asset_path.stem.replace("_", " ").replace("-", " ").strip().title() or asset_path.stem
        return LamAssetResponse(
            id=asset_path.stem,
            name=label,
            source_type="builtin",
            status="ready",
            asset_path=str(asset_path.resolve()),
            preview_image_url=None,
            source_image_url=None,
            created_at=None,
            updated_at=None,
            error_message=None,
        )

    def _load_generated_asset(self, asset_id: str) -> Optional[LamAssetResponse]:
        payload = self._load_generated_metadata(asset_id)
        if not payload:
            return None
        return LamAssetResponse(**payload)

    def _start_generation(self, asset_id: str) -> None:
        thread = threading.Thread(target=self._run_generation, args=(asset_id,), daemon=True)
        thread.start()

    def _run_generation(self, asset_id: str) -> None:
        metadata = self._load_generated_metadata(asset_id)
        if not metadata:
            return

        asset_dir = self._asset_dir(asset_id)
        asset_zip = Path(metadata["asset_path"])
        source_image_path = metadata.get("source_image_path")
        command_template = os.getenv("LAM_EXPORT_COMMAND_TEMPLATE")
        fallback_asset = os.getenv("LAM_EXPORT_FALLBACK_SAMPLE")

        try:
            if asset_zip.exists():
                asset_zip.unlink()

            if command_template:
                command = command_template.format(
                    asset_id=asset_id,
                    output_dir=str(asset_dir.resolve()),
                    asset_zip=str(asset_zip.resolve()),
                    source_image=str(Path(source_image_path).resolve()),
                    project_root=str(self.project_root.resolve()),
                )
                logger.info(f"Running LAM export command for {asset_id}: {command}")
                result = subprocess.run(
                    command,
                    shell=True,
                    cwd=str(self.project_root.resolve()),
                    capture_output=True,
                    text=True,
                    timeout=int(os.getenv("LAM_EXPORT_TIMEOUT_SECONDS", "3600")),
                )
                if result.returncode != 0:
                    stderr = (result.stderr or result.stdout or "LAM export command failed").strip()
                    raise RuntimeError(stderr[-1000:])
            elif fallback_asset and Path(fallback_asset).exists():
                shutil.copy2(Path(fallback_asset), asset_zip)
            else:
                raise RuntimeError("LAM exporter not configured")

            if not asset_zip.exists():
                candidate_zips = [
                    path
                    for path in asset_dir.glob("*.zip")
                    if path.name != asset_zip.name and path.is_file()
                ]
                if candidate_zips:
                    shutil.copy2(candidate_zips[0], asset_zip)
                elif not self._package_output_directory(asset_dir, asset_zip, asset_id):
                    raise RuntimeError("LAM exporter did not produce a usable asset zip")

            metadata["status"] = "ready"
            metadata["updated_at"] = datetime.now().isoformat()
            metadata["error_message"] = None
            self._save_generated_metadata(asset_id, metadata)
        except Exception as exc:
            logger.error(f"LAM asset generation failed for {asset_id}: {exc}")
            if asset_zip.exists():
                asset_zip.unlink()
            metadata["status"] = "failed"
            metadata["updated_at"] = datetime.now().isoformat()
            metadata["error_message"] = str(exc)
            self._save_generated_metadata(asset_id, metadata)

    def _package_output_directory(self, asset_dir: Path, asset_zip: Path, asset_id: str) -> bool:
        temp_zip = asset_zip.with_suffix(f"{asset_zip.suffix}.tmp")
        files = [
            path
            for path in asset_dir.rglob("*")
            if path.is_file() and path.name not in {"metadata.json", asset_zip.name, temp_zip.name}
        ]
        if not files:
            return False
        if temp_zip.exists():
            temp_zip.unlink()
        try:
            with zipfile.ZipFile(temp_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(f"{asset_id}/", "")
                for file_path in files:
                    relative_path = file_path.relative_to(asset_dir)
                    archive.write(file_path, arcname=str(Path(asset_id) / relative_path).replace("\\", "/"))
            os.replace(temp_zip, asset_zip)
        except Exception:
            if temp_zip.exists():
                temp_zip.unlink()
            raise
        return True


lam_asset_library = LamAssetLibrary()

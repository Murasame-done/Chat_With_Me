import json
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from loguru import logger

try:
    from ..models.avatar import SessionCreate, SessionResponse
except ImportError:
    from models.avatar import SessionCreate, SessionResponse


class SessionService:
    def __init__(self):
        self.sessions_dir = Path("sessions")
        self.configs_dir = Path("config")
        self.avatars_dir = Path("avatars")
        self.sessions_dir.mkdir(exist_ok=True)
        self.configs_dir.mkdir(exist_ok=True)

    def create_session(self, session_data: SessionCreate) -> str:
        session_id = str(uuid.uuid4())
        avatar_info = self._load_avatar_info(session_data.avatar_id)
        config_file = None
        if avatar_info:
            avatar_config = Path(avatar_info.get("config_file") or "")
            if avatar_config.exists():
                session_config = self.configs_dir / f"session_{session_id}.yaml"
                shutil.copyfile(avatar_config, session_config)
                config_file = str(session_config)

        session_info = {
            "id": session_id,
            "avatar_id": session_data.avatar_id,
            "session_name": session_data.session_name or f"Session_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "config_file": config_file,
        }
        with (self.sessions_dir / f"session_{session_id}.json").open("w", encoding="utf-8") as file:
            json.dump(session_info, file, ensure_ascii=False, indent=2)
        return session_id

    def _load_avatar_info(self, avatar_id: str) -> Optional[dict]:
        path = self.avatars_dir / f"{avatar_id}.json"
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def get_session(self, session_id: str) -> Optional[SessionResponse]:
        session_file = self.sessions_dir / f"session_{session_id}.json"
        if not session_file.exists():
            return None
        with session_file.open("r", encoding="utf-8") as file:
            session_info = json.load(file)
        return SessionResponse(**session_info)

    def get_all_sessions(self) -> List[SessionResponse]:
        sessions = []
        for json_file in self.sessions_dir.glob("session_*.json"):
            try:
                with json_file.open("r", encoding="utf-8") as file:
                    sessions.append(SessionResponse(**json.load(file)))
            except Exception as exc:
                logger.error(f"Error loading session {json_file}: {exc}")
        sessions.sort(key=lambda item: item.created_at, reverse=True)
        return sessions

    def update_session_status(self, session_id: str, status: str) -> bool:
        session_file = self.sessions_dir / f"session_{session_id}.json"
        if not session_file.exists():
            return False
        with session_file.open("r", encoding="utf-8") as file:
            session_info = json.load(file)
        session_info["status"] = status
        session_info["updated_at"] = datetime.now().isoformat()
        with session_file.open("w", encoding="utf-8") as file:
            json.dump(session_info, file, ensure_ascii=False, indent=2)
        return True

    def delete_session(self, session_id: str) -> bool:
        session_file = self.sessions_dir / f"session_{session_id}.json"
        if not session_file.exists():
            return False
        with session_file.open("r", encoding="utf-8") as file:
            session_info = json.load(file)
        config_file = Path(session_info.get("config_file") or "")
        if config_file.exists():
            config_file.unlink()
        session_file.unlink()
        return True


session_service = SessionService()


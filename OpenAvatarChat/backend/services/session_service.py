import json
import uuid
from pathlib import Path
from datetime import datetime
from typing import List, Optional
from loguru import logger

from models.avatar import SessionCreate, SessionResponse

class SessionService:
    def __init__(self):
        self.sessions_dir = Path("sessions")
        self.sessions_dir.mkdir(exist_ok=True)

    def create_session(self, session_data: SessionCreate) -> str:
        """创建会话"""
        session_id = str(uuid.uuid4())
        
        session_info = {
            "id": session_id,
            "avatar_id": session_data.avatar_id,
            "session_name": session_data.session_name or f"Session_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        session_file = self.sessions_dir / f"session_{session_id}.json"
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(session_info, f, ensure_ascii=False, indent=2)
        
        return session_id

    def get_session(self, session_id: str) -> Optional[SessionResponse]:
        """获取会话"""
        session_file = self.sessions_dir / f"session_{session_id}.json"
        if not session_file.exists():
            return None
        
        with open(session_file, 'r', encoding='utf-8') as f:
            session_info = json.load(f)
        
        return SessionResponse(
            id=session_info["id"],
            avatar_id=session_info["avatar_id"],
            session_name=session_info["session_name"],
            status=session_info["status"],
            created_at=session_info["created_at"],
            updated_at=session_info.get("updated_at")
        )

    def get_all_sessions(self) -> List[SessionResponse]:
        """获取所有会话"""
        sessions = []
        for json_file in self.sessions_dir.glob("session_*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    session_info = json.load(f)
                    sessions.append(SessionResponse(
                        id=session_info["id"],
                        avatar_id=session_info["avatar_id"],
                        session_name=session_info["session_name"],
                        status=session_info["status"],
                        created_at=session_info["created_at"],
                        updated_at=session_info.get("updated_at")
                    ))
            except Exception as e:
                logger.error(f"Error loading session {json_file}: {e}")
        
        sessions.sort(key=lambda x: x.created_at, reverse=True)
        return sessions

    def update_session_status(self, session_id: str, status: str) -> bool:
        """更新会话状态"""
        session_file = self.sessions_dir / f"session_{session_id}.json"
        if not session_file.exists():
            return False
        
        with open(session_file, 'r', encoding='utf-8') as f:
            session_info = json.load(f)
        
        session_info["status"] = status
        session_info["updated_at"] = datetime.now().isoformat()
        
        with open(session_file, 'w', encoding='utf-8') as f:
            json.dump(session_info, f, ensure_ascii=False, indent=2)
        
        return True

    def delete_session(self, session_id: str) -> bool:
        """删除会话"""
        session_file = self.sessions_dir / f"session_{session_id}.json"
        if not session_file.exists():
            return False
        
        session_file.unlink()
        return True


# 全球实例
session_service = SessionService()
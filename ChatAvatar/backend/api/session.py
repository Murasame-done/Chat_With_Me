# backend/api/session.py
from fastapi import APIRouter, HTTPException
from typing import List

try:
    from ..models.avatar import SessionCreate, SessionResponse
    from ..services.session_service import session_service
except ImportError:
    from models.avatar import SessionCreate, SessionResponse
    from services.session_service import session_service

router = APIRouter()


@router.post("/", response_model=SessionResponse)
async def create_session(session_data: SessionCreate):
    """创建会话"""
    try:
        session_id = session_service.create_session(session_data)
        session = session_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=500, detail="Failed to create session")
        return session
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/", response_model=List[SessionResponse])
async def get_sessions():
    """获取所有会话"""
    try:
        sessions = session_service.get_all_sessions()
        return sessions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """获取特定会话"""
    try:
        session = session_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.put("/{session_id}/status")
async def update_session_status(session_id: str, status: str):
    """更新会话状态"""
    try:
        valid_statuses = ["active", "paused", "ended"]
        if status not in valid_statuses:
            raise HTTPException(status_code=400, detail=f"Invalid status. Valid values: {valid_statuses}")
        
        success = session_service.update_session_status(session_id, status)
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"message": f"Session status updated to {status}"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    """删除会话"""
    try:
        success = session_service.delete_session(session_id)
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"message": "Session deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


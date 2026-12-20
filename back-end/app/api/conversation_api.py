from fastapi import APIRouter, Depends, Body
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.db.sqlite_db import get_db
from app.modules.conversation import conversation_service

router = APIRouter(prefix="/api/conversation", tags=["会话管理"])


class ConversationCreateRequest(BaseModel):
    doc_id: str | None = None


class ConversationTitleUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=50, description="新的会话标题")


@router.post("/create")
def create_conversation(payload: ConversationCreateRequest, db: Session = Depends(get_db)):
    data = conversation_service.create_conversation(db, payload.doc_id)
    return {"code": 0, "msg": "success", "data": data}


@router.get("/list")
def list_conversations(db: Session = Depends(get_db)):
    return {"code": 0, "msg": "success", "data": conversation_service.list_conversations(db)}


@router.get("/{conversation_id}/messages")
def get_messages(conversation_id: str, db: Session = Depends(get_db)):
    return {"code": 0, "msg": "success", "data": conversation_service.get_messages(db, conversation_id)}


@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conversation_service.delete_conversation(db, conversation_id)
    return {"code": 0, "msg": "删除成功", "data": None}


@router.patch("/{conversation_id}/title")
def update_conversation_title(conversation_id: str, body: ConversationTitleUpdate, db: Session = Depends(get_db)):
    success = conversation_service.rename_conversation(db, conversation_id, body.title)
    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")
    return {
        "code": 0,"msg": "修改成功",
        "data": {
            "conversation_id": conversation_id,
            "title": body.title.strip()[:50]
        }
    }

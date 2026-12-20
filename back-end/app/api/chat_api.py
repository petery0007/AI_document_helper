import json
from fastapi import APIRouter, Depends, Query, Body
from starlette.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db.sqlite_db import get_db, Conversation
from app.modules.rag.rag_service import RAGService

router = APIRouter(prefix="/api", tags=["问答"])
rag = RAGService()


class ChatRequest(BaseModel):
    question: str
    conversation_id: str | None = None
    doc_id: str | None = None


# ---------- 非流式 ----------
@router.post("/chat")
def chat(body: ChatRequest, db: Session = Depends(get_db)):
    try:
        answer, references, conversation_title = rag.query(db, body.question, body.conversation_id, body.doc_id)
        return {
            "code": 0,
            "msg": "success",
            "data": {"answer": answer, "references": references, "conversation_title": conversation_title},
        }
    except Exception as e:
        return {"code": 1, "msg": f"问答失败: {str(e)}", "data": None}


# ---------- 流式（SSE） ----------
@router.get("/chat/stream")
async def chat_stream(
        question: str = Query(...),
        conversation_id: str = Query(None),
        doc_id: str = Query(None),
        db: Session = Depends(get_db),
):
    async def event_generator():
        try:
            # 用来存最终的conversation_id，循环结束后查标题
            final_conv_id = conversation_id
            async for ev in rag.astream_query(db, question, conversation_id, doc_id):
                if ev["type"] == "references":
                    # 引用事件：前端解析 type 识别，不当作文本追加
                    payload = {"type": "references", "items": ev["items"]}
                    yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
                elif ev["type"] == "text":
                    payload = {"type": "text", "content": ev["content"]}
                    yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
            # ========== 循环结束！流内容全部输出完，在这里发送标题更新事件 ==========
            if final_conv_id:
                conv = db.query(Conversation).filter(
                    Conversation.conversation_id == final_conv_id
                ).first()
                if conv:
                    title_payload = {"type": "title_update", "title": conv.title}
                    yield f"data: {json.dumps(title_payload, ensure_ascii=False)}\n\n"
            # 结束标记
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: 生成失败: {str(e)}\n\n"
            yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
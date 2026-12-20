import uuid
import json
from datetime import datetime
from sqlalchemy.orm import Session
from app.db.sqlite_db import Conversation, Message
from app.modules.rag.rag_service import rag_service
from langchain_core.messages import HumanMessage

def _gen_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def _generate_title_by_llm(question: str) -> str:
    """内部工具：调用 LLM 生成简洁会话标题，失败返回兜底截取结果"""
    try:
        prompt = (
            "请根据用户的提问，生成一个简洁准确的会话标题。\n"
            "要求：不超过12个字，不要加引号、标点符号和多余解释，直接返回标题文本。\n"
            f"用户提问：{question}"
        )
        # 调用大模型（根据你实际的 LLM 封装方法调整参数）
        result = rag_service.llm.invoke([HumanMessage(content=prompt)])
        title = result.content.strip().replace("\n", "")
        # 二次兜底：防止模型返回异常长文本
        return title[:20] if title else question[:20]
    except Exception:
        # LLM 调用失败，回退到原截取逻辑
        return question[:20]


def create_conversation(db: Session, doc_id: str | None = None) -> dict:
    conv = Conversation(
        conversation_id=_gen_id("conv"),
        title="新对话",
        doc_id=doc_id,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {"conversation_id": conv.conversation_id, "title": conv.title}


def list_conversations(db: Session) -> list[dict]:
    convs = db.query(Conversation).order_by(Conversation.update_time.desc()).all()
    return [
        {
            "conversation_id": c.conversation_id,
            "title": c.title,
            "update_time": c.update_time.strftime("%Y-%m-%d %H:%M:%S") if c.update_time else "",
        }
        for c in convs
    ]


def get_messages(db: Session, conversation_id: str) -> list[dict]:
    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.create_time.asc())
        .all()
    )
    result = []
    for m in msgs:
        refs = []
        if m.references:
            try:
                refs = json.loads(m.references)
            except Exception:
                refs = []
        result.append(
            {
                "role": m.role,
                "content": m.content,
                "references": refs,
                "create_time": m.create_time.strftime("%Y-%m-%d %H:%M:%S") if m.create_time else "",
            }
        )
    return result


def delete_conversation(db: Session, conversation_id: str) -> None:
    """级联删除：先删消息，再删会话"""
    db.query(Message).filter(Message.conversation_id == conversation_id).delete()
    db.query(Conversation).filter(Conversation.conversation_id == conversation_id).delete()
    db.commit()


def save_message(db: Session, conversation_id: str, role: str, content: str, references: list | None = None) -> None:
    msg = Message(
        message_id=_gen_id("msg"),
        conversation_id=conversation_id,
        role=role,
        content=content,
        references=json.dumps(references or [], ensure_ascii=False),
    )
    db.add(msg)
    db.commit()


def touch_conversation(db: Session, conversation_id: str, first_question: str | None = None) -> None:
    """刷新会话时间；首条问题调用 LLM 生成短标题，失败自动兜底截取前20字"""
    conv = db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
    if not conv:
        return
    if first_question and conv.title == "新对话":
        # 替换原切片逻辑，改为 LLM 生成
        conv.title = _generate_title_by_llm(first_question)
    conv.update_time = datetime.now()
    db.commit()

def rename_conversation(db: Session, conversation_id: str, new_title: str) -> bool:
    """手动修改会话名称
    返回 True 修改成功，False 会话不存在
    """
    conv = db.query(Conversation).filter(Conversation.conversation_id == conversation_id).first()
    if not conv:
        return False
    # 去除首尾空格并限制最大长度，避免异常输入
    conv.title = new_title.strip()[:50]
    conv.update_time = datetime.now()
    db.commit()
    return True

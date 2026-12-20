import os
import uuid
from fastapi import UploadFile
from sqlalchemy.orm import Session
from app.db.sqlite_db import Document
from app.db.milvus_client import get_vector_store
from app.modules.document.indexer import DocumentIndexer

UPLOAD_DIR = "data/uploads"


def list_documents(db: Session) -> list[dict]:
    docs = db.query(Document).order_by(Document.upload_time.desc()).all()
    return [
        {
            "doc_id": d.doc_id,
            "filename": d.filename,
            "file_type": d.file_type,
            "chunk_count": d.chunk_count,
            "status": d.status,
            "upload_time": d.upload_time.strftime("%Y-%m-%d %H:%M:%S") if d.upload_time else "",
        }
        for d in docs
    ]


def _save_uploaded_file(file: UploadFile) -> str:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    file_id = uuid.uuid4().hex
    path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")
    with open(path, "wb") as f:
        f.write(file.file.read())
    return path


def upload_document(db: Session, file: UploadFile) -> dict:
    path = _save_uploaded_file(file)
    indexer = DocumentIndexer()
    doc_id = indexer.index_document(path, file.filename)
    doc = db.query(Document).filter(Document.doc_id == doc_id).first()
    return {
        "doc_id": doc_id,
        "filename": file.filename,
        "status": doc.status if doc else "processing",
    }


def delete_document(db: Session, doc_id: str) -> None:
    # 1. 清理 Milvus 中该文档的全部向量（filter 用 Milvus 表达式字符串）
    vector_store = get_vector_store()
    try:
        vector_store.delete(expr=f'doc_id == "{doc_id}"')
    except Exception as e:
        # 向量删除失败不阻断元数据删除，仅打印日志
        print(f"[warn] 删除 Milvus 向量异常: {e}")

    # 2. 删除 SQLite 文档记录
    db.query(Document).filter(Document.doc_id == doc_id).delete()
    db.commit()

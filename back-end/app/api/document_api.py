from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.orm import Session
from app.db.sqlite_db import get_db
from app.modules.document import document_service

router = APIRouter(prefix="/api/document", tags=["文档管理"])


@router.post("/upload")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        data = document_service.upload_document(db, file)
        return {"code": 0, "msg": "上传成功", "data": data}
    except Exception as e:
        return {"code": 1, "msg": f"上传失败: {str(e)}", "data": None}


@router.get("/list")
def list_documents(db: Session = Depends(get_db)):
    return {"code": 0, "msg": "success", "data": document_service.list_documents(db)}


@router.delete("/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db)):
    document_service.delete_document(db, doc_id)
    return {"code": 0, "msg": "删除成功", "data": None}

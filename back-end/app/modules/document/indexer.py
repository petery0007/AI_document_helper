import uuid
from app.db.milvus_client import get_vector_store
from app.db.sqlite_db import get_db, Document
from app.modules.document.parser import DocumentParser

class DocumentIndexer:
    def __init__(self):
        self.parser = DocumentParser()
        self.vector_store = get_vector_store()

    def index_document(self, file_path: str, filename: str) -> str:
        """完整入库流程：解析→切分→向量化→入库→更新元数据"""
        db = next(get_db())
        doc_id = str(uuid.uuid4()).replace("-", "")
        doc_record=None
        try:
            # 1. 解析切分
            chunks = self.parser.parse_file(file_path, filename)

            # 2. 写入SQLite元数据
            doc_record = Document(
                doc_id=doc_id,
                filename=filename,
                file_type=filename.split(".")[-1],
                chunk_count=len(chunks),
                status="processing"
            )
            db.add(doc_record)
            db.commit()

            # 3. 批量向量化并写入Milvus（分批写入避免超时）
            texts = [chunk["content"] for chunk in chunks]
            metadatas = [{**chunk["metadata"], "doc_id": doc_id} for chunk in chunks]

            batch_size = 20
            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i:i+batch_size]
                batch_metas = metadatas[i:i+batch_size]
                self.vector_store.add_texts(batch_texts, batch_metas)

            # 4. 更新状态为完成
            doc_record.status = "completed"
            db.commit()
            print(f"✅ 文档 {filename} 入库完成，共 {len(chunks)} 个块")
            return doc_id

        except Exception as e:
            db.rollback()
            doc_record = db.query(Document).filter(Document.doc_id == doc_id).first()
            if doc_record:
                doc_record.status = "failed"
                db.commit()
            raise e

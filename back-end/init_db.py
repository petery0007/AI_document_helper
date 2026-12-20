from app.db.sqlite_db import init_db
from app.db.milvus_client import get_vector_store

if __name__ == "__main__":
    init_db()
    print("✅ SQLite数据库初始化完成")

    vs = get_vector_store()
    vs.add_texts(["初始化测试文本"], metadatas=[{"doc_id": "init_test"}])
    print("✅ Milvus集合初始化完成")

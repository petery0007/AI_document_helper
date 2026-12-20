from app.db.milvus_client import get_vector_store

vs = get_vector_store()
collection = vs.col

# 加载集合
collection.load()

# 查询所有 doc_id，看看库里到底有哪些文档
res = collection.query(
    expr="",
    output_fields=["doc_id", "filename"],
    limit=100
)

print("库里所有向量的doc_id：")
doc_ids = set()
for item in res:
    doc_ids.add(item.get("doc_id"))
    print(item)

print(f"\n去重后的文档列表：{doc_ids}")
print(f"是否存在目标doc_id：{'9a621151e85f4cee80ccc3a291c0bc2f' in doc_ids}")

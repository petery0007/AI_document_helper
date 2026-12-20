from app.modules.rag.rag_service import RAGService

rag = RAGService()
answer, refs = rag.query("文档里讲了什么核心内容？","9a621151e85f4cee80ccc3a291c0bc2f")
print("回答：\n", answer)
print("\n引用片段：")
for i, ref in enumerate(refs):
    print(f"[{i+1}] {ref[:80]}...")

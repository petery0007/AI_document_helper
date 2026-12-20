from app.modules.document.indexer import DocumentIndexer

indexer = DocumentIndexer()
doc_id = indexer.index_document("测试文档.txt", "测试文档.txt")
print("入库成功，文档ID：", doc_id)

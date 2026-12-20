import warnings
# 屏蔽milvus相关弃用警告
warnings.filterwarnings("ignore", category=DeprecationWarning)
from pymilvus import PyMilvusDeprecationWarning
warnings.filterwarnings("ignore", category=PyMilvusDeprecationWarning)


from langchain_milvus import Milvus
from langchain_community.embeddings import DashScopeEmbeddings
from app.config import settings

# 初始化嵌入模型
embeddings = DashScopeEmbeddings(
    model=settings.EMBEDDING_MODEL_NAME,
    dashscope_api_key=settings.DASHSCOPE_API_KEY
)

# 初始化Milvus向量库实例
vector_store = Milvus(
    embedding_function=embeddings,
    collection_name=settings.MILVUS_COLLECTION_NAME,
    connection_args={
        "host": settings.MILVUS_HOST,
        "port": settings.MILVUS_PORT
    },
    text_field="content",
    vector_field="vector",
    enable_dynamic_field=True,
    auto_id=True,
    drop_old=False  # 开发阶段需要重置数据时再设为True
)

def get_vector_store():
    return vector_store
